"""MV/MZ non-destructive runtime patch subsystem."""
from __future__ import annotations

from .patch_manager import PatchManager, PatchStatus, resolve_mv_mz_web_root
from .patch_manifest import (
    OVERLAY_DIR_NAME,
    PATCH_DIR_NAME,
    PATCH_PLUGIN_NAME,
    OverlayFileEntry,
    PatchManifest,
    load_manifest,
    manifest_path,
)
from .runtime_plugin import build_runtime_plugin_source

__all__ = [
    "OVERLAY_DIR_NAME",
    "PATCH_DIR_NAME",
    "PATCH_PLUGIN_NAME",
    "OverlayFileEntry",
    "PatchManager",
    "PatchManifest",
    "PatchStatus",
    "build_runtime_plugin_source",
    "load_manifest",
    "manifest_path",
    "resolve_mv_mz_web_root",
]
