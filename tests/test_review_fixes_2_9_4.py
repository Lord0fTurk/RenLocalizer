# -*- coding: utf-8 -*-
"""Regression tests for the verified findings of the 2.9.3 code review."""
from __future__ import annotations

import textwrap
from pathlib import Path

from src.core.ai_translator import _parse_scene_batch
from src.core.pipeline.extraction import merge_tl_content
from src.core.pipeline.saving import manage_runtime_hook
from src.core.runtime_hook_template import render_runtime_hook
from src.utils.config import ConfigManager


def _hook_function(name: str, end_marker: str, namespace: dict):
    rendered = render_runtime_hook("turkish")
    lines = rendered.splitlines()
    start = next(i for i, l in enumerate(lines) if f"def {name}(" in l)
    end = next(i for i, l in enumerate(lines[start:], start) if end_marker in l)
    exec(compile(textwrap.dedent("\n".join(lines[start:end])), "<hook>", "exec"), namespace)
    return namespace[name]


def test_hook_answers_from_the_mru_cache_with_the_translation():
    ns = {
        "_rl_loaded": True,
        "_rl_miss_set": set(),
        "_rl_mru_cache": {"Hello": "Merhaba"},
        "_rl_stats_mru_hits": 0,
        "_rl_prev_say_menu_filter": None,
    }
    say_filter = _hook_function("_rl_say_menu_text_filter", "LAYER 2", ns)
    assert say_filter("Hello") == "Merhaba"      # used to fall back to "Hello"
    assert ns["_rl_stats_mru_hits"] == 1


def test_hook_leaves_numbers_times_and_domains_alone():
    rendered = render_runtime_hook("turkish")
    assert "_rl_fix_punct_spacing" not in rendered
    assert "_rl_punct_space_re" not in rendered


def test_scene_parser_keeps_a_colon_that_belongs_to_the_line():
    response = "[0] Listen: we must go.\n[1] Saat 12:30'da gel."
    parsed = _parse_scene_batch(
        response, 2, ["Ann", "Bob"], ["Listen: we must go.", "Come at 12:30."]
    )
    assert parsed == ["Listen: we must go.", "Saat 12:30'da gel."]


def test_scene_parser_still_drops_a_translated_speaker_label():
    parsed = _parse_scene_batch(
        "[0] Anne: Gel buraya.", 1, ["Mother"], ["Come here."]
    )
    assert parsed == ["Gel buraya."]


def test_scene_parser_without_sources_never_strips_a_colon():
    assert _parse_scene_batch("[0] Dinle: gidelim.", 1, ["Ann"]) == ["Dinle: gidelim."]


def test_the_game_sources_are_never_rewritten():
    from src.core.pipeline import extraction, orchestrator

    assert not hasattr(extraction, "make_source_translatable")
    assert not hasattr(orchestrator.TranslationPipeline, "_make_source_translatable")


NEW_STRINGS = 'translate turkish strings:\n\n    old "Quit"\n    new "Cik"\n\n    old "B"\n    new "C"\n'


def test_merge_keeps_the_indentation_of_every_old_line():
    existing = (
        'translate turkish d1_aaaa:\n\n    e "Selam"\n\n'
        'translate turkish strings:\n\n    old "Start"\n    new "Basla"\n'
    )
    merged = merge_tl_content(existing, NEW_STRINGS, "turkish")
    assert '\nold ' not in merged
    assert merged.count('    old "') == 3


def test_merge_into_a_file_without_a_strings_block_keeps_indentation():
    merged = merge_tl_content('translate turkish d1_aaaa:\n\n    e "Selam"\n', NEW_STRINGS, "turkish")
    assert '\nold ' not in merged
    assert merged.count('    old "') == 2


