"""
Text Segmenter for RPG Maker text.

Splits RPG Maker strings into alternating text/code segments so that only
clean text is sent to translation APIs.  RPG control codes are NEVER exposed
to the translator and therefore can never be corrupted.

Architecture
------------
1. Uses the same comprehensive regex patterns as syntax_guard_rpgm for code detection.
2. Splits a string into alternating TEXT/CODE segments.
3. `clean_text()` joins all TEXT segments with a resilient ASCII separator.
4. `reassemble()` splits the translated result, interleaves CODE segments,
   and returns the fully restored string.

Separator
---------
We use `` |||TXTSEG||| `` — pure ASCII, Google-safe, no RPGM tokens nearby.
If the separator is lost during translation, proportional positioning is used
as fallback.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Separator
# ---------------------------------------------------------------------------
TEXT_SEGMENT_SEPARATOR = "|||TXTSEG|||"

# Canonical form for splitting (handles optional spaces and transliterations like ТХЦЭГь/THCEG)
_TSS_CANONICAL_RE = re.compile(
    r"\|\s*\|\s*\|(?:\s*[A-Za-zА-Яа-я0-9_\s]{3,15}\s*)\|\s*\|\s*\|"
)
_TSS_SCRUB_RE = re.compile(
    r"\|\s*\|\s*\|[^|\n]*\|\s*\|\s*\||\|{3}[^|\n]*\|{3}"
)

# ---------------------------------------------------------------------------
# Code pattern — reuse the battle-tested regex from syntax_guard_rpgm
# ---------------------------------------------------------------------------
# This is the canonical RPG Maker / WOLF code pattern used across segmentation,
# token protection, quality checks, and editor validation. Ordered most-specific first.
RPGM_CODE_PATTERN_STR = (
    r'(\[\[.*?\]\]|'                     # [[escaped]]
    r'\{\{.*?\}\}|'                      # {{escaped}}
    r'〈TERM_\d+〉|'                     # Glossary placeholders
    r'\\(?:[cCiIpPfFwWvVnNoOaAhHxXyY]|fs|fn|oc|ow|hc|ac|px|py|wc|tt|bg|cself|sself|self|cdb|udb|sdb|space|sysS|syss|sys|r)\[(?:[^\[\]]*|\[[^\[\]]*\])*\]|'  # Nested brackets like \C[\V[1]], \cself[66], \self[1], \cdb[0:1:0], \sys[10]
    r'\\(?:REM_[A-Za-z0-9_]+|RLI)\[[^\]]*\]|'  # Remtairy loc & language-icon tags (\REM_DESC[...], \RLI[N])
    r'\\c\[\d+\]|'                       # \c[n] - color
    r'\\C\[\d+\]|'                       # \C[n] - color (uppercase)
    r'\\i\[\d+\]|'                       # \i[n] - icon
    r'\\I\[\d+\]|'                       # \I[n] - icon (uppercase)
    r'\\p\[\d+\]|'                       # \p[n] - party member name
    r'\\P\[[^\]]+\]|'                    # \P[var] - player variable
    r'\\f\[[^\]]+\]|'                    # \f[filename] - face image
    r'\\(?:[Nn][Aa][Mm][Ee]|[Nn][CcRr]?)<[^>]+>|'  # \n<>, \N<>, \nc<>, \nr<>, \name<> speaker wrappers
    r'\\[Ww]\[\d+\]|'                    # \W[n]/\w[n] - wait frames
    r'\\[Ff][Bb]|'                       # \FB/\fb - font bold toggle
    r'\\[Ff][Ii]|'                       # \FI/\fi - font italic toggle
    r'\\[Vv]\[\d+\]|'                    # \V[n]/\v[n] - variable value
    r'\\[Nn]\[\d+\]|'                    # \N[n]/\n[n] - actor name
    r'\\[Ff][Ss]\[\d+\]|'               # \FS[n]/\fs[n] - font size
    r'\\[Ff][Ss]\b|'                     # \FS without bracket
    r'\\[Ff][Nn]<[^>]+>|'                # \FN<font>/\fn<font> - font name
    r'\\[Oo][Cc]\[\d+\]|'               # \OC[n] - VisuStella outline color
    r'\\[Oo][Ww]\[[^\]]+\]|'            # \OW[width]/\ow[width] - outline width
    r'\\[Hh][Cc]\[\d+\]|'               # \HC[n] - VisuStella hex color
    r'\\[Hh][Cc]<[^>]+>|'                # \HC<color>/\hc<color> - hex color (angle form)
    r'\\[Aa][Cc]\[\d+\]|'               # \AC[n] - VisuStella actor color
    r'\\[Pp][Xx]\[\d+\]|'               # \PX[n] - position X
    r'\\[Pp][Yy]\[\d+\]|'               # \PY[n] - position Y
    r'\\[Ww][Cc]\[\d+\]|'               # \WC[n] - window color
    r'\\[Tt][Tt]\[[^\]]+\]|'            # \TT[text] - tooltip
    r'\\[Bb][Gg]\[[^\]]+\]|'            # \BG[img] - background image
    r'\\[Mm][Ss][Gg][Cc][Oo][Rr][Ee][^\[]*\[[^\]]*\]|'  # \MSGCore[...]
    r'\\[Pp][Oo][Pp]\[[^\]]*\]|'        # \pop[...] - popup
    r'\\[Ww][Oo][Rr][Dd][Ww][Rr][Aa][Pp]\[[^\]]*\]|'  # \WordWrap[...]
    r'\\msghnd|'                         # \msghnd
    r'\\[{}.<>!#gG$\\nip^;|]|'           # Simple escapes (incl. \G currency, \| wait, \# Remtairy)
    r'\b(?:if|en|req|cond|eval)\s*\((?:[^()\n]|\([^()\n]*\))+\)|'  # Choice condition plugins: if(s[1]), en(v[2]>=10)
    r'\b[vsVS]\[\d+\]|'                 # Variable/switch references: v[2], s[10]
    r'</?[a-zA-Z][a-zA-Z0-9_\s:-]*>|'    # XML/plugin tags: <WordWrap>, <ChoiceHelp>, <page condition>
    r'\[(?:sad|happy|angry|sweat|confused|smirk|evil|thinking|doubt|grin|NOTE|custom)\d*\]|'  # Flavor tags
    r'(?<!\w)%[1-9](?!\d))'              # Engine format parameters (%1..%9, not %50/%100)
)
_PROTECT_PATTERN_STR = RPGM_CODE_PATTERN_STR

_CODE_RE = re.compile(RPGM_CODE_PATTERN_STR)
_SPEAKER_WRAPPER_RE = re.compile(r'^(\\(?:name|n[cr]?|N)<)(.*)(>)$', re.IGNORECASE | re.DOTALL)

# ---------------------------------------------------------------------------
# Segment types
# ---------------------------------------------------------------------------
class SegmentType(Enum):
    TEXT = auto()
    CODE = auto()


@dataclass
class Segment:
    type: SegmentType
    content: str

    def __repr__(self) -> str:
        return f"<{self.type.name}:{self.content!r}>"


# ---------------------------------------------------------------------------
# Core API
# ---------------------------------------------------------------------------

def segment_text(text: str, *, merge_adjacent_codes: bool = True) -> List[Segment]:
    """Split *text* into alternating TEXT/CODE segments.

    When *merge_adjacent_codes* is True, consecutive CODE segments are merged into
    a single CODE run so TEXT parts remain separated cleanly for batch translation.
    Speaker wrappers (`\\n<...>`, `\\nc<...>`, `\\nr<...>`, `\\N<...>`, `\\name<...>`)
    are recursively split so speaker names remain translatable TEXT.
    """
    if not text:
        return [Segment(SegmentType.TEXT, "")]

    segments: List[Segment] = []
    pos = 0

    for m in _CODE_RE.finditer(text):
        # TEXT before this code
        if m.start() > pos:
            _append_text(segments, text[pos:m.start()])

        raw = m.group(0)
        wrapper = _SPEAKER_WRAPPER_RE.match(raw)
        if wrapper:
            open_tag, inner, close_tag = wrapper.groups()
            _append_code(segments, open_tag, merge_adjacent=merge_adjacent_codes)
            if inner:
                for child in segment_text(inner, merge_adjacent_codes=merge_adjacent_codes):
                    if child.type == SegmentType.TEXT:
                        _append_text(segments, child.content)
                    else:
                        _append_code(segments, child.content, merge_adjacent=merge_adjacent_codes)
            _append_code(segments, close_tag, merge_adjacent=merge_adjacent_codes)
        else:
            _append_code(segments, raw, merge_adjacent=merge_adjacent_codes)

        pos = m.end()

    # Remaining TEXT after the last code
    if pos < len(text):
        _append_text(segments, text[pos:])

    if not segments:
        segments.append(Segment(SegmentType.TEXT, text))

    return segments


def clean_text(text: str) -> Tuple[str, List[Segment]]:
    """Convenience: segment *text* and return (clean_translation_text, segments).

    The clean text contains *only* TEXT segments joined by separator.
    """
    segments = segment_text(text)
    parts = [s.content for s in segments if s.type == SegmentType.TEXT]
    return TEXT_SEGMENT_SEPARATOR.join(parts), segments


def reassemble(translated_clean: str, segments: List[Segment]) -> str:
    """Re-insert original CODE segments into *translated_clean*.

    Strategy
    --------
    1. Try to split *translated_clean* on the segment separator.
    2. If the part count matches the TEXT segment count, interleave codes.
    3. Otherwise fall back to proportional positioning.
    4. Guarantee: Scrub any residual separator tokens from the final text.
    """
    text_count = sum(1 for s in segments if s.type == SegmentType.TEXT)
    if text_count == 0:
        return "".join(s.content for s in segments)

    parts = _split_clean(translated_clean, text_count)

    if len(parts) == text_count:
        res = _interleave(parts, segments)
    else:
        logger.debug(
            "reassemble: separator split mismatch (got %d, expected %d) — "
            "falling back to proportional positioning",
            len(parts), text_count,
        )
        res = _proportional_reinsert(translated_clean, segments)

    # Scrubber: Separator markers should NEVER leak into final game text under any circumstances
    if "|||" in res or "TXTSEG" in res or "ТХЦЭГ" in res or "THCEG" in res:
        res = _TSS_SCRUB_RE.sub("", res)
        res = re.sub(r"  +", " ", res).strip()

    return res


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _append_text(segments: List[Segment], content: str) -> None:
    if segments and segments[-1].type == SegmentType.TEXT:
        segments[-1].content += content
    else:
        segments.append(Segment(SegmentType.TEXT, content))


def _append_code(segments: List[Segment], content: str, *, merge_adjacent: bool = True) -> None:
    if merge_adjacent and segments and segments[-1].type == SegmentType.CODE:
        segments[-1].content += content
    else:
        segments.append(Segment(SegmentType.CODE, content))


def _split_clean(text: str, expected: int) -> List[str]:
    raw_parts = _TSS_CANONICAL_RE.split(text)
    if len(raw_parts) == expected:
        return raw_parts
    non_empty = [p for p in raw_parts if p != ""]
    if len(non_empty) >= expected:
        return non_empty[:expected]
    if non_empty:
        return non_empty
    return [text]


def _interleave(text_parts: List[str], segments: List[Segment]) -> str:
    out: List[str] = []
    t_idx = 0
    for seg in segments:
        if seg.type == SegmentType.TEXT:
            out.append(text_parts[t_idx] if t_idx < len(text_parts) else "")
            t_idx += 1
        else:
            out.append(seg.content)
    return "".join(out)


def _calculate_code_positions(segments: List[Segment], clean_full: str) -> List[Tuple[float, str]]:
    positions: List[Tuple[float, str]] = []
    cum_len = 0
    full_len = max(len(clean_full), 1)
    for seg in segments:
        if seg.type == SegmentType.TEXT:
            cum_len += len(seg.content) + len(TEXT_SEGMENT_SEPARATOR)
        else:
            ratio = cum_len / full_len
            positions.append((ratio, seg.content))
    return positions


def _proportional_reinsert(translated: str, segments: List[Segment]) -> str:
    """Fallback: place codes at proportional positions.

    Only reached when the separator split fails.
    """
    clean_parts = [seg.content for seg in segments if seg.type == SegmentType.TEXT]
    clean_full = TEXT_SEGMENT_SEPARATOR.join(clean_parts)
    if not clean_full:
        return _TSS_SCRUB_RE.sub("", translated).strip()

    positions = _calculate_code_positions(segments, clean_full)
    if not positions:
        return _TSS_SCRUB_RE.sub("", translated).strip()

    # Pre-clean separator remnants so they are never interleaved with codes
    result = _TSS_SCRUB_RE.sub("", translated)
    result = re.sub(r"  +", " ", result).strip()
    tlen = len(result)
    for ratio, code in reversed(positions):
        insert_at = int(ratio * tlen)
        best = _find_word_boundary(result, insert_at)
        left = result[:best].rstrip()
        right = result[best:].lstrip()
        if left and right:
            result = f"{left} {code} {right}"
        elif right:
            result = f"{code} {right}"
        elif left:
            result = f"{left} {code}"
        else:
            result = code

    result = _TSS_SCRUB_RE.sub("", result)
    return re.sub(r"  +", " ", result).strip()


def _find_word_boundary(text: str, pos: int) -> int:
    for delta in range(21):
        for candidate in (pos + delta, pos - delta):
            if 0 <= candidate <= len(text):
                if candidate == 0 or candidate == len(text):
                    return candidate
                if text[candidate - 1] == " " or text[candidate] == " ":
                    return candidate
    return pos
