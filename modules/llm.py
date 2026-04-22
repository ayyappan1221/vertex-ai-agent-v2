"""
LLM client using Ollama generate API (compatible with GGUF models).
"""

import requests
import json
import re
from typing import Generator

import config

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class LLM:
    """Ollama-based LLM using chat API."""

    def __init__(self, tool_handler=None) -> None:
        self._url = f"{config.OLLAMA_HOST}/api/chat"
        self._tool_handler = tool_handler

    def complete(
        self,
        messages: list[dict],
        tools=None,
        lang: str = "en",
    ) -> str:
        msgs = self._inject_lang(messages, lang)
        return self._execute(msgs, tools or [])

    def chat(
        self,
        messages: list[dict],
        tools=None,
        lang: str = "en",
    ) -> tuple[list[str], Generator[str, None, None]]:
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

    @staticmethod
    def _inject_lang(messages: list[dict], lang: str) -> list[dict]:
        msgs = [dict(m) for m in messages]
        english_note = (
            "IMPORTANT: Respond in English only. Keep replies short (1-2 sentences)."
        )
        for m in msgs:
            if m.get("role") == "system":
                if "English" not in m["content"]:
                    m["content"] = english_note + "\n\n" + m["content"]
                return msgs
        msgs.insert(0, {"role": "system", "content": english_note})
        return msgs

    def _execute(self, messages: list[dict], tools: list[dict]) -> str:
        """Execute LLM with Ollama chat API."""
        # Build messages for chat API
        chat_messages = self._build_messages(messages)

        payload = {
            "model": config.OLLAMA_MODEL_EN,
            "messages": chat_messages,
            "stream": False,
            "options": {
                "temperature": config.LLM_TEMPERATURE,
                "num_ctx": config.LLM_CTX,
                "num_predict": config.LLM_MAX_TOKENS,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
            },
        }

        response = requests.post(
            self._url,
            json=payload,
            timeout=config.OLLAMA_TIMEOUT,
        )

        if response.status_code != 200:
            raise RuntimeError(
                f'"{config.OLLAMA_MODEL_EN}" failed (status {response.status_code}): {response.text[:200]}'
            )

        data = response.json()
        message = data.get("message", {})
        return (message.get("content", "") or "").strip()

    def _build_prompt(self, messages: list[dict]) -> str:
        """Build prompt from messages."""
        parts = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                parts.append(f"System: {content}")
            elif role == "user":
                parts.append(f"User: {content}")
            elif role == "assistant":
                parts.append(f"Assistant: {content}")
        return "\n\n".join(parts) + "\n\nAssistant:"

    def _build_messages(self, messages: list[dict]) -> list[dict]:
        """Build messages for chat API."""
        return [
            {"role": m.get("role", "user"), "content": m.get("content", "")}
            for m in messages
        ]


_instances: dict[int, "LLM"] = {}


def get_llm(tool_handler=None) -> "LLM":
    key = id(tool_handler)
    if key not in _instances:
        _instances[key] = LLM(tool_handler)
    return _instances[key]
