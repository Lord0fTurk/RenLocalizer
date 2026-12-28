# -*- coding: utf-8 -*-
"""RPG Maker and WOLF RPG Editor control codes."""
from __future__ import annotations

import re
from typing import Callable, Iterator, Optional, Tuple

from src.games.rpgmaker.constants import SAFE_INTERNAL_MERGE
from src.games.rpgmaker.text_segmenter import RPGM_CODE_PATTERN_STR
from src.games.token_guard import TokenListGuard

_CODE = re.compile("(?:" + re.escape(SAFE_INTERNAL_MERGE) + ")|" + RPGM_CODE_PATTERN_STR)
_NAME_OPEN = re.compile(r"\\(?:[Nn][Aa][Mm][Ee]|[Nn][CcRr]?)<(?=[^<>]+>)")
_NAME_CLOSE = re.compile(">")


class _Codes:
    """The codes of a text, as the parts of ``re.Pattern`` the guard uses.

    A speaker tag (``\\n<Harold>``) is two codes with the name between them as text.
    """

    def finditer(self, text: str) -> Iterator[re.Match]:
        position = 0
        while position < len(text):
            found = _CODE.search(text, position)
            if found is None:
                return
            opening = _NAME_OPEN.match(text, found.start())
            if opening is None:
                yield found
                position = found.end()
                continue
            yield opening
            closing = text.index(">", opening.end())
            yield from self.finditer_between(text, opening.end(), closing)
            yield _NAME_CLOSE.match(text, closing)
            position = closing + 1

    @staticmethod
    def finditer_between(text: str, start: int, end: int) -> Iterator[re.Match]:
        yield from _CODE.finditer(text, start, end)

    def sub(self, replace: Callable[[re.Match], str] | str, text: str) -> str:
        parts, position = [], 0
        for match in self.finditer(text):
            parts.append(text[position:match.start()])
            parts.append(replace(match) if callable(replace) else replace)
            position = match.end()
        return "".join(parts) + text[position:]


def _tag_role(code: str) -> Optional[Tuple[str, str]]:
    """Plugin tags such as <b>…</b> come in pairs; every other code stands alone."""
    closing = re.fullmatch(r"</([a-zA-Z][\w\s:-]*)>", code)
    if closing:
        return "close", closing.group(1).lower()
    return None


RPGMAKER_GUARD = TokenListGuard(_Codes(), prompt_context="an RPG Maker game", tag_role=_tag_role)
