"""The shared translate step, without any game (src/pipeline/line_translator.py)."""

from unittest.mock import MagicMock

import pytest

from src.games.base import Line, RunContext
from src.games.guard import NoGuard
from src.pipeline.line_translator import LineTranslator
from src.translation import TranslationEngine, TranslationManager, TranslationResult
from src.translation.base import BaseTranslator
from src.utils.config import ConfigManager, TranslationSettings


class CodeGuard(NoGuard):
    """A made-up game whose only code is \\N."""

    prompt_context = "a test game"
    token_marker = "MARK"

    def protect(self, text, mode="token"):
        return (text.replace("\\N", "⟦MARK_0⟧"), {"⟦MARK_0⟧": "\\N"}) if "\\N" in text else (text, {})

    def problem(self, original, translated):
        return "code_missing" if original.count("\\N") != translated.count("\\N") else None


class FakeEngine(BaseTranslator):
    def __init__(self, answer, **flags):
        super().__init__()
        self.answer, self.flags, self.sent = answer, flags, []

    async def translate_single(self, request):
        self.sent.append(request.text)
        text = self.answer(request.text)
        if text is None:
            return TranslationResult(request.metadata["original_text"], "", "en", "tr", request.engine, False,
                                     error="engine down", metadata=request.metadata, **self.flags)
        text = request.guard.restore(text, request.metadata["placeholders"])
        return TranslationResult(request.metadata["original_text"], text, "en", "tr", request.engine, True,
                                 metadata=request.metadata)

    def get_supported_languages(self):
        return {}


@pytest.fixture
def run(tmp_path):
    def _run(texts, answer=lambda t: "TR " + t, *, guard=None, glossary=None, flags=None, cached=None, editor=False, **options):
        settings = TranslationSettings()
        settings.request_delay = 0
        settings.max_batch_size = options.pop("batch", 100)
        config = MagicMock(spec=ConfigManager)
        config.translation_settings, config.data_dir = settings, str(tmp_path)
        config.glossary = dict(glossary or {})
        config.get_log_text.side_effect = lambda key, *a, **k: f"[{key}]"
        engine = FakeEngine(answer, **(flags or {}))
        manager = TranslationManager(config_manager=config)
        manager.add_translator(TranslationEngine.GOOGLE, engine)
        cache_file = tmp_path / "cache" / "translation_cache.json"
        for text, done in (cached or {}).items():
            manager._cache[("google", "en", "tr", text)] = TranslationResult(
                text, done, "en", "tr", TranslationEngine.GOOGLE, True)
        if cached:
            cache_file.parent.mkdir()
            manager.save_cache(str(cache_file))
        lines = [t if isinstance(t, Line) else Line(id=f"L{i}", text=t) for i, t in enumerate(texts)]
        ctx = RunContext(path=tmp_path, source_lang="en", target_lang="tr",
                         engine=TranslationEngine.GOOGLE, config=config, guard=guard or CodeGuard(),
                         **{k: options.pop(k) for k in ("cancelled", "log", "progress", "line_done") if k in options})
        translator = LineTranslator(manager, ctx, cache_file, **options)
        if editor:      # as the editor does it: a new app session, the lines' own cache left out
            manager._cache.clear()
            with manager.bypass_cache():
                return translator.translate(lines), engine, config
        outcome = translator.translate(lines)
        return outcome, engine, config
    return _run


def test_every_line_is_translated_by_id(run):
    outcome, engine, _ = run(["Good morning.", "Hello \\N there"])
    assert outcome.translations == {"L0": "TR Good morning.", "L1": "TR Hello \\N there"}
    assert not (outcome.rejected or outcome.failed or outcome.unchanged or outcome.not_reached)


def test_cached_lines_never_reach_the_engine(run):
    outcome, engine, _ = run(["Cached line", "New line"], cached={"Cached line": "Hazır"})
    assert outcome.translations == {"L0": "Hazır", "L1": "TR New line"}
    assert engine.sent == ["New line"]
    assert outcome.counts["cache_hits"] == 1


