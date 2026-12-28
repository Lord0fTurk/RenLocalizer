"""Extensible external localization surface discovery and language filtering."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
import re
from typing import Any

from .hendrix_csv_parser import HENDRIX_CSV_FILENAME
from .remtairy_loc_parser import (
    remtairy_target_filenames,
    resolve_remtairy_language,
)
from .ts_adv_scenario_parser import TS_SCENARIO_EXTENSION

STANDARD_LOCALE_DIR_NAMES: tuple[str, ...] = (
    "locales",
    "languages",
    "lang",
    "i18n",
    "translations",
)
DIAGNOSTIC_EXTERNAL_DIR_NAMES: tuple[str, ...] = (
    "loc",
    "story",
    "text",
    "texts",
    "dialogue",
    "dialogues",
)

HENDRIX_PLUGIN_NAME = "hendrix_localization"
TS_DECODE_PLUGIN_NAME = "ts_decode"
REMTAIRY_PLUGIN_NAME = "remtairytextmanager"
LOCALE_PLUGIN_NAMES: tuple[str, ...] = (
    "dktools_localization",
    "iavra_localization",
    "srd_translationengine",
)
_PLUGIN_FOLDER_PARAM_KEYS: tuple[str, ...] = (
    "locale folder",
    "locales folder",
    "languages folder",
    "folder",
    "directory",
    "path",
    "location",
)
_PLUGIN_DEFAULT_LANG_KEYS: tuple[str, ...] = (
    "standard language",
    "default language",
    "source language",
    "primary language",
)

_LANG_CODE_MAP: dict[str, str] = {
    "en": "en",
    "eng": "en",
    "english": "en",
    "en-us": "en",
    "en-gb": "en",
    "ja": "ja",
    "jp": "ja",
    "jpn": "ja",
    "japanese": "ja",
    "ja-jp": "ja",
    "ko": "ko",
    "kr": "ko",
    "kor": "ko",
    "korean": "ko",
    "ko-kr": "ko",
    "ru": "ru",
    "rus": "ru",
    "russian": "ru",
    "ru-ru": "ru",
    "es": "es",
    "sp": "es",
    "spa": "es",
    "spanish": "es",
    "es-es": "es",
    "es-419": "es",
    "zh-cn": "zh-cn",
    "zh-hans": "zh-cn",
    "sch": "zh-cn",
    "chs": "zh-cn",
    "sc": "zh-cn",
    "zh-tw": "zh-tw",
    "zh-hant": "zh-tw",
    "tch": "zh-tw",
    "cht": "zh-tw",
    "tc": "zh-tw",
    "zh": "zh",
    "cn": "zh",
    "chinese": "zh",
    "de": "de",
    "de-de": "de",
    "german": "de",
    "fr": "fr",
    "fr-fr": "fr",
    "french": "fr",
    "pt": "pt",
    "pt-pt": "pt",
    "pt-br": "pt-br",
    "portuguese": "pt",
    "tr": "tr",
    "tr-tr": "tr",
    "turkish": "tr",
    "it": "it",
    "it-it": "it",
    "italian": "it",
    "vi": "vi",
    "th": "th",
    "pl": "pl",
    "uk": "uk",
    "id": "id",
    "ar": "ar",
}


@dataclass(slots=True)
class SurfaceDiscoveryResult:
    """Aggregated external localization files, counts, settings, and diagnostic logs."""

    files: list[str] = field(default_factory=list)
    surface_counts: dict[str, int] = field(default_factory=dict)
    settings_updates: dict[str, Any] = field(default_factory=dict)
    logs: list[tuple[str, str]] = field(default_factory=list)


def canonicalize_lang_code(code: str) -> str | None:
    """Normalize a language tag or folder/key name, returning None for non-languages."""
    if not isinstance(code, str):
        return None
    norm = code.strip().lower().replace("_", "-")
    if not norm:
        return None
    return _LANG_CODE_MAP.get(norm)


def is_external_locale_file(file_path: str, extra_dir_names: tuple[str, ...] | list[str] | None = None) -> bool:
    """Return True when a `.json` file lives under a known external locale directory."""
    if not isinstance(file_path, str) or not file_path.lower().endswith(".json"):
        return False
    normalized = file_path.replace("\\", "/").lower()
    dir_names = list(STANDARD_LOCALE_DIR_NAMES)
    if extra_dir_names:
        dir_names.extend(d.strip("/\\ ").lower() for d in extra_dir_names if isinstance(d, str) and d.strip())
    return any(f"/{dir_name}/" in normalized for dir_name in dir_names if dir_name)


def looks_like_json_document(file_path: str) -> bool:
    """Return True when a `.json` file begins with `{` or `[` (after optional BOM)."""
    try:
        with open(file_path, "rb") as handle:
            while True:
                chunk = handle.read(256)
                if not chunk:
                    return False
                if chunk.startswith(b"\xef\xbb\xbf"):
                    chunk = chunk[3:]
                stripped = chunk.lstrip(b" \t\r\n\x00")
                if not stripped:
                    continue
                return stripped.startswith((b"{", b"["))
    except OSError:
        return False


def infer_lang_from_locale_relpath(rel_path: str) -> str | None:
    """Infer a canonical language code from a locale-relative path or filename."""
    parts = [part for part in rel_path.replace("\\", "/").split("/") if part]
    if not parts:
        return None

    if len(parts) > 1:
        dir_lang = canonicalize_lang_code(parts[0])
        if dir_lang:
            return dir_lang

    stem = os.path.splitext(parts[-1])[0]
    direct = canonicalize_lang_code(stem)
    if direct:
        return direct

    tokens = [tok for tok in re.split(r"[_.\-]+", stem) if tok]
    if len(tokens) >= 2:
        compound = canonicalize_lang_code(f"{tokens[-2]}-{tokens[-1]}")
        if compound:
            return compound
    if len(tokens) >= 1:
        return canonicalize_lang_code(tokens[-1])
    return None


def _match_desired_bucket(desired: str | None, buckets: set[str]) -> str | None:
    if not desired:
        return None
    if desired in buckets:
        return desired
    if desired == "zh":
        for candidate in ("zh-cn", "zh-tw"):
            if candidate in buckets:
                return candidate
    if desired in ("zh-cn", "zh-tw") and "zh" in buckets:
        return "zh"
    return None


def filter_locale_files_for_source_lang(
    base_dir: str,
    json_files: list[str],
    source_lang: str,
    default_lang: str | None = None,
) -> list[str]:
    """Filter multi-language locale files down to the single active source language."""
    if len(json_files) <= 1:
        return list(json_files)

    tagged: list[tuple[str, str | None]] = [
        (fp, infer_lang_from_locale_relpath(os.path.relpath(fp, base_dir)))
        for fp in json_files
    ]
    buckets = {lang for _fp, lang in tagged if lang is not None}
    if len(buckets) < 2:
        return list(json_files)

    norm_src = (source_lang or "").strip().lower()
    desired = (
        canonicalize_lang_code(norm_src)
        if norm_src and norm_src != "auto"
        else canonicalize_lang_code(default_lang or "")
    )
    matched_bucket = _match_desired_bucket(desired, buckets)
    if not matched_bucket:
        return list(json_files)

    return [fp for fp, lang in tagged if lang is None or lang == matched_bucket]


_PLUGINS_ASSIGNMENT_RE = re.compile(
    r"(?:var|let|const)?\s*\$plugins\s*=\s*(\[.*\])",
    re.DOTALL,
)


def _extract_plugins_json_array(payload: str) -> list[dict[str, Any]] | None:
    """Parse the `$plugins = [...]` array safely, ignoring header comments with brackets."""
    match = _PLUGINS_ASSIGNMENT_RE.search(payload)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    start = payload.find("[")
    end = payload.rfind("]")
    if start < 0 or end <= start:
        return None
    try:
        parsed = json.loads(payload[start : end + 1])
        return parsed if isinstance(parsed, list) else None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def load_active_plugins(plugin_js_path: str | None) -> dict[str, dict[str, Any]]:
    """Parse `js/plugins.js` and return `{lower_name: entry}` for enabled plugins."""
    if not plugin_js_path or not os.path.isfile(plugin_js_path):
        return {}
    try:
        with open(plugin_js_path, "r", encoding="utf-8-sig") as handle:
            payload = handle.read()
    except OSError:
        return {}

    plugins = _extract_plugins_json_array(payload)
    if not plugins:
        return {}

    active: dict[str, dict[str, Any]] = {}
    for entry in plugins:
        if not isinstance(entry, dict) or entry.get("status") is not True:
            continue
        name = entry.get("name")
        if isinstance(name, str) and name.strip():
            active[name.strip().lower()] = entry
    return active


def _find_child_ci(parent: str, target_name: str, *, must_be_dir: bool) -> str | None:
    if not parent or not os.path.isdir(parent):
        return None
    target_lower = target_name.lower()
    try:
        with os.scandir(parent) as entries:
            for entry in entries:
                if entry.name.lower() != target_lower:
                    continue
                if must_be_dir and entry.is_dir():
                    return entry.path
                if not must_be_dir and entry.is_file():
                    return entry.path
    except OSError:
        return None
    return None


def _resolve_relative_dir(roots: tuple[str, ...], rel_dir: str) -> str | None:
    cleaned = rel_dir.strip().strip("/\\")
    if not cleaned or ".." in cleaned.split("/") or ".." in cleaned.split("\\"):
        return None
    segments = [seg for seg in re.split(r"[/\\]+", cleaned) if seg]
    if not segments or (len(segments) == 1 and segments[0].lower() == "data"):
        return None

    for root in roots:
        current = root
        for seg in segments:
            found = _find_child_ci(current, seg, must_be_dir=True)
            if not found:
                current = ""
                break
            current = found
        if current and os.path.isdir(current):
            return current
    return None


def _walk_locale_json_files(locale_dir: str) -> list[str]:
    found: list[str] = []
    for walk_root, dirs, filenames in os.walk(locale_dir):
        dirs[:] = sorted(d for d in dirs if d != ".rpgm_backup" and not d.startswith("."))
        for fname in sorted(filenames):
            if not fname.lower().endswith(".json"):
                continue
            full_path = os.path.join(walk_root, fname)
            if looks_like_json_document(full_path):
                found.append(full_path)
    return found


def _collect_hendrix_surface(
    roots: tuple[str, ...],
    active_plugins: dict[str, dict[str, Any]],
    result: SurfaceDiscoveryResult,
) -> None:
    if HENDRIX_PLUGIN_NAME not in active_plugins:
        return
    for root in roots:
        csv_path = _find_child_ci(root, HENDRIX_CSV_FILENAME, must_be_dir=False)
        if csv_path and os.path.isfile(csv_path):
            result.files.append(csv_path)
            result.surface_counts["hendrix_csv"] = result.surface_counts.get("hendrix_csv", 0) + 1
            result.logs.append(("info", f"Detected Hendrix Localization CSV surface: {os.path.basename(csv_path)}"))
            return


def _collect_ts_adv_surface(
    roots: tuple[str, ...],
    active_plugins: dict[str, dict[str, Any]],
    result: SurfaceDiscoveryResult,
    claimed_dirs: set[str],
) -> None:
    ts_plugin = active_plugins.get(TS_DECODE_PLUGIN_NAME)
    if ts_plugin is None:
        return
    params = ts_plugin.get("parameters")
    decode_key = 255
    if isinstance(params, dict):
        try:
            decode_key = int(params.get("Key", 255))
        except (TypeError, ValueError):
            decode_key = 255
    result.settings_updates["ts_decode_key"] = decode_key

    search_roots = (roots[1], roots[0]) if len(roots) > 1 else roots
    for root in search_roots:
        scenario_dir = _find_child_ci(root, "scenario", must_be_dir=True)
        if not scenario_dir:
            continue
        claimed_dirs.add(os.path.normcase(os.path.abspath(scenario_dir)))
        matched = 0
        try:
            with os.scandir(scenario_dir) as entries:
                for entry in entries:
                    if entry.is_file() and entry.name.lower().endswith(TS_SCENARIO_EXTENSION):
                        result.files.append(entry.path)
                        matched += 1
        except OSError:
            continue
        if matched:
            result.surface_counts["ts_adv_scenarios"] = matched
            result.logs.append(("info", f"Detected TS_ADV scenario surface: {os.path.basename(scenario_dir)}"))
        return


def _collect_remtairy_surface(
    roots: tuple[str, ...],
    active_plugins: dict[str, dict[str, Any]],
    source_lang: str,
    result: SurfaceDiscoveryResult,
    claimed_dirs: set[str],
) -> None:
    plugin = active_plugins.get(REMTAIRY_PLUGIN_NAME)
    if plugin is None:
        return
    params = plugin.get("parameters") if isinstance(plugin.get("parameters"), dict) else {}
    lang_code = resolve_remtairy_language(source_lang, params.get("RemLanguage"))
    result.settings_updates["remtairy_language"] = lang_code

    loc_dir = None
    for root in roots:
        loc_dir = _find_child_ci(root, "loc", must_be_dir=True)
        if loc_dir:
            break
    if not loc_dir:
        return

    claimed_dirs.add(os.path.normcase(os.path.abspath(loc_dir)))
    added = 0
    for target_name in remtairy_target_filenames(lang_code):
        candidate = _find_child_ci(loc_dir, target_name, must_be_dir=False)
        if candidate and looks_like_json_document(candidate):
            result.files.append(candidate)
            added += 1
    if added:
        result.surface_counts["remtairy_loc"] = added
        result.logs.append(
            ("info", f"Detected RemtairyTextManager loc surface ({lang_code}): {added} file(s)")
        )


def _extract_plugin_locale_hints(active_plugins: dict[str, dict[str, Any]]) -> tuple[list[str], str | None]:
    custom_dirs: list[str] = []
    default_lang: str | None = None
    matched_entries: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for pname in LOCALE_PLUGIN_NAMES:
        entry = active_plugins.get(pname)
        if entry:
            matched_entries.append(entry)
            seen_names.add(pname)
    for pname, entry in active_plugins.items():
        if pname not in seen_names and pname.startswith("iavra_localization"):
            matched_entries.append(entry)
            seen_names.add(pname)

    for entry in matched_entries:
        params = entry.get("parameters")
        if not isinstance(params, dict):
            continue
        for k, v in params.items():
            if not isinstance(v, str) or not v.strip():
                continue
            k_lower = str(k).strip().lower()
            if k_lower in _PLUGIN_FOLDER_PARAM_KEYS:
                custom_dirs.append(v.strip())
            elif k_lower in _PLUGIN_DEFAULT_LANG_KEYS and default_lang is None:
                default_lang = canonicalize_lang_code(v)
    return custom_dirs, default_lang


def _collect_locale_folder_surface(
    roots: tuple[str, ...],
    active_plugins: dict[str, dict[str, Any]],
    source_lang: str,
    result: SurfaceDiscoveryResult,
    claimed_dirs: set[str],
) -> None:
    custom_dirs, default_lang = _extract_plugin_locale_hints(active_plugins)
    candidate_paths: list[str] = []
    seen_dirs: set[str] = set()
    custom_dir_names: list[str] = []

    for custom_rel in custom_dirs:
        found = _resolve_relative_dir(roots, custom_rel)
        if found:
            norm = os.path.normcase(os.path.abspath(found))
            if norm not in seen_dirs:
                seen_dirs.add(norm)
                candidate_paths.append(found)
                custom_dir_names.append(os.path.basename(found).lower())

    if custom_dir_names:
        result.settings_updates["external_locale_dirs"] = custom_dir_names

    for dir_name in STANDARD_LOCALE_DIR_NAMES:
        for root in roots:
            found = _find_child_ci(root, dir_name, must_be_dir=True)
            if found:
                norm = os.path.normcase(os.path.abspath(found))
                if norm not in seen_dirs:
                    seen_dirs.add(norm)
                    candidate_paths.append(found)
                break

    total_added = 0
    for locale_dir in candidate_paths:
        claimed_dirs.add(os.path.normcase(os.path.abspath(locale_dir)))
        raw_jsons = _walk_locale_json_files(locale_dir)
        filtered = filter_locale_files_for_source_lang(
            locale_dir, raw_jsons, source_lang, default_lang=default_lang
        )
        for fp in filtered:
            result.files.append(fp)
            total_added += 1
            rel_name = os.path.relpath(fp, locale_dir)
            result.logs.append(("info", f"Found locale file: {rel_name}"))

    if total_added:
        result.surface_counts["external_locales"] = total_added


def _emit_unrecognized_external_folder_notices(
    project_root: str,
    claimed_dirs: set[str],
    result: SurfaceDiscoveryResult,
) -> None:
    for dir_name in DIAGNOSTIC_EXTERNAL_DIR_NAMES:
        cand_dir = _find_child_ci(project_root, dir_name, must_be_dir=True)
        if not cand_dir:
            continue
        norm = os.path.normcase(os.path.abspath(cand_dir))
        if norm in claimed_dirs:
            continue
        if _walk_locale_json_files(cand_dir):
            result.logs.append(
                (
                    "info",
                    f"Skipped unrecognized external JSON folder '{os.path.basename(cand_dir)}' automatically for safety.",
                )
            )


def discover_external_localization_surfaces(
    project_root: str,
    plugin_js_path: str | None,
    settings: dict[str, Any] | None = None,
) -> SurfaceDiscoveryResult:
    """Discover enabled external localization files safely without scanning arbitrary folders."""
    cfg = settings or {}
    source_lang = str(cfg.get("source_lang", "auto") or "auto")
    active_plugins = load_active_plugins(plugin_js_path)
    roots = (project_root, os.path.dirname(project_root))
    result = SurfaceDiscoveryResult()
    claimed_dirs: set[str] = set()

    _collect_hendrix_surface(roots, active_plugins, result)
    _collect_ts_adv_surface(roots, active_plugins, result, claimed_dirs)
    _collect_remtairy_surface(roots, active_plugins, source_lang, result, claimed_dirs)
    _collect_locale_folder_surface(roots, active_plugins, source_lang, result, claimed_dirs)
    _emit_unrecognized_external_folder_notices(project_root, claimed_dirs, result)
    if any(
        result.surface_counts.get(key, 0) > 0
        for key in ("external_locales", "remtairy_loc", "hendrix_csv")
    ):
        result.settings_updates["preserve_system_locale"] = True
    return result
