# -*- coding: utf-8 -*-
"""EditorBackend: load, filter, edit, save, and the lock during translation runs."""
import contextlib
import os
import threading
import time
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QCoreApplication, QObject, pyqtSignal

from src.games.base import TranslationOutcome
from src.games.renpy.module import RENPY
from src.games.renpy.guard import RENPY_GUARD
from src.backend.editor_backend import EditorBackend

TL = (
    "translate turkish start_1:\n\n    # m \"Hello, [name]!\"\n    m \"\"\n\n"
    "translate turkish start_2:\n\n    # m \"Bye.\"\n    m \"Bye.\"\n\n"
    "translate turkish strings:\n\n    old \"Start\"\n    new \"Başla\"\n"
)


@pytest.fixture(scope="module")
def qapp():
    app = QCoreApplication.instance() or QCoreApplication([])
    yield app


class FakeApp(QObject):
    translationStarted = pyqtSignal()
    translationFinished = pyqtSignal(bool, str)
    logMessage = pyqtSignal(str, str)

    def __init__(self, game_dir, tmp_path):
        super().__init__()
        self._game_dir = game_dir
        self._project_path = os.path.dirname(game_dir)
        self._is_translating = False
        self.config = SimpleNamespace(
            get_ui_text=lambda key, default=None, **kw: default,
            data_dir=str(tmp_path / "data"),
            translation_settings=SimpleNamespace(
                target_language="turkish", use_global_cache=False, cache_path="cache", source_language="auto"),
        )

        self.game = SimpleNamespace(editor_source=lambda: RENPY.editor_source(self._project_path, self.config))


@pytest.fixture
def editor(qapp, tmp_path):
    game_dir = tmp_path / "proj" / "game"
    (game_dir / "tl" / "turkish").mkdir(parents=True)
    (game_dir / "script.rpy").write_text('define m = Character("Mia")\n', encoding="utf-8")
    (game_dir / "tl" / "turkish" / "script.rpy").write_text(TL, encoding="utf-8")
    app = FakeApp(str(game_dir), tmp_path)
    backend = EditorBackend(app)
    messages = []
    backend.notify.connect(lambda level, msg: messages.append((level, msg)))
    backend.messages = messages
    backend.logged = []
    app.logMessage.connect(lambda level, msg: backend.logged.append((level, msg)))
    backend.fake_app = app
    return backend


def wait_idle(backend, timeout=60.0):
    deadline = time.time() + timeout
    QCoreApplication.processEvents()
    while backend.busy and time.time() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    QCoreApplication.processEvents()
    assert not backend.busy


def load(editor):
    editor.refreshLanguages()
    assert editor.languages == ["turkish"]
    assert editor.preferredLanguage() == "turkish"
    editor.loadLanguage("turkish")
    wait_idle(editor)
    assert editor.loaded


def test_load_filter_and_select(editor):
    load(editor)
    # Loading is routine: it goes to the log, not on the screen
    assert [level for level, _ in editor.logged] == ["info"] and editor.messages == []
    assert editor.totalCount == 3
    assert editor.stats["empty"] == 1 and editor.stats["source_copy"] == 1
    editor.setStatusFilter("untranslated")
    assert editor.totalCount == 2
    editor.setStatusFilter("all")
    editor.setSearch("hello")
    assert [r["speaker"] for r in editor.rows] == ["Mia"]
    sel = editor.selected
    assert sel["original"] == "Hello, [name]!" and sel["tokens"] == ["[name]"]
    assert sel["nextText"] == "Bye."


