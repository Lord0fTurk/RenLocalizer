"""Shared verified download and safe archive extraction helpers.

Used by both the built-in llama.cpp runtime downloader and the application
auto-updater so streaming, SHA-256 verification, cancellation, and path-traversal
guards live in one place.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import logging
from pathlib import Path
import shutil
import stat
import tarfile
import threading
import time
from typing import Callable, Dict, Optional
import urllib.error
import urllib.request
import zipfile

from src.utils.net import build_ssl_context

logger = logging.getLogger(__name__)


class DownloadError(RuntimeError):
    """Raised when a remote asset cannot be fetched or verified."""


class DownloadCancelled(DownloadError):
    """Raised when an in-progress download is cancelled via ``cancel_event``."""


@dataclass(frozen=True)
class ReleaseAsset:
    """Metadata for one downloadable GitHub release asset."""

    name: str
    url: str
    size: int = 0
    sha256: str = ""


def parse_release_assets(payload: dict) -> Dict[str, ReleaseAsset]:
    """Parses the ``assets`` array of a GitHub release JSON payload."""
    assets: Dict[str, ReleaseAsset] = {}
    for item in payload.get("assets") or []:
        name = str(item.get("name") or "")
        if not name:
            continue
        digest = str(item.get("digest") or "")
        sha256 = (
            digest.split("sha256:", 1)[-1].strip().lower()
            if digest.startswith("sha256:")
            else ""
        )
        assets[name] = ReleaseAsset(
            name=name,
            url=str(item.get("browser_download_url") or ""),
            size=int(item.get("size") or 0),
            sha256=sha256,
        )
    return assets


def fetch_github_release(
    api_url: str,
    *,
    user_agent: str = "RenLocalizer",
    timeout: int = 20,
) -> dict:
    """Fetches and parses a GitHub release JSON document."""
    request = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(
            request, timeout=timeout, context=build_ssl_context()
        ) as response:
            return json.loads(response.read().decode("utf-8")) or {}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise DownloadError(f"Could not read GitHub release {api_url}: {exc}") from exc


def parse_sha256_sums(text: str) -> Dict[str, str]:
    """Parses a ``sha256sum`` output file (``<hex>  <filename>``) into a mapping."""
    result: Dict[str, str] = {}
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        hex_digest, filename = parts[0].strip().lower(), parts[1].strip()
        # Handle BSD/binary prefix markers like '*RenLocalizer-Windows-x64.zip'
        if filename.startswith("*"):
            filename = filename[1:]
        if len(hex_digest) == 64 and all(c in "0123456789abcdef" for c in hex_digest):
            result[Path(filename).name] = hex_digest
    return result


def download_verified(
    url: str,
    dest: Path,
    *,
    expected_sha256: str = "",
    expected_size: int = 0,
    strict_size: bool = False,
    asset_name: str = "",
    user_agent: str = "RenLocalizer",
    timeout: int = 60,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    progress_interval_s: float = 0.0,
) -> str:
    """Streams *url* to *dest*, verifies SHA-256 if given, and returns the hex digest."""
    label = asset_name or dest.name
    if not url:
        raise DownloadError(f"Release asset {label} has no download URL")

    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    digest = hashlib.sha256()
    downloaded = 0
    last_emit = 0.0

    try:
        with (
            urllib.request.urlopen(
                request, timeout=timeout, context=build_ssl_context()
            ) as response,
            open(dest, "wb") as out,
        ):
            total = int(response.headers.get("Content-Length") or expected_size or 0)
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled(f"Download of {label} cancelled")
                chunk = response.read(262144)
                if not chunk:
                    break
                if strict_size and downloaded + len(chunk) > expected_size:
                    raise DownloadError(f"Release asset {label} exceeded its declared size.")
                out.write(chunk)
                digest.update(chunk)
                downloaded += len(chunk)
                if progress_cb is not None:
                    now = time.monotonic()
                    if (
                        progress_interval_s <= 0.0
                        or (now - last_emit) >= progress_interval_s
                        or (total > 0 and downloaded >= total)
                    ):
                        last_emit = now
                        progress_cb(downloaded, total)
    except DownloadError:
        dest.unlink(missing_ok=True)
        raise
    except (urllib.error.URLError, OSError) as exc:
        dest.unlink(missing_ok=True)
        raise DownloadError(f"Download of {label} failed: {exc}") from exc

    if strict_size and downloaded != expected_size:
        dest.unlink(missing_ok=True)
        raise DownloadError(f"Release asset {label} did not match its declared size.")
    actual_sha256 = digest.hexdigest().lower()
    expected_norm = (expected_sha256 or "").strip().lower()
    if expected_norm and actual_sha256 != expected_norm:
        dest.unlink(missing_ok=True)
        raise DownloadError(
            f"Checksum mismatch for {label} — the download was discarded."
        )
    return actual_sha256


def _common_top_dir(names: list[str]) -> Optional[str]:
    """Returns the single shared top-level folder name if every safe entry sits inside it."""
    roots = set()
    safe_names = []
    for name in names:
        clean = name.strip("/")
        if not clean or clean.startswith("..") or "/../" in clean:
            continue
        safe_names.append(clean)
        roots.add(clean.split("/", 1)[0])
        if len(roots) > 1:
            return None
    if len(roots) == 1:
        only = next(iter(roots))
        if any("/" in n for n in safe_names):
            return only
    return None


def safe_extract(
    archive: Path,
    target_dir: Path,
    *,
    strip_top_dir: bool = False,
) -> int:
    """Extracts *archive* into *target_dir*, skipping path-traversal entries.

    Returns the number of skipped unsafe entries.
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    resolved_target = target_dir.resolve()

    def _is_inside(rel_name: str) -> bool:
        if not rel_name:
            return False
        destination = (target_dir / rel_name).resolve()
        return destination == resolved_target or destination.is_relative_to(resolved_target)

    skipped = 0
    if archive.suffix.lower() == ".zip":
        with zipfile.ZipFile(archive) as zf:
            infos = zf.infolist()
            top = _common_top_dir([i.filename for i in infos]) if strip_top_dir else None
            prefix = f"{top}/" if top else ""
            for info in infos:
                rel = info.filename
                if prefix and rel.startswith(prefix):
                    rel = rel[len(prefix) :]
                if not rel or rel.endswith("/"):
                    if rel and _is_inside(rel):
                        (target_dir / rel).mkdir(parents=True, exist_ok=True)
                    continue
                if not _is_inside(rel):
                    skipped += 1
                    continue
                dest_path = target_dir / rel
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(dest_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                unix_mode = info.external_attr >> 16
                if unix_mode & stat.S_IXUSR:
                    try:
                        dest_path.chmod(dest_path.stat().st_mode | 0o755)
                    except OSError:
                        pass
    else:
        with tarfile.open(archive) as tf:
            members = tf.getmembers()
            top = _common_top_dir([m.name for m in members]) if strip_top_dir else None
            prefix = f"{top}/" if top else ""
            safe_members = []
            for member in members:
                if member.issym() or member.islnk():
                    skipped += 1
                    continue
                rel = member.name
                if prefix:
                    if rel == top:
                        continue
                    if rel.startswith(prefix):
                        rel = rel[len(prefix) :]
                if not rel or not _is_inside(rel):
                    if rel:
                        skipped += 1
                    continue
                member.name = rel
                safe_members.append(member)
            try:
                tf.extractall(target_dir, members=safe_members, filter="data")
            except TypeError:
                tf.extractall(target_dir, members=safe_members)

    if skipped:
        logger.warning(
            "Skipped %d archive entries that pointed outside %s", skipped, target_dir
        )
    return skipped