def test_rejected_line_keeps_the_original_and_reason(run):
    outcome, _, _ = run(["Hello \\N there"], lambda t: "Merhaba")
    assert outcome.translations == {"L0": "Hello \\N there"}
    assert outcome.rejected == {"L0": "code_missing"}
    assert outcome.rejected_texts == {"L0": "Merhaba"}


def test_failed_lines_are_not_reported_as_translated(run):
    outcome, _, _ = run(["One line", "Two lines"], lambda t: None if "One" in t else "TR " + t)
    assert outcome.failed == {"L0"} and "L0" not in outcome.translations
    assert "engine down" in outcome.first_error


def test_stop_returns_finished_lines_and_not_reached(run):
    seen = []
    outcome, _, _ = run([f"Line number {i}" for i in range(6)], batch=2, cancelled=lambda: len(seen) >= 1,
                        line_done=lambda *a: seen.append(a))
    assert set(outcome.translations) == {"L0", "L1"}
    assert outcome.not_reached == {"L2", "L3", "L4", "L5"} and outcome.stopped


def test_rate_limit_stop_is_not_reported_as_complete(run):
    outcome, _, _ = run([f"Line number {i}" for i in range(4)], lambda t: None, batch=2, flags={"quota_exceeded": True})
    assert outcome.stop_reason == "quota" and outcome.stopped
    assert outcome.not_reached == {"L2", "L3"}


def test_same_text_in_two_lines_is_sent_once_and_returned_twice(run):
    outcome, engine, _ = run(["Same text here", "Same text here"])
    assert outcome.translations == {"L0": "TR Same text here", "L1": "TR Same text here"}
    assert engine.sent == ["Same text here"]


def test_glossary_terms_survive_for_a_non_renpy_guard(run):
    outcome, engine, _ = run(["The Holy Blade shines \\N"], glossary={"Holy Blade": "Kutsal Kılıç"})
    assert "Kutsal Kılıç" in outcome.translations["L0"] and "\\N" in outcome.translations["L0"]
    assert "Holy Blade" not in engine.sent[0]


def test_names_are_protected_for_the_run_only(run):
    lines = [Line(id="a", text="Rose waved at Hunter.", speaker="Hunter")]
    outcome, engine, config = run(lines, protected_names=lambda lines: {"Rose"})
    assert "Rose" not in engine.sent[0] and "Hunter" not in engine.sent[0]
    assert outcome.translations["a"] == "TR Rose waved at Hunter."
    assert config.glossary == {}


def test_lines_the_game_leaves_out_are_not_sent(run):
    outcome, engine, _ = run(["audio/bgm.ogg", "Real text here"], keep_line=lambda line: "/" not in line.text)
    assert engine.sent == ["Real text here"]
    assert outcome.counts["filtered_technical"] == 1 and "L0" not in outcome.translations


def test_nothing_to_send_is_not_a_failure(run):
    outcome, engine, _ = run(["a/b"], keep_line=lambda line: False)
    assert outcome.translations == {} and outcome.counts["sent"] == 0 and not outcome.failed


def test_a_split_line_is_sent_in_parts_and_joined(run):
    from src.games.guard import SplitPlan

    class SplitGuard(CodeGuard):
        def split(self, text):
            if "|" not in text:
                return None
            return SplitPlan(parts=text.split("|"), join=lambda parts: "|".join(parts), label="Pipe")

    outcome, engine, _ = run(["First half|Second half"], guard=SplitGuard())
    assert sorted(engine.sent) == ["First half", "Second half"]
    assert outcome.translations == {"L0": "TR First half|TR Second half"}
    assert outcome.segments == {"First half": "TR First half", "Second half": "TR Second half"}



# ── Japanese, Chinese or Korean left in the answer ───────────────────────

def _answers(*texts):
    queue = list(texts)
    return lambda _text: queue.pop(0) if len(queue) > 1 else queue[0]


