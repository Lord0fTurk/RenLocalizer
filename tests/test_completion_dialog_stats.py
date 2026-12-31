import json
from pathlib import Path
from types import SimpleNamespace


from src.games.base import Extraction, TranslationOutcome, WriteResult
from src.games.renpy.extract.tl_parser import get_translation_stats
from src.pipeline import GameRunner


def _run_stats(files, counts, failed_paths=(), stop_reason=""):
    runner = GameRunner(None, None)
    runner.stop_reason = stop_reason or ""
    written = WriteResult(1, list(failed_paths), "", totals=get_translation_stats(files))
    return runner._stats(Extraction([]), TranslationOutcome(counts=counts), written)


def test_completion_stats_playable_calculation():
    # Mock TranslationFile entries
    file_mock = SimpleNamespace(
        entries=[
            # 8 translated
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: False),
            # 1 same_as_source (names/sounds)
            SimpleNamespace(needs_translation=lambda: False, is_source_copy=lambda: True),
            # 1 empty (failed)
            SimpleNamespace(needs_translation=lambda: True, is_source_copy=lambda: False),
        ]
    )

    stats = _run_stats([file_mock], {"engine_failed": 2, "guard_blocked": 1})
    assert stats["total"] == 10
    assert stats["translated"] == 8
    assert stats["same_as_source"] == 1
    assert stats["empty"] == 1
    assert stats["pending"] == 3
    # 3 lines failed or were blocked, but only 2 slots are not translated:
    # neither of them may count as ready, whatever text the slot holds now.
    assert stats["left"] == 2
    assert stats["playable_count"] == 8
    assert stats["playable_pct"] == 80.0


def _stats(translated, same, *, empty=0, failed_paths=(), stop_reason=None, **counts):
    def slot(is_empty, is_copy):
        return SimpleNamespace(needs_translation=lambda: is_empty, is_source_copy=lambda: is_copy)

    entries = [slot(False, False)] * translated + [slot(False, True)] * same + [slot(True, False)] * empty
    return _run_stats([SimpleNamespace(entries=entries)], counts, failed_paths, stop_reason)


def test_a_stopped_run_is_not_reported_as_ready():
    # 20 of 275 lines done when the user pressed Stop; 5 names stay as they are.
    stats = _stats(20, 255, not_reached=250, stopped=True)
    assert stats["outcome"] == "stopped" and stats["stop_reason"] == ""
    assert stats["left"] == 250 and stats["kept"] == 5
    assert stats["playable_pct"] == 9.1  # 25 / 275


def test_lines_the_engine_failed_make_the_run_partial():
    stats = _stats(100, 175, engine_failed=175)
    assert stats["outcome"] == "partial"
    assert stats["left"] == 175 and stats["kept"] == 0
    assert stats["playable_pct"] == 36.4


def test_a_quota_stop_says_why_it_stopped():
    stats = _stats(20, 80, not_reached=80, stopped=True, stop_reason="quota")
    assert stats["outcome"] == "stopped" and stats["stop_reason"] == "quota"


def test_blocked_lines_finish_the_run_but_never_show_a_full_hundred():
    stats = _stats(19_999, 1, guard_blocked=1)
    assert stats["outcome"] == "complete"  # nothing is left to send
    assert stats["left"] == 1 and stats["playable_pct"] == 99.9


def test_a_clean_run_is_complete_and_keeps_names():
    stats = _stats(90, 10)
    assert stats["outcome"] == "complete"
    assert stats["left"] == 0 and stats["kept"] == 10 and stats["playable_pct"] == 100.0


def test_unwritten_files_make_the_run_partial():
    assert _stats(90, 10, failed_paths=["a.rpy"])["outcome"] == "partial"


