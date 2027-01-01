"""Manage non-destructive MV/MZ runtime overlay patches on disk."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
import re
import shutil
import tempfile
from typing import Any

from src.games.rpgmaker.validation import Validator
from src.games.rpgmaker.backup import BackupManager
from src.games.rpgmaker.file_ops import safe_write

from .patch_manifest import (
    FONTS_DIR_NAME,
    OVERLAY_DIR_NAME,
    PATCH_DIR_NAME,
    PATCH_PLUGIN_NAME,
    PLUGIN_PARAMS_FILENAME,
    UI_STRINGS_FILENAME,
    OverlayFileEntry,
    PatchManifest,
    compute_file_sha256,
    load_manifest,
    manifest_path,
    save_manifest,
)
from .runtime_plugin import build_runtime_plugin_source

_PLUGINS_ASSIGN_RE = re.compile(r"((?:var|let|const)\s+\$plugins\s*=\s*)(\[.*\])", re.DOTALL)
_PLUGIN_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)


@dataclass(slots=True)
class PatchStatus:
    """Snapshot describing whether a runtime patch is installed and up to date."""

    installed: bool
    web_root: str
    target_lang: str = ""
    file_count: int = 0
    stale_files: list[str] = field(default_factory=list)
    has_plugin_params: bool = False
    has_font_override: bool = False


def _find_child_ci(parent: str, child_name: str, *, must_be_dir: bool) -> str | None:
    if not parent or not os.path.isdir(parent):
        return None
    target_lower = child_name.lower()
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


def _is_web_root(directory: str) -> bool:
    if not directory or not os.path.isdir(directory):
        return False
    data_dir = _find_child_ci(directory, "data", must_be_dir=True)
    js_dir = _find_child_ci(directory, "js", must_be_dir=True)
    if not data_dir or not js_dir:
        return False
    plugins_js = _find_child_ci(js_dir, "plugins.js", must_be_dir=False)
    return plugins_js is not None


def resolve_mv_mz_web_root(project_path: str | None) -> str | None:
    """Resolve the MV (`www/`) or MZ root containing both `data/` and `js/plugins.js`."""
    if not project_path:
        return None
    current = os.path.abspath(project_path)
    if os.path.isfile(current):
        current = os.path.dirname(current)
    if not os.path.isdir(current):
        return None

    candidates: list[str] = []
    www_dir = _find_child_ci(current, "www", must_be_dir=True)
    if www_dir:
        candidates.append(www_dir)
    candidates.append(current)
    if os.path.basename(current).lower() == "data":
        candidates.append(os.path.dirname(current))

    for candidate in candidates:
        if _is_web_root(candidate):
            return candidate
    return None


class PatchManager:
    """Reads, writes, registers, verifies, and removes an MV/MZ runtime overlay patch."""

    def __init__(self, web_root: str) -> None:
        self.web_root = os.path.abspath(web_root)
        self.patch_dir = os.path.join(self.web_root, PATCH_DIR_NAME)
        self.overlay_dir = os.path.join(self.patch_dir, OVERLAY_DIR_NAME)
        self.fonts_dir = os.path.join(self.patch_dir, FONTS_DIR_NAME)
        self.js_dir = _find_child_ci(self.web_root, "js", must_be_dir=True) or os.path.join(self.web_root, "js")
        self.plugins_dir = _find_child_ci(self.js_dir, "plugins", must_be_dir=True) or os.path.join(self.js_dir, "plugins")
        self.plugin_js_path = _find_child_ci(self.js_dir, "plugins.js", must_be_dir=False) or os.path.join(self.js_dir, "plugins.js")
        self.runtime_plugin_path = os.path.join(self.plugins_dir, f"{PATCH_PLUGIN_NAME}.js")

    def is_installed(self) -> bool:
        """Return True when both manifest and `RPGMLocalizer_Patch.js` exist."""
        return os.path.isfile(manifest_path(self.web_root)) and os.path.isfile(self.runtime_plugin_path)

    def to_rel_url(self, file_path: str) -> str | None:
        """Convert *file_path* inside `web_root` into a POSIX relative URL."""
        if not file_path:
            return None
        abs_file = os.path.abspath(file_path)
        try:
            common = os.path.commonpath([os.path.normcase(self.web_root), os.path.normcase(abs_file)])
        except ValueError:
            return None
        if common != os.path.normcase(self.web_root):
            return None
        rel = os.path.relpath(abs_file, self.web_root).replace("\\", "/")
        if not rel or rel == "." or rel.startswith("..") or rel.lower().startswith(f"{PATCH_DIR_NAME}/"):
            return None
        return rel

    @contextmanager
    def stage_overlay(self, original: str, overlay: str) -> Iterator[str]:
        """Stage an overlay at its original relative path for path-sensitive parsers."""
        relative_path = self.to_rel_url(original) or os.path.basename(original)
        with tempfile.TemporaryDirectory(prefix="rpgm_overlay_") as staging:
            staged_path = os.path.join(staging, relative_path)
            os.makedirs(os.path.dirname(staged_path), exist_ok=True)
            shutil.copy2(overlay, staged_path)
            yield staged_path

    def write_overlay_file(
        self, orig_file_path: str, payload_bytes: bytes, *, before_replace: Callable[[], None] | None = None
    ) -> OverlayFileEntry:
        """Write translated bytes into `rpgmlocalizer_patch/overlay/<rel>` and return metadata."""
        rel_url = self.to_rel_url(orig_file_path)
        if not rel_url:
            raise ValueError(f"File sits outside MV/MZ web_root ({self.web_root}): {orig_file_path}")

        overlay_rel = f"{PATCH_DIR_NAME}/{OVERLAY_DIR_NAME}/{rel_url}"
        dest_path = os.path.join(self.overlay_dir, rel_url.replace("/", os.sep))
        entry = OverlayFileEntry(
            overlay_rel=overlay_rel,
            source_sha256=compute_file_sha256(orig_file_path) if os.path.isfile(orig_file_path) else "",
            source_size=os.path.getsize(orig_file_path) if os.path.isfile(orig_file_path) else 0,
        )
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with safe_write(dest_path, mode="wb", before_replace=before_replace) as handle:
            handle.write(payload_bytes)
        return entry

    def get_overlay_path(self, orig_file_path: str) -> str | None:
        """Return disk path of the patched overlay copy for *orig_file_path*, if any."""
        rel_url = self.to_rel_url(orig_file_path)
        if not rel_url:
            return None
        candidate = os.path.join(self.overlay_dir, rel_url.replace("/", os.sep))
        if os.path.isfile(candidate):
            return candidate
        manifest = load_manifest(self.web_root)
        if not manifest:
            return None
        rel_lower = rel_url.lower()
        for key, entry in manifest.overlay.items():
            if key.replace("\\", "/").lower() == rel_lower:
                mapped = os.path.join(self.web_root, entry.overlay_rel.replace("/", os.sep))
                if os.path.isfile(mapped):
                    return mapped
        return None

    @contextmanager
    def stage_plugin_config(self) -> Iterator[str]:
        """Stage the original plugin list with existing runtime parameter overrides applied."""
        prefix, plugins, suffix = self._read_plugins_js()
        overrides = self._read_json_dict(os.path.join(self.patch_dir, PLUGIN_PARAMS_FILENAME))
        for plugin in plugins:
            if isinstance(plugin, dict) and isinstance(plugin.get("name"), str):
                translated = overrides.get(plugin["name"])
                if isinstance(translated, dict) and isinstance(plugin.get("parameters"), dict):
                    plugin["parameters"] = {**plugin["parameters"], **translated}
        with tempfile.TemporaryDirectory(prefix="rpgm_plugin_config_") as staging:
            path = os.path.join(staging, "plugins.js")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self._render_plugins_js(prefix, plugins, suffix))
            yield path

    def write_plugin_params(
        self,
        translated_plugins: list[dict[str, Any]],
        original_plugins: list[dict[str, Any]] | None = None,
        *,
        replace: bool = False,
    ) -> str | None:
        """Persist translated plugin parameter maps separately from `js/plugins.js`.

        With *replace* the previous file is ignored (used when the target language changes).
        """
        orig_by_name: dict[str, Any] = {}
        if isinstance(original_plugins, list):
            for entry in original_plugins:
                if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                    orig_by_name[entry["name"]] = entry.get("parameters")

        overrides: dict[str, Any] = {}
        for entry in translated_plugins:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name or name == PATCH_PLUGIN_NAME:
                continue
            params = entry.get("parameters")
            if orig_by_name and params == orig_by_name.get(name):
                continue
            overrides[name] = params

        dest = os.path.join(self.patch_dir, PLUGIN_PARAMS_FILENAME)
        if not overrides:
            if replace:
                return None
            return f"{PATCH_DIR_NAME}/{PLUGIN_PARAMS_FILENAME}" if os.path.isfile(dest) else None

        existing = {} if replace else self._read_json_dict(dest)
        existing.update(overrides)
        os.makedirs(self.patch_dir, exist_ok=True)
        with safe_write(dest, mode="w", encoding="utf-8") as handle:
            json.dump(existing, handle, ensure_ascii=False, indent=2)
        return f"{PATCH_DIR_NAME}/{PLUGIN_PARAMS_FILENAME}"

    def write_ui_strings(self, ui_strings: dict[str, str], *, replace: bool = False) -> str | None:
        """Merge runtime UI string replacements into `ui_strings.json` (or replace them)."""
        cleaned = {
            orig: trans
            for orig, trans in ui_strings.items()
            if isinstance(orig, str) and isinstance(trans, str) and orig and trans and orig != trans
        }
        dest = os.path.join(self.patch_dir, UI_STRINGS_FILENAME)
        if not cleaned:
            if replace:
                return None
            return f"{PATCH_DIR_NAME}/{UI_STRINGS_FILENAME}" if os.path.isfile(dest) else None

        existing = {} if replace else self._read_json_dict(dest)
        existing.update(cleaned)
        os.makedirs(self.patch_dir, exist_ok=True)
        with safe_write(dest, mode="w", encoding="utf-8") as handle:
            json.dump(existing, handle, ensure_ascii=False, indent=2)
        return f"{PATCH_DIR_NAME}/{UI_STRINGS_FILENAME}"

    def read_ui_strings(self) -> dict[str, str]:
        """Return persisted runtime UI string replacements from `ui_strings.json`."""
        raw = self._read_json_dict(os.path.join(self.patch_dir, UI_STRINGS_FILENAME))
        return {
            k: v
            for k, v in raw.items()
            if isinstance(k, str) and isinstance(v, str) and k and v
        }

    def install_font(self, font_source_path: str) -> str | None:
        """Bundle a font file inside `rpgmlocalizer_patch/fonts/` without altering CSS."""
        if not font_source_path or not os.path.isfile(font_source_path):
            return None
        os.makedirs(self.fonts_dir, exist_ok=True)
        basename = os.path.basename(font_source_path)
        dest_path = os.path.join(self.fonts_dir, basename)
        shutil.copy2(font_source_path, dest_path)
        return f"{PATCH_DIR_NAME}/{FONTS_DIR_NAME}/{basename}"

    def register_runtime_plugin(self, backup_manager: BackupManager | None = None) -> None:
        """Write `RPGMLocalizer_Patch.js` and prepend its entry at index 0 in `plugins.js`."""
        plugin_source = build_runtime_plugin_source()
        js_check = Validator.validate_js_syntax(plugin_source)
        if not js_check.is_valid:
            raise ValueError(f"Generated runtime plugin failed JS validation: {', '.join(js_check.errors)}")

        os.makedirs(self.plugins_dir, exist_ok=True)
        with safe_write(self.runtime_plugin_path, mode="w", encoding="utf-8") as handle:
            handle.write(plugin_source)

        if not os.path.isfile(self.plugin_js_path):
            raise FileNotFoundError(f"plugins.js not found at {self.plugin_js_path}")

        prefix, plugins, suffix = self._read_plugins_js()
        already_registered = any(
            isinstance(item, dict) and item.get("name") == PATCH_PLUGIN_NAME
            for item in plugins
        )
        filtered = [
            item for item in plugins
            if not (isinstance(item, dict) and item.get("name") == PATCH_PLUGIN_NAME)
        ]
        patch_entry = {
            "name": PATCH_PLUGIN_NAME,
            "status": True,
            "description": "RPGMLocalizer non-destructive runtime localization patch",
            "parameters": {},
        }
        updated_plugins = [patch_entry, *filtered]

        # Skip redundant update if index 0 already holds identical active entry
        if already_registered and plugins and plugins[0] == patch_entry and len(updated_plugins) == len(plugins):
            return

        new_content = self._render_plugins_js(prefix, updated_plugins, suffix)
        val_res = Validator.validate_js_syntax(new_content)
        if not val_res.is_valid:
            raise ValueError(f"plugins.js failed JS validation after registration: {', '.join(val_res.errors)}")

        if backup_manager is not None and not already_registered:
            backup_manager.create_backup(self.plugin_js_path)

        with safe_write(self.plugin_js_path, mode="w", encoding="utf-8") as handle:
            handle.write(new_content)

    def finalize_manifest(
        self,
        overlay_entries: dict[str, OverlayFileEntry],
        *,
        engine: str,
        target_lang: str,
        plugin_params_file: str | None = None,
        ui_strings_file: str | None = None,
        font_file: str | None = None,
        font_family: str | None = None,
        merge_existing: bool = True,
        replace_content: bool = False,
    ) -> PatchManifest:
        """Save or merge `rpgmlocalizer_patch/manifest.json` atomically.

        *replace_content* starts a fresh language generation: overlay entries, plugin
        parameters and UI strings of the previous manifest are dropped (the bundled font is
        kept), so output from another target language is never mixed in.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        existing = load_manifest(self.web_root) if merge_existing else None

        merged_overlay: dict[str, OverlayFileEntry] = (
            dict(existing.overlay) if existing and not replace_content else {}
        )
        merged_overlay.update(overlay_entries)
        carry_content = existing if not replace_content else None

        manifest = PatchManifest(
            engine=engine or (existing.engine if existing else "mv"),
            target_lang=target_lang or (existing.target_lang if existing else "tr"),
            created_at=(existing.created_at if existing and existing.created_at else now_iso),
            updated_at=now_iso,
            overlay=merged_overlay,
            plugin_params_file=plugin_params_file or (carry_content.plugin_params_file if carry_content else None),
            ui_strings_file=ui_strings_file or (carry_content.ui_strings_file if carry_content else None),
            font_file=font_file or (existing.font_file if existing else None),
            font_family=font_family or (existing.font_family if existing else None),
            debug_dump_missing=existing.debug_dump_missing if existing else False,
        )
        save_manifest(self.web_root, manifest)
        return manifest

    def drop_overlays(self, files: Iterable[str]) -> list[str]:
        """Take the patched copies of these game files out of the patch: the game reads its own again."""
        manifest = load_manifest(self.web_root)
        if manifest is None:
            return []
        gone = {rel.lower() for rel in map(self.to_rel_url, files) if rel}
        kept = {key: entry for key, entry in manifest.overlay.items() if key.replace("\\", "/").lower() not in gone}
        if len(kept) == len(manifest.overlay):
            return []
        manifest.overlay = kept
        save_manifest(self.web_root, manifest)
        return self.prune_unreferenced()

    def prune_unreferenced(self) -> list[str]:
        """Delete overlay, UI-string and plugin-parameter files the manifest no longer references."""
        manifest = load_manifest(self.web_root)
        if manifest is None:
            return []
        removed: list[str] = []
        keep = {
            os.path.normcase(os.path.abspath(os.path.join(self.web_root, entry.overlay_rel.replace("/", os.sep))))
            for entry in manifest.overlay.values()
        }
        if os.path.isdir(self.overlay_dir):
            for root, _dirs, files in os.walk(self.overlay_dir):
                for name in files:
                    path = os.path.join(root, name)
                    if os.path.normcase(os.path.abspath(path)) not in keep:
                        os.remove(path)
                        removed.append(path)
        for filename, referenced in (
            (UI_STRINGS_FILENAME, manifest.ui_strings_file),
            (PLUGIN_PARAMS_FILENAME, manifest.plugin_params_file),
        ):
            path = os.path.join(self.patch_dir, filename)
            if not referenced and os.path.isfile(path):
                os.remove(path)
                removed.append(path)
        return removed

    def plugins_js_without_patch(self) -> str | None:
        """The text of `plugins.js` without our entry, or None when there is nothing to take out."""
        if not os.path.isfile(self.plugin_js_path):
            return None
        prefix, plugins, suffix = self._read_plugins_js()
        filtered = [
            item for item in plugins
            if not (isinstance(item, dict) and item.get("name") == PATCH_PLUGIN_NAME)
        ]
        if len(filtered) == len(plugins):
            return None
        rewritten = self._render_plugins_js(prefix, filtered, suffix)
        val_res = Validator.validate_js_syntax(rewritten)
        if not val_res.is_valid:
            raise ValueError(f"plugins.js failed JS validation on uninstall: {', '.join(val_res.errors)}")
        return rewritten

    def uninstall_patch(self) -> bool:
        """Remove `RPGMLocalizer_Patch` from `plugins.js` and delete patch files on disk."""
        removed_anything = False

        rewritten = self.plugins_js_without_patch()
        if rewritten is not None:
            with safe_write(self.plugin_js_path, mode="w", encoding="utf-8") as handle:
                handle.write(rewritten)
            removed_anything = True

        if os.path.isfile(self.runtime_plugin_path):
            os.remove(self.runtime_plugin_path)
            removed_anything = True

        if os.path.isdir(self.patch_dir):
            shutil.rmtree(self.patch_dir)
            removed_anything = True

        return removed_anything

    def get_status(self, *, verify_hashes: bool = True) -> PatchStatus:
        """Inspect installation state and verify whether any source files changed on disk.

        ``verify_hashes=False`` compares existence and size only (cheap enough for the UI
        thread); the default also re-hashes every source file, which reads all game data.
        """
        manifest = load_manifest(self.web_root)
        installed = manifest is not None and os.path.isfile(self.runtime_plugin_path)
        if not manifest:
            return PatchStatus(installed=False, web_root=self.web_root)

        stale: list[str] = []
        for rel_url, entry in manifest.overlay.items():
            src_path = os.path.join(self.web_root, rel_url.replace("/", os.sep))
            if not os.path.isfile(src_path):
                stale.append(rel_url)
                continue
            if entry.source_size and os.path.getsize(src_path) != entry.source_size:
                stale.append(rel_url)
                continue
            if verify_hashes and entry.source_sha256 and compute_file_sha256(src_path) != entry.source_sha256:
                stale.append(rel_url)

        return PatchStatus(
            installed=installed,
            web_root=self.web_root,
            target_lang=manifest.target_lang,
            file_count=len(manifest.overlay),
            stale_files=stale,
            has_plugin_params=bool(manifest.plugin_params_file),
            has_font_override=bool(manifest.font_file),
        )

    def read_runtime_diagnostics(self) -> tuple[bool, list[str]]:
        """Read observations for the installed patch generation."""
        manifest = load_manifest(self.web_root)
        if manifest is None:
            return False, []
        runtime_path = os.path.join(self.patch_dir, "runtime_status.json")
        runtime = self._read_json_dict(runtime_path)
        if runtime.get("active") is not True or runtime.get("target_lang") != manifest.target_lang:
            return False, []
        generation = runtime.get("manifest_updated_at")
        if generation:
            if generation != manifest.updated_at:
                return False, []
        else:
            try:
                if os.stat(runtime_path).st_mtime_ns < os.stat(manifest_path(self.web_root)).st_mtime_ns:
                    return False, []
            except OSError:
                return False, []
        urls = runtime.get("unmatched_locale_urls", [])
        return True, [url for url in urls[:64] if isinstance(url, str)] if isinstance(urls, list) else []

    def _read_plugins_js(self) -> tuple[str, list[dict[str, Any]], str]:
        with open(self.plugin_js_path, "r", encoding="utf-8-sig") as handle:
            content = handle.read()
        assign_match = _PLUGINS_ASSIGN_RE.search(content)
        if assign_match:
            arr_start = assign_match.start(2)
            arr_end = assign_match.end(2)
            array_text = assign_match.group(2)
        else:
            match = _PLUGIN_ARRAY_RE.search(content)
            if not match:
                raise ValueError(f"Unsupported plugins.js format in {self.plugin_js_path}")
            arr_start = match.start()
            arr_end = match.end()
            array_text = match.group(0)
        prefix = content[:arr_start]
        suffix = content[arr_end:]
        plugins = json.loads(array_text)
        if not isinstance(plugins, list):
            raise ValueError(f"Expected JSON array in {self.plugin_js_path}")
        return prefix, plugins, suffix

    @staticmethod
    def _render_plugins_js(prefix: str, plugins: list[dict[str, Any]], suffix: str) -> str:
        serialized = json.dumps(plugins, ensure_ascii=False, indent=2)
        return f"{prefix}{serialized}{suffix}"

    @staticmethod
    def _read_json_dict(path: str) -> dict[str, Any]:
        if not os.path.isfile(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                loaded = json.load(handle)
            return loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            return {}
