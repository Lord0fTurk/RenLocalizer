"""Update checker for RenLocalizer.

Fetches the latest release tag and platform asset metadata from GitHub and
compares the tag against the running application version. Uses the GitHub REST
API first and falls back to the releases HTML page when needed.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import re
from typing import Dict, Optional, Tuple

import requests

from src.utils.downloader import parse_release_assets
from src.utils.updater.target import SHA256_SUMS_NAME, UpdateTarget, resolve_update_target

RELEASES_URL = "https://github.com/Lord0fTurk/RenLocalizer/releases"
DOWNLOAD_BASE_URL = "https://github.com/Lord0fTurk/RenLocalizer/releases/download"
API_URL = "https://api.github.com/repos/Lord0fTurk/RenLocalizer/releases/latest"


@dataclass
class UpdateCheckResult:
    current_version: str
    latest_version: str
    update_available: bool
    release_url: str
    error: Optional[str] = None
    asset_name: str = ""
    asset_url: str = ""
    asset_size: int = 0
    sha256: str = ""
    sha256_sums_url: str = ""
    can_auto_update: bool = False
    auto_update_reason: str = ""
    release_notes: str = ""


_PRERELEASE_RE = re.compile(r"(?i)\d[-._]?(?:alpha|beta|rc|preview|pre|dev|a|b)[-._]?\d*$")


def _parse_version(version: str) -> Tuple[int, ...]:
    parts = re.findall(r"\d+", version or "")
    if not parts:
        return (0,)
    return tuple(int(p) for p in parts)


def _is_newer(latest: str, current: str) -> bool:
    latest_parts = _parse_version(latest)
    current_parts = _parse_version(current)
    length = max(len(latest_parts), len(current_parts))
    latest_parts += (0,) * (length - len(latest_parts))
    current_parts += (0,) * (length - len(current_parts))
    return latest_parts > current_parts


def _extract_asset_info(
    payload: Optional[dict],
    tag: str,
    target: UpdateTarget,
) -> Dict[str, object]:
    """Extracts the matching asset URL, size, and SHA-256 metadata."""
    info: Dict[str, object] = {
        "asset_name": target.asset_name,
        "asset_url": "",
        "asset_size": 0,
        "sha256": "",
        "sha256_sums_url": "",
    }
    if not target.asset_name:
        return info

    if payload is not None:
        assets = parse_release_assets(payload)
        matched = assets.get(target.asset_name)
        sums = assets.get(SHA256_SUMS_NAME)
        if matched is not None:
            info["asset_url"] = matched.url
            info["asset_size"] = matched.size
            info["sha256"] = matched.sha256
        if sums is not None:
            info["sha256_sums_url"] = sums.url
        return info

    # Deterministic fallback when only the HTML tag was scraped.
    if tag:
        info["asset_url"] = f"{DOWNLOAD_BASE_URL}/{tag}/{target.asset_name}"
        info["sha256_sums_url"] = f"{DOWNLOAD_BASE_URL}/{tag}/{SHA256_SUMS_NAME}"
    return info


def has_verified_asset(tag: str, name: str, url: str, size: int, digest: str) -> bool:
    """Require a stable version, exact repository asset, size and API checksum."""
    return (
        bool(re.fullmatch(r"v?[0-9]+[.][0-9]+[.][0-9]+", tag))
        and url == f"{DOWNLOAD_BASE_URL}/{tag}/{name}"
        and size > 0
        and bool(re.fullmatch(r"[0-9a-f]{64}", digest))
    )


def _fetch_latest_release(
    timeout: int = 10,
) -> Tuple[str, str, Optional[dict], str]:
    headers = {"User-Agent": "RenLocalizer"}

    # Preferred: GitHub API
    try:
        response = requests.get(API_URL, timeout=timeout, headers=headers)
        if response.status_code == 200:
            payload = response.json() or {}
            if not payload.get("draft") and not payload.get("prerelease"):
                tag = (payload.get("tag_name") or payload.get("name") or "").strip()
                url = (payload.get("html_url") or RELEASES_URL).strip()
                notes = str(payload.get("body") or "").strip()
                if tag:
                    return tag, url or RELEASES_URL, payload, notes
    except Exception as exc:
        logging.getLogger(__name__).debug("Update check failed: %s", exc)

    # Fallback: /releases/latest redirects to the newest stable release. The plain
    # releases page lists pre-releases first.
    response = requests.get(f"{RELEASES_URL}/latest", timeout=timeout, headers=headers)
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}")

    tag_re = r"/releases/tag/([^\"'<>\s?#]+)"
    tags = re.findall(tag_re, str(response.url)) or re.findall(tag_re, response.text)
    tag = next((t for t in tags if not _PRERELEASE_RE.search(t)), None)
    if not tag:
        raise RuntimeError("Latest release tag not found on releases page")

    return tag, RELEASES_URL, None, ""


def check_for_updates(current_version: str, timeout: int = 10) -> UpdateCheckResult:
    target = resolve_update_target()
    try:
        latest_version, url, payload, notes = _fetch_latest_release(timeout=timeout)
    except Exception as exc:
        return UpdateCheckResult(
            current_version=current_version,
            latest_version="",
            update_available=False,
            release_url=RELEASES_URL,
            error=str(exc),
            can_auto_update=target.can_auto_update,
            auto_update_reason=target.reason,
        )

    newer = _is_newer(latest_version, current_version)
    asset_info = _extract_asset_info(payload, latest_version, target) if newer else {}
    has_asset_url = bool(asset_info.get("asset_url"))
    can_auto = bool(target.can_auto_update and newer and payload is not None and has_verified_asset(
        latest_version, target.asset_name, str(asset_info.get("asset_url") or ""),
        int(asset_info.get("asset_size") or 0), str(asset_info.get("sha256") or ""),
    ))
    reason = target.reason
    if target.can_auto_update and newer and not has_asset_url:
        reason = "asset_not_found"

    if target.can_auto_update and newer and has_asset_url and not can_auto:
        reason = "manual_install"

    return UpdateCheckResult(
        current_version=current_version,
        latest_version=latest_version,
        update_available=newer,
        release_url=url or RELEASES_URL,
        error=None,
        asset_name=str(asset_info.get("asset_name") or ""),
        asset_url=str(asset_info.get("asset_url") or ""),
        asset_size=int(asset_info.get("asset_size") or 0),
        sha256=str(asset_info.get("sha256") or ""),
        sha256_sums_url=str(asset_info.get("sha256_sums_url") or ""),
        can_auto_update=can_auto,
        auto_update_reason=reason,
        release_notes=notes,
    )