def test_edit_warning_save_and_lock(editor):
    load(editor)
    editor.setSearch("hello")
    editor.applyEdit("Merhaba!")
    assert editor.selected["problem"] == "placeholder_set_mismatch" and editor.selected["problemText"]
    editor.applyEdit("Merhaba, [name]!")
    assert editor.selected["problem"] == "" and editor.hasUnsavedChanges

    editor.fake_app.translationStarted.emit()
    assert editor.locked
    editor.applyEdit("ignored while a translation run writes the same files")
    editor.save()
    assert not editor.busy and editor.selected["translated"] == "Merhaba, [name]!"
    editor.fake_app.translationFinished.emit(True, "")
    wait_idle(editor)
    assert not editor.locked and editor.hasUnsavedChanges  # reload kept the edit

    editor.save()
    wait_idle(editor)
    assert not editor.hasUnsavedChanges
    assert any(level == "success" for level, _ in editor.messages)
    text = open(os.path.join(editor.fake_app._game_dir, "tl", "turkish", "script.rpy"), encoding="utf-8-sig").read()
    assert 'm "Merhaba, [name]!"' in text
    backups = os.path.join(editor.fake_app._game_dir, "tl", ".diagnostics", "turkish", "editor_backup")
    assert any(f.endswith(".rpy.bak") for _, _, fs in os.walk(backups) for f in fs)


def test_replace_all_respects_filters(editor):
    load(editor)
    editor.setKindFilter("string")
    assert editor.replaceAll("Başla", "Oyna", False) == 1
    editor.setKindFilter("all")
    editor.setSearch("bye")
    assert editor.rows[0]["translated"] == "Bye."


class _FakeManager:
    """Records whether the cache was bypassed while the pipeline ran."""

    def __init__(self):
        self.bypassed = False

    @contextlib.contextmanager
    def bypass_cache(self):
        self.bypassed = True
        try:
            yield
        finally:
            self.bypassed = False


def _fake_pipeline(monkeypatch, calls, answer):
    import src.pipeline as pipeline_pkg

    class FakePipeline:
        def __init__(self, config, manager):
            self.manager = manager

        def configure(self, module, path, **kwargs):
            calls.update(kwargs, path=path)

        def translate(self, lines, context=()):
            calls["text"] = lines[0].text
            calls["context"] = [(line.text, line.speaker, line.protect_speaker) for line in context]
            calls["cache_bypassed"] = self.manager.bypassed
            return TranslationOutcome(translations={lines[0].id: answer})

    monkeypatch.setattr(pipeline_pkg, "GameRunner", FakePipeline)


def test_suggest_fills_the_editor_without_saving(editor, monkeypatch):
    calls = {}
    _fake_pipeline(monkeypatch, calls, "Merhaba, [name]!")
    app = editor.fake_app
    app._selected_engine = "google"
    app.translation_manager = _FakeManager()
    app._is_builtin_local_llm = lambda: False
    app._refresh_active_translator = lambda: None
    app.config.proxy_settings = SimpleNamespace(enabled=False)

    load(editor)
    editor.setSearch("hello")
    editor.suggest()
    wait_idle(editor)
    assert calls["text"] == "Hello, [name]!" and calls["target_language"] == "turkish"
    # Names are decided from the whole game, not from the chosen line.
    assert calls["context"] == [("Hello, [name]!", "m", True), ("Bye.", "m", True), ("Start", "", True)]
    # The cache would only hand back the current translation.
    assert calls["cache_bypassed"] and not app.translation_manager.bypassed
    assert editor.selected["translated"] == "Merhaba, [name]!" and editor.selected["modified"]
    path = os.path.join(app._game_dir, "tl", "turkish", "script.rpy")
    assert "Merhaba" not in open(path, encoding="utf-8").read()


def test_suggest_says_so_when_the_engine_repeats_the_translation(editor, monkeypatch):
    calls = {}
    _fake_pipeline(monkeypatch, calls, "Başla")
    app = editor.fake_app
    app._selected_engine = "bing"
    app.translation_manager = _FakeManager()
    app._is_builtin_local_llm = lambda: False
    app._refresh_active_translator = lambda: None
    app.config.proxy_settings = SimpleNamespace(enabled=False)

    load(editor)
    editor.setSearch("start")
    editor.suggest()
    wait_idle(editor)
    assert calls["text"] == "Start" and calls["cache_bypassed"]
    assert editor.selected["translated"] == "Başla" and not editor.selected["modified"]
    assert editor.messages[-1][0] == "info"


def test_warning_follows_the_text_being_typed(editor):
    load(editor)
    editor.setSearch("hello")
    assert editor.problemFor("Merhaba, [name]!") == ""
    assert "[variable]" in editor.problemFor("Merhaba!")
    assert editor.problemFor("") == ""  # an empty slot is untranslated, not broken
    # Nothing is applied while typing: the row still has its stored translation.
    assert editor.selected["translated"] == "" and not editor.selected["modified"]

