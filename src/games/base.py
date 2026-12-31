# -*- coding: utf-8 -*-
"""What a game engine and the shared code exchange."""
from __future__ import annotations

import errno
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from src.games.guard import TextGuard


def _ignore(*_args: Any) -> None:
    """Default listener."""


@dataclass
class Line:
    """One text of the game that can be translated."""

    id: str                     # unique in the run; two places may hold the same text
    text: str
    speaker: str = ""
    file: str = ""
    line: int = 0
    kind: str = "text"          # text | dialogue | ui
    marked: bool = False        # the game itself marks this text as translatable
    translation: str = ""       # what the game already has
    protect_speaker: bool = True  # False when the speaker is a name the game itself translates


@dataclass
class RunContext:
    """One translation run of one game."""

    path: Path                  # what the user selected
    source_lang: str            # code the engines understand, or "auto"
    target_lang: str            # code the engines understand
    engine: Any                 # TranslationEngine
    config: Any                 # ConfigManager
    guard: TextGuard
    target_name: str = ""       # how the game spells the target language; default: target_lang
    options: Dict[str, Any] = field(default_factory=dict)
    from_scratch: bool = False
    use_proxy: bool = False
    log: Callable[[str, str], None] = _ignore               # (level, message)
    progress: Callable[[int, int, str], None] = _ignore     # (done, total, text)
    line_done: Callable[[str, str, str], None] = _ignore    # (speaker, original, translation)
    cancelled: Callable[[], bool] = lambda: False
    stage: Callable[[Any, str], None] = _ignore             # (PipelineStage, message)
    warn: Callable[[str, str], None] = _ignore              # (title, message): a dialog, not only a log line
    log_error: Callable[[str], None] = _ignore              # for the error log and the report
    log_progress: Callable[[str, str], None] = _ignore      # like log, but lines may be dropped
    diagnostics: Any = None                                 # RunDiagnostics


class RunFailed(Exception):
    """The run cannot go on; the message is written for the user."""


class RunStopped(Exception):
    """The user stopped the run before there was anything to save."""


@dataclass
class TranslationOutcome:
    """What happened to every line. ``translations`` also holds the lines that
    kept their original (blocked by the guard, or returned unchanged)."""

    translations: Dict[str, str] = field(default_factory=dict)      # Line.id -> text
    by_text: Dict[str, str] = field(default_factory=dict)           # original -> text
    segments: Dict[str, str] = field(default_factory=dict)          # parts of split lines
    rejected: Dict[str, str] = field(default_factory=dict)          # Line.id -> reason code
    rejected_texts: Dict[str, str] = field(default_factory=dict)    # Line.id -> what the engine said
    failed: Set[str] = field(default_factory=set)
    unchanged: Set[str] = field(default_factory=set)
    not_reached: Set[str] = field(default_factory=set)
    first_error: str = ""
    stop_reason: str = ""                                           # "quota" when the engine gave up
    counts: Dict[str, Any] = field(default_factory=dict)

    @property
    def stopped(self) -> bool:
        return bool(self.counts.get("stopped"))


@dataclass
class Extraction:
    """The lines that still need a translation. Empty: the game is up to date."""

    lines: List[Line]
    known: List[Line] = field(default_factory=list)     # already translated: not sent, but shown in the editor


BUSY, DISK_FULL, TOO_SLOW, OUR_FAULT = "busy", "full", "slow", "program"
_SYSTEM_ERROR = re.compile(r"\[(Errno|WinError) (\d+)\]")
_DISK_FULL = {("Errno", errno.ENOSPC), ("WinError", 112), ("WinError", 39)}


def write_failure(reason: object) -> str:
    """Why a file could not be written, as the result page tells it.

    Windows gives the same error for a file in use and one it does not let us
    change, so both are ``BUSY``. What is not an error of the system is ours."""
    text = str(reason)
    if isinstance(reason, TimeoutError) or "deadline exceeded" in text:
        return TOO_SLOW
    found = _SYSTEM_ERROR.search(text)
    if found:
        return DISK_FULL if (found[1], int(found[2])) in _DISK_FULL else BUSY
    return BUSY if isinstance(reason, OSError) or text.startswith("Backup failed") else OUR_FAULT


@dataclass
class WriteResult:
    files_written: int
    failed: List[str]                       # files that could not be written
    output_path: str
    # total / translated / same_as_source / empty over the whole game, and
    # "unwritten": translated lines whose file could not be written. None:
    # only this run's lines count.
    totals: Optional[Dict[str, int]] = None
    problems: int = 0                       # written lines the game would not load
    notes: List[str] = field(default_factory=list)
    why: Dict[str, str] = field(default_factory=dict)   # failed file -> write_failure(); BUSY when missing
    outputs: List[str] = field(default_factory=list)    # the written files, to notice when something else changes them


