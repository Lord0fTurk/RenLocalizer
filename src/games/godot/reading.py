# -*- coding: utf-8 -*-
"""Reading all text of a Godot game."""
from __future__ import annotations

import struct

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.games.base import RunFailed
from src.games.godot.analysis import count_unreadable_scripts, find_json_key_candidates
from src.games.godot.copies import translation_copies
from src.games.godot.external.gdre import GdreBackend, GdreError, find_gdre
from src.games.godot.harvest import (
    KIND_D1_JSON, KIND_DIALOGUE, KIND_DIALOGUE_TRES, KIND_DTL, classify, harvest_compiled_scripts_native,
    harvest_decompiled_scripts, harvest_pack, parse_json_keys,
)
from src.games.godot.harvesters.base import HarvestedEntry, StringSourceType
from src.games.godot.langpack import LangPackError, LangPackSchema, find_language_root, harvest_strings, learn_schema, unreadable_data
from src.games.godot.pck.layered import LayeredPCKReader
from src.games.godot.pck.crypto import PCKEncryptionError, PCKKeyRequiredError
from src.games.godot.pck.reader import CustomPckSignatureError, PCKReader
from src.games.godot.project import extra_packs, pick_game_file

logger = logging.getLogger(__name__)

Log = Callable[[str, str], None]        # (level, message)
Text = Callable[..., str]               # get_ui_text

_DIALOGUE_KINDS = (KIND_DIALOGUE, KIND_DIALOGUE_TRES, KIND_DTL, KIND_D1_JSON)
_NO_SPEAKER = ("", "Choice", "Narrator")


@dataclass
class GodotText:
    reader: PCKReader
    entries: Dict[str, HarvestedEntry]                       # by key, in the order of the game
    keys_of: Dict[str, List[str]]                            # text -> the entries that show it
    json_keys: Tuple[str, ...] = ()
    schema: Optional[LangPackSchema] = None                  # the game loads language packs of its own
    pack_strings: List[str] = field(default_factory=list)    # ... with these texts

    def texts(self) -> List[str]:
        return list(dict.fromkeys([*self.pack_strings, *self.keys_of]))

    def speaker(self, text: str) -> str:
        for key in self.keys_of.get(text, ()):
            entry = self.entries[key]
            if classify(entry.source_file) in _DIALOGUE_KINDS and (entry.context or "") not in _NO_SPEAKER:
                # {variable} and ??? are no names
                return entry.context if any(char.isalpha() for char in entry.context) and "{" not in entry.context else ""
        return ""

    def kind(self, text: str) -> str:
        keys = self.keys_of.get(text)
        if not keys:
            return "text"
        entry = self.entries[keys[0]]
        if classify(entry.source_file) in _DIALOGUE_KINDS:
            return "dialogue"
        return "ui" if entry.source_type is StringSourceType.SCENE_UI else "text"


def open_package(folder: Path, key: str, text: Text,
                 log: Callable[[str, str], None] = lambda _level, _message: None) -> PCKReader:
    """The game's package, ready to read. ``RunFailed`` says what is missing."""
    try:
        reader = PCKReader(pick_game_file(folder, key), key=key or None)
        reader.open()
        reader.verify_key()
        return _with_extra_packs(reader, folder, key, text, log)
    except CustomPckSignatureError as exc:
        raise RunFailed(text("game_problem_godot_custom")) from exc
    except PCKKeyRequiredError as exc:
        raise RunFailed(text("game_problem_godot_key")) from exc
    except PCKEncryptionError as exc:
        raise RunFailed(text("godot_key_wrong")) from exc
    except FileNotFoundError as exc:
        raise RunFailed(text("game_not_recognized")) from exc
    except (struct.error, EOFError) as exc:  # a package cut off in the middle
        raise RunFailed(text("game_unreadable")) from exc


