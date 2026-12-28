"""2.9.3: shared AI prompts, OpenRouter speed settings and the 429 pause."""
import asyncio
import time
from types import SimpleNamespace

import pytest

from src.translation.ai_prompts import build_translation_prompt
from src.translation.ai_translator import (
    OPENROUTER_MIN_CONCURRENCY,
    OpenRouterTranslator,
    ai_request_concurrency,
)
from src.pipeline.translating import get_effective_translation_batch_size
from src.translation.base import TranslationEngine
from src.games.renpy.guard import RENPY_GUARD


def _config(**overrides):
    values = dict(
        openai_model="deepseek/deepseek-v4.1-flash-1017", openai_base_url="", selected_engine="openrouter",
        ai_concurrency=1, ai_batch_size=15, ai_scene_batch_size=15, ai_batch_format="scene",
        ai_model_profile="auto", ai_custom_system_prompt="", ai_retry_count=1, ai_timeout=30,
        ai_temperature=0.3, ai_max_tokens=2048,
    )
    values.update(overrides)
    return SimpleNamespace(translation_settings=SimpleNamespace(**values))


@pytest.mark.parametrize("output_format", ["single", "scene", "xml", "json"])
def test_prompt_describes_the_placeholders_that_are_really_sent(output_format):
    xml = build_translation_prompt("English", "German", output_format, True, context=RENPY_GUARD.prompt_context)
    assert '<ph id="N">' in xml and "__PH_" not in xml
    tokens = build_translation_prompt("English", "German", output_format, False, context=RENPY_GUARD.prompt_context)
    assert "__PH_0__" in tokens and "<ph id" not in tokens


def test_prompt_carries_no_other_language():
    prompt = build_translation_prompt("English", "Japanese", "json", context=RENPY_GUARD.prompt_context)
    assert "Japanese" in prompt
    assert "Merhaba" not in prompt and "Turkish" not in prompt


def test_custom_prompt_keeps_the_technical_rules():
    prompt = build_translation_prompt("English", "French", "scene", True, "Translate like a pirate.", context=RENPY_GUARD.prompt_context)
    assert prompt.startswith("Translate like a pirate.")
    assert '<ph id="N">' in prompt and "[N] translation" in prompt


def test_openrouter_concurrency_has_a_floor_and_others_do_not():
    assert ai_request_concurrency(_config()) == OPENROUTER_MIN_CONCURRENCY
    assert ai_request_concurrency(_config(ai_concurrency=12)) == 12
    assert ai_request_concurrency(_config(selected_engine="openai")) == 1
    assert ai_request_concurrency(_config(selected_engine="local_llm", ai_concurrency=2)) == 2


def test_pipeline_step_feeds_the_openrouter_floor():
    config = _config()
    step = get_effective_translation_batch_size(TranslationEngine.OPENAI, config)
    assert step == 30 * OPENROUTER_MIN_CONCURRENCY


def test_openrouter_turns_reasoning_off():
    translator = OpenRouterTranslator(api_key="k", config_manager=_config())
    assert translator._semaphore_count == OPENROUTER_MIN_CONCURRENCY
    assert translator._provider_extra_body() == {"reasoning": {"effort": "none"}}


def test_rate_limit_pause_is_shared_announced_once_and_stoppable():
    translator = OpenRouterTranslator(api_key="k", config_manager=_config())
    messages = []
    translator.status_callback = lambda level, message: messages.append((level, message))
    translator._start_cooldown(60)
    translator._start_cooldown(60)
    assert [level for level, _ in messages] == ["warning"]
    assert "60" in messages[0][1]

    translator.should_stop_callback = lambda: True
    started = time.monotonic()
    asyncio.run(translator._wait_for_cooldown())
    assert time.monotonic() - started < 1


def _status_error(status, text):
    try:                      # openai 3.x moved from httpx to httpx2
        import httpx2 as httpx
    except ImportError:
        import httpx
    from openai import APIStatusError

    response = httpx.Response(status, request=httpx.Request("POST", "http://x"), headers={"retry-after": "1"})
    return APIStatusError(text, response=response, body=None)


def _translator_answering(*answers, **overrides):
    """A translator whose client returns (or raises) the given answers in turn; the last repeats."""
    translator = OpenRouterTranslator(api_key="k", config_manager=_config(**overrides))
    queue = list(answers)

    async def create(**kwargs):
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        content, finish = answer
        choice = SimpleNamespace(finish_reason=finish, message=SimpleNamespace(content=content))
        return SimpleNamespace(choices=[choice])

    translator._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return translator


def _request(text):
    from src.translation.base import TranslationRequest

    return TranslationRequest(text, "en", "tr", TranslationEngine.OPENAI, guard=RENPY_GUARD)


def test_a_rate_limit_is_not_quota_until_nothing_has_succeeded_for_a_while():
    translator = _translator_answering(_status_error(429, "rate limited"), ai_retry_count=0)
    result = asyncio.run(translator.translate_single(_request("Hello there")))
    assert not result.success and not result.quota_exceeded

    translator._rate_limited_since = time.monotonic() - 1000
    translator._last_rate_limit = time.monotonic()
    result = asyncio.run(translator.translate_single(_request("Hello there")))
    assert result.quota_exceeded


