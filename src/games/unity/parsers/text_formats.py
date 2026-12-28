# -*- coding: utf-8 -*-
"""Format-agnostic string extractors shared by loose files and in-bundle TextAssets."""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING, Any

from src.games.unity.cjk import is_single_cjk
from src.games.unity.parsers.ink_json import ink_strings, is_ink_document
from src.games.unity.parsers.loc_table import (
    base_language,
    detect_layout,
    header_language,
    key_language,
    looks_like_identifier,
    parse_rows,
    table_strings,
)
from src.games.unity.parsers.xml_text import translate_xml, xml_strings
from src.games.unity.parsers.yarn_lines import looks_like_yarn, yarn_strings

if TYPE_CHECKING:
    from src.games.unity.harvesters.harvest_stats import HarvestStats

logger = logging.getLogger(__name__)

NON_TRANSLATABLE_KEYS = frozenset({
    "id", "guid", "uuid", "type", "tag", "asset", "prefab", "path",
    "audio", "sound", "bgm", "sfx", "image", "texture", "icon", "scene", "event",
    "shader", "anim", "clip", "key", "voice", "sprite", "portrait", "animation",
    "m_internalids", "m_keydatastring", "m_bucketdatastring", "m_entrydatastring",
    "m_extradatastring", "m_providerids", "m_resourceproviderdata", "m_locatorid",
})

YARN_CONTROL_PREFIXES = ("title:", "tags:", "===", "---", "<<", "//")


_CAMEL_HUMP_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def is_technical_key(key: str) -> bool:
    """Check if JSON key represents technical metadata rather than dialogue/UI."""
    k = _CAMEL_HUMP_RE.sub("_", key.strip()).lower()
    if k.replace("_", "") in NON_TRANSLATABLE_KEYS or k in NON_TRANSLATABLE_KEYS:
        return True
    if k.endswith(("_id", "_guid", "_uuid", "_key", "_type", "_tag", "_name_id", "_ref", "_reference", "_path")):
        return True
    if k.startswith(("id_", "guid_", "uuid_")):
        return True
    return False


# A record with this many different languages among its field names is one multi-language entry.
MIN_RECORD_LANGUAGES = 3


def readable_keys(node: dict[str, Any], source_lang: str, stats: "HarvestStats | None" = None) -> list[str]:
    """Fields of a JSON object to read: only the source language of a multi-language record.

    ``{"id": "a", "english_text": "...", "french_text": "...", "japanese_text": "..."}``
    carries one text per language; harvesting all of them would translate the same
    line several times, in languages the player never reads.
    """
    tags = {key: key_language(str(key)) for key, value in node.items() if isinstance(value, (str, dict, list))}
    languages = {tag for tag in tags.values() if tag}
    if len(languages) < MIN_RECORD_LANGUAGES:
        return list(node)
    wanted = base_language(source_lang)
    if stats is not None:
        if wanted in languages:
            stats.tables_matched += 1
        else:
            stats.tables_skipped.update(languages)
    return [key for key in node if tags.get(key) is None or tags[key] == wanted]


def strings_from_json_data(
    data: Any, key_name: str = "", source_lang: str = "en", stats: "HarvestStats | None" = None
) -> list[str]:
    """Collect string leaves from parsed JSON, skipping technical keys and other languages."""
    found: list[str] = []
    stack: list[tuple[Any, str]] = [(data, key_name)]
    while stack:
        item, key = stack.pop()
        if isinstance(item, dict):
            stack.extend((item[name], str(name)) for name in readable_keys(item, source_lang, stats))
        elif isinstance(item, list):
            stack.extend((elem, key) for elem in item)
        elif isinstance(item, str) and (len(item.strip()) > 1 or is_single_cjk(item)) and not is_technical_key(key):
            found.append(item)
    found.reverse()
    return found