def test_an_answer_with_source_script_left_is_asked_again(run):
    outcome, engine, _ = run(["今日はいい天気ですね。"], _answers("Bugün hava いい", "Bugün hava güzel."))
    assert outcome.translations == {"L0": "Bugün hava güzel."}
    assert len(engine.sent) == 2


def test_a_retry_that_is_no_better_keeps_the_first_answer(run):
    outcome, engine, _ = run(["今日はいい天気ですね。"], _answers("Bugün hava いい", "今日はいい天気 bugün"))
    assert outcome.translations == {"L0": "Bugün hava いい"}
    assert len(engine.sent) == 2 and not outcome.rejected


@pytest.mark.parametrize("text, answer", [
    ("今日はいい天気ですね。", "Bugün hava güzel."),          # nothing left
    ("Smile (ノ°ο°)ノ now", "Şimdi gülümse (ノ°ο°)ノ"),      # an emoticon, not Japanese text
])
def test_a_clean_answer_is_not_asked_twice(text, answer, run):
    _, engine, _ = run([text], lambda _t: answer)
    assert len(engine.sent) == 1


def test_a_glossary_term_written_in_japanese_is_not_leftover(run):
    _, engine, _ = run(["勇者が来た。"], lambda t: t.replace("が来た。", " geldi.") if "勇者" not in t else "勇者 geldi.",
                       glossary={"勇者": "勇者"})
    assert len(engine.sent) == 1


def test_a_speaker_that_is_translatable_text_is_not_protected(run):
    lines = [Line(id="L0", text="Old Man"), Line(id="L1", text="Old Man, wake up.", speaker="Old Man",
                                                    protect_speaker=False)]
    outcome, engine, _ = run(lines, lambda t: t.replace("Old Man", "Yaşlı Adam"))
    assert outcome.translations["L0"] == "Yaşlı Adam"


# ── One form for each name ──────────────────────────────────────────────

def _spoken(speaker, *texts, others=()):
    lines = [Line(id=f"S{i}", text=text, speaker=speaker, protect_speaker=False) for i, text in enumerate(texts)]
    return lines + [Line(id=f"O{i}", text=text) for i, text in enumerate(others)]


def test_a_proper_name_of_a_translatable_speaker_is_kept(run):
    lines = _spoken("Rain", "I will go now.", others=["Wait for me, Rain."])
    outcome, _, _ = run(lines, lambda t: t.replace("Rain", "Yağmur"))
    assert outcome.translations["O0"] == "Wait for me, Rain."


@pytest.mark.parametrize("speaker, other", [
    ("Mayor", "Ask the Mayor about the mayor house."),   # also a common word
    ("Old Man", "I saw the Old Man there."),             # a description
    ("Dimon", "Dimon is here."),                         # nothing shows it is a name
])
def test_a_speaker_that_may_be_a_word_is_left_to_the_engine(speaker, other, run):
    outcome, _, _ = run(_spoken(speaker, "Good evening.", others=[other]),
                        lambda t: t.replace(speaker, "XX"))
    assert outcome.translations["O0"] == other.replace(speaker, "XX")


def _japanese(answers):
    """The engine romanizes the name differently each time it is asked."""
    queue = list(answers)

    def answer(text):
        if text == "さくら":
            return queue.pop(0)
        return text.replace("さくら", "Sakuraa")
    return answer


def test_a_japanese_name_is_translated_once_and_used_everywhere(run):
    lines = [Line(id="L0", text="さくらは来た", speaker="さくら"), Line(id="L1", text="さくらだ")]
    outcome, engine, _ = run(lines, _japanese(["Sakura."]))
    assert engine.sent[0] == "さくら"
    assert outcome.translations["L0"].startswith("Sakura") and "Sakuraa" not in outcome.translations["L0"]
    assert outcome.translations["L1"].startswith("Sakura") and "Sakuraa" not in outcome.translations["L1"]


