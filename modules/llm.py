"""
LLM client using Ollama.

Main interface:
  complete(messages, tools, lang) -> str          — blocking, full response
  chat(messages, tools, lang) -> ([], generator)  — streaming sentences
"""

from __future__ import annotations

import json
import re
from typing import Any, Generator, Optional

import ollama

import config

# Sentence-splitting pattern
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class LLM:
    """Ollama-based LLM."""

    def __init__(self, tool_handler=None) -> None:
        self._client = ollama.Client(host=config.OLLAMA_HOST)
        self._tool_handler = tool_handler

    # ── Public API ─────────────────────────────────────────────────────────

    def complete(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        lang: str = "en",
    ) -> str:
        """Blocking call — returns full response string."""
        msgs = self._inject_lang(messages, lang)
        return self._execute(msgs, tools or [])

    def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        lang: str = "en",
    ) -> tuple[list[str], Generator[str, None, None]]:
        """
        Streaming call — returns ([], generator_of_sentences).
        Caller iterates the generator; completed sentences are also stored in the list.
        """
        collected: list[str] = []
        msgs = self._inject_lang(messages, lang)

        def _gen() -> Generator[str, None, None]:
            full = self._execute(msgs, tools or [])
            sentences = _SENTENCE_END.split(full)
            for s in sentences:
                s = s.strip()
                if s:
                    collected.append(s)
                    yield s

        return collected, _gen()

    # ── Internals ──────────────────────────────────────────────────────────

    @staticmethod
    def _inject_lang(messages: list[dict], lang: str) -> list[dict]:
        """Ensure the system message contains an English-only instruction."""
        msgs = [dict(m) for m in messages]  # shallow copy
        english_note = "IMPORTANT: Always respond in English only."
        for m in msgs:
            if m.get("role") == "system":
                if "English" not in m["content"]:
                    m["content"] = english_note + "\n\n" + m["content"]
                return msgs
        msgs.insert(0, {"role": "system", "content": english_note})
        return msgs

    def _execute(self, messages: list[dict], tools: list[dict]) -> str:
        """
        Execute LLM with Ollama using chat API.
        """
        # Build messages for chat API
        chat_msgs = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role in ("system", "user", "assistant"):
                chat_msgs.append({"role": role, "content": content})

        response = self._client.chat(
            model=config.OLLAMA_MODEL_EN,
            messages=chat_msgs,
            options={
                "temperature": config.LLM_TEMPERATURE,
                "num_ctx": config.LLM_CTX,
                "num_predict": config.LLM_MAX_TOKENS,
            },
        )

        return (response.message.content or "").strip()


# ── Singletons ──────────────────────────────────────────────────────────────

_instances: dict[int, "LLM"] = {}


def get_llm(tool_handler=None) -> "LLM":
    key = id(tool_handler)
    if key not in _instances:
        _instances[key] = LLM(tool_handler)
    return _instances[key]
