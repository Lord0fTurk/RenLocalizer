# -*- coding: utf-8 -*-
"""Texts the game itself compares: translating one side of ``x == "The door is open"`` breaks the game.

The other side sits in a script or an event condition that nobody reads, so such a text keeps its
original wherever it is stored. The one exception is the condition "is this actor named ...?": the name
is shown everywhere, so the condition is translated along with it (tag ``NAME_CONDITION``).
"""
from __future__ import annotations

import re
import zlib
from pathlib import Path
from typing import Iterable, List, Set, Tuple

Entry = Tuple[str, str, str, str]           # file, key, text, tag

COMPARED = "compared"                       # a text of a condition, never translated
NAME_CONDITION = "name_condition"           # "the name of the actor is ..."

_OPERATOR = re.compile(r"[!=]==?|\b(?:case|when)\b")
_AFTER = re.compile(r"""\s*(?:"([^"\\\n]{1,200})"|'([^'\\\n]{1,200})')""")
_BEFORE = re.compile(r"""(?:"([^"\\\n]{1,200})"|'([^'\\\n]{1,200})')\s*$""")
_NAME = re.compile(r"\.name(?:\(\))?\s*$")
_NAME_AFTER = re.compile(r"\s*[\w$.()\[\]@]*\.name\b")
# In a plugin ".name" is often a command's or a file's; these words say it belongs to the database.
_DATABASE = re.compile(r"actor|class|item|skill|weapon|armor|enem|state|troop|member|battler|\$data", re.IGNORECASE)
_DATABASE_FILES = {"actors", "classes", "items", "skills", "weapons", "armors", "enemies", "states", "troops"}
# Plugins explain themselves with examples: "actor.name() === 'Harold'" in a help text compares nothing.
_COMMENT = re.compile(r"^[ \t]*/\*.*?\*/|^[ \t]*//[^\n]*|^=begin\b.*?^=end\b|^[ \t]*#[^\n]*", re.MULTILINE | re.DOTALL)
_RUBY = (".rxdata", ".rvdata", ".rvdata2")


def compared_in(source: str, plugin: bool = False) -> Tuple[Set[str], Set[str]]:
    """(texts compared with anything, texts compared with a ``.name``) in a script."""
    values: Set[str] = set()
    names: Set[str] = set()
    for operator in _OPERATOR.finditer(source):
        before = source[max(0, operator.start() - 220):operator.start()]
        after = source[operator.end():operator.end() + 220]
        right = _AFTER.match(after)
        left = None if operator[0] in ("case", "when") else _BEFORE.search(before)
        for literal, is_name in ((right, bool(_NAME.search(before))), (left, bool(_NAME_AFTER.match(after)))):
            if not literal:
                continue
            text = literal[1] or literal[2]
            values.add(text)
            if is_name and (not plugin or _DATABASE.search(before.rpartition("\n")[2] + after.partition("\n")[0])):
                names.add(text)
    return values, names


def _ruby_text(data: bytes, scripts: bool) -> str:
    """The strings of a Marshal file as they lie in it; the scripts of a game are packed one by one."""
    if not scripts:
        return data.decode("utf-8", "ignore")
    parts, at = [], data.find(b"x\x9c")
    while at >= 0:
        try:
            parts.append(zlib.decompressobj().decompress(data[at:], 8 * 1024 * 1024))
        except zlib.error:
            pass
        at = data.find(b"x\x9c", at + 2)
    return b"\n".join(parts).decode("utf-8", "ignore")


def compared_in_game(files: Iterable[str], data_dir: str) -> Tuple[Set[str], Set[str]]:
    """The same for the events, scripts and plugins of a whole game."""
    values: Set[str] = set()
    names: Set[str] = set()
    data = Path(data_dir)
    places = {Path(file) for file in files if file.lower().endswith((".json", *_RUBY))}
    places.update(path for path in data.glob("Scripts.*") if path.suffix.lower() in _RUBY)
    places.update((data.parent / "js" / "plugins").glob("*.js"))
    for path in places:
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        kind = path.suffix.lower()
        if kind in _RUBY:
            text = _ruby_text(raw, path.stem.lower() == "scripts")
        else:
            text = raw.decode("utf-8", "ignore")
            if kind == ".json":
                text = text.replace('\\"', '"').replace("\\n", "\n")
        code = kind == ".js" or path.stem.lower() == "scripts"
        found = compared_in(_COMMENT.sub("", text) if code else text, plugin=code)
        values |= found[0]
        names |= found[1]
    return values, names


def _kind(tag: str) -> str:
    """The bare tag: "name | EV001" and "message_dialogue/hasPicture" carry more."""
    return re.split(r" \||/", tag)[0]


def _is_database_name(file: str, key: str, tag: str) -> bool:
    if key.endswith((".name", ".@name")):
        return Path(file).stem.lower() in _DATABASE_FILES
    return tag == "name" and key.endswith("parameters.1")       # Change Name


def is_shown_name(file: str, key: str, tag: str) -> bool:
    """Whether the entry is what an actor is called."""
    return _is_database_name(file, key, _kind(tag)) and (
        Path(file).stem.lower() == "actors" or not key.endswith((".name", ".@name")))


def without_compared(entries: List[Entry], files: Iterable[str], data_dir: str) -> Tuple[List[Entry], List[Entry], List[str]]:
    """(entries to translate, name conditions, texts that keep their original)."""
    values, names = compared_in_game(files, data_dir)
    wolf = {text.strip() for _file, _key, text, tag in entries if _kind(tag) == COMPARED}
    kept: List[Entry] = []
    conditions: List[Entry] = []
    held: List[str] = []
    for entry in entries:
        file, key, text, tag = entry
        tag = _kind(tag)
        if tag == COMPARED:
            continue
        if tag == NAME_CONDITION:
            conditions.append(entry)
        elif (".@JS" in key and not file.lower().endswith(".js") and text in values) \
                or (text in names and _is_database_name(file, key, tag)) \
                or (text.strip() in wolf and tag not in ("dialogue", "choice")):
            held.append(text)
        else:
            kept.append(entry)
    return kept, conditions, list(dict.fromkeys(held))
