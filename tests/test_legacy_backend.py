"""The app asks once whether to take over what an older app knows."""
import json
import os
import sys

import pytest

pytest.importorskip("PyQt6.QtWidgets")
from PyQt6.QtWidgets import QApplication  # noqa: E402

from src.utils import legacy_apps  # noqa: E402


@pytest.fixture
def backend(tmp_path, monkeypatch):
    folder = tmp_path / "old" / "GodotLocalizer"
    folder.mkdir(parents=True)
    (folder / "config.json").write_text(json.dumps(
        {"engine": "openai", "openai_key": "sk-secret", "target_lang": "de"}), encoding="utf-8")
    monkeypatch.setenv(legacy_apps.BASE_ENV, str(tmp_path / "old"))
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from src.backend.app_backend import AppBackend

    b = AppBackend(parent=app)
    monkeypatch.setattr(b.config, "save_config", lambda *a, **k: True)
    b.config.app_settings.old_apps_seen = []
    b.config.api_keys.openai_api_key = ""
    b.config.game_settings = {}
    yield b


def test_offers_what_is_there_without_showing_a_key(backend):
    assert backend.legacy.ask is True
    offer, = backend.legacy.apps
    assert offer["name"] == "GodotLocalizer"
    assert "API" in offer["items"] and "sk-secret" not in str(offer)


def test_taking_over_changes_the_running_app(backend):
    changed = []
    backend.openaiApiKeyChanged.connect(lambda: changed.append("key"))
    backend.legacy.takeOver()
    assert backend.selectedEngine == "openai"
    assert backend.config.api_keys.openai_api_key == "sk-secret"
    assert backend.config.translation_settings.target_language == "german"
    assert changed and backend.legacy.ask is False


def test_saying_no_is_remembered_and_takes_nothing(backend):
    backend.legacy.notNow()
    assert backend.legacy.ask is False
    assert backend.config.app_settings.old_apps_seen == ["GodotLocalizer"]
    assert backend.config.api_keys.openai_api_key == ""
    assert backend.legacy.apps                      # still offered in Settings


def test_the_dialog_opens_on_start_and_from_settings(backend):
    from PyQt6.QtCore import QObject, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine

    engine = QQmlApplicationEngine()
    for name, value in {"appBackend": backend, "editorBackend": QObject(), "developerBackend": QObject()}.items():
        engine.rootContext().setContextProperty(name, value)
    engine.load(QUrl.fromLocalFile("src/gui/qml/Main.qml"))
    root, = engine.rootObjects()
    QApplication.processEvents()
    dialog = root.findChild(QObject, "importOldAppsDialog")
    assert dialog is not None and dialog.property("visible")
    for _ in range(20):
        QApplication.processEvents()
    assert dialog.property("height") >= dialog.property("implicitHeight")     # nothing hangs out of the box
    assert root.findChild(QObject, "importOldAppsButton") is not None
    root.close()
    engine.deleteLater()
