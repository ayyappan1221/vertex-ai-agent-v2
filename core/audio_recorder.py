"""
Audio recorder with robust VAD.
- Amplitude-based VAD (primary), webrtcvad (optional enhancement)
- Very low threshold (0.003) to catch quiet laptop mics
- Buffers ALL audio once speech starts (silence preserved for Whisper)
- Exposes current_rms for live UI amplitude bar
"""

from __future__ import annotations

import math
import threading
from typing import Optional

import numpy as np
import sounddevice as sd

import config

# How many silence chunks before we stop recording
_SILENCE_FRAMES_LIMIT = int(config.SILENCE_TIMEOUT_S / config.CHUNK_DURATION_S)
# Minimum speech chunks to count as real speech (not noise)
_MIN_SPEECH_FRAMES = int(config.MIN_SPEECH_DURATION_MS / 1000 / config.CHUNK_DURATION_S)


class AudioRecorder:
    """Thread-safe audio recorder with VAD."""

    def __init__(self) -> None:
        self.sample_rate = config.SAMPLE_RATE_STT
        self.channels = config.CHANNELS
        self.chunk_size = int(self.sample_rate * config.CHUNK_DURATION_S)
        self.current_rms: float = 0.0
        self._threshold = config.SPEECH_RMS_THRESHOLD
        self._device_id = self._find_best_mic()

        # Try webrtcvad for better silence detection
        self._vad = None
        try:
            import webrtcvad

            self._vad = webrtcvad.Vad(config.VAD_AGGRESSIVENESS)
        except ImportError:
            pass  # fall back to amplitude only

    def _find_best_mic(self) -> int | None:
        """Find the laptop mic instead of a virtual/webcam mic if possible."""
        try:
            devices = sd.query_devices()
            for i, dev in enumerate(devices):
                name = dev["name"].lower()
                # Direct Realtek mic array (index 2 based on test output)
                if dev["max_input_channels"] > 0 and "realtek" in name:
                    if "webcam" not in name and "droid" not in name:
                        return i
                # Also try WASAPI version (index 16)
                if dev["max_input_channels"] > 0 and "wasapi" in name.lower():
                    name2 = dev["name"].lower()
                    if "realtek" in name2 and "array" in name2:
                        return i
        except Exception:
            pass
        # Use Realtek mic array directly (index 2 in current list)
        return 2

    # ── helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _rms(chunk: np.ndarray) -> float:
        """Root-mean-square of a float32 audio chunk."""
        f = chunk.astype(np.float32)
        return float(math.sqrt(np.mean(f * f)) if len(f) > 0 else 0.0)

    def _is_speech(self, chunk: np.ndarray, rms: float) -> bool:
        """Return True if chunk is likely speech."""
        if rms < self._threshold:
            return False
        if self._vad is not None:
            try:
                # webrtcvad needs exactly VAD_FRAME_MS ms of 16-bit PCM
                frame_samples = int(self.sample_rate * config.VAD_FRAME_MS / 1000)
                frame = chunk[:frame_samples]
                if len(frame) == frame_samples:
                    pcm = (frame * 32768).astype(np.int16).tobytes()
                    return self._vad.is_speech(pcm, self.sample_rate)
            except Exception:
                pass
        return True  # amplitude threshold passed, no VAD to contradict

    # ── public API ─────────────────────────────────────────────────────────

    def record_until_silence(
        self,
        timeout: float = config.RECORD_SECONDS,
        silence_threshold: float = config.SILENCE_TIMEOUT_S,
        stop_event: Optional[threading.Event] = None,
    ) -> np.ndarray:
        """
        Record until silence or timeout.
        Returns float32 numpy array (empty if no speech detected).
        """
        silence_limit = int(silence_threshold / config.CHUNK_DURATION_S)
        frames: list[np.ndarray] = []
        all_audio: list[np.ndarray] = []  # every chunk, for debugging
        speech_started = False
        silence_frames = 0
        speech_frames = 0
        max_frames = int(timeout / config.CHUNK_DURATION_S)
        frame_count = 0

        with sd.InputStream(
            samplerate=self.sample_rate,
            device=self._device_id,
            channels=self.channels,
            dtype="float32",
            blocksize=self.chunk_size,
        ) as stream:
            while frame_count < max_frames:
                if stop_event and stop_event.is_set():
                    break

                chunk, _ = stream.read(self.chunk_size)
                chunk = chunk[:, 0] if chunk.ndim > 1 else chunk.ravel()
                rms = self._rms(chunk)
                self.current_rms = rms
                frame_count += 1

                if self._is_speech(chunk, rms):
                    if not speech_started:
                        speech_started = True
                    frames.append(chunk)
                    speech_frames += 1
                    silence_frames = 0
                else:
                    if speech_started:
                        frames.append(chunk)  # keep silence mid-speech
                        silence_frames += 1
                        if silence_frames >= silence_limit:
                            break

        self.current_rms = 0.0

        if not speech_started or speech_frames < _MIN_SPEECH_FRAMES:
            return np.array([], dtype=np.float32)

        return np.concatenate(frames).astype(np.float32)

    def calibrate(self, seconds: float = 3.0) -> float:
        """
        Listen for `seconds` and return average RMS.
        Useful for choosing SPEECH_RMS_THRESHOLD.
        """
        samples = int(seconds / config.CHUNK_DURATION_S)
        rms_vals: list[float] = []
        with sd.InputStream(
            samplerate=self.sample_rate,
            device=self._device_id,
            channels=self.channels,
            dtype="float32",
            blocksize=self.chunk_size,
        ) as stream:
            for _ in range(samples):
                chunk, _ = stream.read(self.chunk_size)
                chunk = chunk[:, 0] if chunk.ndim > 1 else chunk.ravel()
                rms_vals.append(self._rms(chunk))
        avg = float(np.mean(rms_vals))
        # Suggest threshold as 2× ambient noise
        suggested = avg * 2.0
        return suggested


def get_recorder() -> AudioRecorder:
    return AudioRecorder()
