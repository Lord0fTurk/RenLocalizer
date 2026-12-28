# -*- coding: utf-8 -*-
"""Inkle Ink compiled story (``.ink.json``) text extraction and patching.

Compiled Ink stores display text as ``"^text"`` list items; every other string
is a runtime command (``"ev"``, ``"out"``, ``"/str"``) or a divert/variable
path stored as a dict value. Tags are wrapped in ``"#" ... "/#"`` markers (ink
v21+) and must not be translated because game code matches on them.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

_TEXT_PREFIX = "^"
_TAG_START = "#"
_TAG_END = "/#"
_EVAL_START = "ev"
_EVAL_END = "/ev"
_STRING_START = "str"
_STRING_END = "/str"
# Bits of a choice point's "flg": the text both the choice and the story show, and the text only the choice shows.
_START_TEXT = 0x2
_CHOICE_ONLY_TEXT = 0x4
_LOGIC_OPERATORS = frozenset({"==", "!=", "<", ">", "<=", ">=", "&&", "||", "!", "?", "!?", "+", "-", "*", "/", "%", "MIN", "MAX"})
_ASSIGNMENTS = frozenset({"VAR=", "temp="})
_LOGIC_KEYS = frozenset({"VAR=", "temp=", "VAR?", "CNT?", "f()"})


def is_ink_document(data: Any) -> bool:
    """True when parsed JSON is a compiled Ink story."""
    return isinstance(data, dict) and "inkVersion" in data and "root" in data


def _map_segment(segment: str, fn: Callable[[str], str]) -> str:
    """Apply fn to the trimmed core of a text segment, keeping its glue whitespace."""
    core = segment.strip()
    if len(core) < 2:
        return segment
    start = segment.index(core)
    return f"{segment[:start]}{fn(core)}{segment[start + len(core):]}"


def _block_end(node: list[Any], start: int) -> int:
    """Index of the '/ev' that closes the 'ev' at start (blocks nest inside strings)."""
    depth = 0
    for index in range(start, len(node)):
        if node[index] == _EVAL_START:
            depth += 1
        elif node[index] == _EVAL_END:
            depth -= 1
            if depth == 0:
                return index
    return len(node)


def _label_end(node: list[Any], start: int, end: int, labels: int) -> int:
    """Index after the first ``labels`` strings of a choice's block; its condition follows them."""
    index = start + 1
    for _ in range(labels):
        depth = 0
        while index < end:
            item = node[index]
            index += 1
            if item == _STRING_START:
                depth += 1
            elif item == _STRING_END:
                depth -= 1
                if depth == 0:
                    break
    return index


def _is_logic(node: list[Any], start: int, end: int) -> bool:
    """True when the block compares or assigns values instead of printing them."""
    after = node[end + 1] if end + 1 < len(node) else None
    if isinstance(after, dict) and _ASSIGNMENTS & after.keys():
        return True  # ~ mood = "happy": game logic may compare the value later
    return any(
        (isinstance(item, str) and item in _LOGIC_OPERATORS) or (isinstance(item, dict) and _LOGIC_KEYS & item.keys())
        for item in node[start + 1:end]
    )


def _logic_indices(node: list[Any]) -> set[int]:
    """Positions inside evaluation blocks whose strings the player never sees."""
    hidden: set[int] = set()
    index = 0
    while index < len(node):
        if node[index] != _EVAL_START:
            index += 1
            continue
        end = _block_end(node, index)
        choice = node[end + 1] if end + 1 < len(node) else None
        if isinstance(choice, dict) and "*" in choice:
            flags = choice.get("flg")
            flags = flags if isinstance(flags, int) else _CHOICE_ONLY_TEXT
            labels = bool(flags & _START_TEXT) + bool(flags & _CHOICE_ONLY_TEXT)
            hidden.update(range(_label_end(node, index, end, labels), end))
        elif _is_logic(node, index, end):
            hidden.update(range(index + 1, end))
        index = end + 1
    return hidden


def _clone_ink_shell(node: Any, fn: Callable[[str], str]) -> tuple[Any, list[tuple[Any, Any, Any]]]:
    """Clone a single list/dict level of an Ink AST and return deferred child nodes."""
    if isinstance(node, list):
        out: list[Any] = []
        children: list[tuple[Any, Any, Any]] = []
        in_tag = False
        hidden = _logic_indices(node)
        for idx, item in enumerate(node):
            if item == _TAG_START:
                in_tag = True
                out.append(item)
            elif item == _TAG_END:
                in_tag = False
                out.append(item)
            elif isinstance(item, str) and item.startswith(_TEXT_PREFIX) and not in_tag and idx not in hidden:
                out.append(_TEXT_PREFIX + _map_segment(item[1:], fn))
            elif isinstance(item, (list, dict)):
                children.append((out, len(out), item))
                out.append(None)
            else:
                out.append(item)
        return out, children
    out_dict: dict[Any, Any] = {}
    children = []
    for key, value in node.items():
        if isinstance(value, (list, dict)):
            out_dict[key] = None
            children.append((out_dict, key, value))
        else:
            out_dict[key] = value
    return out_dict, children


def _map_content(root_node: Any, fn: Callable[[str], str]) -> Any:
    """Iteratively rebuild an Ink node in pre-order with display strings passed through fn."""
    if not isinstance(root_node, (list, dict)):
        return root_node
    root_copy, root_children = _clone_ink_shell(root_node, fn)
    stack: list[tuple[Any, Any, Any]] = list(reversed(root_children))
    while stack:
        parent, key_or_idx, child = stack.pop()
        child_copy, grandchildren = _clone_ink_shell(child, fn)
        parent[key_or_idx] = child_copy
        for gc in reversed(grandchildren):
            stack.append(gc)
    return root_copy


def ink_strings(data: dict[str, Any]) -> list[str]:
    """Collect display text from a compiled Ink story."""
    found: list[str] = []

    def _collect(text: str) -> str:
        found.append(text)
        return text

    _map_content(data["root"], _collect)
    return found


def translate_ink(data: dict[str, Any], translations: dict[str, str]) -> dict[str, Any]:
    """Return a copy of the story with display text replaced from translations."""
    patched = dict(data)
    patched["root"] = _map_content(data["root"], lambda text: translations.get(text, text))
    return patched
