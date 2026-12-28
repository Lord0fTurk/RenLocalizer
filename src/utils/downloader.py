"""Shared verified download and safe archive extraction helpers.

Used by the built-in llama.cpp runtime downloader, the application auto-updater
and the files the Unity module puts into a game, so streaming, SHA-256
verification, cancellation, and path-traversal guards live in one place.

``download_cached`` is for files with a pinned SHA256: a cached copy is reused only
while its hash matches, and a fresh download is accepted only after it matches. That
makes the source irrelevant for integrity: when GitHub itself cannot be reached,
public GitHub proxy mirrors are tried, and a mirror that serves anything else is
rejected like any bad file.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import http.client
import json
import logging
import os
from pathlib import Path
import shutil
import ssl
import stat
import tarfile
import threading
import time
from typing import Callable, Dict, Iterable, Optional
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from src.utils.net import build_ssl_context
from src.utils.path_manager import get_data_path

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


# ── Pinned files ─────────────────────────────────────────────────────────

_PINNED_AGENT = "RenLocalizer"
_CHUNK = 1 << 16
_MAX_DOWNLOAD_BYTES = 250 * 1024 * 1024
# Pauses before the 2nd and 3rd attempt; a flaky mirror or a dropped connection often recovers.
_RETRY_DELAYS = (2.0, 5.0)
# HTTP statuses worth another attempt (rate limit, timeout, server-side trouble).
_RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})
# Public prefix proxies for github.com release assets (``<prefix>https://github.com/...``), tried
# only after GitHub itself failed. They see the client address and the file name, nothing else.
_GITHUB_MIRROR_PREFIXES = ("https://ghfast.top/", "https://gh-proxy.com/", "https://ghproxy.net/")
_GITHUB_HOST = "github.com"
# HTTP(S) proxies from the app settings; tried before a direct connection (see ``set_proxies``).
_proxies: tuple[str, ...] = ()


def set_proxies(proxies: Iterable[str]) -> None:
    """Use these HTTP(S) proxies for downloads (the user's proxy list); SOCKS proxies are skipped.

    Each download tries them in turn and then connects directly (or through the system proxy),
    so a dead proxy never blocks the download.
    """
    global _proxies
    usable: list[str] = []
    for proxy in proxies:
        if urllib.parse.urlsplit(proxy).scheme.lower() in ("http", "https"):
            usable.append(proxy)
        else:
            logger.warning("Downloads cannot use proxy %s (only http/https proxies are supported)", proxy)
    _proxies = tuple(usable)


class IntegrityError(DownloadError):
    """A downloaded or cached file does not match its pinned SHA256."""


class FetchError(DownloadError):
    """A pinned file could not be downloaded (offline, blocked host, TLS failure, HTTP error).

    ``url`` and ``target`` let the caller tell the user which file failed and where a manually
    downloaded copy has to be placed: ``target`` is the cache path, whose SHA256 is verified on use.
    """

    def __init__(self, url: str, target: Path, cause: str) -> None:
        host = urllib.parse.urlsplit(url).hostname or url
        super().__init__(f"{host}: {cause}")
        self.url = url
        self.target = target
        self.cause = cause


FileEvent = Callable[[str, int, int, str], None]     # (event, done, total, file name)


def _emit(listener: Optional[FileEvent], event: str, done: int, total: int, name: str) -> None:
    if listener is not None:
        listener(event, done, total, name)


def get_cache_dir() -> Path:
    return get_data_path() / "cache"


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        while chunk := source.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class RemoteFile:
    """A downloadable release asset and its expected SHA256 (lowercase hex)."""

    url: str
    sha256: str
    max_bytes: int = _MAX_DOWNLOAD_BYTES

    @property
    def filename(self) -> str:
        """Sanitized, URL-decoded last URL segment (``be.764%2B5f39645`` -> ``be.764+5f39645``)."""
        raw = urllib.parse.unquote(self.url.rsplit("/", 1)[-1])
        cleaned = raw.replace("\\", "/").rsplit("/", 1)[-1].strip()
        name = Path(cleaned).name
        if not name or name in (".", ".."):
            raise ValueError(f"Invalid remote filename in URL: {self.url!r}")
        return name

    @property
    def sources(self) -> tuple[str, ...]:
        """The URL itself, then (for github.com URLs only) the public mirrors of it."""
        if urllib.parse.urlsplit(self.url).hostname != _GITHUB_HOST:
            return (self.url,)
        return (self.url, *(prefix + self.url for prefix in _GITHUB_MIRROR_PREFIXES))


def download_cached(
    remote: RemoteFile, on_event: FileEvent | None = None, subdir: str = "hooks"
) -> Path:
    """Return a verified local copy of ``remote``, downloading it at most once.

    The download goes to a ``.part`` file that is renamed only after its hash
    matched, so an interrupted or tampered transfer never becomes a cache hit.
    """
    cache_dir = get_cache_dir() / subdir
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / remote.filename
    if target.is_file():
        if _sha256_of(target) == remote.sha256.lower():
            logger.info("Using cached download: %s", target)
            _emit(on_event, "download.cached", 1, 1, remote.filename)
            return target
        logger.warning("Cached %s failed its checksum; downloading it again", target.name)

    temp = target.with_suffix(target.suffix + f".part_{os.getpid()}_{threading.get_ident()}")
    try:
        _download_verified(remote, temp, target, on_event)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    _emit(on_event, "download.done", 1, 1, remote.filename)
    return target


def _verify_hash(path: Path, remote: RemoteFile) -> None:
    """Raise ``IntegrityError`` unless ``path`` has the pinned SHA256."""
    actual = _sha256_of(path)
    if actual != remote.sha256.lower():
        raise IntegrityError(f"{remote.filename}: SHA256 mismatch (expected {remote.sha256}, got {actual})")


def _download_verified(
    remote: RemoteFile, temp: Path, target: Path, on_event: FileEvent | None
) -> None:
    """Fetch ``remote`` into ``temp`` from its own URL, then from mirrors, until the SHA256 matches.

    The error of the first source is the one raised when every source failed: it is the one that
    names the real host and carries the URL a user can open by hand.
    """
    first_error: OSError | None = None
    for index, url in enumerate(remote.sources):
        try:
            _fetch_with_retries(url, remote, temp, target, on_event, _RETRY_DELAYS if index == 0 else ())
            _verify_hash(temp, remote)
        except DownloadError as exc:
            first_error = first_error or exc
            logger.warning("Could not get %s from %s: %s", remote.filename, url, exc)
            continue
        if index:
            logger.warning("Downloaded %s from the mirror %s", remote.filename, url)
        return
    if first_error is not None:
        raise first_error


def _describe_failure(exc: Exception) -> str:
    """Short, plain-language cause of a failed transfer (what the user can act on)."""
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code} {exc.reason}".strip()
    if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, Exception):
        return _describe_failure(exc.reason)
    if isinstance(exc, ssl.SSLCertVerificationError):
        detail = getattr(exc, "verify_message", None) or exc
        return f"TLS certificate rejected ({detail}); an antivirus or proxy may be intercepting HTTPS"
    if isinstance(exc, ssl.SSLError):
        return f"TLS error ({exc.reason or exc})"
    if isinstance(exc, TimeoutError):
        return "connection timed out"
    if isinstance(exc, http.client.IncompleteRead):
        return "connection closed before the file was complete"
    return str(exc) or type(exc).__name__


def _is_transient(exc: Exception) -> bool:
    """Whether another attempt could succeed (not for 404/403, bad URLs or size-cap violations)."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in _RETRYABLE_STATUS
    if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, ssl.SSLCertVerificationError):
        return False
    if isinstance(exc, ssl.SSLCertVerificationError):
        return False
    return isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ssl.SSLError))


