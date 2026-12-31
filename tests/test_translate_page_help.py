"""What the Translate page tells people who are unsure: which games work, where to
go when the game looks wrong afterwards, and that they may leave while it runs."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from src.games import registry

QML = Path(__file__).resolve().parents[1] / "src" / "gui" / "qml"


def test_every_engine_with_a_font_tool_names_the_symptom():
    for game in registry.GAME_TYPES:
        if not registry.is_available(game):
            continue
        for tool in registry.load_module(game).tools():
            if "font" in tool.id:
                assert tool.symptom, f"{tool.id} does not say when it helps"


def test_the_translate_page_guides_people(run_qml_check):
    run_qml_check("_check_page")


def test_persian_runs_from_right_to_left(run_qml_check):
    run_qml_check("_check_direction")


def _check_direction(_tmp_path: Path):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtCore import QPointF, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine
    from PyQt6.QtQuick import QQuickItem, QQuickWindow  # noqa: F401  (their types)
    from PyQt6.QtWidgets import QApplication

    from src.backend.app_backend import AppBackend
    from src.backend.developer_backend import DeveloperBackend
    from src.backend.editor_backend import EditorBackend

    app = QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.save_config = lambda *a, **k: True
    backend.config.app_settings.check_for_updates = False
    engine = QQmlApplicationEngine(app)
    keep = [EditorBackend(backend, parent=app), DeveloperBackend(backend, parent=app)]
    context = engine.rootContext()
    context.setContextProperty("appBackend", backend)
    context.setContextProperty("editorBackend", keep[0])
    context.setContextProperty("developerBackend", keep[1])
    engine.addImportPath(str(QML))
    engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
    root = engine.rootObjects()[0]
    root.show()

    def left_of(name):
        for _ in range(30):
            app.processEvents()
        stack = [root.contentItem()]
        while stack:
            item = stack.pop()
            if item.objectName() == name and item.isVisible():
                return item.mapToScene(QPointF(0, 0)).x()
            stack.extend(item.childItems())
        raise AssertionError(name)

    for language, from_right in (("en", False), ("fa", True), ("tr", False)):
        backend.setUILanguage(language)
        assert (left_of("nav_0") > left_of("nav_1")) is from_right, language
        assert (left_of("versionLabel") > left_of("supportLink")) is from_right, language
    os._exit(0)


def _check_page(tmp_path: Path):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtCore import QPointF, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, QQmlExpression
    from PyQt6.QtQuick import QQuickItem, QQuickWindow  # noqa: F401  (their types)
    from PyQt6.QtWidgets import QApplication

    sys.path.insert(0, str(Path(__file__).parent))
    import game_samples
    from src.backend.app_backend import AppBackend
    from src.backend.developer_backend import DeveloperBackend
    from src.backend.editor_backend import EditorBackend

    app = QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.save_config = lambda *a, **k: True
    backend.config.app_settings.check_for_updates = False
    engine = QQmlApplicationEngine(app)
    keep = [EditorBackend(backend, parent=app), DeveloperBackend(backend, parent=app)]
    context = engine.rootContext()
    context.setContextProperty("appBackend", backend)
    context.setContextProperty("editorBackend", keep[0])
    context.setContextProperty("developerBackend", keep[1])
    engine.addImportPath(str(QML))
    engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
    root = engine.rootObjects()[0]
    root.show()

    def pump(seconds=0.3):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.005)

    def ask(expression):
        query = QQmlExpression(engine.contextForObject(root), root, expression)
        value = query.evaluate()[0]
        assert not query.hasError(), query.error().toString()
        return value

    def texts():
        found, stack = [], [root.contentItem()]
        while stack:
            item = stack.pop()
            if not item.isVisible():
                continue
            stack.extend(item.childItems())
            value = item.property("text")
            if isinstance(value, str) and value:
                found.append(value)
        return " | ".join(found)

    backend.setUILanguage("en")
    pump()
    # Before a game is chosen: every supported engine is named
    for game in registry.GAME_TYPES:
        assert registry.LABELS[game] in texts(), registry.LABELS[game]

    # Swapping makes no sense while the source is detected; it once invented a target
    backend.setSourceLanguage("auto")
    backend.setTargetLanguage("german")
    pump()
    assert ask("pageDashboard.canSwap") is False
    backend.setSourceLanguage("english")
    pump()
    assert ask("pageDashboard.canSwap") is True

    # Languages have names, not folder names; an unknown folder keeps its own
    assert backend.languageLabel("german") == "Deutsch"
    assert backend.languageLabel("my_fan_patch") == "my_fan_patch"

    game = tmp_path / "Game"
    game.mkdir()
    game_samples.renpy(game)
    backend.setProjectPath(str(game))
    ask("pageDashboard.projectPathField.text = '%s'" % str(game).replace("\\", "/"))
    pump(1)
    assert ".rpy" not in texts().split("Output")[0]

    # Running: the title tells it from the taskbar
    backend.translationStarted.emit()
    backend.stageChanged.emit("translating", "t")
    backend.progressChanged.emit(42, 100, "")
    pump()
    assert ask("root.title").startswith("42%")
    assert "tell you when it is done" in texts()

    # Done: reasons that did not happen are not listed, symptoms lead to a tool
    backend._completion_stats_data = dict(
        outcome="complete", total=100, translated=88, kept=2, left=10, playable_pct=90.0, saved_count=1,
        engine_failed=0, guard_blocked=10, not_reached=0, stop_reason="", write_failures=0, show_support=False)
    backend.completionStatsChanged.emit()
    backend.statsReady.emit(100, 88, 10)
    backend.translationFinished.emit(True, "ok")
    pump()
    assert not ask("root.title").startswith("42%")
    def named(name):
        stack = [root.contentItem()]
        while stack:
            item = stack.pop()
            if not item.isVisible():
                continue
            if item.objectName() == name:
                return item
            stack.extend(item.childItems())
        return None

    def click(name):
        named(name).clicked.emit()
        pump()

    # The way out is seen first, in the smallest window too, without scrolling
    root.setProperty("width", 760)
    root.setProperty("height", 600)
    pump()
    assert ask("toast.opacity") == 0                   # it would lie over the way out and repeat the title
    for name in ("resultBack", "resultOther", "resultFix"):
        assert 0 < named(name).mapToScene(QPointF(0, 0)).y() < 560, name
    assert named("resultBack").mapToScene(QPointF(0, 0)).y() < 120
    shown = texts()
    assert "10 lines stayed in the original language" in shown and "Translated 88 of 100 lines" in shown
    assert "squares" in shown                          # shown without a click
    assert "88.0%" not in shown.replace(",", ".") and named("resultTexts") is None
    click("resultDetails")
    shown = texts()
    assert "88.0%" in shown.replace(",", ".") and "protect the game" in shown and ": 0" not in shown

    # The lines to correct are the ones the Texts page opens with
    click("resultFix")
    assert ask("root.navIndex") == 5 and keep[0].statusFilter == "rejected"
    # Coming back shows the result again; choosing the page once more leaves it
    click("nav_0")
    assert ask("pageDashboard.view") == "done"
    click("nav_0")
    assert ask("pageDashboard.view") == "ready"
    ask("pageDashboard.resultSeen = false")
    pump()
    click("resultBack")
    assert ask("pageDashboard.view") == "ready"
    ask("pageDashboard.resultSeen = false")
    pump()
    click("resultOther")
    assert ask("pageDashboard.view") == "empty"

    # An unfinished run counts what is left at once, and offers nothing to correct yet
    backend.translationStarted.emit()
    backend._completion_stats_data = dict(
        outcome="stopped", total=100, translated=40, kept=0, left=60, playable_pct=40.0, saved_count=1,
        engine_failed=0, guard_blocked=1, not_reached=59, stop_reason="", write_failures=0, show_support=False)
    backend.completionStatsChanged.emit()
    backend.statsReady.emit(100, 40, 60)
    backend.translationFinished.emit(True, "ok")
    pump()
    assert "Not sent yet: 59" in texts() and named("resultFix") is None and named("resultTexts")

    # A file that could not be written is named, with the reason and what helps
    shown = dict(outcome="partial", total=100, translated=40, kept=0, left=60, playable_pct=40.0, saved_count=1,
                 engine_failed=0, guard_blocked=0, not_reached=0, stop_reason="", write_failures=5, unwritten=60,
                 show_support=False)
    for groups, words in (
        ([{"why": "busy", "files": ["a.json", "b.json", "c.json", "d.json"]}, {"why": "full", "files": ["e.json"]}],
         ["a.json, b.json, c.json (+1)", "Close the game", "e.json", "disk is full"]),
        ([{"why": "program", "files": ["a.json"]}], ["a.json", "fault of RenLocalizer", "Log page"]),
    ):
        backend._completion_stats_data = {**shown, "unwritten_files": groups}
        backend.completionStatsChanged.emit()
        pump()
        assert [word for word in words if word not in texts()] == []
        assert "the file could not be written: 60" in texts()

    # Later, for a game started from its own folder: the game's page still offers it
    backend.translationStarted.emit()
    backend.translationFinished.emit(False, "")
    tl = game / "game" / "tl" / "german"
    tl.mkdir(parents=True, exist_ok=True)
    (tl / "script.rpy").write_text('translate german strings:\n    old "a"\n    new "b"\n', encoding="utf-8")
    backend.setTargetLanguage("german")
    backend.refreshProjectInfo()                     # as when the game is chosen again
    ask("pageDashboard.resultSeen = true")
    pump(1)
    assert "Is something wrong in the game?" in texts()
    os._exit(0)