def test_font_injector_script_survives_a_run(tmp_path: Path):
    proj = tmp_path / "Game"
    game_dir = proj / "game"
    (game_dir / "tl" / "turkish").mkdir(parents=True)
    (game_dir / "tl" / "turkish" / "strings.json").write_text('{"translations": {}}', encoding="utf-8")
    font_script = game_dir / "zzz_renlocalizer_font.rpy"
    font_script.write_text("# font", encoding="utf-8")
    stale = game_dir / "old_renlocalizer_runtime.rpy"
    stale.write_text("# stale", encoding="utf-8")

    cfg = ConfigManager(str(tmp_path / "cfg.json"))
    cfg.translation_settings.enable_runtime_hook = True
    manage_runtime_hook(str(proj), "turkish", cfg, lambda *_: None)

    assert font_script.is_file()
    assert not stale.exists()


def test_rpa_extraction_never_touches_the_unrpa_package():
    root = Path(__file__).resolve().parent.parent
    for name in ("requirements.txt", "constraints-release.txt", "RenLocalizer.spec"):
        assert "unrpa" not in (root / name).read_text(encoding="utf-8").replace("unrpa_adapter", "")

    src = (root / "src" / "utils" / "unrpa_adapter.py").read_text(encoding="utf-8")
    assert "from unrpa" not in src and "import unrpa" not in src


def test_google_close_also_closes_the_bing_fallback():
    import asyncio

    from src.core.translators.google import GoogleTranslator

    closed = []

    class FakeBing:
        async def close(self):
            closed.append(True)

    async def run():
        g = GoogleTranslator()
        g._bing_fallback = FakeBing()
        await g.close()
        return g

    g = asyncio.run(run())
    assert closed == [True]
    assert g._bing_fallback is None


# ── OpenAI parameter drift (T9) ──────────────────────────────────────────────

def _openai(model, base_url=None):
    from src.core.ai_translator import OpenAITranslator

    return OpenAITranslator(api_key="sk-test", model=model, base_url=base_url)


class _Reply:
    def __init__(self, text="ok"):
        class Msg:
            content = text

        class Choice:
            message = Msg()
            finish_reason = "stop"

        self.choices = [Choice()]


class _FakeClient:
    """Records every request; ``refuse`` maps a call number to an error to raise."""

    def __init__(self, refuse=None):
        self.calls = []
        self._refuse = refuse or {}
        outer = self

        class Completions:
            async def create(self, **kwargs):
                outer.calls.append(kwargs)
                err = outer._refuse.get(len(outer.calls))
                if err is not None:
                    raise err
                return _Reply()

        class Chat:
            completions = Completions()

        self.chat = Chat()


def _bad_request(message):
    try:                      # openai 3.x moved from httpx to httpx2
        import httpx2 as httpx
    except ImportError:
        import httpx
    from openai import BadRequestError

    request = httpx.Request("POST", "http://test/v1/chat/completions")
    return BadRequestError(message, response=httpx.Response(400, request=request), body=None)


def _ask(translator, client):
    import asyncio

    translator._client = client
    return asyncio.run(translator._call_api("sys", "hello"))


def test_official_openai_uses_max_completion_tokens_and_keeps_temperature():
    client = _FakeClient()
    assert _ask(_openai("gpt-4o-mini"), client) == "ok"
    sent = client.calls[0]
    assert "max_completion_tokens" in sent and "max_tokens" not in sent
    assert "temperature" in sent


def test_reasoning_models_get_no_temperature():
    for model in ("o3-mini", "o4-mini", "gpt-5", "gpt-5-mini"):
        client = _FakeClient()
        _ask(_openai(model), client)
        assert "temperature" not in client.calls[0], model
    client = _FakeClient()
    _ask(_openai("gpt-5-chat-latest"), client)
    assert "temperature" in client.calls[0]


def test_compatible_servers_keep_the_classic_parameters():
    client = _FakeClient()
    _ask(_openai("llama3", base_url="http://localhost:11434/v1"), client)
    sent = client.calls[0]
    assert "max_tokens" in sent and "max_completion_tokens" not in sent
    assert "temperature" in sent


def test_a_400_about_max_tokens_is_answered_with_the_new_name_once():
    refusal = _bad_request(
        "Unsupported parameter: 'max_tokens' is not supported with this model. "
        "Use 'max_completion_tokens' instead."
    )
    client = _FakeClient(refuse={1: refusal})
    t = _openai("some-model", base_url="http://localhost:1234/v1")
    assert _ask(t, client) == "ok"
    assert "max_tokens" in client.calls[0]
    assert "max_completion_tokens" in client.calls[1] and "max_tokens" not in client.calls[1]
    # learned: the next request goes straight out in the right form
    client.calls.clear()
    _ask(t, client)
    assert "max_completion_tokens" in client.calls[0]