def _fetch_with_retries(
    url: str,
    remote: RemoteFile,
    destination: Path,
    target: Path,
    on_event: FileEvent | None,
    delays: tuple[float, ...],
) -> None:
    """Run ``_fetch`` once per route and retry slot; network failures end as a ``DownloadError`` naming the host.

    Routes are the configured proxies and then a direct connection; the attempts cycle through them,
    with ``delays`` as the pauses between attempts (none for a mirror, which only gets one pass).
    """
    routes: tuple[str | None, ...] = (*_proxies, None)
    attempts = max(len(delays) + 1, len(routes))
    for attempt in range(attempts):
        try:
            _fetch(url, remote, destination, on_event, routes[attempt % len(routes)])
            return
        except IntegrityError:
            raise
        except (OSError, http.client.HTTPException) as exc:
            if not _is_transient(exc):
                if isinstance(exc, (urllib.error.URLError, ssl.SSLError)):
                    raise FetchError(url, target, _describe_failure(exc)) from exc
                raise
            logger.warning("Download of %s failed (attempt %d): %s", remote.filename, attempt + 1, exc)
            if attempt == attempts - 1:
                raise FetchError(url, target, _describe_failure(exc)) from exc
            if attempt < len(delays):
                time.sleep(delays[attempt])


def _open(request: urllib.request.Request, proxy: str | None) -> http.client.HTTPResponse:
    """Open ``request`` through ``proxy``, or with the system's own proxy settings when it is None."""
    if proxy is None:
        return urllib.request.urlopen(request, timeout=60, context=build_ssl_context())
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy, "https": proxy}),
        urllib.request.HTTPSHandler(context=build_ssl_context()),
    )
    return opener.open(request, timeout=60)


def _fetch(
    url: str, remote: RemoteFile, destination: Path, on_event: FileEvent | None, proxy: str | None = None
) -> None:
    """Stream ``url`` into ``destination`` while reporting byte progress."""
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme != "https":
        raise ValueError(f"Refusing non-HTTPS download URL: {url!r}")
    logger.info("Downloading %s -> %s%s", url, destination, f" (proxy {proxy})" if proxy else "")
    request = urllib.request.Request(url, headers={"User-Agent": _PINNED_AGENT})
    with _open(request, proxy) as resp, open(destination, "wb") as out:
        total = int(resp.headers.get("Content-Length", 0) or 0)
        if total > remote.max_bytes:
            raise IntegrityError(f"{remote.filename}: Content-Length {total} exceeds safety cap")
        done = 0
        while chunk := resp.read(_CHUNK):
            done += len(chunk)
            if done > remote.max_bytes:
                raise IntegrityError(f"{remote.filename}: download exceeded {remote.max_bytes} bytes")
            out.write(chunk)
            _emit(on_event, "download.progress", done, total, remote.filename)
