# -*- coding: utf-8 -*-
"""Godot's text guard: BBCode, format items, variables of dialogue add-ons."""
from __future__ import annotations

import re

from src.games.token_guard import TokenListGuard

# Unity uGUI / TextMeshPro RichText tag names (longest first so prefixes never shadow).
_RICHTEXT_TAGS = (
    "line-height|line-indent|font-weight|lowercase|uppercase|smallcaps|allcaps|"
    "material|gradient|voffset|noparse|mspace|indent|margin|rotate|sprite|"
    "cspace|style|align|alpha|color|space|width|nobr|link|mark|page|quad|font|"
    "size|pos|sup|sub|br|b|i|u|s"
)

# Godot RichTextLabel BBCode tag names (longest first); [lb]/[rb] are literal-bracket escapes.
_GODOT_BBCODE_TAGS = (
    "opentype_features|outline_color|outline_size|ordered_list|font_size|fgcolor|bgcolor|tornado|"
    "rainbow|animation|dropcap|center|indent|number|bullet|string|normal|italics|bold_italics|"
    "color|table|image|shake|pulse|right|left|fill|font|code|hint|lang|char|cell|wave|fade|"
    "img|url|ol|ul|lb|rb|p|b|i|u|s|"
    # Dialogic inline text effects, written like BBCode but resolved by the dialogue box at runtime
    "pause|speed|signal|portrait|mood|nl|n|br"
)

# Order matters: the first match wins.
_PATTERNS = [
    # RichText tags with attributes (e.g. <color=#ff0000>, <size=20>, <sprite=0>, <br/>)
    rf"</?(?:{_RICHTEXT_TAGS})(?:=[^>]*|\s+[^>]*)?\s*/?>",
    # TextMeshPro shorthand color tag (e.g. <#ff0000>)
    r"<#[0-9a-fA-F]{3,8}>",
    # Dialogue Manager / Dialogic mustache expressions ({{player.name}}): the whole expression is code
    r"\{\{[^{}]*\}\}",
    # Escaped literal braces in string.Format ({{ and }})
    r"\{\{|\}\}",
    # Indexed C# format items with alignment/format (e.g. {0}, {0,-10}, {1:N2}, {2,5:0.00})
    r"\{\d+(?:\s*,\s*-?\d+)?(?::[^{}]*)?\}",
    # Named / dotted / Smart String / Ink-Yarn / I2 params (e.g. {playerName}, {player.name}, {$gold}, {[PARAM]})
    r"\{(?:\$?[A-Za-z_][\w.\[\]]*|\[[\w.]+\])(?::[^{}]*)?\}",
    # Dialogic variable lookups with subscripts ({Save.dict["characters"]["Morgan"]["lust"]})
    r"\{[A-Za-z_][\w.]*(?:\[[^{}\]]*\])+\}",
    # NGUI BBCode colors and styles (e.g. [ff0000], [-], [b], [/b], [url=x])
    r"\[(?:[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?|-|/?(?:b|i|u|s|c|sub|sup|url(?:=[^\]]*)?))\]",
    # Game directives in square brackets (e.g. [wait=0.5], [pic=39]): a name, '=' and a short value without
    # spaces. An engine would translate the name ("[resim=39]") and the game would not know it.
    r"\[[A-Za-z_][A-Za-z0-9_]*=[^\]\s]{1,64}\]",
    # Godot RichTextLabel BBCode (e.g. [color=red], [/color], [font_size=24], [wave amp=50], [img]..[/img])
    rf"\[/?(?:{_GODOT_BBCODE_TAGS})(?:[ =][^\]]*)?\]",
    # Game-defined variables written as a lowercase word in brackets (e.g. [damage], [block], [player_name]);
    # the game substitutes them at runtime, so a translated "[hasar]" would be shown literally.
    # Capitalised words ([Leave], [Corrupt]) are ordinary text and stay translatable.
    r"(?-i:\[[a-z][a-z0-9_]{2,30}\])",  # case-sensitive although the whole pattern is compiled IGNORECASE
    # Godot String.format() / printf specifiers (e.g. %s, %5d, %.2f, %+d, %03d, %c, %%)
    r"%%|%[+\-0#]*\d*(?:\.\d+)?[sdifxXcv]",
    # Common escape sequences
    r"\\n|\\r|\\t",
]

PROTECT_RE = re.compile("|".join(_PATTERNS), re.IGNORECASE)

_OPEN_TAG_RE = re.compile(r"^<(?:(#)[0-9a-f]{3,8}|([a-z-]+)(?:[=\s][^>]*)?)>$", re.IGNORECASE)
_CLOSE_TAG_RE = re.compile(r"^</([a-z-]+)\s*>$", re.IGNORECASE)
_NGUI_OPEN_RE = re.compile(r"^\[(?:[0-9a-f]{6}(?:[0-9a-f]{2})?|b|i|u|s|c|sub|sup|url=[^\]]*)\]$", re.IGNORECASE)
_NGUI_COLOR_RE = re.compile(r"[0-9a-f]{6}(?:[0-9a-f]{2})?")
_SELF_CLOSING_TAGS = frozenset({"br", "sprite", "quad", "space", "pos", "page"})


def _ngui_role(token: str) -> tuple[str, str] | None:
    """Classify NGUI BBCode tokens ([ff0000]/[-], [b]/[/b])."""
    if token == "[-]":
        return "close", "ngui-color"
    if token.startswith("[/"):
        return "close", "ngui-" + token[2:-1].split("=")[0]
    if _NGUI_OPEN_RE.match(token):
        name = token[1:-1].split("=")[0]
        return "open", "ngui-color" if _NGUI_COLOR_RE.fullmatch(name) else "ngui-" + name
    return None


_GODOT_BBCODE_TOKEN_RE = re.compile(rf"^\[(/?)({_GODOT_BBCODE_TAGS})(?:[ =][^\]]*)?\]$")
_GODOT_BBCODE_STANDALONE = frozenset({"lb", "rb", "pause", "speed", "signal", "portrait", "mood", "nl", "n", "br"})


def _godot_bbcode_role(token: str) -> tuple[str, str] | None:
    """Classify Godot RichTextLabel BBCode tokens ([color=red]/[/color], [center]/[/center])."""
    match = _GODOT_BBCODE_TOKEN_RE.match(token)
    if not match or match.group(2) in _GODOT_BBCODE_STANDALONE:
        return None
    return ("close" if match.group(1) else "open"), "bb-" + match.group(2)


def tag_role(token: str) -> tuple[str, str] | None:
    """Classify a token as ('open'|'close', tag_name); None for unpaired tokens."""
    lowered = token.lower()
    if lowered.startswith("["):
        return _ngui_role(lowered) or _godot_bbcode_role(lowered)
    close = _CLOSE_TAG_RE.match(lowered)
    if close:
        return "close", close.group(1)
    opening = _OPEN_TAG_RE.match(lowered)
    if not opening or lowered.endswith("/>"):
        return None
    name = "color" if opening.group(1) else opening.group(2)
    return None if name in _SELF_CLOSING_TAGS else ("open", name)


GODOT_GUARD = TokenListGuard(PROTECT_RE, prompt_context="a Godot game", tag_role=tag_role)