def test_a_400_about_temperature_drops_it_and_remembers():
    refusal = _bad_request(
        "Unsupported value: 'temperature' does not support 0.3 with this model. "
        "Only the default (1) value is supported."
    )
    client = _FakeClient(refuse={1: refusal})
    t = _openai("a-new-model")
    assert _ask(t, client) == "ok"
    assert "temperature" in client.calls[0] and "temperature" not in client.calls[1]
    client.calls.clear()
    _ask(t, client)
    assert "temperature" not in client.calls[0]


# ── Glossary case (T18) ──────────────────────────────────────────────────────

def test_glossary_capitalisation_keeps_the_rest_of_a_multi_word_term():
    from src.core.glossary_manager import preserve_case

    assert preserve_case("Dark Lord", "Karanlık Lord") == "Karanlık Lord"
    assert preserve_case("Dark lord", "karanlık lord") == "Karanlık lord"
    assert preserve_case("DARK LORD", "karanlık lord") == "KARANLIK LORD"
    assert preserve_case("dark lord", "Karanlık Lord") == "Karanlık Lord"


# ── tl_parser: a voice line is not dialogue (Y8) ─────────────────────────────

VOICED = (
    'translate turkish d1_aaaa:\n\n'
    '    # voice "v1.ogg"\n'
    '    # e "Hello there"\n'
    '    voice "v1.ogg"\n'
    '    e ""\n\n'
    'translate turkish d2_bbbb:\n\n'
    '    # e "Plain line"\n'
    '    e ""\n'
)


def test_a_voice_statement_is_never_read_as_a_translation(tmp_path: Path):
    from src.core.tl_parser import TLParser

    path = tmp_path / "a.rpy"
    path.write_bytes(VOICED.encode("utf-8"))
    parser = TLParser()
    tl_file = parser.parse_file(str(path))

    assert [(e.character, e.original_text) for e in tl_file.entries] == [("e", "Plain line")]

    translations = {e.translation_id: "Düz satır" for e in tl_file.entries}
    rewritten = parser.update_translations(tl_file, translations)
    assert '    voice "v1.ogg"\n' in rewritten            # untouched
    assert 'voice "' + "Düz" not in rewritten
    assert '    e "Düz satır"' in rewritten


# ── LibreTranslate: a line that still lacks its tags is not a success (T8) ───

class _LibreResp:
    status = 200

    async def json(self, **kwargs):
        return {"translatedText": ["Merhaba dünya"]}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _LibreSession:
    def post(self, *args, **kwargs):
        return _LibreResp()


def test_libretranslate_does_not_report_success_when_tags_are_still_missing(monkeypatch):
    import asyncio

    from src.core.translators import services
    from src.core.translators.base import TranslationRequest

    t = services.LibreTranslateTranslator(base_url="http://localhost:5000")

    async def session():
        return _LibreSession()

    monkeypatch.setattr(t, "_get_session", session)
    # The repair step gives up: the answer keeps no tag at all.
    monkeypatch.setattr(services, "inject_missing_placeholders", lambda restored, *a, **k: "Merhaba dünya")

    req = TranslationRequest(text="Hello {i}world{/i}", source_lang="en", target_lang="tr", engine=services.TranslationEngine.LIBRETRANSLATE)
    result = asyncio.run(t.translate_batch([req]))[0]
    assert result.success is False


def test_glossary_file_is_written_atomically(tmp_path, monkeypatch):
    import json

    import src.utils.path_manager as path_manager
    from src.utils.config import ConfigManager

    monkeypatch.setattr(path_manager, "get_data_path", lambda: tmp_path)
    cfg = ConfigManager()
    cfg.glossary = {"Dark Lord": "Karanlık Lord"}
    assert cfg.save_glossary() is True
    target = cfg.data_dir / cfg.translation_settings.glossary_file
    assert json.loads(target.read_text(encoding="utf-8")) == {"Dark Lord": "Karanlık Lord"}
    assert not list(cfg.data_dir.glob("*.tmp"))


