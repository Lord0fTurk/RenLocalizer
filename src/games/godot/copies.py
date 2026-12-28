# -*- coding: utf-8 -*-
"""Finds the translations a game ships, so they are not read as its original text.

Two layouts are common: a folder per language beside the original (``scenes`` and ``scenes_de``) and a file
per language in a folder for them (``locales/de.json``).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Dict, List, Tuple

from src.games.godot.pck.reader import PCKReader

_CODES = frozenset(
    "ar as az be bg bn bs ca cs cy da de el en es et eu fa fi fil fr ga gl gu he hi hr hu hy id is it ja ka kk km "
    "kn ko lt lv mk ml mn mr ms my nb ne nl no or pa pl pt ro ru sk sl sq sr sv sw ta te th tl to tr uk ur uz vi zh"
    .split()
)
_ALSO_WORDS = frozenset({"as", "id", "is", "it", "no", "or", "to", "my"})   # "item_id" is no Indonesian folder
_FOLDERS = frozenset({"i18n", "l10n", "lang", "langs", "languages", "locale", "locales",
                      "localisation", "localization", "translations"})
_CODE = r"(?P<code>[a-z]{2,3}(?:[_-][A-Za-z]{2,4})?)"
_SUFFIXED = re.compile(rf"^(?P<base>.+?)[_.-]{_CODE}$")
_BARE = re.compile(rf"^{_CODE}$")
_MAX_BYTES = 8 * 1024 * 1024


def _language(code: str) -> str:
    return re.split(r"[_-]", code.lower())[0]


def translation_copies(reader: PCKReader, source_lang: str = "auto") -> frozenset[str]:
    """The res:// paths that hold a translation of other files, not the original.

    What is written in the chosen source language is always read.
    """
    wanted = "" if source_lang in ("", "auto") else _language(source_lang)
    paths = [path for path in reader.entries if path.startswith("res://") and "/.godot/" not in path]
    folders = {path[:index] for path in paths for index in range(len("res://"), len(path)) if path[index] == "/"}

    # folder per language: "data/scenes_de" beside "data/scenes"
    variants: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for folder in folders:
        parent, _, name = folder.rpartition("/")
        match = _SUFFIXED.match(name)
        if match and _language(match["code"]) in _CODES and f"{parent}/{match['base']}" in folders:
            variants[f"{parent}/{match['base']}"].append((folder, _language(match["code"])))
    copied = set()
    for found in variants.values():
        if len(found) == 1 and found[0][1] in _ALSO_WORDS:
            continue
        copied.update(folder + "/" for folder, language in found if language != wanted)
    copies = {path for path in paths if any(path.startswith(folder) for folder in copied)}

    # file per language: "locales/de.json"
    by_folder: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for path in paths:
        folder, _, name = path.rpartition("/")
        match = _BARE.match(name.rsplit(".", 1)[0])
        own = folder.rsplit("/", 1)[-1].lower()
        if match and _language(match["code"]) in _CODES and (own in _FOLDERS or own.split("_")[0] in _FOLDERS):
            by_folder[folder].append((path, _language(match["code"])))
    for found in by_folder.values():
        languages = {language for _path, language in found}
        original = wanted if wanted in languages else "en" if "en" in languages else ""
        for path, language in found:
            if language != original and (original or _keyed_by_the_original(reader, path)):
                copies.add(path)
    return frozenset(copies)


def _keyed_by_the_original(reader: PCKReader, path: str) -> bool:
    """A table from the original sentence to its translation."""
    if not path.lower().endswith(".json") or reader.entries[path].size > _MAX_BYTES:
        return False
    raw = reader.read_file_bytes(path)
    try:
        data = json.loads((raw or b"").decode("utf-8-sig", errors="replace"))
    except ValueError:
        return False
    keys = list(data)[:200] if isinstance(data, dict) else []
    return bool(keys) and sum(" " in key.strip() for key in keys) > len(keys) / 2
