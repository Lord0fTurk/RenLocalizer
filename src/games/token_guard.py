# -*- coding: utf-8 -*-
"""The guard of engines whose code is a set of tokens: tags, variables, format items (Godot, Unity).

Every token must come back exactly as often as it was there. The engine gives
the pattern; what counts as an opening or closing tag is its own function.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from src.games.guard import Mode, SplitPlan
from src.games.placeholders import unwrap_html, unwrap_xml, wrap_html, wrap_xml

TagRole = Callable[[str], Optional[Tuple[str, str]]]        # token -> ("open"|"close", name), None: stands alone

ISSUE_LEAKED = "leaked"
ISSUE_MISSING = "missing"
ISSUE_UNEXPECTED = "unexpected"

_TOKEN_KEY = re.compile(r"⟦ULPH_(\d+)⟧")
_GLOSSARY_KEY = re.compile(r"⟦RLPH([0-9A-Fa-f]+)_G(\d+)⟧|G\d+")
# Engines (CJK targets especially) swap ⟦ ⟧ for other brackets. Recovery is deliberately narrow:
# either a complete bracket pair around the token, or a bare ``ULPH_N``. A lone bracket is never
# consumed, so a legitimate quote such as 「…」 next to a mangled token is not eaten.
_OPEN = r"⟦\[\(\{［（｛【〔「『《«‹⟪<＜"
_CLOSE = r"⟧\]\)\}］）｝】〕」』》»›⟫>＞"
_FUZZY = re.compile(
    rf"[{_OPEN}]\s*ULPH[_＿\s-]*(\d+)\s*[{_CLOSE}]|(?<!\w)ULPH_(\d+)(?!\d)", re.IGNORECASE)
# Engines also rewrite the pseudo-word itself (ULPH -> "ulf", "UPLH", "ULPH-0"), drop one bracket or
# both, or HTML-escape them. The index is what identifies the slot, so recovery trusts it:
# next to a sentinel bracket any letters may stand in for ULPH, without brackets only ULPH itself.
# RLPH is the glossary's word: those tokens are not ours.
_STEM = r"(?!RLPH)[^\W\d_]{0,8}[\s_＿\-]*"
_MANGLED = (
    re.compile(rf"⟦\s*{_STEM}(\d+)(?:\s*[⟧\]\)\}}])?", re.IGNORECASE),
    re.compile(rf"[\[\(\{{]\s*{_STEM}(\d+)\s*⟧", re.IGNORECASE),
    re.compile(r"(?<!\w)(?!RLPH)[^\W\d_]{1,8}[\s_＿\-]*(\d+)\s*⟧", re.IGNORECASE),
)
_BARE = re.compile(r"(?<!\w)ULPH[\s_＿\-]*(\d+)(?!\d)", re.IGNORECASE)
_ENTITIES = ((re.compile(r"&#(?:10214|x27e6);", re.IGNORECASE), "⟦"),
             (re.compile(r"&#(?:10215|x27e7);", re.IGNORECASE), "⟧"))
_LEAKED = re.compile(r"ULPH_\d+|RLPH[0-9A-F]{6}|<ph\s+id=|</ph\s*>|__PH_\w+?__", re.IGNORECASE)
# A renamed sentinel without brackets ("ulf_0"): a short word, underscore and index the source never had.
_JUNK = re.compile(r"(?<![\w.])[^\W\d_]{2,6}_\d{1,3}(?!\w)")
# Written line breaks may move or go: no game stops over one.
_COSMETIC = frozenset({"\\n", "\\r", "\\t"})


class TokenListGuard:
    token_marker = "ULPH"

    def __init__(self, pattern: re.Pattern[str], *, prompt_context: str, tag_role: TagRole) -> None:
        self.pattern, self.prompt_context, self.tag_role = pattern, prompt_context, tag_role

    # ── Around the translation ──────────────────────────────────────────

    def protect(self, text: str, mode: Mode = "token") -> Tuple[str, Dict[str, str]]:
        if mode == "xml":
            return wrap_xml(text, self.pattern)
        if mode == "html":
            return wrap_html(text, self.pattern), {}
        found: Dict[str, str] = {}

        def hide(match: re.Match[str]) -> str:
            token = f"⟦ULPH_{len(found)}⟧"
            found[token] = match.group(0)
            return token

        return self.pattern.sub(hide, text), found

    def restore(self, text: str, placeholders: Dict[str, str], mode: Mode = "token") -> str:
        """The code back in place, also where the engine mangled a token."""
        if mode == "html":
            return unwrap_html(text)
        if mode == "xml":
            return unwrap_xml(text, placeholders)
        if not placeholders:
            return text
        for entity, bracket in _ENTITIES:
            text = entity.sub(bracket, text)
        for token, original in placeholders.items():
            text = text.replace(token, original)
        for token, original in placeholders.items():
            glossary = _GLOSSARY_KEY.fullmatch(token)
            if glossary and glossary.group(1):
                text = re.sub(
                    rf"(?:[{_OPEN}]\s?)?RLPH\s*{glossary.group(1)}[\s_＿\-]*G\s*{glossary.group(2)}(?!\d)(?:\s?[{_CLOSE}])?",
                    lambda _match, value=original: value, text, flags=re.IGNORECASE)
        ours = {int(key.group(1)): original for token, original in placeholders.items()
                if (key := _TOKEN_KEY.fullmatch(token))}

        def original_of(match: re.Match[str]) -> str:
            return ours.get(int(next(group for group in match.groups() if group is not None)), match.group(0))

        if "⟦" in text or "⟧" in text:  # first: a lone sentinel bracket must go with its token
            for mangled in _MANGLED:
                text = mangled.sub(original_of, text)
        if "ulph" in text.lower():
            text = _BARE.sub(original_of, _FUZZY.sub(original_of, text))
        return text

    def missing(self, text: str, placeholders: Dict[str, str]) -> List[str]:
        """Codes that came back less often than they were sent (glossary terms are not code)."""
        sent = Counter(self._keys(original for key, original in placeholders.items() if not _GLOSSARY_KEY.fullmatch(key)))
        lost = sent - self._tokens(text)
        return sorted(lost.elements())

    def inject(self, translated: str, protected: str, placeholders: Dict[str, str], missing: List[str]) -> str:
        return self.repair(unwrap_xml(self.restore(protected, placeholders), placeholders), translated)

    # ── Checking a finished translation ─────────────────────────────────

    @staticmethod
    def _keys(tokens: Iterable[str]) -> List[str]:
        """Tokens the way they are compared: tags in any case, variables exactly."""
        return [token if token.startswith(("{", "%")) else token.lower() for token in tokens if token not in _COSMETIC]

    def _tokens(self, text: str) -> Counter:
        return Counter(self._keys(match.group(0) for match in self.pattern.finditer(text)))

    def issues(self, original: str, translated: str) -> List[Tuple[str, List[str]]]:
        """(kind, tokens) of everything that is wrong with *translated*."""
        found: List[Tuple[str, List[str]]] = []
        sentinel_left = any(mark in translated and mark not in original for mark in "⟦⟧") or bool(
            set(_JUNK.findall(translated)) - set(_JUNK.findall(original)))
        if sentinel_left or (_LEAKED.search(translated) and not _LEAKED.search(original)):
            found.append((ISSUE_LEAKED, []))
        expected, actual = self._tokens(original), self._tokens(translated)
        if expected - actual:
            found.append((ISSUE_MISSING, sorted((expected - actual).elements())))
        if actual - expected:
            found.append((ISSUE_UNEXPECTED, sorted((actual - expected).elements())))
        return found

    def problem(self, original: str, translated: str) -> Optional[str]:
        kinds = [kind for kind, _tokens in self.issues(original, translated)]
        if not kinds:
            return None
        return "placeholder_remnant" if ISSUE_LEAKED in kinds else "placeholder_set_mismatch"

    def repair(self, original: str, translated: str) -> str:
        """Put back stand-alone tokens an engine dropped; unchanged when that is not safe.

        They go to the position proportional to where they sat in the original, at a word boundary.
        Paired tags are never guessed: wrapping the wrong words is worse than keeping the original.
        """
        issues = self.issues(original, translated)
        if not issues or any(kind != ISSUE_MISSING for kind, _tokens in issues):
            return translated
        missing = Counter(token for _kind, tokens in issues for token in tokens)
        if any(self.tag_role(token) is not None or self._became_text(token, original, translated) for token in missing):
            return translated
        repaired = translated
        # Ratio descending; tokens at the very start are prepended in reverse source order so the first
        # one ends up first, tokens at the very end appended in source order.
        for ratio, _order, token in sorted(
                self._positions(original, missing), key=lambda item: (-item[0], -item[1] if item[0] < 0.1 else item[1])):
            repaired = _insert(repaired, token, ratio)
        return translated if self.issues(original, repaired) else repaired

    def _became_text(self, token: str, original: str, translated: str) -> bool:
        """An engine wrote '{0}' as '0' instead of dropping it: putting it back would show the value twice."""
        inner = token.strip("{}%<>").split(":")[0].split(",")[0].split("=")[0].strip("$[]")
        if not inner:
            return False
        word = re.compile(rf"(?<![\w{{]){re.escape(inner)}(?![\w}}])", re.IGNORECASE)
        return bool(word.search(translated)) and not word.search(self.pattern.sub(" ", original))

    def _positions(self, original: str, missing: Counter) -> List[Tuple[float, int, str]]:
        """(relative position, offset, token) for the last places of each missing token; [] if one has none."""
        left, positions = Counter(missing), []
        for match in reversed(list(self.pattern.finditer(original))):
            token = match.group(0)
            key = (self._keys([token]) or [""])[0]
            if left.get(key, 0) <= 0:
                continue
            left[key] -= 1
            # A token that starts or ends the visible text stays exactly there.
            if not any(char.isalnum() for char in self.pattern.sub("", original[match.end():])):
                ratio = 1.0
            elif not any(char.isalnum() for char in self.pattern.sub("", original[:match.start()])):
                ratio = 0.0
            else:
                ratio = match.start() / max(len(original), 1)
            positions.append((ratio, match.start(), token))
        return positions if sum(left.values()) == 0 else []

    # ── Nothing to do for these engines ─────────────────────────────────

    def split(self, text: str) -> Optional[SplitPlan]:
        return None

    def tidy(self, text: str) -> str:
        return text

    def normalize(self, original: str, translated: str) -> str:
        return translated


def _insert(text: str, token: str, ratio: float) -> str:
    """*token* near ``ratio * len(text)``, at a space within 20 characters when there is one."""
    if ratio < 0.1:
        return f"{token} {text}"
    if ratio > 0.9:
        return f"{text} {token}"
    target = int(ratio * len(text))
    for delta in range(21):
        for position in (target + delta, target - delta):
            if 0 < position < len(text) and text[position - 1] == " ":
                return f"{text[:position]}{token} {text[position:]}"
    return f"{token} {text}" if ratio < 0.5 else f"{text} {token}"
