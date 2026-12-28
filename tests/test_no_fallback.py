"""With "use another service when this one fails" off, the text goes to one service only."""
import asyncio
from urllib.parse import urlsplit

import aiohttp
import pytest
import requests

from src.games.rpgmaker.guard import RPGMAKER_GUARD
from src.translation.base import TranslationEngine, TranslationRequest
from src.translation.factory import build_translator
from src.utils.config import ConfigManager

ENGINES = {"google": TranslationEngine.GOOGLE, "bing": TranslationEngine.BING,
           "nvidia": TranslationEngine.NVIDIA}
HOSTS = {"google": ("google.", "googleapis.com"), "bing": ("edge.microsoft.com",),
         "nvidia": ("integrate.api.nvidia.com",)}


class Refused:
    """A request that fails, like a service that is down."""

    def __init__(self, seen, url):
        seen.append(urlsplit(str(url)).hostname)

    async def __aenter__(self):
        raise aiohttp.ClientConnectionError("down")

    async def __aexit__(self, *args):
        return False


@pytest.fixture
def sent(monkeypatch):
    seen = []
    for method in ("get", "post"):
        monkeypatch.setattr(aiohttp.ClientSession, method, lambda self, url, *a, **k: Refused(seen, url))

        def blocked(url, *a, **k):
            seen.append(urlsplit(str(url)).hostname)
            raise requests.ConnectionError("down")

        monkeypatch.setattr(requests, method, blocked)
    real_sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda delay, *a: real_sleep(0))
    return seen


def make_config(tmp_path, allow):
    config = ConfigManager(config_file=str(tmp_path / "config.json"))
    config.data_dir = tmp_path
    config.translation_settings.allow_engine_fallback = allow
    config.translation_settings.enable_lingva_fallback = True
    config.api_keys.nvidia_api_key = "nvapi-test"
    config.api_keys.gemini_api_key = "test"
    return config


def translate(engine, config):
    translator = build_translator(engine, config)

    async def run():
        lines = [TranslationRequest(text, "en", "tr", ENGINES[engine], guard=RPGMAKER_GUARD,
                                    metadata={"original_text": text})
                 for text in ("Hello there, friend.", "Where are you going?")]
        try:
            return await translator.translate_batch(lines)
        finally:
            await translator.close()

    return asyncio.run(run())


@pytest.mark.parametrize("engine", ["google", "bing", "nvidia"])
def test_no_fallback_sends_text_to_one_service_only(engine, tmp_path, sent):
    results = translate(engine, make_config(tmp_path, allow=False))
    assert not any(result.success for result in results)
    assert sent and all(any(part in host for part in HOSTS[engine]) for host in sent), sorted(set(sent))


@pytest.mark.parametrize("engine", ["google", "bing", "nvidia"])
def test_with_fallback_another_service_is_tried(engine, tmp_path, sent):
    """The counterpart: proves the test above would notice a second service."""
    translate(engine, make_config(tmp_path, allow=True))
    assert any(not any(part in host for part in HOSTS[engine]) for host in sent), sorted(set(sent))


def test_gemini_gets_no_second_service(tmp_path):
    assert build_translator("gemini", make_config(tmp_path, allow=False)).fallback_translator is None
    assert build_translator("gemini", make_config(tmp_path, allow=True)).fallback_translator is not None
