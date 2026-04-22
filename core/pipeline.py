"""
Voice pipeline: STT → LLM → TTS.
process_audio  — full voice round-trip
process_text   — skip STT (type mode)
speak          — TTS only
greet          — play greeting
"""

from __future__ import annotations

import time
from typing import Optional, Generator

import numpy as np
import sounddevice as sd

import config
from core.conversation import ConversationManager
from modules.stt import STT, get_stt
from modules.llm import LLM, get_llm
from modules.tts import TTS, get_tts


class VoicePipeline:
    """End-to-end voice pipeline for a given persona."""

    def __init__(self, persona, tool_handler=None) -> None:
        self.persona = persona
        self._stt: STT = get_stt()
        self._llm: LLM = get_llm(tool_handler)
        self._tts: TTS = get_tts()
        self._conv = ConversationManager()

        # Timing stats (milliseconds)
        self.stats: dict = {
            "stt_ms": 0,
            "llm_ms": 0,
            "tts_ms": 0,
            "total_turns": 0,
        }

    # ── helpers ────────────────────────────────────────────────────────────

    def _build_messages(self, session_id: str) -> list[dict]:
        """System prompt + conversation history."""
        history = self._conv.get(session_id).get_context()
        # Remove any existing system messages from history (we prepend ours)
        history = [m for m in history if m["role"] != "system"]
        return [{"role": "system", "content": self.persona.system_prompt}] + history

    # ── public API ─────────────────────────────────────────────────────────

    def process_audio(
        self,
        audio: np.ndarray,
        session_id: str = "default",
    ) -> tuple[str, str, Optional[np.ndarray]]:
        """
        Full voice round-trip.
        Returns (user_text, response_text, tts_audio_array).
        user_text is empty string if STT found nothing.
        """
        # STT
        t0 = time.perf_counter()
        user_text = self._stt.transcribe(audio)
        self.stats["stt_ms"] = int((time.perf_counter() - t0) * 1000)

        if not user_text.strip():
            return "", "", None

        # Add to history
        self._conv.get(session_id).add_user(user_text)

        # LLM
        t1 = time.perf_counter()
        messages = self._build_messages(session_id)
        response_text = self._llm.complete(
            messages,
            tools=self.persona.tools,
            lang=config.LANG_ENGLISH,
        )
        self.stats["llm_ms"] = int((time.perf_counter() - t1) * 1000)
        self._conv.get(session_id).add_assistant(response_text)
        self.stats["total_turns"] += 1

        # TTS
        t2 = time.perf_counter()
        audio_out, _sr = self._tts.synthesize(response_text)
        self.stats["tts_ms"] = int((time.perf_counter() - t2) * 1000)

        return user_text, response_text, audio_out

    def process_text(
        self,
        user_text: str,
        session_id: str = "default",
    ) -> tuple[str, str]:
        """
        Text → LLM → response text (no STT, no TTS).
        Returns (user_text, response_text).
        """
        self._conv.get(session_id).add_user(user_text)

        t1 = time.perf_counter()
        messages = self._build_messages(session_id)
        response_text = self._llm.complete(
            messages,
            tools=self.persona.tools,
            lang=config.LANG_ENGLISH,
        )
        self.stats["llm_ms"] = int((time.perf_counter() - t1) * 1000)
        self._conv.get(session_id).add_assistant(response_text)
        self.stats["total_turns"] += 1

        return user_text, response_text

    def speak(self, text: str) -> float:
        """Synthesize and play text. Returns duration in seconds."""
        return self._tts.speak(text)

    def greet(self) -> str:
        """Play greeting audio and return greeting text."""
        text = self.persona.greeting
        self.speak(text)
        return text

    def clear_session(self, session_id: str = "default") -> None:
        """Clear conversation history for a session."""
        self._conv.clear(session_id)

    def stream_response(
        self,
        user_text: str,
        session_id: str = "default",
    ) -> Generator[tuple[str, Optional[np.ndarray]], None, None]:
        """
        Streaming version: yields (sentence, audio_chunk) pairs.
        Useful for low-latency sentence-by-sentence playback.
        """
        self._conv.get(session_id).add_user(user_text)
        messages = self._build_messages(session_id)
        full_resp = []

        _collected, gen = self._llm.chat(
            messages,
            tools=self.persona.tools,
            lang=config.LANG_ENGLISH,
        )

        for sentence in gen:
            if sentence.strip():
                full_resp.append(sentence)
                audio, _sr = self._tts.synthesize(sentence)
                yield sentence, audio

        self._conv.get(session_id).add_assistant(" ".join(full_resp))
        self.stats["total_turns"] += 1


def create_pipeline(persona_name: str = "hotel", tool_handler=None) -> VoicePipeline:
    from personas.hotel_receptionist import HotelReceptionist

    persona = HotelReceptionist()
    return VoicePipeline(persona, tool_handler)