def _with_extra_packs(reader: PCKReader, folder: Path, key: str, text: Text,
                      log: Callable[[str, str], None]) -> PCKReader:
    layers, names = [], []
    for path in extra_packs(folder, reader.file_path):
        name = path.relative_to(folder).as_posix()
        try:
            layer = PCKReader(path, key=key or None)
            layer.open()
            layer.verify_key()
        except (OSError, ValueError, struct.error, EOFError):
            log("warning", text("game_file_skipped").replace("{file}", name))
            continue
        layers.append(layer)
        names.append(name)
    if not layers:
        return reader
    log("info", text("godot_extra_packs").replace("{names}", ", ".join(names)))
    return LayeredPCKReader(reader, layers)


def read_text(folder: Path, options: Dict[str, Any], source_lang: str, text: Text,
              log: Log = lambda _level, _message: None, checkpoint: Callable[[], None] = lambda: None) -> GodotText:
    """Every text of the game at *folder*. *checkpoint* is called between files and may raise to stop."""
    reader = open_package(folder, options.get("pck_key", ""), text, log)
    language_root = find_language_root(folder)
    try:
        schema = learn_schema(language_root) if language_root else None
    except LangPackError as exc:
        raise RunFailed(str(exc)) from exc
    for file in unreadable_data(schema) if schema else ():
        log("warning", text("game_file_skipped").replace("{file}", str(file.relative_to(folder))))
    copies = translation_copies(reader, source_lang)
    if copies:
        log("info", text("godot_copies_skipped").replace("{count}", str(len(copies))))
    json_keys = _json_keys(reader, options.get("json_text_keys", ""), copies, text, log)
    checkpoint()

    found = harvest_pack(reader, on_file=checkpoint, source_lang=source_lang, json_keys=json_keys, skip=copies)
    found += _scripts(reader, options, text, log)
    entries: Dict[str, HarvestedEntry] = {}
    keys_of: Dict[str, List[str]] = {}
    for entry in found:
        entries[entry.key] = entry
        keys_of.setdefault(entry.source_text.strip(), []).append(entry.key)
    return GodotText(reader, entries, keys_of, json_keys, schema, list(harvest_strings(schema)) if schema else [])


def _json_keys(reader: PCKReader, chosen: str, copies: frozenset, text: Text, log: Log) -> Tuple[str, ...]:
    """The user's data fields and those that plainly hold sentences. The unclear ones are only named."""
    keys = parse_json_keys(chosen)
    candidates = find_json_key_candidates(reader, frozenset(keys), skip=copies)
    clear = [candidate.key for candidate in candidates if candidate.selected]
    unclear = [candidate.key for candidate in candidates if candidate.needs_question]
    if clear:
        log("info", text("godot_fields_added").replace("{names}", ", ".join(clear)))
    if unclear:
        log("info", text("godot_fields_unclear").replace("{names}", ", ".join(unclear[:12])))
    return tuple(dict.fromkeys([*keys, *clear]))


def _scripts(reader: PCKReader, options: Dict[str, Any], text: Text, log: Log) -> List[HarvestedEntry]:
    """Text inside compiled scripts. Newer formats are read here, older ones need GDRE Tools."""
    if not any(path.endswith(".gdc") for path in reader.entries):
        return []
    gdre = find_gdre(options.get("gdre_path", ""))
    if gdre is not None:
        try:
            scripts = GdreBackend(gdre).decompile_scripts(reader.file_path, key=options.get("pck_key", ""))
            found = harvest_decompiled_scripts(reader, scripts)
            if not isinstance(reader, LayeredPCKReader):
                return found
            # GDRE saw the main package only: scripts an extra pack replaces or adds are read here.
            return ([entry for entry in found if not reader.from_layer(entry.source_file + "c")]
                    + [entry for entry in harvest_compiled_scripts_native(reader)
                       if reader.from_layer(entry.source_file + "c")])
        except GdreError as exc:
            log("warning", text("godot_gdre_failed").replace("{error}", str(exc)))
    unreadable = count_unreadable_scripts(reader)
    if unreadable:
        log("warning", text("godot_old_scripts").replace("{count}", str(unreadable)))
    return harvest_compiled_scripts_native(reader)
