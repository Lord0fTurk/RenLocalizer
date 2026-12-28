# -*- coding: utf-8 -*-
"""Where the translation editor reads a game's lines from and writes them to."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from src.games.guard import TextGuard


@dataclass
class SaveOutcome:
    saved_ids: List[int] = field(default_factory=list)
    saved_files: List[str] = field(default_factory=list)
    conflicts: List[str] = field(default_factory=list)   # changed on disk since loading
    failed_ids: List[int] = field(default_factory=list)  # line no longer where it was
    errors: List[str] = field(default_factory=list)


class EditorSource(ABC):
    """The translations of one game, one language at a time.

    Rows are the dicts ``EditorStore`` keeps: ``original``, ``translated``,
    ``kind`` ("dialogue", "string" or "text"), ``file_path``, ``file_rel``,
    ``line``, ``block_id``, ``speaker``, ``speaker_name``, ``source_ref`` and
    ``rejected``. ``save`` gets the edited ones back, with the store's ``id``.
    """

    module: Any         # the GameModule
    run_path: Path      # what a run of this game is configured with
    root: str           # tells two games apart
    name: str
    guard: TextGuard

    @abstractmethod
    def languages(self) -> List[str]:
        """The languages this game has a translation in."""

    @abstractmethod
    def load(self, language: str) -> List[Dict[str, Any]]:
        """Every line of the translation."""

    @abstractmethod
    def save(self, language: str, rows: List[Dict[str, Any]]) -> SaveOutcome:
        """Put edited lines into the game."""

    @abstractmethod
    def cache_file(self, language: str) -> str:
        """The translation cache runs of this game use."""

    def output_dir(self, language: str) -> str:
        """The folder with the translated files, for the Developer page. "": none."""
        return ""

    def diagnostics_dir(self, language: str) -> str:
        """The folder with the last run's reports. "": none."""
        return ""

    def missed_texts(self, language: str) -> List[Dict[str, Any]]:
        """Texts the game showed without a translation, if it reports them."""
        return []
