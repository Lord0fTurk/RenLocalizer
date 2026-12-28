"""Manifest schema and atomic persistence for non-destructive MV/MZ runtime patches."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from typing import Any

from src.games.rpgmaker.file_ops import safe_write

PATCH_DIR_NAME = "rpgmlocalizer_patch"
OVERLAY_DIR_NAME = "overlay"
FONTS_DIR_NAME = "fonts"
MANIFEST_FILENAME = "manifest.json"
PLUGIN_PARAMS_FILENAME = "plugin_params.json"
UI_STRINGS_FILENAME = "ui_strings.json"
PATCH_PLUGIN_NAME = "RPGMLocalizer_Patch"
PATCH_SCHEMA_VERSION = 1


@dataclass(slots=True)
class OverlayFileEntry:
    """Tracks one overlay file and the checksum/size of the original source file."""

    overlay_rel: str
    source_sha256: str
    source_size: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "overlay_rel": self.overlay_rel,
            "source_sha256": self.source_sha256,
            "source_size": self.source_size,
        }

    @classmethod
    def from_dict(cls, raw: Any) -> OverlayFileEntry | None:
        if isinstance(raw, str):
            return cls(overlay_rel=raw, source_sha256="", source_size=0)
        if not isinstance(raw, dict):
            return None
        overlay_rel = raw.get("overlay_rel")
        if not isinstance(overlay_rel, str) or not overlay_rel:
            return None
        return cls(
            overlay_rel=overlay_rel,
            source_sha256=str(raw.get("source_sha256", "")),
            source_size=int(raw.get("source_size", 0) or 0),
        )


@dataclass(slots=True)
class PatchManifest:
    """Metadata consumed by both `RPGMLocalizer_Patch.js` and the desktop UI."""

    version: int = PATCH_SCHEMA_VERSION
    engine: str = "mv"
    target_lang: str = "tr"
    created_at: str = ""
    updated_at: str = ""
    overlay: dict[str, OverlayFileEntry] = field(default_factory=dict)
    plugin_params_file: str | None = None
    ui_strings_file: str | None = None
    font_file: str | None = None
    font_family: str | None = None
    debug_dump_missing: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "engine": self.engine,
            "target_lang": self.target_lang,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "overlay": {key: val.to_dict() for key, val in sorted(self.overlay.items())},
            "plugin_params_file": self.plugin_params_file,
            "ui_strings_file": self.ui_strings_file,
            "font_file": self.font_file,
            "font_family": self.font_family,
            "debug_dump_missing": self.debug_dump_missing,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PatchManifest:
        raw_overlay = raw.get("overlay")
        parsed_overlay: dict[str, OverlayFileEntry] = {}
        if isinstance(raw_overlay, dict):
            for key, item in raw_overlay.items():
                if not isinstance(key, str) or not key:
                    continue
                entry = OverlayFileEntry.from_dict(item)
                if entry is not None:
                    parsed_overlay[key] = entry
        return cls(
            version=int(raw.get("version", PATCH_SCHEMA_VERSION) or PATCH_SCHEMA_VERSION),
            engine=str(raw.get("engine", "mv") or "mv"),
            target_lang=str(raw.get("target_lang", "tr") or "tr"),
            created_at=str(raw.get("created_at", "") or ""),
            updated_at=str(raw.get("updated_at", "") or ""),
            overlay=parsed_overlay,
            plugin_params_file=raw.get("plugin_params_file") or None,
            ui_strings_file=raw.get("ui_strings_file") or None,
            font_file=raw.get("font_file") or None,
            font_family=raw.get("font_family") or None,
            debug_dump_missing=bool(raw.get("debug_dump_missing", False)),
        )


def compute_file_sha256(file_path: str) -> str:
    """Compute SHA-256 hex digest using bounded chunked reads."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def manifest_path(web_root: str) -> str:
    """Return the expected path to `rpgmlocalizer_patch/manifest.json`."""
    return os.path.join(web_root, PATCH_DIR_NAME, MANIFEST_FILENAME)


def load_manifest(web_root: str) -> PatchManifest | None:
    """Read and parse `manifest.json` from *web_root*, returning None if unavailable."""
    path = manifest_path(web_root)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            return None
        return PatchManifest.from_dict(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return None


def save_manifest(web_root: str, manifest: PatchManifest) -> str:
    """Atomically write *manifest* under *web_root* and return its file path."""
    path = manifest_path(web_root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with safe_write(path, mode="w", encoding="utf-8") as handle:
        json.dump(manifest.to_dict(), handle, ensure_ascii=False, indent=2)
    return path
