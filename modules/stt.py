"""
Speech-to-Text using faster-whisper (large-v3).
Model files are stored directly in models/whisper/ (not a subfolder).
"""

from __future__ import annotations

import numpy as np
from faster_whisper import WhisperModel

import config

# Common hotel terms for the initial prompt
_HOTEL_CONTEXT = (
    "Grand Vertex Hotel. Room booking, check-in, check-out, suite, deluxe, "
    "standard room, WiFi, breakfast, amenities, reservation."
)


class STT:
    """Wrapper around faster-whisper WhisperModel."""

    def __init__(self) -> None:
        model_path = str(config.WHISPER_MODEL_PATH)
        self._model = WhisperModel(
            model_path,
            device=config.WHISPER_DEVICE,
            compute_type=config.WHISPER_COMPUTE,
            local_files_only=True,
        )

    def transcribe(self, audio: np.ndarray, lang: str = "en") -> str:
        """
        Transcribe float32 audio array to text.
        Returns empty string if nothing is transcribed.
        """
        if audio is None or len(audio) == 0:
            return ""

        # Ensure float32 in [-1, 1]
        audio = audio.astype(np.float32)
        peak = np.max(np.abs(audio))
        if peak > 0:
            audio = audio / peak

        segments, _info = self._model.transcribe(
            audio,
            language=lang,
            beam_size=config.WHISPER_BEAM_SIZE,
            temperature=0.0,
            initial_prompt=_HOTEL_CONTEXT,
            vad_filter=True,
            vad_parameters={
                "threshold": 0.3,
                "min_speech_duration_ms": 250,
                "min_silence_duration_ms": 500,
                "speech_pad_ms": 200,
            },
            condition_on_previous_text=False,
            no_speech_threshold=0.7,
            compression_ratio_threshold=2.4,
        )

        text = " ".join(seg.text.strip() for seg in segments).strip()
        return _post_process(text)


def _post_process(text: str) -> str:
    """Light corrections for common hotel mis-transcriptions."""
    fixes = {
        " sweets ": " suite ",
        "sweet ": "suite ",
        " delux ": " deluxe ",
        "wi fi": "WiFi",
        "wifi": "WiFi",
        "check in": "check-in",
        "check out": "check-out",
        " a c ": " AC ",
        " ac ": " AC ",
    }
    low = text.lower()
    result = text
    for bad, good in fixes.items():
        if bad in low:
            result = result.replace(bad, good)
    return result.strip()


# Module-level singleton
_instance: STT | None = None


def get_stt() -> STT:
    global _instance
    if _instance is None:
        _instance = STT()
    return _instance