class GameSession(ABC):
    """One run on one game: created by ``GameModule.open``, used once."""

    cache_file: Path

    @abstractmethod
    def extract(self) -> Extraction:
        """The lines to translate. Raises RunFailed or RunStopped."""

    @abstractmethod
    def write(self, extraction: Extraction, outcome: TranslationOutcome) -> WriteResult:
        """Put the translations into the game. The editor may also pass new texts for ``known`` lines."""

    def reload(self, lines: List[Line]) -> Extraction:
        """What ``write`` needs for *lines* of an earlier run, to save the editor's changes."""
        return self.extract()

    def keep_line(self, line: Line) -> bool:
        """False for text that must not be sent (file names, code)."""
        return True

    def protected_names(self, lines: List[Line]) -> Set[str]:
        """Names that stay as they are, besides the speakers."""
        return set()

    def memory(self) -> Any:
        """An external translation memory (``get_exact(text)``), or None."""
        return None

    def backup(self) -> Any:
        """Before a from-scratch run: keep the present translation; a token, or None."""
        return None

    def restore_backup(self, token: Any) -> None:
        """Undo ``backup``: the run failed or was stopped."""


@dataclass(frozen=True)
class Choice:
    value: str
    title: Tuple[str, str]            # (locale key, English)
    hint: Tuple[str, str] = ("", "")
    recommended: bool = False


@dataclass(frozen=True)
class OptionSpec:
    """One option of an engine. The interface and the CLI are built from these."""

    id: str
    kind: str                         # switch | choice | text | file | number | secret
    title: Tuple[str, str]
    hint: Tuple[str, str] = ("", "")
    default: Any = None
    choices: Tuple[Choice, ...] = ()
    place: str = "settings"           # run (at most four) | settings | developer
    required_when: str = ""           # a Detection.problem this option solves: shown at once

    def clean(self, value: Any) -> Any:
        """*value* when it fits this option, else the default."""
        if self.kind == "switch":
            return value if isinstance(value, bool) else bool(self.default)
        if self.kind == "choice":
            return value if value in [choice.value for choice in self.choices] else self.default
        if self.kind == "number":
            try:
                return int(value)
            except (TypeError, ValueError):
                return self.default
        return value.strip() if isinstance(value, str) else (self.default or "")


@dataclass(frozen=True)
class ToolAction:
    """One button of a tool."""

    id: str
    title: Tuple[str, str]                  # (locale key, English)
    confirm: Tuple[str, str] = ("", "")     # asked first, when given
    needs_language: bool = False            # works on one of the game's translations
    changes_game: bool = False              # not while a translation runs
    needs: str = ""                         # "file" or "folder": the user picks one first (ToolContext.picked)


@dataclass(frozen=True)
class ToolSpec:
    """One entry of the Toolbox page."""

    id: str
    title: Tuple[str, str]
    desc: Tuple[str, str]
    icon: str                               # a name of Icons.qml
    actions: Tuple[ToolAction, ...]
    symptom: Tuple[str, str] = ()           # what the player sees in the game when this tool helps


@dataclass
class ToolContext:
    path: Path
    config: Any
    target_language: str
    picked: str = ""                        # what the user chose for ToolAction.needs


@dataclass
class ToolResult:
    text: str
    level: str = "success"                  # success | info | warning | error


@dataclass
class RevertResult:
    files: int
    backup: str                             # where the removed files are kept


class GameModule(ABC):
    """What the app knows about one kind of game."""

    id: str
    label: str
    guard: TextGuard
    keeps_record = True     # the runner writes a record for the editor; False: the game's files can be read back

    @abstractmethod
    def inspect(self, path: Path, config: Any) -> Dict[str, Any]:
        """Facts and notices for the project card. Never writes."""

    def count_lines(self, path: Path, config: Any) -> Optional[int]:
        """Roughly how many lines the game has, for the time estimate. None: not known cheaply."""
        return None

    def has_translation(self, path: Path, language: str, config: Any) -> bool:
        """The game already holds a translation of ours, or another one, in *language*."""
        return False

    def translated_languages(self, path: Path, config: Any) -> List[str]:
        """Languages of our translations the game holds, also without a record of the run."""
        return []

    def run_path(self, selected: Path, root: Path) -> Path:
        """What to run on, when the user picked *selected* and the game is at *root*."""
        return root

    def options(self) -> Tuple[OptionSpec, ...]:
        return ()

    def option_value(self, config: Any, option: OptionSpec) -> Any:
        return option.clean(config.game_options(self.id).get(option.id, option.default))

    def set_option(self, config: Any, option: OptionSpec, value: Any) -> None:
        config.set_game_option(self.id, option.id, value)

    def run_options(self, config: Any) -> Dict[str, Any]:
        """``RunContext.options`` of a run with the stored settings."""
        return {option.id: self.option_value(config, option) for option in self.options()}

    def tools(self) -> Tuple[ToolSpec, ...]:
        """The engine's own entries of the Toolbox."""
        return ()

    def run_tool(self, action_id: str, ctx: ToolContext, language: str = "") -> ToolResult:
        """Do what a button of ``tools()`` says. ``RunFailed`` explains why it could not."""
        raise RunFailed(action_id)

    def revert(self, path: Path, config: Any, language: str = "") -> RevertResult:
        """Take our translation out of the game again; "" means every language."""
        raise RunFailed(config.get_ui_text(
            "tool_revert_unsupported", "The translation of this kind of game cannot be removed automatically."))

    def editor_source(self, path: Path, config: Any) -> Any:
        """The ``EditorSource`` of the game at *path*."""
        from src.editor.record_source import RecordSource
        return RecordSource(self, path, config)

    @abstractmethod
    def open(self, ctx: RunContext) -> GameSession:
        """Start a run on the game at ``ctx.path``."""