def test_completion_stats_locales_parity():
    locales_dir = Path("locales")
    required_keys = {
        "completion_playable_rate",
        "completion_badge_translated",
        "completion_badge_identical",
        "completion_tooltip_identical",
        "completion_badge_left",
        "completion_left_failed",
        "completion_left_blocked",
        "completion_left_unsent",
        "completion_title_stopped",
        "completion_title_partial",
        "completion_hint_left",
        "completion_left_title",
        "completion_left_why",
        "completion_fix_lines",
        "completion_details",
        "completion_hint_quota",
        "completion_hint_files",
        "completion_why_busy",
        "completion_why_full",
        "completion_why_slow",
        "completion_why_program",
        "completion_left_unwritten",
        "stage_stopped",
        "stage_partial",
        "dash_nothing_done",
        "desktop_notify_partial_msg",
        "completion_saved_files",
        "completion_support_text",
        "completion_support_btn",
        "completion_support_hide",
        "nav_patreon_support",
        "nav_patreon_sub",
    }
    for locale_path in locales_dir.glob("*.json"):
        data = json.loads(locale_path.read_text(encoding="utf-8"))
        missing = required_keys - set(data.keys())
        assert not missing, f"{locale_path.name} is missing keys: {missing}"


def test_app_backend_completion_stats_property():
    from src.backend.app_backend import AppBackend
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication.instance() or QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.save_config = lambda *a, **k: True  # the run counter must not touch the user's config

    signal_received = []
    backend.completionStatsChanged.connect(lambda: signal_received.append(True))

    mock_result = SimpleNamespace(
        success=True,
        message="Translation complete",
        stats={
            "total": 100,
            "translated": 90,
            "same_as_source": 8,
            "empty": 2,
            "pending": 2,
            "guard_blocked": 2,
            "engine_failed": 0,
            "playable_count": 98,
            "playable_pct": 98.0,
            "saved_count": 15,
            "partial": True,
        },
        output_path="/tmp/out",
        error="",
    )

    backend._on_pipeline_finished(mock_result)

    assert len(signal_received) > 0
    st = backend.completionStats
    assert st["total"] == 100
    assert st["translated"] == 90
    assert st["same_as_source"] == 8
    assert st["playable_pct"] == 98.0
    assert st["guard_blocked"] == 2


def test_support_row_appears_from_the_third_finished_run_until_dismissed():
    from src.backend.app_backend import AppBackend
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication.instance() or QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.save_config = lambda *a, **k: True  # keep the user's config untouched
    backend.send_desktop_notification = lambda *a, **k: None
    backend.config.app_settings.completed_runs = 0
    backend.config.app_settings.hide_support_prompt = False

    def finish(success=True, translated=10):
        result = SimpleNamespace(success=success, message="", output_path="", error="",
                                 stats={"total": 10, "translated": translated})
        backend._on_pipeline_finished(result)
        return backend.completionStats["show_support"]

    seen = [finish(), finish()]
    seen.append(finish(translated=0))  # nothing translated: not counted
    seen.append(finish())
    seen.append(finish(success=False))  # failed runs never ask
    backend.setHideSupportPrompt(True)
    seen.append(finish())
    assert seen == [False, False, False, True, False, False]
    assert backend.config.app_settings.completed_runs == 4


def _finished_backend(result):
    from src.backend.app_backend import AppBackend
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication.instance() or QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.save_config = lambda *a, **k: True
    backend.config.app_settings.completed_runs = 10
    backend.config.app_settings.hide_support_prompt = False
    notes, boxes = [], []
    backend.send_desktop_notification = lambda title, msg, is_error=False: notes.append((title, msg, is_error))
    backend.alert_failure = boxes.append
    backend._on_pipeline_finished(result)
    return backend, notes, boxes


def _result(success, stage, stats=None):
    return SimpleNamespace(success=success, message="m", output_path="", error="", stage=stage, stats=stats or {})


