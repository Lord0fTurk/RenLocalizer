"""Sentences that were broken over several rows of a message box.

A game stores each row of a message by itself, so a sentence too long for the box
reached the translation service in pieces. Rows are put together where the break
was only made to fit the box; a break the writer wanted (a name above the words,
a poem, a list) stays. The translation is laid out over the same rows again."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Tuple

from src.games.rpgmaker.constants import SAFE_INTERNAL_MERGE
from src.games.rpgmaker.layout import measure, wrap
from src.games.rpgmaker.text_segmenter import _CODE_RE

Entry = Tuple[str, str, str, str]               # file, key, text, tag

_ROW_RE = re.compile(r"^(.*)\.(\d+)\.parameters\.0$")
_NEARLY_FULL = 0.9                              # writers break a little before the edge
_ENOUGH_ROWS = 30                               # fewer say nothing about the width of the box
_SENTENCE_END = tuple(".!?:;\"'”’»)]」』）】。！？♪♥~～")
_OPENING = tuple("「『（【〈《(\"“«・　")


def _seen(text: str) -> str:
    return _CODE_RE.sub("", text)


def _wide(char: str) -> bool:
    return unicodedata.east_asian_width(char) in "WF"


def cells(text: str) -> int:
    """Width on the screen: a Chinese or Japanese letter takes the room of two."""
    return sum(2 if _wide(char) else 1 for char in _seen(text))


def _spaceless(char: str) -> bool:
    return _wide(char) and not "\uac00" <= char <= "\ud7a3"      # Korean is written with spaces


def is_forced(row: str, following: str, box: int) -> bool:
    """Whether the line ended only because the box did."""
    here, there = _seen(row).rstrip(), _seen(following)
    if not here or not there.strip():
        return False
    first = there.strip()
    if _spaceless(here[-1]) or _spaceless(first[0]):
        if first.startswith(_OPENING) or there[0] == "　" or here.endswith(_SENTENCE_END):
            return False
        return cells(here) >= box * 0.5
    if cells(here) + 1 + cells(first.split()[0]) > box * _NEARLY_FULL:
        return True
    goes_on = first[0].islower() and (here.endswith(("..", "…")) or not here.endswith(_SENTENCE_END))
    return goes_on and there[0] == first[0] and cells(here) >= box * 0.5


def _glue(left: str, right: str) -> str:
    left, right = left.rstrip(), right.lstrip()
    end, start = _seen(left)[-1:], _seen(right)[:1]
    if end and start and _spaceless(end) and _spaceless(start):
        return left + right
    if end == "-" and _seen(left)[-2:-1].isalpha():
        return left + right
    return f"{left} {right}"


@dataclass
class Message:
    """One text for the translation service, and the rows it came from."""

    file: str
    keys: List[str]
    tag: str
    rows: List[List[str]]                       # paragraphs of rows
    raw: str                                    # what the game holds at the first key
    between: str = ""                           # what separates rows kept under one key
    box: int = 0

    @property
    def joined(self) -> bool:
        return any(len(rows) > 1 for rows in self.rows)

    @property
    def text(self) -> str:
        if not self.joined:
            return self.raw
        parts = []
        for rows in self.rows:
            whole = rows[0]
            for row in rows[1:]:
                whole = _glue(whole, row)
            parts.append(whole)
        return self.between.join(parts)

    def lay_out(self, translation: str) -> Dict[str, str]:
        """key -> what to write there."""
        if not self.joined:
            return {self.keys[0]: translation}
        if not self.between:
            # The writers leave out an empty text; a blank one clears the row.
            return {key: row or " " for key, row in zip(self.keys, fit(translation, self.rows[0], self.box))}
        parts = re.split(rf"\s*{re.escape(self.between.strip())}\s*", translation) if self.between.strip() \
            else translation.split(self.between)
        if len(parts) != len(self.rows):
            return {self.keys[0]: translation}
        laid = [row for part, rows in zip(parts, self.rows) for row in fit(part, rows, self.box)]
        return {self.keys[0]: self.between.join(laid)}


def fit(text: str, rows: List[str], box: int) -> List[str]:
    """*text* over exactly as many rows as there were; what is longer makes the last one two."""
    if len(rows) == 1:
        return [text]
    count, length = len(rows), max(1, measure(text))
    width = max(1, int(box * length / max(1, cells(text))))
    laid = wrap(text, width)
    if len(laid) < count:
        # Every row must change, or the end of the old sentence stays on the screen.
        words = text.split()
        # Only text written without spaces may be cut anywhere.
        cut = len(words) < count and any(_spaceless(char) for char in _seen(text))
        least = 1 if cut else max((measure(word) for word in words), default=1)
        for narrower in range(min(width, length), least - 1, -1):
            tried = wrap(text, narrower)
            if len(tried) >= count:
                laid = tried
                break
    laid += [""] * (count - len(laid))
    laid[count - 1:] = ["\n".join(laid[count - 1:])]
    lead = rows[0][:len(rows[0]) - len(rows[0].lstrip())]
    return [lead + laid[0], *laid[1:]]


@dataclass
class _Rows:
    """The rows of one message box, before joining."""

    file: str
    kind: str
    tag: str
    keys: List[str] = field(default_factory=list)
    rows: List[str] = field(default_factory=list)
    raw: str = ""
    between: str = ""


def _boxes(entries: Iterable[Entry]) -> List[_Rows]:
    found: List[_Rows] = []
    last: Tuple[str, str, int] | None = None
    for file, key, text, tag in entries:
        name = tag.split(" |")[0]
        place = _ROW_RE.match(key) if name.startswith("message_dialogue") else None
        if place:
            here = (file, place[1], int(place[2]))
            if last and here == (last[0], last[1], last[2] + 1):
                found[-1].keys.append(key)
                found[-1].rows.append(text)
            else:
                found.append(_Rows(file, name, tag, [key], [text], text))
            last = here
            continue
        last = None
        box = _Rows(file, name, tag, [key], [text], text)
        if name.startswith("message_dialogue") and SAFE_INTERNAL_MERGE in text:
            box.between = SAFE_INTERNAL_MERGE
        elif name == "dialogue" and "\n" in text:          # WOLF
            box.between = "\r\n" if "\r\n" in text else "\n"
        if box.between:
            box.rows = text.split(box.between)
        found.append(box)
    return found


def box_width(rows: List[int], usual: int) -> int:
    """How wide the writer's rows get, unless that cannot be the width of the box."""
    if len(rows) < _ENOUGH_ROWS:
        return usual
    widest = sorted(rows)[int(len(rows) * 0.95)]
    return widest if usual * 0.6 <= widest <= usual * 1.4 else usual


