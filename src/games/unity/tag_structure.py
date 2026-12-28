# -*- coding: utf-8 -*-
"""Pairing and order of markup tags: roles of tokens, order check and repair of swapped tags."""

from __future__ import annotations

import re
from collections import Counter

_OPEN_TAG_RE = re.compile(r"^<(?:(#)[0-9a-f]{3,8}|([a-z-]+)(?:[=\s][^>]*)?)>$", re.IGNORECASE)
_CLOSE_TAG_RE = re.compile(r"^</([a-z-]+)\s*>$", re.IGNORECASE)
_NGUI_OPEN_RE = re.compile(r"^\[(?:[0-9a-f]{6}(?:[0-9a-f]{2})?|b|i|u|s|c|sub|sup|em\d|url=[^\]]*)\]$", re.IGNORECASE)
_NGUI_COLOR_RE = re.compile(r"[0-9a-f]{6}(?:[0-9a-f]{2})?")
# Text Animator appearance pairs ({fade}...{/fade}); {speed} is left out, it is usually a game variable.
_ANIMATOR_BRACE_RE = re.compile(r"^\{(/?)#?(wiggle|dangle|bounce|rainb|shake|swing|slide|wave|pend|incr|fade|rot|size)\}$")
_SELF_CLOSING_TAGS = frozenset({"br", "sprite", "quad", "space", "pos", "page", "waitfor", "waitinput"})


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


def tag_role(token: str) -> tuple[str, str] | None:
    """Classify a token as ('open'|'close', tag_name); None for unpaired tokens."""
    lowered = token.lower()
    if lowered.startswith("["):
        return _ngui_role(lowered)
    brace = _ANIMATOR_BRACE_RE.match(lowered)
    if brace:
        return "close" if brace.group(1) else "open", "animator-" + brace.group(2)
    close = _CLOSE_TAG_RE.match(lowered)
    if close:
        return "close", close.group(1)
    opening = _OPEN_TAG_RE.match(lowered)
    if not opening or lowered.endswith("/>"):
        return None
    name = "color" if opening.group(1) else opening.group(2)
    return None if name in _SELF_CLOSING_TAGS else ("open", name)


_Tags = list[tuple[int, int, str, str, str]]  # (start, end, token, 'open' | 'close', name)


def _paired_tags(text: str, token_re: re.Pattern[str]) -> _Tags:
    """Every opening and closing tag of the text, in order."""
    found = ((match, tag_role(match.group(0))) for match in token_re.finditer(text))
    return [(m.start(), m.end(), m.group(0), *role) for m, role in found if role is not None]


def _closes_before_opening(tags: _Tags) -> set[str]:
    """Names with a closing tag that has no opening tag before it."""
    depth: Counter[str] = Counter()
    broken: set[str] = set()
    for _start, _end, _token, role, name in tags:
        depth[name] += 1 if role == "open" else -1
        if depth[name] < 0:
            broken.add(name)
    return broken


def _is_nested(tags: _Tags) -> bool:
    """Whether every tag is closed, innermost first."""
    stack: list[str] = []
    for _start, _end, _token, role, name in tags:
        if role == "open":
            stack.append(name)
        elif not stack or stack.pop() != name:
            return False
    return not stack


def misplaced_tags(original: str, translated: str, token_re: re.Pattern[str]) -> list[str]:
    """Closing tags the translation put in the wrong place; [] when its tags work like the original's.

    uGUI shows the raw tags of a text whose tags are not nested, and TextMeshPro formats up to the end
    after a swapped pair. A game may leave tags open or crossed on purpose, so only what holds for the
    original is asked of the translation.
    """
    source, result = _paired_tags(original, token_re), _paired_tags(translated, token_re)
    broken = _closes_before_opening(result) - _closes_before_opening(source)
    if not broken and _is_nested(source) and not _is_nested(result):
        broken = {name for *_rest, name in result}
    return sorted({token.lower() for _s, _e, token, role, name in result if role == "close" and name in broken})


def repair_tag_order(original: str, translated: str, token_re: re.Pattern[str]) -> str | None:
    """Put swapped tags back in order (``</i>word<i>`` -> ``<i>word</i>``); None when that would be a guess."""
    repaired: str | None = translated
    while repaired is not None and (names := _closes_before_opening(_paired_tags(repaired, token_re))):
        repaired = _swap_first_pair(repaired, names, token_re)
    if repaired is None:
        return None
    repaired = _order_adjacent_closers(repaired, token_re)
    return None if misplaced_tags(original, repaired, token_re) else repaired


def _swap_first_pair(text: str, names: set[str], token_re: re.Pattern[str]) -> str | None:
    """Exchange the first closing tag without an opening one and the next opening tag of that name."""
    depth: Counter[str] = Counter()
    early: tuple[int, int, str, str] | None = None
    for start, end, token, role, name in _paired_tags(text, token_re):
        if early is not None:
            if role == "open" and name == early[3]:
                between = text[early[1]:start]
                if not token_re.sub("", between).strip():
                    return None  # nothing between them: the words they belonged to are unknown
                return f"{text[:early[0]]}{token}{between}{early[2]}{text[end:]}"
            continue
        depth[name] += 1 if role == "open" else -1
        if depth[name] < 0 and name in names:
            early = (start, end, token, name)
    return None


def _order_adjacent_closers(text: str, token_re: re.Pattern[str]) -> str:
    """Close innermost first where closing tags stand side by side (``<b><i>x</b></i>``)."""
    stack: list[str] = []
    pieces: list[str] = []
    run: dict[str, list[str]] = {}
    position = run_end = 0

    def flush() -> None:
        while run:
            name = stack[-1] if stack and stack[-1] in run else next(iter(run))
            pieces.append(run[name].pop(0))
            if not run[name]:
                del run[name]
            if name in stack:
                del stack[len(stack) - 1 - stack[::-1].index(name)]

    for start, end, token, role, name in _paired_tags(text, token_re):
        if run and (role == "open" or start != run_end):
            flush()
        pieces.append(text[position:start])
        position = run_end = end
        if role == "open":
            stack.append(name)
            pieces.append(token)
        else:
            run.setdefault(name, []).append(token)
    flush()
    return "".join(pieces) + text[position:]
