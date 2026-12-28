# -*- coding: utf-8 -*-
"""Pinned downloads: cached by SHA256, mirrors, proxies, retries."""

import hashlib
import io
from pathlib import Path

import pytest

from src.utils.downloader import IntegrityError, RemoteFile, download_cached


def test_downloader_cached_hit(tmp_path: Path, monkeypatch) -> None:
    """Verify download_cached returns existing file without network requests."""
    # Point cache dir to tmp_path
    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)

    hooks_dir = tmp_path / "hooks"
    hooks_dir.mkdir(parents=True)
    cached_file = hooks_dir / "test_package.zip"
    payload = b"A" * 15_000
    cached_file.write_bytes(payload)

    events: list[tuple] = []
    remote = RemoteFile("https://invalid.example.com/test_package.zip", hashlib.sha256(payload).hexdigest())
    result = download_cached(remote, on_event=lambda *event: events.append(event), subdir="hooks")

    assert result == cached_file
    assert ("download.cached", 1, 1, "test_package.zip") in events


class _FakeResponse(io.BytesIO):
    headers: dict[str, str] = {}

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


def _serve(monkeypatch: pytest.MonkeyPatch, body: bytes) -> list[str]:
    requested: list[str] = []

    def fake_urlopen(request, timeout: float = 0, context: object = None) -> _FakeResponse:  # type: ignore[no-untyped-def]
        requested.append(request.full_url)
        return _FakeResponse(body)

    monkeypatch.setattr("src.utils.downloader.urllib.request.urlopen", fake_urlopen)
    return requested


def test_downloader_replaces_corrupted_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)
    good = b"real archive"
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks" / "pkg.zip").write_bytes(b"truncated")
    requested = _serve(monkeypatch, good)

    result = download_cached(RemoteFile("https://example.com/pkg.zip", hashlib.sha256(good).hexdigest()))
    assert requested == ["https://example.com/pkg.zip"]
    assert result.read_bytes() == good


def test_downloader_rejects_tampered_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)
    _serve(monkeypatch, b"tampered")
    remote = RemoteFile("https://example.com/pkg.zip", hashlib.sha256(b"expected").hexdigest())

    with pytest.raises(IntegrityError):
        download_cached(remote)
    assert list((tmp_path / "hooks").iterdir()) == []  # neither the file nor a .part is kept


def _failing_urlopen(monkeypatch: pytest.MonkeyPatch, error: Exception) -> list[str]:
    attempts: list[str] = []

    def fake_urlopen(request, timeout: float = 0, context: object = None):  # type: ignore[no-untyped-def]
        attempts.append(request.full_url)
        raise error

    monkeypatch.setattr("src.utils.downloader.urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr("src.utils.downloader._RETRY_DELAYS", (0.0, 0.0))
    return attempts


def test_offline_download_is_retried_then_names_host_and_cache_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import urllib.error

    from src.utils.downloader import DownloadError

    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)
    attempts = _failing_urlopen(monkeypatch, urllib.error.URLError(TimeoutError()))
    remote = RemoteFile("https://example.com/releases/download/v1/pkg.zip", "0" * 64)

    with pytest.raises(DownloadError) as caught:
        download_cached(remote)
    assert len(attempts) == 3  # a host that is not github.com has no mirrors
    assert str(caught.value) == "example.com: connection timed out"
    assert caught.value.target == tmp_path / "hooks" / "pkg.zip"
    assert caught.value.url == remote.url


def test_http_404_is_not_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.error

    from src.utils.downloader import DownloadError

    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)
    error = urllib.error.HTTPError("https://example.com/pkg.zip", 404, "Not Found", {}, None)  # type: ignore[arg-type]
    attempts = _failing_urlopen(monkeypatch, error)

    with pytest.raises(DownloadError, match="HTTP 404"):
        download_cached(RemoteFile("https://example.com/pkg.zip", "0" * 64))
    assert len(attempts) == 1


def test_untrusted_tls_certificate_is_reported_without_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import ssl
    import urllib.error

    from src.utils.downloader import DownloadError

    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: tmp_path)
    cert_error = ssl.SSLCertVerificationError(1, "self-signed certificate in certificate chain")
    attempts = _failing_urlopen(monkeypatch, urllib.error.URLError(cert_error))

    with pytest.raises(DownloadError, match="TLS certificate rejected"):
        download_cached(RemoteFile("https://example.com/pkg.zip", "0" * 64))
    assert len(attempts) == 1


