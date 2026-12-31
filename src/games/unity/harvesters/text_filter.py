# -*- coding: utf-8 -*-
"""Shared rules deciding whether a harvested string is player-visible text.

Every string that passes is sent to a (possibly paid) translation engine, so the
harvesters share one definition of "technical" instead of three diverging ones:

* ``looks_technical``: paths, file names, namespaces, GUIDs, colors, symbol runs.
* ``is_code_literal_text``: C# string literals (Mono ``#US`` stream and IL2CPP
  metadata are the same kind of data), which are mostly identifiers, keys and
  format templates, so a natural-language heuristic is applied on top.

Serialized asset text (``AssetHarvester``) is mostly display text already and only
adds its own Unity-specific rules on top of ``looks_technical``.
"""

from __future__ import annotations

import re

from src.games.unity.cjk import is_single_cjk
from src.games.unity.guard import PROTECT_RE

TECHNICAL_PREFIXES: tuple[str, ...] = (
    "Assets/", "Resources/", "Packages/", "Plugins/", "Data/", "Shaders/", "Shader/",
    "Hidden/", "Legacy Shaders/", "UnityEngine.", "UnityEditor.", "TMPro.", "System.",
    "Mono.", "mscorlib", "Assembly-", "IEnumerator", "http://", "https://",
)
FILE_EXTENSIONS: tuple[str, ...] = (
    ".dll", ".exe", ".dat", ".asset", ".prefab", ".mat", ".shader", ".png", ".jpg", ".jpeg",
    ".tga", ".psd", ".anim", ".controller", ".ttf", ".otf", ".unity", ".unity3d", ".ress",
    ".resource", ".wav", ".mp3", ".ogg", ".bytes", ".json", ".xml", ".csv", ".txt",
)
_GUID_OR_HASH_RE = re.compile(r"^[0-9a-fA-F]{32}$|^[0-9a-fA-F-]{36}$|^[0-9a-fA-F]{40,64}$")
_COLOR_OR_SYMBOLS_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$|^[_{}0-9\-./\\:;]+$")
# One token that reads like code: dotted.path, snake_case, camelCase or CONSTANT_CASE.
_IDENTIFIER_RE = re.compile(r"^\S*(?:\w\.\w|_|[a-z][A-Z])\S*$")
_NON_LATIN_SCRIPT_RE = re.compile(
    r"[Ͱ-ϿЀ-ӿ֐-׿؀-ۿ฀-๿"
    r"぀-ヿ㐀-䶿一-鿿가-힯]"
)
_SENTENCE_MARKS: tuple[str, ...] = (" ", ".", ",", "!", "?", ":", "'", '"', "\n")


def looks_technical(text: str) -> bool:
    """True for paths, file names, namespaces, hashes, colors and symbol-only strings."""
    stripped = text.strip()
    prefix = next((found for found in TECHNICAL_PREFIXES if stripped.startswith(found)), "")
    # "System.IO" is a name; in "System. I hate it." the word only ends a sentence.
    if prefix and not (prefix.endswith(".") and " " in stripped and not stripped[len(prefix):][:1].isalnum()):
        return True
    if stripped.lower().endswith(FILE_EXTENSIONS):
        return True
    return bool(_GUID_OR_HASH_RE.match(stripped) or _COLOR_OR_SYMBOLS_RE.match(stripped))


# Exception and log texts of .NET and Unity itself. In an IL2CPP game they share one string pool with the game's
# own texts. One of these words can appear in a game; two of them in one line are a message for programmers.
_RUNTIME_JARGON_RE = re.compile(
    r"\b(?:argument|parameter|exception|null|array|buffer|stream|thread|delegate|enumerat(?:or|ion)|collection|"
    r"non-negative|index|assembly|serializ\w+|deserializ\w+|instance|constructor|method|property|interface|"
    r"callback|handle|byte(?:s|\[\])?|encoding|socket|certificate|cipher|async\w*|dispos(?:ed|ing)|"
    r"shader|texture|mesh|prefab|component|rendertexture|initiali[sz]ed|overflow|underflow|string)\b",
    re.IGNORECASE,
)
_FAILURE_RE = re.compile(
    r"\b(?:cannot|can't|could not|couldn't|unable|failed|invalid|unexpected|must (?:not )?be|must have|"
    r"not (?:found|supported|allowed|valid|implemented|specified|set)|does not|is not|was not|out of range|already)\b",
    re.IGNORECASE,
)
# Type and member names inside a sentence: GameObject, System.IO, OnEnable(), List`1
_CODE_NAME_RE = re.compile(r"\b[A-Z][a-z]+(?:[A-Z][a-z]+)+\b|\b[A-Z]\w+\.[A-Z]\w+|\w\(\)|\w`\d")


def is_runtime_message(text: str) -> bool:
    """True for error texts of .NET, Unity and libraries, which no player ever reads."""
    if " " not in text or _FAILURE_RE.search(text) is None:
        return False
    jargon = {match.group(0).lower() for match in _RUNTIME_JARGON_RE.finditer(text)}
    return len(jargon) + (1 if _CODE_NAME_RE.search(text) else 0) >= 2


def _visible_part(text: str) -> str | None:
    """Strip RichText/format tokens; None when a leading '<' is a compiler symbol, not markup.

    ``<color=red>Game Over</color>`` is display text, while ``<Module>`` or
    ``<Name>k__BackingField`` are compiler-generated identifiers.
    """
    plain = PROTECT_RE.sub(" ", text).strip()
    if text.startswith("<") and plain == text:
        return None
    if "__" in plain and " " not in plain:
        return None
    return plain


def is_code_literal_text(text: str, max_length: int = 1500) -> bool:
    """True when a C# string literal is likely shown to the player."""
    stripped = text.strip()
    if (len(stripped) < 2 and not is_single_cjk(stripped)) or len(stripped) > max_length:
        return False
    plain = _visible_part(stripped)
    if not plain or plain.startswith(("<", "m_", "_")) or looks_technical(plain):
        return False
    if plain.isdigit() or not any(c.isalpha() for c in plain):
        return False
    if _NON_LATIN_SCRIPT_RE.search(plain):
        return True
    if _IDENTIFIER_RE.match(plain):
        return False
    if is_runtime_message(plain):
        return False
    if any(mark in plain for mark in _SENTENCE_MARKS):
        return True
    # Single short words are kept only when capitalized like UI labels ("Play", "Quit").
    return 3 <= len(plain) <= 30 and plain[0].isupper()