# ── DeepL (T7) ───────────────────────────────────────────────────────────────

class _DeepLResp:
    def __init__(self, status, payload):
        self.status = status
        self._payload = payload

    async def json(self, **kwargs):
        return self._payload

    async def text(self):
        return "bad"

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _DeepLSession:
    def __init__(self, replies):
        self.replies = list(replies)
        self.sent = []

    def post(self, url, data=None, **kwargs):
        self.sent.append(data)
        return self.replies.pop(0)


def _deepl(monkeypatch, replies):
    from src.core.translators import services

    t = services.DeepLTranslator(api_key="key:fx")
    session = _DeepLSession(replies)

    async def get_session():
        return session

    monkeypatch.setattr(t, "_get_session", get_session)
    return t, session


def _deepl_request(text):
    from src.core.translators.base import TranslationEngine, TranslationRequest

    return TranslationRequest(text=text, source_lang="en", target_lang="tr", engine=TranslationEngine.DEEPL)


def test_deepl_traditional_chinese_is_not_sent_as_simplified():
    from src.core.translators.services import DeepLTranslator

    t = DeepLTranslator(api_key="k")
    assert t._map_lang("zh-tw", is_target=True) == "ZH-HANT"
    assert t._map_lang("zh-cn", is_target=True) == "ZH"


def test_deepl_escapes_markup_characters_and_gives_them_back(monkeypatch):
    import asyncio

    reply = _DeepLResp(200, {"translations": [{"text": "Tom &amp; Jerry, 5 &lt; 10"}]})
    t, session = _deepl(monkeypatch, [reply])
    result = asyncio.run(t.translate_batch([_deepl_request("Tom & Jerry, 5 < 10")]))[0]

    assert "Tom &amp; Jerry, 5 &lt; 10" in session.sent[0]["text"][0]   # what DeepL's XML parser needs
    assert result.translated_text == "Tom & Jerry, 5 < 10"


def test_deepl_does_not_retry_a_request_it_will_always_refuse(monkeypatch):
    import asyncio

    t, session = _deepl(monkeypatch, [_DeepLResp(400, {"message": "bad"}), _DeepLResp(400, {"message": "bad"})])
    result = asyncio.run(t.translate_batch([_deepl_request("Hello")]))[0]

    assert result.success is False
    assert len(session.sent) == 1


# ── Project id and line splitting (R16, P14) ────────────────────────────────

def test_a_hostile_save_directory_cannot_leave_the_data_folder(tmp_path: Path):
    from src.utils.path_manager import get_project_id

    game = tmp_path / "Game" / "game"
    game.mkdir(parents=True)
    (game / "options.rpy").write_text(
        'define config.save_directory = "..\\\\..\\\\evil/x"\n', encoding="utf-8"
    )
    project_id = get_project_id(str(tmp_path / "Game"))
    assert ".." not in project_id and "/" not in project_id and "\\" not in project_id


def test_an_ordinary_save_directory_keeps_its_id(tmp_path: Path):
    from src.utils.path_manager import get_project_id

    game = tmp_path / "Game" / "game"
    game.mkdir(parents=True)
    (game / "options.rpy").write_text('define config.save_directory = "MyGame-1700000000"\n', encoding="utf-8")
    assert get_project_id(str(tmp_path / "Game")) == "renpy_MyGame-1700000000"


def test_parser_splits_lines_like_renpy(tmp_path: Path):
    from src.core.parser import RenPyParser

    script = tmp_path / "s.rpy"
    script.write_bytes('e "one\u2028still line one"\r\ne "two"\n'.encode("utf-8"))
    lines = RenPyParser()._read_file_lines(script)
    assert lines == ['e "one\u2028still line one"', 'e "two"']


def test_clearing_the_cache_needs_a_second_click():
    import json

    root = Path(__file__).resolve().parent.parent
    qml = (root / "src" / "gui" / "qml" / "pages" / "SettingsPage.qml").read_text(encoding="utf-8")
    start = qml.index("id: clearTmButton")
    block = qml[start:start + 1400]
    assert block.index("if (!armed)") < block.index("appBackend.clearTranslationCache()")
    for locale in (root / "locales").glob("*.json"):
        assert json.loads(locale.read_text(encoding="utf-8")).get("clear_tm_confirm"), locale.name