_GITHUB_URL = "https://github.com/o/r/releases/download/v1/pkg.zip"


def _serve_by_host(
    monkeypatch: pytest.MonkeyPatch, cache: Path, replies: dict[str, bytes | Exception]
) -> list[str]:
    """Fake urlopen that answers by URL prefix; a prefix mapped to an exception raises it."""
    requested: list[str] = []

    def fake_urlopen(request, timeout: float = 0, context: object = None):  # type: ignore[no-untyped-def]
        requested.append(request.full_url)
        for prefix, reply in replies.items():
            if request.full_url.startswith(prefix):
                if isinstance(reply, Exception):
                    raise reply
                return _FakeResponse(reply)
        raise AssertionError(f"unexpected request {request.full_url}")

    monkeypatch.setattr("src.utils.downloader.urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr("src.utils.downloader._RETRY_DELAYS", (0.0, 0.0))
    monkeypatch.setattr("src.utils.downloader.get_cache_dir", lambda: cache)
    return requested


def test_github_mirror_is_used_when_github_is_unreachable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.error

    good = b"real archive"
    requested = _serve_by_host(
        monkeypatch,
        tmp_path,
        {
            "https://github.com/": urllib.error.URLError(TimeoutError()),
            "https://ghfast.top/": urllib.error.URLError(TimeoutError()),
            "https://gh-proxy.com/": good,
        },
    )
    result = download_cached(RemoteFile(_GITHUB_URL, hashlib.sha256(good).hexdigest()))

    assert result.read_bytes() == good
    assert requested[:3] == [_GITHUB_URL] * 3  # GitHub itself is retried first
    assert requested[-2:] == ["https://ghfast.top/" + _GITHUB_URL, "https://gh-proxy.com/" + _GITHUB_URL]


def test_mirror_serving_the_wrong_file_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.error

    good = b"real archive"
    requested = _serve_by_host(
        monkeypatch,
        tmp_path,
        {
            "https://github.com/": urllib.error.URLError(TimeoutError()),
            "https://ghfast.top/": b"<html>captive portal</html>",
            "https://gh-proxy.com/": good,
        },
    )
    result = download_cached(RemoteFile(_GITHUB_URL, hashlib.sha256(good).hexdigest()))

    assert result.read_bytes() == good
    assert requested[-1] == "https://gh-proxy.com/" + _GITHUB_URL
    assert [p.name for p in (tmp_path / "hooks").iterdir()] == ["pkg.zip"]


def test_all_sources_failing_reports_github_and_its_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.error

    from src.utils.downloader import DownloadError

    _serve_by_host(monkeypatch, tmp_path, {"https://": urllib.error.URLError(TimeoutError())})

    with pytest.raises(DownloadError) as caught:
        download_cached(RemoteFile(_GITHUB_URL, "0" * 64))
    assert str(caught.value) == "github.com: connection timed out"
    assert caught.value.url == _GITHUB_URL


def test_configured_proxy_is_tried_first_and_a_dead_one_falls_back_to_direct(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import urllib.error

    from src.utils import downloader

    monkeypatch.setattr(downloader, "_proxies", ())
    downloader.set_proxies(["http://proxy.local:8080", "socks5://127.0.0.1:1080"])
    assert downloader._proxies == ("http://proxy.local:8080",)  # SOCKS is not usable with urllib

    good = b"real archive"
    seen_proxies: list[dict[str, str]] = []

    class _DeadProxyOpener:
        def open(self, request, timeout: float = 0):  # type: ignore[no-untyped-def]
            raise urllib.error.URLError(ConnectionRefusedError())

    def fake_build_opener(handler, *_others):  # type: ignore[no-untyped-def]
        seen_proxies.append(handler.proxies)
        return _DeadProxyOpener()

    monkeypatch.setattr(downloader.urllib.request, "build_opener", fake_build_opener)
    requested = _serve(monkeypatch, good)
    monkeypatch.setattr(downloader, "_RETRY_DELAYS", (0.0, 0.0))
    monkeypatch.setattr(downloader, "get_cache_dir", lambda: tmp_path)

    result = download_cached(RemoteFile("https://example.com/pkg.zip", hashlib.sha256(good).hexdigest()))

    assert result.read_bytes() == good
    assert seen_proxies[0] == {"http": "http://proxy.local:8080", "https": "http://proxy.local:8080"}
    assert requested == ["https://example.com/pkg.zip"]  # the direct attempt that followed the dead proxy
