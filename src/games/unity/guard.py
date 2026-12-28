# -*- coding: utf-8 -*-
"""Unity's text guard: rich text, C# format items, tags of common dialogue add-ons."""
from __future__ import annotations

import re
from typing import Optional

from src.games.token_guard import TokenListGuard
from src.games.unity.tag_structure import misplaced_tags, repair_tag_order, tag_role

ISSUE_ORDER = "tag_order_mismatch"

# Unity uGUI / TextMeshPro RichText tag names (longest first so prefixes never shadow).
_RICHTEXT_TAGS = (
    "margin-left|margin-right|line-height|line-indent|font-weight|lowercase|uppercase|smallcaps|allcaps|"
    "material|gradient|voffset|noparse|mspace|indent|margin|rotate|sprite|"
    "cspace|style|align|alpha|color|space|width|nobr|link|mark|page|quad|font|"
    "size|pos|sup|sub|br|b|i|u|s"
)

# Built-in tags of Febucci's Text Animator, a common typewriter add-on. Only its own names: a generic
# "<word>" would also hide display text such as "<Unknown>".
_ANIMATOR_TAGS = (
    "waitinput|waitfor|wiggle|dangle|bounce|rainb|shake|speed|swing|slide|wave|pend|incr|fade|rot"
)

# Body of a format item after ':': plain characters or one balanced {...} group.
_FORMAT_BODY = r"(?:[^{}]|\{[^{}]*\})*"

# Unity RichText tags & C# format placeholders pattern (order matters: first match wins)
_PATTERNS = [
    # RichText tags with attributes (e.g. <color=#ff0000>, <size=20>, <sprite=0>, <br/>)
    rf"</?(?:{_RICHTEXT_TAGS})(?:=[^>]*|\s+[^>]*)?\s*/?>",
    # TextMeshPro shorthand color tag (e.g. <#ff0000>)
    r"<#[0-9a-fA-F]{3,8}>",
    # Escaped literal braces in string.Format ({{ and }})
    r"\{\{|\}\}",
    # Indexed C# format items with alignment/format (e.g. {0}, {0,-10}, {1:N2}, {2,5:0.00}); the
    # format part may hold one nested level so Smart String plurals ({0:plural:{} item|{} items}) stay whole
    rf"\{{\d+(?:\s*,\s*-?\d+)?(?::{_FORMAT_BODY})?\}}",
    # Named / dotted / Smart String / Ink-Yarn / I2 params (e.g. {playerName}, {player.name}, {$gold}, {[PARAM]})
    rf"\{{(?:\$?[A-Za-z_][\w.\[\]]*|\[[\w.]+\])(?::{_FORMAT_BODY})?\}}",
    # NGUI BBCode colors and styles (e.g. [ff0000], [-], [b], [/b], [url=x])
    r"\[(?:[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?|-|/?(?:b|i|u|s|c|sub|sup|url(?:=[^\]]*)?))\]",
    # Game directives in square brackets (e.g. [pic=39], [picc=12], [wait=0.5]): a name, '=' and a short
    # value without spaces. An engine would translate the name ("[resim=39]") and the game would not know it.
    r"\[[A-Za-z_][A-Za-z0-9_]*=[^\]\s]{1,64}\]",
    # Pixel Crushers Dialogue System: [lua(...)], [em1]...[/em1]
    r"\[lua\(.*?\)\]|\[/?em\d\]",
    # Yarn Spinner commands inside a line (e.g. <<wait 1>>)
    r"<<[^<>]+>>",
    # Text Animator effects and actions (e.g. <wave a=2>, </shake>, <waitfor=1>) and events (<?name>)
    rf"</?(?:{_ANIMATOR_TAGS})(?:=[^<>]*|\s+[^<>]*)?\s*/?>|<\?[A-Za-z_][^<>]*>",
    # Text Animator appearance/disappearance: {/fade}, {#fade}, {/#fade} ({fade} is a named item above)
    r"\{(?:/#?|#)[A-Za-z_]\w*\}",
    # Printf style format specifiers (e.g. %s, %5d, %.2f, positional %1$s), but not the "%s" of "100%sure"
    r"(?<!\d)%(?:\d+\$)?-?\d*(?:\.\d+)?[sdifxX]|%(?:\d+\$)?-?\d*(?:\.\d+)?[sdifxX](?![A-Za-z])",
    # Common escape sequences
    r"\\n|\\r|\\t",
]

PROTECT_RE = re.compile("|".join(_PATTERNS), re.IGNORECASE)


class _UnityGuard(TokenListGuard):
    """Also the order of paired tags: uGUI shows the raw tags of a text whose tags are not nested."""

    def problem(self, original: str, translated: str) -> Optional[str]:
        reason = super().problem(original, translated)
        if reason is None and misplaced_tags(original, translated, self.pattern):
            return ISSUE_ORDER
        return reason

    def repair(self, original: str, translated: str) -> str:
        if self.problem(original, translated) == ISSUE_ORDER:
            repaired = repair_tag_order(original, translated, self.pattern)
            return translated if repaired is None else repaired
        return super().repair(original, translated)


UNITY_GUARD = _UnityGuard(PROTECT_RE, prompt_context="a Unity game", tag_role=tag_role)