# ── Settings reach the disk without a clean exit (U4) ───────────────────────

def test_autosave_writes_a_changed_setting_once(tmp_path, monkeypatch):
    import json

    import src.utils.path_manager as path_manager
    from src.utils.config import ConfigManager

    monkeypatch.setattr(path_manager, "get_data_path", lambda: tmp_path)
    ConfigManager().save_if_changed()                     # first start writes the file
    cfg = ConfigManager()
    assert cfg.save_if_changed() is False                 # nothing changed since load

    cfg.translation_settings.max_concurrent_threads = 3
    assert cfg.save_if_changed() is True
    on_disk = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert on_disk["translation_settings"]["max_concurrent_threads"] == 3
    assert cfg.save_if_changed() is False                 # already written


def test_autosave_never_overwrites_a_file_it_could_not_read(tmp_path, monkeypatch):
    import src.utils.path_manager as path_manager
    from src.utils.config import ConfigManager

    monkeypatch.setattr(path_manager, "get_data_path", lambda: tmp_path)
    (tmp_path / "config.json").write_bytes(b"{ not json")
    cfg = ConfigManager()
    cfg.translation_settings.max_concurrent_threads = 3

    assert cfg.save_if_changed() is False
    assert (tmp_path / "config.json").read_bytes() == b"{ not json"


def test_progress_bar_is_one_slice_per_stage_and_never_runs_back():
    root = Path(__file__).resolve().parent.parent
    main = (root / "src" / "gui" / "qml" / "Main.qml").read_text(encoding="utf-8")
    # parsing ends at 40, saving starts at 90: translating owns what is between
    assert '"parsing": 40' in main and '"saving": 90' in main
    assert "0.40 + 0.50 * Math.min(1, current / total)" in main
    assert "pageDashboard.progressBar.value = current / total" not in main


def test_progress_line_holds_only_the_count_and_the_time_left():
    """The source line used to share one label with them and pushed both out of view."""
    root = Path(__file__).resolve().parent.parent
    main = (root / "src" / "gui" / "qml" / "Main.qml").read_text(encoding="utf-8")
    page = (root / "src" / "gui" / "qml" / "pages" / "DashboardPage.qml").read_text(encoding="utf-8")
    assert "progressLabel.text" not in main + page
    assert "progressLabel.done = current" in main and "progressLabel.timeLeft = timeLeftText(" in main


def test_monospace_font_is_a_single_family_name():
    root = Path(__file__).resolve().parent.parent
    for path in (root / "src" / "gui" / "qml").rglob("*.qml"):
        assert "'Courier New'" not in path.read_text(encoding="utf-8"), path.name


# ── The default target language follows the system, not Turkish (U8) ────────

def _detect(monkeypatch, value):
    from src.utils import config

    monkeypatch.setenv("RENLOCALIZER_TARGET_LANG", value)
    return config.detect_system_target_language.__wrapped__()


def test_target_language_follows_the_system_language(monkeypatch):
    assert _detect(monkeypatch, "de_DE.UTF-8") == "de"
    assert _detect(monkeypatch, "pt_BR") == "pt"
    assert _detect(monkeypatch, "ja") == "ja"
    assert _detect(monkeypatch, "tr_TR") == "tr"


def test_chinese_and_aliases_pick_the_right_variant(monkeypatch):
    assert _detect(monkeypatch, "zh_CN") == "zh-CN"
    assert _detect(monkeypatch, "zh_TW") == "zh-TW"
    assert _detect(monkeypatch, "nb_NO") == "no"


def test_an_unknown_system_language_falls_back_to_english(monkeypatch):
    from src.utils import config

    # nothing else on the machine may answer before English does
    monkeypatch.setattr(config.locale, "getlocale", lambda *a, **k: (None, None))
    for var in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        monkeypatch.delenv(var, raising=False)
    assert _detect(monkeypatch, "xx_YY") == "en"