@pytest.mark.parametrize("status,text", [(402, "Insufficient credits"), (429, "insufficient_quota")])
def test_no_credit_stops_at_once(status, text):
    translator = _translator_answering(_status_error(status, text), ai_retry_count=3)
    started = time.monotonic()
    result = asyncio.run(translator.translate_single(_request("Hello there")))
    assert result.quota_exceeded and time.monotonic() - started < 1


def test_cut_off_batch_asks_the_unfinished_lines_again():
    translator = _translator_answering(
        ("[0] Bir\n[1] Ik", "length"), ("İki", "stop"), ("Üç", "stop"),
    )
    results = asyncio.run(translator.translate_batch([_request("One"), _request("Two"), _request("Three")]))
    assert [r.translated_text for r in results] == ["Bir", "İki", "Üç"]


def test_openrouter_batches_are_larger_and_get_more_tokens():
    from src.translation.ai_translator import ai_lines_per_request

    assert ai_lines_per_request(_config(), TranslationEngine.OPENAI) == 30
    assert ai_lines_per_request(_config(selected_engine="openai"), TranslationEngine.OPENAI) == 15
    assert OpenRouterTranslator(api_key="k", config_manager=_config())._get_max_tokens() == 4096


def test_openrouter_probe_asks_for_the_key_not_the_model_list():
    translator = OpenRouterTranslator(api_key="bad", config_manager=_config())
    asked = []

    async def get(path, **kwargs):
        asked.append(path)
        raise _status_error(401, "no auth")

    client = SimpleNamespace(get=get)
    translator._client = SimpleNamespace(with_options=lambda **kwargs: client)
    assert "rejected the key" in asyncio.run(translator.probe_endpoint())
    assert asked == ["/key"]


def test_translator_and_module_warnings_reach_the_log_file(tmp_path, monkeypatch):
    import logging

    from src.utils import logger as logger_module

    monkeypatch.setattr(logger_module, "get_log_path", lambda name: tmp_path / "log.txt")
    logger_module.setup_logger()
    try:
        logging.getLogger("OpenRouterTranslator").warning("from the class logger")
        logging.getLogger("src.translation.ai_translator").error("from the module logger")
        logging.getLogger("src.games.renpy.extract.rpyc_reader").info("per-line trace")
        text = (tmp_path / "log.txt").read_text(encoding="utf-8")
        assert "from the class logger" in text and "from the module logger" in text
        assert "per-line trace" not in text
    finally:
        for name in ("RenLocalizer", *logger_module._EXTRA_LOGGER_NAMES):
            log = logging.getLogger(name)
            for handler in list(log.handlers):
                log.removeHandler(handler)
                handler.close()


@pytest.mark.parametrize("engine,stored,url,used", [
    ("openrouter", "gpt-4o-mini", "", "deepseek/deepseek-v4.1-flash-1017"),
    ("openrouter", "tencent/hy-mt2-7b", "", "tencent/hy-mt2-7b"),
    ("deepseek", "gpt-4o-mini", "", "deepseek-v4-flash"),
    ("openai", "deepseek/deepseek-v4.1-flash-1017", "", "gpt-4o-mini"),
    ("openai", "vendor/model", "http://my-gateway/v1", "vendor/model"),
    ("openai", "", "", "gpt-4o-mini"),
])
def test_model_field_shows_the_model_that_is_sent(engine, stored, url, used):
    from src.translation.ai_translator import effective_openai_model

    assert effective_openai_model(engine, stored, url) == used


@pytest.mark.parametrize("message,calls,stops_run", [
    ("Error 402 reason: in_flight_budget_exhausted", 2, False),
    ("Error 402 insufficient credits", 1, True),
])
def test_only_an_empty_account_stops_on_402(tmp_path, monkeypatch, message, calls, stops_run):
    from unittest.mock import AsyncMock, MagicMock

    from src.translation import ai_translator as ai
    from src.utils.config import ConfigManager

    class Refused(Exception):
        status_code = 402

    cfg = ConfigManager(config_file=str(tmp_path / "config.json"))
    cfg.translation_settings.ai_retry_count = 1
    translator = ai.OpenAITranslator(api_key="sk-test", config_manager=cfg)
    client = MagicMock()
    client.chat.completions.create = AsyncMock(side_effect=Refused(message))
    monkeypatch.setattr(translator, "_get_client", lambda: client)
    monkeypatch.setattr(ai, "_OPENAI_AVAILABLE", True)
    monkeypatch.setattr(ai, "APIStatusError", Refused)
    monkeypatch.setattr(ai, "_jitter_sleep", lambda *a: 0.01)
    outcome = {}
    monkeypatch.setattr(translator, "_set_call_outcome", lambda **kw: outcome.update(kw))

    asyncio.run(translator._call_api("system", "user"))

    assert client.chat.completions.create.await_count == calls
    assert bool(outcome.get("quota_exceeded")) is stops_run


@pytest.mark.parametrize("engine,floors", [("openrouter", (8, 30, 4096)), ("google", (1, 5, 256))])
def test_sliders_start_at_the_lowest_value_with_an_effect(engine, floors):
    from src.backend.app_backend import AppBackend

    app = SimpleNamespace(config=SimpleNamespace(translation_settings=SimpleNamespace(
        selected_engine=engine, openai_base_url="")))
    names = ("aiConcurrencyMin", "aiSceneLinesMin", "aiMaxTokensMin")
    assert tuple(getattr(AppBackend, n).fget(app) for n in names) == floors