def test_runtime_miss_does_not_select_a_partial_editor_match(editor):
    editor.focusEntry("turkish", "Hello", "", True)
    wait_idle(editor)
    assert editor.rows
    assert editor.selected == {}

    editor.focusEntry("turkish", "Hello, [name]!", "", True)
    assert editor.selected["original"] == "Hello, [name]!"


def test_developer_lists_runtime_misses_from_active_language(editor):
    from pathlib import Path

    from src.backend.developer_backend import DeveloperBackend

    path = Path(editor.fake_app._game_dir) / "tl" / ".diagnostics" / "turkish"
    path.mkdir(parents=True)
    records = [
        '{"text":"Hello, [name]!","layer":"say_menu","source_kind":"dialogue"}',
        '{"text":"Hello, [name]!","layer":"replace_text"}',
        'incomplete record',
    ]
    (path / "runtime_missed_strings.jsonl").write_text(chr(10).join(records), encoding="utf-8")
    backend = DeveloperBackend(editor.fake_app)
    backend.refresh()
    backend.setCategoryFilter("runtime")
    assert len(backend.items) == 1
    assert backend.items[0]["editorQuery"] == "Hello, [name]!"
    assert backend.items[0]["badge"] == "say_menu"


def _batch_app(editor, monkeypatch, answers, fail=False, hold=False):
    """Fake pipeline answering by original text, one line per call; returns what it was sent."""
    import src.pipeline as pipeline_pkg

    sent = []
    stopped = threading.Event()

    class FakePipeline:
        should_stop = False

        def __init__(self, config, manager):
            pass

        def configure(self, module, path, **kwargs):
            pass

        def batch_size(self):
            return 1

        def stop(self):
            self.should_stop = True
            stopped.set()

        def translate(self, lines, context=()):
            sent.append([line.text for line in lines])
            if hold and len(sent) > 1:
                stopped.wait(5)
            return TranslationOutcome(
                translations={} if fail else {line.id: answers.get(line.text, line.text) for line in lines},
                counts={"sent": len(lines), "engine_failed": len(lines) if fail else 0})

    monkeypatch.setattr(pipeline_pkg, "GameRunner", FakePipeline)
    app = editor.fake_app
    app._selected_engine = "google"
    app.translation_manager = _FakeManager()
    app._is_builtin_local_llm = lambda: False
    app._refresh_active_translator = lambda: None
    app.config.proxy_settings = SimpleNamespace(enabled=False)
    return sent


def test_batch_translates_the_checked_lines_without_saving(editor, monkeypatch):
    sent = _batch_app(editor, monkeypatch, {"Hello, [name]!": "Merhaba, [name]!"})
    load(editor)
    editor.pickAll()
    assert editor.pickedCount == 3
    editor.translatePicked()
    assert editor.batchRunning
    editor.applyEdit("ignored while the batch runs")
    wait_idle(editor)

    assert sent == [["Hello, [name]!"], ["Bye."], ["Start"]]
    assert not editor.batchRunning
    # The source coming back ("Start") never replaces an existing translation.
    assert [r["translated"] for r in editor.rows] == ["Merhaba, [name]!", "Bye.", "Başla"]
    assert editor.stats["modified"] == 1
    assert editor.pickedCount == 2  # the unresolved lines stay checked
    path = os.path.join(editor.fake_app._game_dir, "tl", "turkish", "script.rpy")
    assert "Merhaba" not in open(path, encoding="utf-8").read()


def test_batch_stops_when_the_engine_fails_every_line(editor, monkeypatch):
    sent = _batch_app(editor, monkeypatch, {}, fail=True)
    alerts = []
    editor.fake_app.alert_failure = alerts.append
    load(editor)
    editor.pickAll()
    editor.translatePicked()
    wait_idle(editor)
    assert len(sent) == 1 and not editor.hasUnsavedChanges
    assert any(level == "error" for level, _ in editor.messages)
    assert len(alerts) == 1