def test_the_renpy_name_of_the_default_language_is_not_hardcoded(monkeypatch):
    from src.utils import config

    monkeypatch.setenv("RENLOCALIZER_TARGET_LANG", "es_ES")
    config.detect_system_target_language.cache_clear()
    try:
        assert config.ConfigManager.default_renpy_language() == "spanish"
    finally:
        monkeypatch.setenv("RENLOCALIZER_TARGET_LANG", "tr")
        config.detect_system_target_language.cache_clear()


def test_glossary_capitalisation_follows_the_target_language():
    from src.core.glossary_manager import preserve_case

    assert preserve_case("Istanbul", "istanbul", "tr") == "İstanbul"
    assert preserve_case("Istanbul", "istanbul", "turkish") == "İstanbul"
    assert preserve_case("ISTANBUL", "istanbul", "az") == "İSTANBUL"
    assert preserve_case("Istanbul", "istanbul", "de") == "Istanbul"     # no dotted i elsewhere
    assert preserve_case("Istanbul", "istanbul") == "Istanbul"           # language unknown: neutral


def test_the_pipeline_tells_the_glossary_which_language_it_writes():
    from src.core.output_formatter import RenPyOutputFormatter

    formatter = RenPyOutputFormatter()
    formatter.target_language = "tr"
    assert formatter.apply_glossary("Gidiyorum.", {"Gidiyorum": "istanbul"}, original_text="x") == "İstanbul."


# ── The hook still loads on Ren'Py 7 (Python 2.7) (Y4) ──────────────────────

def test_runtime_hook_uses_nothing_that_python_2_lacks():
    import ast
    import re

    rendered = render_runtime_hook("turkish")
    blocks = re.split(r"^init (?:-?\d+) python:\n", rendered, flags=re.M)[1:]
    assert blocks
    forbidden_attrs = {"casefold", "isascii", "removeprefix", "removesuffix"}
    forbidden_kwargs = {"exist_ok", "flush", "sort_keys"}
    problems = []
    for block in blocks:
        tree = ast.parse(textwrap.dedent(block))
        for node in ast.walk(tree):
            kind = type(node).__name__
            if kind in {"JoinedStr", "NamedExpr", "AnnAssign", "Nonlocal", "YieldFrom", "AsyncFunctionDef", "MatMult"}:
                problems.append((kind, node.lineno))
            if isinstance(node, ast.FunctionDef) and (node.args.kwonlyargs or node.args.posonlyargs or node.returns):
                problems.append(("signature", node.lineno))
            if isinstance(node, ast.Raise) and node.cause:
                problems.append(("raise from", node.lineno))
            if isinstance(node, ast.Call):
                if any(k.arg in forbidden_kwargs for k in node.keywords):
                    problems.append(("keyword", node.lineno))
                if isinstance(node.func, ast.Name) and node.func.id == "super" and not node.args:
                    problems.append(("super()", node.lineno))
            # str.casefold exists once, inside the helper that falls back to lower()
            if isinstance(node, ast.Attribute) and node.attr in forbidden_attrs:
                problems.append((node.attr, node.lineno))
    # the only casefold/lower fallback lives in _rl_casefold
    assert [p for p in problems if p[0] != "casefold"] == []
    assert len([p for p in problems if p[0] == "casefold"]) == 1


def test_hook_helpers_behave_like_the_calls_they_replace():
    ns = {}
    rendered = render_runtime_hook("turkish")
    lines = rendered.splitlines()
    start = next(i for i, l in enumerate(lines) if "def _rl_casefold(" in l)
    end = next(i for i, l in enumerate(lines[start:], start) if "_rl_text_types = (str,)" in l) + 1
    ns["_rl_os"] = __import__("os")
    exec(compile(textwrap.dedent("\n".join(lines[start:end])), "<hook>", "exec"), ns)

    assert ns["_rl_casefold"]("StraSSe") == "strasse"
    assert ns["_rl_is_ascii"]("plain") is True and ns["_rl_is_ascii"]("café") is False
    assert ns["_rl_text_types"] == (str,)


# ── Thinking is off by default for every AI engine ──────────────────────────

