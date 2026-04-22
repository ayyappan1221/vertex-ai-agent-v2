"""Abstract base persona."""

from __future__ import annotations
from abc import ABC, abstractmethod


class BasePersona(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    @property
    @abstractmethod
    def greeting(self) -> str: ...

    @property
    @abstractmethod
    def tools(self) -> list[dict]: ...