def test_backend_passes_the_outcome_on_and_does_not_celebrate_an_unfinished_run():
    from src.pipeline.base import PipelineStage

    stats = _stats(100, 175, engine_failed=175)
    backend, notes, _ = _finished_backend(_result(True, PipelineStage.COMPLETED, stats))
    st = backend.completionStats
    assert (st["outcome"], st["left"], st["kept"], st["engine_failed"]) == ("partial", 175, 0, 175)
    assert st["show_support"] is False
    assert notes == [("completion_title_partial", "desktop_notify_partial_msg", False)]


def test_stopping_before_any_line_is_a_stop_and_not_an_error():
    from src.pipeline.base import PipelineStage

    backend, notes, boxes = _finished_backend(_result(False, PipelineStage.IDLE))
    assert backend.completionStats["outcome"] == "stopped"
    assert notes == [] and boxes == []


def test_a_failed_run_is_failed():
    from src.pipeline.base import PipelineStage

    backend, notes, boxes = _finished_backend(_result(False, PipelineStage.ERROR))
    assert backend.completionStats["outcome"] == "failed"
    assert boxes == ["m"] and notes[0][2] is True


def test_the_window_shows_what_really_happened(run_qml_check):
    run_qml_check("_check_result_screen")


def _check_result_screen(_tmp_path):
    import os
    import sys

    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QML_DISABLE_DISK_CACHE"] = "1"
    from PyQt6 import sip
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, QQmlExpression
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv[:1])
    from src.backend.app_backend import AppBackend
    from src.backend.developer_backend import DeveloperBackend
    from src.backend.editor_backend import EditorBackend

    backend = AppBackend(parent=app)
    backend.config.app_settings.check_for_updates = False
    engine = QQmlApplicationEngine(app)
    extra = [EditorBackend(backend, parent=app), DeveloperBackend(backend, parent=app)]
    for name, obj in (("appBackend", backend), ("editorBackend", extra[0]), ("developerBackend", extra[1])):
        engine.rootContext().setContextProperty(name, obj)
    qml = Path(__file__).resolve().parents[1] / "src" / "gui" / "qml"
    engine.addImportPath(str(qml))
    engine.load(QUrl.fromLocalFile(str(qml / "Main.qml")))
    root = engine.rootObjects()[0]
    context = engine.contextForObject(root)

    def js(code):
        expression = QQmlExpression(context, root, code)
        value = expression.evaluate()
        assert not expression.hasError(), expression.error().toString()
        return value[0] if isinstance(value, tuple) else value

    try:
        # the bar follows the lines, and the stages around them never run back
        seen = []
        backend.translationStarted.emit()
        for stage in ("validating", "unren", "generating", "parsing", "translating"):
            backend.stageChanged.emit(stage, stage)
            seen.append(js("pageDashboard.progressBar.value"))
        for done in (1, 20, 275):
            backend.progressChanged.emit(done, 275, "")
            seen.append(js("pageDashboard.progressBar.value"))
        assert abs(seen[-2] - 20 / 275) < 0.001
        for stage in ("saving", "completed"):
            backend.stageChanged.emit(stage, stage)
            seen.append(js("pageDashboard.progressBar.value"))
        assert seen == sorted(seen) and seen[-1] == 1.0

        for outcome, success, total in (("complete", True, 275), ("stopped", True, 275), ("partial", True, 275),
                                        ("stopped", False, 0), ("failed", False, 0)):
            backend.translationStarted.emit()
            backend._completion_stats_data = {"outcome": outcome, "total": total, "translated": 100 if total else 0,
                                              "left": 175 if total and outcome != "complete" else 0}
            backend.completionStatsChanged.emit()
            backend.statsReady.emit(total, 100 if total else 0, 175 if total else 0)
            backend.translationFinished.emit(success, "")
            expected = {"complete": "completed", "failed": "error"}.get(outcome, outcome)
            assert js("root.currentStage") == expected
            assert js("root.getStageDisplayText(root.currentStage)")
            assert js("pageDashboard.hasResult") is (total > 0)
            assert js("pageDashboard.result.unfinished") is (outcome in ("stopped", "partial"))
    finally:
        for obj in (engine, *extra, backend):
            sip.delete(obj)
