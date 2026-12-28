# -*- coding: utf-8 -*-
"""How a game protects its code while a line is translated.

Tags, variables and control codes differ per game engine, so every translation
request carries the guard of its own game. There is deliberately no global
"current guard": the editor and a translation run can work at the same time.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Literal, Optional, Protocol, Tuple

Mode = Literal["token", "xml", "html"]


@dataclass(frozen=True)
class SplitPlan:
    """A line that holds several texts, sent to the engine one by one."""

    parts: List[str]
    join: Callable[[List[str]], Optional[str]]  # None: the parts no longer fit together
    label: str = ""
    # Parts before this index are only the frame around the texts.
    first_text: int = 0


class TextGuard(Protocol):
    # Completes "You are localizing ... from English into Turkish."
    prompt_context: str
    # Part of every placeholder token; still in a result = restoring failed.
    token_marker: str

    def protect(self, text: str, mode: Mode = "token") -> Tuple[str, Dict[str, str]]:
        """The text with its code replaced, and placeholder -> original code."""

    def restore(self, text: str, placeholders: Dict[str, str], mode: Mode = "token") -> str:
        """The code back in place of the placeholders."""

    def missing(self, text: str, placeholders: Dict[str, str]) -> List[str]:
        """Original codes that did not come back."""

    def inject(self, translated: str, protected: str, placeholders: Dict[str, str], missing: List[str]) -> str:
        """Put codes the engine dropped back at a proportional position."""

    def split(self, text: str) -> Optional[SplitPlan]:
        """How to send a line that packs several texts, or None."""

    def tidy(self, text: str) -> str:
        """Undo spaces an engine added inside the game's codes."""

    def normalize(self, original: str, translated: str) -> str:
        """Drop markup the engine put around the whole line on its own."""

    def problem(self, original: str, translated: str) -> Optional[str]:
        """Reason code why this translation would break the game, or None."""

    def repair(self, original: str, translated: str) -> str:
        """The translation with a repairable mistake fixed, else unchanged."""


class NoGuard:
    """Text without game code. Placeholders the caller made are still handled."""

    prompt_context = "a game"
    token_marker = "⟦"

    def protect(self, text: str, mode: Mode = "token") -> Tuple[str, Dict[str, str]]:
        return text, {}

    def restore(self, text: str, placeholders: Dict[str, str], mode: Mode = "token") -> str:
        for token, original in placeholders.items():
            text = text.replace(token, original)
        return text

    def missing(self, text: str, placeholders: Dict[str, str]) -> List[str]:
        return [original for original in placeholders.values() if original not in text]

    def inject(self, translated: str, protected: str, placeholders: Dict[str, str], missing: List[str]) -> str:
        return translated

    def tidy(self, text: str) -> str:
        return text

    def problem(self, original: str, translated: str) -> Optional[str]:
        return None

    def repair(self, original: str, translated: str) -> str:
        return translated

    def normalize(self, original: str, translated: str) -> str:
        return translated

    def split(self, text: str) -> Optional[SplitPlan]:
        return None