def test_stopped_batch_keeps_what_was_translated(editor, monkeypatch):
    sent = _batch_app(editor, monkeypatch, {"Hello, [name]!": "Merhaba, [name]!"}, hold=True)
    load(editor)
    editor.pickAll()
    editor._chunkDone.connect(lambda *_: editor.stopBatch())
    editor.translatePicked()
    wait_idle(editor)
    assert not editor.batchRunning and len(sent) < 3
    assert editor.rows[0]["translated"] == "Merhaba, [name]!"


def test_checking_rows_by_click_range_and_page(editor):
    load(editor)
    first, second, third = [r["id"] for r in editor.rows]
    editor.togglePick(first)
    editor.pickRange(third)
    assert editor.pickedOnPage == [first, second, third]
    editor.togglePickPage()
    assert editor.pickedCount == 0
    editor.togglePick(second)
    editor.setStatusFilter("translated")  # the check survives filtering
    assert editor.pickedCount == 1 and editor.pickedOnPage == []
    editor.clearPicks()
    assert editor.pickedCount == 0


def test_refused_output_reaches_the_editor_but_not_the_file(editor, monkeypatch):
    _batch_app(editor, monkeypatch, {})
    import src.pipeline as pipeline_pkg

    def refuse(self, lines, context=()):
        return TranslationOutcome(
            translations={line.id: line.text for line in lines},
            rejected_texts={line.id: "Merhaba!" for line in lines},  # [name] lost
            counts={"sent": len(lines), "guard_blocked": len(lines)})

    monkeypatch.setattr(pipeline_pkg.GameRunner, "translate", refuse)
    load(editor)
    editor.setSearch("hello")
    editor.suggest()
    wait_idle(editor)
    assert editor.selected["translated"] == "Merhaba!" and editor.selected["problem"]

    editor.save()
    assert not editor.busy and editor.hasUnsavedChanges  # nothing writable
    path = os.path.join(editor.fake_app._game_dir, "tl", "turkish", "script.rpy")
    assert "Merhaba" not in open(path, encoding="utf-8").read()

    editor.applyEdit("Merhaba, [name]!")
    editor.save()
    wait_idle(editor)
    assert not editor.hasUnsavedChanges
    assert "Merhaba, [name]!" in open(path, encoding="utf-8-sig").read()


def test_output_the_engine_dropped_itself_reaches_the_editor(editor, monkeypatch):
    from src.translation.base import note_refused

    _batch_app(editor, monkeypatch, {})
    import src.pipeline as pipeline_pkg

    def give_up(self, lines, context=()):
        for line in lines:
            note_refused(line.text, "Merhaba!")
        return TranslationOutcome(translations={line.id: line.text for line in lines}, counts={"sent": len(lines)})

    monkeypatch.setattr(pipeline_pkg.GameRunner, "translate", give_up)
    load(editor)
    editor.setSearch("hello")
    editor.suggest()
    wait_idle(editor)
    assert editor.selected["translated"] == "Merhaba!" and editor.selected["problem"]


def test_gemini_reports_what_it_drops():
    from src.translation.ai_translator import GeminiTranslator
    from src.translation.base import REFUSED

    translator = object.__new__(GeminiTranslator)
    request = SimpleNamespace(text="Hi <ph id=\"0\">[name]</ph>",
                              metadata={"original_text": "Hi [name]", "placeholders": {"0": "[name]"}},
                              guard=RENPY_GUARD)
    dropped = {}
    token = REFUSED.set(dropped)
    try:
        assert translator._finalize_translation(request, "Selam") is None
    finally:
        REFUSED.reset(token)
    assert dropped == {"Hi [name]": "Selam"}


def test_opening_with_a_status_shows_only_those_lines(editor):
    """The result page sends people to the lines that need them, whatever was searched before."""
    editor.refreshLanguages()
    editor.loadLanguage("turkish")
    editor.showStatus("untranslated")       # still loading, as right after a run
    wait_idle(editor)
    assert editor.statusFilter == "untranslated" and editor.totalCount == 2
    editor.setSearch("hello")
    editor.setKindFilter("string")
    editor.showStatus("untranslated")
    assert editor.search == "" and editor.totalCount == 2