def strings_from_json_document(
    data: Any, source_lang: str = "en", stats: "HarvestStats | None" = None
) -> list[str]:
    """Collect strings from parsed JSON, dispatching compiled Ink stories to their extractor."""
    if is_ink_document(data):
        return ink_strings(data)
    return strings_from_json_data(data, "", source_lang, stats)


def _note_table_languages(header: list[str], source_lang: str, stats: "HarvestStats") -> None:
    """Record that a table with several languages was read, and whether the source language is one of them."""
    languages = {code for cell in header if (code := header_language(cell))}
    if len(languages) < 2:
        return
    if base_language(source_lang) in languages:
        stats.tables_matched += 1
    else:
        stats.tables_skipped.update(languages)


def strings_from_csv_text(
    text: str, delimiter: str = ",", source_lang: str = "en", stats: "HarvestStats | None" = None
) -> list[str]:
    """Collect source-column cells of a string table, or display-like cells of a plain sheet."""
    rows = parse_rows(text, delimiter)
    layout = detect_layout(rows[0], source_lang) if rows else None
    if layout is not None:
        if stats is not None:
            _note_table_languages(rows[0], source_lang, stats)
        return table_strings(rows, layout)
    found: list[str] = []
    for row in rows:
        for cell in row:
            value = cell.strip()
            if len(value) > 1 and not value.isdigit() and not looks_like_identifier(value):
                found.append(value)
    return found


def is_control_line(line: str) -> bool:
    """Return True for blank lines and Yarn/Ink control lines that must never be translated."""
    stripped = line.strip()
    return not stripped or stripped.startswith(YARN_CONTROL_PREFIXES)


def strings_from_lines(text: str) -> list[str]:
    """Collect non-empty lines, skipping Yarn/Ink style control lines."""
    return [line.strip() for line in text.splitlines() if not is_control_line(line)]


def strings_from_xml_text(text: str) -> list[str]:
    """Collect element text nodes from XML content."""
    return xml_strings(text)


def translate_xml_text(text: str, translations: dict[str, str]) -> str | None:
    """Replace element text/tail nodes in XML content; None if XML is invalid."""
    return translate_xml(text, translations)


def sniff_and_extract(text: str, source_lang: str = "en", stats: "HarvestStats | None" = None) -> list[str]:
    """Detect the content format of an untyped text blob and extract its strings."""
    stripped = text.lstrip("\ufeff").strip()
    if not stripped:
        return []
    if stripped[0] in "{[":
        try:
            return strings_from_json_document(json.loads(stripped, strict=False), source_lang, stats)
        except json.JSONDecodeError:
            logger.debug("Blob looked like JSON but failed to parse; using line mode")
    if stripped.startswith("<"):
        xml_strings = strings_from_xml_text(stripped)
        if xml_strings:
            return xml_strings
    if looks_like_yarn(stripped):
        return yarn_strings(stripped)
    delimiter = _detect_table_delimiter(stripped)
    if delimiter:
        return strings_from_csv_text(stripped, delimiter, source_lang, stats)
    return strings_from_lines(stripped)


def _detect_table_delimiter(text: str) -> str | None:
    """Return ',' or '\\t' when the first lines form a consistent table."""
    sample_lines = [ln for ln in text.splitlines()[:20] if ln.strip()]
    if len(sample_lines) < 3:
        return None
    sample = "\n".join(sample_lines)
    for delimiter in ("\t", ","):
        rows = parse_rows(sample, delimiter)
        if len(rows) < 3:
            continue
        widths = {len(r) for r in rows if any(c.strip() for c in r)}
        if len(widths) != 1:
            continue
        cols = next(iter(widths))
        if cols < 2:
            continue
        if delimiter == "," and cols == 2:
            # Avoid misclassifying normal prose sentences containing a single comma:
            # require a recognized language/key header or an identifier-like first column.
            has_layout = detect_layout(rows[0], "en") is not None
            first_col_ids = all(looks_like_identifier(r[0].strip()) or " " not in r[0].strip() for r in rows)
            if not (has_layout or first_col_ids):
                continue
        return delimiter
    return None