def test_openai_reasoning_models_start_with_the_lowest_effort():
    client = _FakeClient()
    _ask(_openai("gpt-5-mini"), client)
    assert client.calls[0]["reasoning_effort"] == "none"

    client = _FakeClient()
    _ask(_openai("gpt-4o-mini"), client)                    # not a reasoning model
    assert "reasoning_effort" not in client.calls[0]

    client = _FakeClient()
    _ask(_openai("gpt-5", base_url="http://localhost:1234/v1"), client)   # someone else's server
    assert "reasoning_effort" not in client.calls[0]


def test_a_refused_effort_steps_up_one_value_at_a_time_then_gives_up():
    refusal = lambda value: _bad_request(f"Unsupported value: 'reasoning_effort' does not support '{value}'")
    client = _FakeClient(refuse={1: refusal("none"), 2: refusal("minimal"), 3: refusal("low")})
    t = _openai("o4-mini")
    assert _ask(t, client) == "ok"
    sent = [c.get("reasoning_effort") for c in client.calls]
    assert sent == ["none", "minimal", "low", None]
    client.calls.clear()
    _ask(t, client)
    assert "reasoning_effort" not in client.calls[0]            # learned


def test_local_models_are_asked_not_to_think():
    from src.core.ai_translator import LocalLLMTranslator

    body = LocalLLMTranslator(api_key="none", model="qwen3")._provider_extra_body()
    assert body["reasoning_effort"] == "none"
    assert body["chat_template_kwargs"] == {"enable_thinking": False}


def _gemini_thinking(model):
    from src.core import ai_translator

    cfg = ai_translator._build_gemini_thinking_config(model)
    return None if cfg is None else (cfg.thinking_budget, str(cfg.thinking_level.value) if cfg.thinking_level else None)


def test_gemini_thinking_follows_what_each_family_allows():
    pytest = __import__("pytest")
    from src.core import ai_translator

    if ai_translator._GEMINI_MODE != "google_genai":
        pytest.skip("google-genai is not installed")
    assert _gemini_thinking("gemini-2.5-flash") == (0, None)
    assert _gemini_thinking("gemini-2.5-flash-lite") == (0, None)
    assert _gemini_thinking("gemini-2.5-pro") == (128, None)          # cannot be turned off
    assert _gemini_thinking("gemini-3-flash-preview") == (None, "MINIMAL")
    assert _gemini_thinking("gemini-3.1-pro-preview") == (None, "LOW")  # Pro has no "minimal"
    assert _gemini_thinking("gemini-1.5-flash") is None


def test_gemini_retries_without_thinking_when_the_model_refuses_it():
    import asyncio

    pytest = __import__("pytest")
    from src.core import ai_translator

    if ai_translator._GEMINI_MODE != "google_genai":
        pytest.skip("google-genai is not installed")

    calls = []

    class Models:
        async def generate_content(self, model, contents, config):
            calls.append(config)
            if len(calls) == 1:
                raise RuntimeError("400 INVALID_ARGUMENT: Budget 0 is invalid. This model only works in thinking mode.")

            class Reply:
                text = " ok "

            return Reply()

    class Aio:
        models = Models()

    class Client:
        aio = Aio()

    t = ai_translator.GeminiTranslator(api_key="key", model="gemini-flash-latest")
    t._client = Client()
    assert asyncio.run(t._generate("hi", "sys", 256, 0.3)) == "ok"
    assert calls[0].thinking_config is not None
    assert calls[1].thinking_config is None
    assert t._thinking_rejected is True


def test_hybrid_is_the_mode_that_carries_the_recommended_badge():
    root = Path(__file__).resolve().parent.parent
    qml = (root / "src" / "gui" / "qml" / "pages" / "SettingsPage.qml").read_text(encoding="utf-8")
    hybrid = qml.index("btnHybridMode")
    native = qml.index("btnNativeMode")
    badge = qml.index('"badge_recommended"')
    assert qml.count('"badge_recommended"') == 1
    assert hybrid < badge < native                       # inside the hybrid button, before the native one
    assert ConfigManager().translation_settings.output_mode == "hybrid"
