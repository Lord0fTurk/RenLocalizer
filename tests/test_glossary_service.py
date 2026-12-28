"""Translating the empty words of the glossary uses the service the user chose."""
import asyncio
from urllib.parse import urlsplit

import aiohttp
import pytest
import requests
from PyQt6.QtGui import QGuiApplication

from src.backend.app_backend import AppBackend


@pytest.fixture
def glossary(tmp_path, monkeypatch):
    app = QGuiApplication.instance() or QGuiApplication([])
    seen = []

    class Refused:
        def __init__(self, url):
            seen.append(urlsplit(str(url)).hostname)

        async def __aenter__(self):
            raise aiohttp.ClientConnectionError("down")

        async def __aexit__(self, *args):
            return False

    def blocked(url, *args, **kwargs):
        seen.append(urlsplit(str(url)).hostname)
        raise requests.ConnectionError("down")

    for method in ("get", "post"):
        monkeypatch.setattr(aiohttp.ClientSession, method, lambda self, url, *a, **k: Refused(url))
        monkeypatch.setattr(requests, method, blocked)
    real_sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda delay, *a: real_sleep(0))

    backend = AppBackend()
    backend.config.glossary_path = str(tmp_path / "glossary.json")
    backend.config.glossary = {"Hero": ""}
    backend.config.translation_settings.allow_engine_fallback = False
    toasts = []
    backend.glossary.glossaryToast.connect(lambda message, kind: toasts.append((message, kind)))
    yield backend, seen, toasts
    app.processEvents()


def test_only_the_chosen_service_gets_the_words(glossary):
    backend, seen, toasts = glossary
    backend.config.translation_settings.selected_engine = "bing"
    backend.glossary._translate_empty_glossary_thread()
    assert seen and set(seen) == {"edge.microsoft.com"}
    assert "Bing" in toasts[0][0] and "Google" not in toasts[0][0]


def test_a_service_that_is_down_is_an_error_not_a_success(glossary):
    backend, _, toasts = glossary
    backend.config.translation_settings.selected_engine = "bing"
    backend.glossary._translate_empty_glossary_thread()
    assert toasts[-1][1] == "error"
    assert backend.config.glossary == {"Hero": ""}


def test_a_local_model_that_is_not_running_is_said(glossary):
    backend, seen, toasts = glossary
    settings = backend.config.translation_settings
    settings.selected_engine, settings.local_llm_mode = "local_llm", "builtin"
    backend.glossary._translate_empty_glossary_thread()
    assert [kind for _, kind in toasts] == ["warning"] and not seen