def messages_of(entries: Iterable[Entry], usual_width: Callable[[str], int],
                separate: Callable[[str, str, str], bool] = lambda file, key, raw: False) -> List[Message]:
    """The texts to translate. *separate* names messages to leave as the game has them."""
    boxes = _boxes(entries)
    broken: Dict[str, List[int]] = {}
    for box in boxes:
        broken.setdefault(box.kind, []).extend(cells(row) for row in box.rows[:-1] if row.strip())
    width = {kind: box_width(rows, usual_width(kind)) for kind, rows in broken.items()}

    found: List[Message] = []
    for box in boxes:
        parts: List[List[int]] = []
        whole = len(box.rows) == 1 or separate(box.file, box.keys[0], box.raw)
        for at, row in enumerate(box.rows):
            if parts and not whole and is_forced(box.rows[at - 1], row, width[box.kind]):
                parts[-1].append(at)
            else:
                parts.append([at])
        if box.between:
            found.append(Message(box.file, box.keys, box.tag, [[box.rows[at] for at in part] for part in parts],
                                 box.raw, box.between, width[box.kind]))
            continue
        found.extend(Message(box.file, [box.keys[at] for at in part], box.tag, [[box.rows[at] for at in part]],
                             box.rows[part[0]], "", width[box.kind]) for part in parts)
    return found
