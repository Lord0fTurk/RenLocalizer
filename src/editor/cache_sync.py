# -*- coding: utf-8 -*-
"""Hand-edited translations also go into the cache, so the next run reuses them."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from src.translation import TranslationEngine, TranslationResult
from src.translation.factory import engine_enum
from src.utils.encoding import read_json_safely, save_json_safely


def sync_translation_cache(
    cache_file: str,
    target_lang_codes: List[str],
    changes: Dict[str, str],
    *,
    insert_missing_engine: Optional[str] = None,
    insert_missing_source: str = "auto",
    insert_missing_target: Optional[str] = None,
) -> int:
    """Put hand-edited translations into the project's translation cache.

    Only an existing cache file is updated, and only entries for the given
    target language, so a later run (or a regenerated tl folder) reuses the
    edit instead of the old machine translation. When *insert_missing_engine*
    is given, newly translated originals missing from all target-language
    buckets are added under that engine bucket.
    """
    if not changes or not cache_file or not os.path.isfile(cache_file):
        return 0
    data = read_json_safely(cache_file)
    if not isinstance(data, dict):
        return 0
    wanted = {c.lower() for c in target_lang_codes if c}
    count = 0
    seen_originals = set()
    preferred_tl: Optional[str] = None
    for sl_map in data.values():
        if not isinstance(sl_map, dict):
            continue
        for tl_map in sl_map.values():
            if not isinstance(tl_map, dict):
                continue
            for tl, text_map in tl_map.items():
                if tl.lower() not in wanted or not isinstance(text_map, dict):
                    continue
                if preferred_tl is None:
                    preferred_tl = tl
                for original, text in changes.items():
                    if original in text_map:
                        seen_originals.add(original)
                        if text_map[original] != text:
                            text_map[original] = text
                            count += 1
    if insert_missing_engine:
        missing = {o: t for o, t in changes.items() if o not in seen_originals}
        if missing:
            target_tl = insert_missing_target or preferred_tl or (target_lang_codes[-1] if target_lang_codes else "")
            if target_tl:
                eng_map = data.setdefault(insert_missing_engine, {})
                if isinstance(eng_map, dict):
                    src_map = eng_map.setdefault(insert_missing_source or "auto", {})
                    if isinstance(src_map, dict):
                        text_map = src_map.setdefault(target_tl, {})
                        if isinstance(text_map, dict):
                            for original, text in missing.items():
                                if text_map.get(original) != text:
                                    text_map[original] = text
                                    count += 1
    if count:
        save_json_safely(cache_file, data, indent=2)
    return count


def sync_memory_cache(
    cache: Any, target_lang_codes: List[str], changes: Dict[str, str], *,
    engine: str, source: str = "auto", target: str = "",
) -> None:
    """The same for a manager's loaded cache; originals it lacks are added under *engine*."""
    wanted = {code.lower() for code in target_lang_codes if code}
    updated = set()
    bucket = None
    for key, value in list(cache.items()):
        if not (isinstance(key, tuple) and len(key) == 4) or key[2].lower() not in wanted:
            continue
        if bucket is None:
            bucket = (*key[:3], getattr(value, "engine", None))
        if key[3] in changes and isinstance(value, TranslationResult):
            value.translated_text = changes[key[3]]
            value.success = True
            updated.add(key[3])
    name, source_lang, target_lang, engine_obj = bucket or (engine_enum(engine).value, source, target, None)
    if not isinstance(engine_obj, TranslationEngine):
        engine_obj = engine_enum(name)
    for original, text in changes.items():
        if original not in updated:
            cache[(name, source_lang, target_lang, original)] = TranslationResult(
                original, text, source_lang, target_lang, engine_obj, True, confidence=1.0)
