"""DeepL against a local server that answers like DeepL's API."""
import asyncio

import pytest
from aiohttp import web

from src.games.rpgmaker.guard import RPGMAKER_GUARD
from src.translation.base import TranslationEngine, TranslationRequest
from src.translation.factory import build_translator
from src.utils.config import ConfigManager
from src.utils.engine_registry import engine_spec


def run_with_server(translator, work, status=200):
    seen = []

    async def translate(request):
        form = await request.post()
        texts = form.getall("text")
        seen.append(texts)
        if len(texts) > 50:
            return web.json_response({"message": "too many texts"}, status=400)
        return web.json_response({"translations": [{"text": "TR " + text} for text in texts]})

    async def usage(request):
        assert request.headers["Authorization"] == "DeepL-Auth-Key key:fx"
        return web.json_response({"character_count": 1, "character_limit": 500000}, status=status)

    async def main():
        app = web.Application()
        app.router.add_post("/v2/translate", translate)
        app.router.add_get("/v2/usage", usage)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        root = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v2"
        translator.base_url_free = translator.base_url_paid = root + "/translate"
        try:
            return await work()
        finally:
            await translator.close()
            await runner.cleanup()

    return asyncio.run(main()), seen


@pytest.fixture
def deepl(tmp_path):
    config = ConfigManager(config_file=str(tmp_path / "config.json"))
    config.data_dir = tmp_path
    config.api_keys.deepl_api_key = "key:fx"
    config.translation_settings.allow_engine_fallback = False
    return build_translator("deepl", config)


def test_deepl_is_offered_in_the_window_and_on_the_command_line():
    spec = engine_spec("deepl")
    assert spec.in_gui and spec.in_cli and spec.icon and spec.cli_note


def test_many_lines_go_in_requests_of_fifty(deepl):
    lines = [TranslationRequest(f"Line {i}", "en", "tr", TranslationEngine.DEEPL, guard=RPGMAKER_GUARD,
                                metadata={"original_text": f"Line {i}"}) for i in range(120)]
    results, seen = run_with_server(deepl, lambda: deepl.translate_batch(lines))
    assert [len(texts) for texts in seen] == [50, 50, 20]
    assert [r.translated_text for r in results] == [f"TR Line {i}" for i in range(120)]


def test_codes_of_the_game_come_back(deepl):
    text = r"You found \V[1] gold & a <key>."
    line = TranslationRequest(text, "en", "tr", TranslationEngine.DEEPL, guard=RPGMAKER_GUARD,
                              metadata={"original_text": text})
    results, _ = run_with_server(deepl, lambda: deepl.translate_batch([line]))
    assert results[0].success and results[0].translated_text == "TR " + text


@pytest.mark.parametrize("status,refused", [(200, False), (403, True), (500, False)])
def test_the_key_is_checked_without_translating(deepl, status, refused):
    reason, seen = run_with_server(deepl, deepl.probe_endpoint, status)
    assert bool(reason) is refused and seen == []