@pytest.mark.parametrize("reply", ["", "さくら", "Sakura is a girl who\nlives here"])
def test_an_unusable_answer_for_a_name_pins_nothing(reply, run):
    lines = [Line(id="L0", text="さくらは来た", speaker="さくら")]
    outcome, _, _ = run(lines, _japanese([reply]))
    assert outcome.translations["L0"] == "Sakuraaは来た"


def test_the_users_own_term_wins_and_the_setting_turns_it_off(run):
    lines = [Line(id="L0", text="さくらは来た", speaker="さくら")]
    _, engine, _ = run(lines, _japanese(["Sakura"]), glossary={"さくら": "Sakurako"})
    assert "さくら" not in engine.sent


@pytest.mark.parametrize("name, text, japanese, touched", [
    ("少女", "美少女だ。", True, False),              # another word that ends in it
    ("少女", "あの少女だ。", True, True),
    ("田中", "田中先生だ。", True, True),             # a title follows a name
    ("アルス", "アルスター城", True, False),
    ("アルス", "アルス・フォンは", True, True),
    ("민수", "김민수가", False, False),
    ("민수", "민수는", False, True),                  # a particle follows a name
    ("小明", "我看见小明了", False, True),            # Chinese shows no word borders
])
def test_a_name_is_not_replaced_inside_a_longer_word(name, text, japanese, touched, run):
    lines = [Line(id="L0", text="はい。" if japanese else "OK", speaker=name), Line(id="L1", text=text)]
    outcome, engine, _ = run(lines, lambda t: "Someone" if t == name else t)
    assert (text not in engine.sent) == touched
    assert ("Someone" in outcome.translations["L1"]) == touched


def test_the_editor_uses_the_name_form_of_the_run(run):
    context = [Line(id="C0", text="はい。", speaker="さくら")]
    outcome, engine, _ = run(["さくらだ"], _japanese(["Sakurako"]), editor=True, context=context,
                             cached={"さくら": "Sakura", "さくらだ": "eski"})
    assert "さくら" not in engine.sent
    assert outcome.translations["L0"].startswith("Sakura") and "Sakurak" not in outcome.translations["L0"]
    assert "Sakuraa" not in outcome.translations["L0"]


def test_the_editor_asks_only_for_names_in_the_chosen_lines(run):
    context = [Line(id="C0", text="はい。", speaker="さくら"), Line(id="C1", text="はい。", speaker="はなこ")]
    _, engine, _ = run(["さくらだ"], _japanese(["Sakura"]), editor=True, context=context)
    assert engine.sent[0] == "さくら" and "はなこ" not in engine.sent


def test_names_are_told_from_words_by_the_whole_game(run):
    context = _spoken("Rain", "I will go now.", others=["Wait for me, Rain."])
    outcome, _, _ = run(["Rain left."], lambda t: t.replace("Rain", "Yağmur"), editor=True, context=context)
    assert outcome.translations["L0"] == "Rain left."
    context = _spoken("Mayor", "Good evening.", others=["Ask the Mayor about the mayor house."])
    outcome, _, _ = run(["Mayor left."], lambda t: t.replace("Mayor", "Başkan"), editor=True, context=context)
    assert outcome.translations["L0"] == "Başkan left."


def test_stop_does_not_wait_for_the_second_try_of_unchanged_lines(run, monkeypatch):
    """Google makes every line wait up to 25 seconds after a 429; Stop had to sit through all of them."""
    import asyncio
    import time

    pressed, asked = [], set()

    async def throttled(self, request):
        if request.text not in asked:           # the run's own question is answered at once, unchanged
            asked.add(request.text)
        else:
            pressed.append(time.monotonic())    # the player presses Stop while the second try waits
            await asyncio.sleep(4)
        return TranslationResult(request.text, request.text, "en", "tr", request.engine, True, metadata=request.metadata)

    monkeypatch.setattr(FakeEngine, "translate_single", throttled)
    texts = [f"She walked home with number {word} in the rain." for word in ("one", "two", "three")]
    started = time.monotonic()
    run(texts, lambda text: text, cancelled=lambda: bool(pressed))
    assert len(pressed) == 1
    assert time.monotonic() - started < 3
