"""
Conversation memory — maintains multi-turn chat history.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
import time

import config


@dataclass
class Message:
    role: str
    content: str
    timestamp: float = field(default_factory=time.time)


class Conversation:
    """Single-session conversation history."""

    def __init__(self, max_turns: int = config.MAX_HISTORY_TURNS) -> None:
        self._messages: list[Message] = []
        self.max_turns = max_turns

    def add_user(self, text: str) -> None:
        self._messages.append(Message("user", text))
        self._prune()

    def add_assistant(self, text: str) -> None:
        self._messages.append(Message("assistant", text))
        self._prune()

    def add_system(self, text: str) -> None:
        self._messages.append(Message("system", text))

    def get_context(self) -> list[dict]:
        """Return messages as list of {role, content} dicts."""
        return [{"role": m.role, "content": m.content} for m in self._messages]

    def clear(self) -> None:
        self._messages.clear()

    def _prune(self) -> None:
        """Keep only max_turns * 2 non-system messages."""
        non_system = [m for m in self._messages if m.role != "system"]
        system = [m for m in self._messages if m.role == "system"]
        if len(non_system) > self.max_turns * 2:
            non_system = non_system[-(self.max_turns * 2) :]
        self._messages = system + non_system


class ConversationManager:
    """Multi-session conversation store."""

    def __init__(self) -> None:
        self._sessions: dict[str, Conversation] = {}

    def get(self, session_id: str) -> Conversation:
        if session_id not in self._sessions:
            self._sessions[session_id] = Conversation()
        return self._sessions[session_id]

    def clear(self, session_id: str) -> None:
        if session_id in self._sessions:
            self._sessions[session_id].clear()
