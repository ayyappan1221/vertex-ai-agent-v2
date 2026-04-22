"""
Text-to-Speech using Kokoro ONNX.
Lazy-loads the model on first call.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Tuple

import numpy as np
import sounddevice as sd

import config

TTS_GAIN = 1.8  # Volume boost (Kokoro output can be quiet)


class TTS:
    """Kokoro ONNX TTS wrapper."""

    def __init__(self) -> None:
        self._kokoro: Any = None  # lazy-loaded; type: ignore

    def _load(self) -> None:
        if self._kokoro is None:
            from kokoro_onnx import Kokoro  # type: ignore[import]

            self._kokoro = Kokoro(
                str(config.KOKORO_MODEL_FILE),
                str(config.KOKORO_VOICES_FILE),
            )

    def synthesize(self, text: str) -> Tuple[np.ndarray, int]:
        """
        Synthesize text to audio.
        Returns (float32_array, sample_rate).
        """
        self._load()
        samples, sr = self._kokoro.create(
            text,
            voice=config.KOKORO_VOICE,
            speed=config.KOKORO_SPEED,
            lang=config.KOKORO_LANG,
        )
        audio = np.clip(np.array(samples, dtype=np.float32) * TTS_GAIN, -1.0, 1.0)
        return audio, int(sr)

    def speak(self, text: str) -> float:
        """Synthesize and play audio. Returns elapsed seconds."""
        t0 = time.perf_counter()
        audio, sr = self.synthesize(text)
        sd.play(audio, samplerate=sr)
        sd.wait()
        return time.perf_counter() - t0


# ── Singleton ────────────────────────────────────────────────────────────────

_instance: Optional[TTS] = None


def get_tts() -> TTS:
    global _instance
    if _instance is None:
        _instance = TTS()
    return _instance
