"""AI requests run in parallel: a refused setting must cost no line of the first wave."""
import asyncio
import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.translation import ai_translator as ai


def _bad_request(message):
    try:  # openai 3.x moved from httpx to httpx2
        import httpx2 as httpx
    except ImportError:
        import httpx
    from openai import BadRequestError

    request = httpx.Request("POST", "http://test/v1/chat/completions")
    return BadRequestError(message, response=httpx.Response(400, request=request), body=None)


def _run(translator, refuse, count):
    """Send *count* requests at once; returns their answers and the fields of every call."""
    calls = []

    async def create(**kwargs):
        calls.append(kwargs)
        await asyncio.sleep(0.01)  # all first requests are out before one is answered
        message = refuse(kwargs)
        if message:
            raise _bad_request(message)
        return SimpleNamespace(choices=[SimpleNamespace(
            finish_reason="stop", message=SimpleNamespace(content="ok"))])

    translator._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    async def wave():
        return await asyncio.wait_for(
            asyncio.gather(*(translator._call_api("sys", "hi") for _ in range(count))), 20)

    return asyncio.run(wave()), calls


def _compatible():
    return ai.OpenAITranslator(api_key="k", model="m", base_url="https://proxy.example/v1")


def _refuse_effort(sent):
    if sent.get("reasoning_effort") == "none":
        return "Unsupported value: 'reasoning_effort' does not support 'none'"


def _refuse_temperature(sent):
    if "temperature" in sent:
        return "Unsupported value: 'temperature' does not support 0.3"


def _refuse_max_tokens(sent):
    if "max_tokens" in sent:
        return "Unsupported parameter: 'max_tokens' is not supported. Use 'max_completion_tokens' instead."


def _refuse_extra_body(sent):
    if sent.get("extra_body"):
        return "Reasoning is mandatory for this endpoint and cannot be disabled."


@pytest.mark.parametrize("build,refuse", [
    (lambda: ai.OpenAITranslator(api_key="k", model="gpt-5"), _refuse_effort),
    (_compatible, _refuse_temperature),
    (_compatible, _refuse_max_tokens),
    (lambda: ai.OpenRouterTranslator(api_key="k"), _refuse_extra_body),
    (lambda: ai.LocalLLMTranslator(), _refuse_extra_body),
])
def test_every_parallel_request_survives_a_refused_setting(build, refuse):
    translator = build()
    answers, calls = _run(translator, refuse, 8)
    assert answers == ["ok"] * 8
    assert len(calls) == 16  # each request is repeated once, no back and forth
    answers, calls = _run(translator, refuse, 1)
    assert answers == ["ok"] and len(calls) == 1  # learned


def test_parallel_refusals_move_the_reasoning_effort_one_step_only():
    translator = ai.OpenAITranslator(api_key="k", model="gpt-5")
    _run(translator, _refuse_effort, 8)
    assert translator._reasoning_effort() == "minimal"


def test_a_server_that_refuses_both_limit_names_does_not_loop():
    def refuse(sent):
        return "Unsupported parameter: 'max_tokens' / 'max_completion_tokens'"

    answers, calls = _run(_compatible(), refuse, 3)
    assert answers == [None] * 3 and len(calls) < 20


def test_a_400_with_another_cause_keeps_the_provider_fields():
    translator = ai.OpenRouterTranslator(api_key="k")
    answers, _calls = _run(translator, lambda sent: "context length exceeded", 4)
    assert answers == [None] * 4
    assert translator._provider_body_rejected is False


def test_parallel_gemini_requests_survive_a_refused_thinking_setting():
    if ai._GEMINI_MODE != "google_genai":
        pytest.skip("google-genai is not installed")

    async def generate_content(model, contents, config):
        await asyncio.sleep(0.01)
        if config.thinking_config is not None:
            raise RuntimeError("400 INVALID_ARGUMENT: thinking level is not supported")
        return SimpleNamespace(text="ok")

    translator = ai.GeminiTranslator(api_key="k", model="gemini-3-pro")
    translator._client = SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))

    async def wave():
        return await asyncio.gather(*(translator._generate("hi", "sys", 256, 0.3) for _ in range(3)))

    assert asyncio.run(wave()) == ["ok"] * 3


def test_the_rate_limit_window_starts_at_the_first_429(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(ai, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    translator = ai.OpenRouterTranslator(api_key="k")

    clock[0] += 3600  # long file preparation before the first request
    assert translator._note_rate_limit() == 0
    for _ in range(5):
        clock[0] += 70
        limited_for = translator._note_rate_limit()
    assert limited_for >= ai.RATE_LIMIT_GIVE_UP_SECONDS

    clock[0] += 3600  # idle editor: the old 429 says nothing any more
    assert translator._note_rate_limit() == 0
    translator._cooldown_until = clock[0] + 600  # the provider asked for this pause
    clock[0] += 610
    assert translator._note_rate_limit() == 610


def test_a_success_ends_the_rate_limit_window():
    translator = ai.OpenRouterTranslator(api_key="k")
    translator._rate_limited_since = time.monotonic() - 1000
    _run(translator, lambda sent: None, 1)
    assert translator._rate_limited_since is None


def test_every_locale_has_every_english_key():
    def keys(node, prefix=""):
        found = set()
        for name, value in node.items():
            found |= keys(value, f"{prefix}{name}.") if isinstance(value, dict) else {prefix + name}
        return found

    folder = Path(__file__).resolve().parent.parent / "locales"
    english = keys(json.loads((folder / "en.json").read_text(encoding="utf-8")))
    for path in sorted(folder.glob("*.json")):
        missing = english - keys(json.loads(path.read_text(encoding="utf-8")))
        assert not missing, f"{path.name}: {sorted(missing)[:10]}"


@pytest.mark.parametrize("message", ["response_format json_schema is not supported", "Bad request"])
def test_a_refused_json_schema_keeps_thinking_off(message):
    calls = []

    async def create(**kwargs):
        calls.append(kwargs)
        if "response_format" in kwargs:
            raise _bad_request(message)
        return SimpleNamespace(choices=[SimpleNamespace(
            finish_reason="stop", message=SimpleNamespace(content="ok"))])

    translator = ai.LocalLLMTranslator(model="qwen3")
    translator._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    assert asyncio.run(translator._call_api("sys", "hi", use_json_schema=True)) == "ok"
    assert translator._provider_body_rejected is False
    asyncio.run(translator._call_api("sys", "hi"))
    assert calls[-1]["extra_body"]["reasoning_effort"] == "none"
