"""The DeepL key and the "use another service" switch are reachable in the window and on the command line."""
import os
import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("PyQt6.QtWidgets")
from PyQt6.QtCore import QObject, QUrl  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture
def backend(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from src.backend.app_backend import AppBackend

    b = AppBackend(parent=app)
    monkeypatch.setattr(b.config, "save_config", lambda *a, **k: True)
    b.config.api_keys.deepl_api_key = ""
    b.config.translation_settings.allow_engine_fallback = True
    yield b


def test_the_window_has_the_fields(backend):
    from PyQt6.QtQml import QQmlApplicationEngine

    engine = QQmlApplicationEngine()
    for name, value in {"appBackend": backend, "editorBackend": QObject(), "developerBackend": QObject()}.items():
        engine.rootContext().setContextProperty(name, value)
    engine.load(QUrl.fromLocalFile("src/gui/qml/Main.qml"))
    root, = engine.rootObjects()
    backend.setSelectedEngine("deepl")
    for name in ("settingsDeeplKeyField", "quickDeeplKeyField", "engineFallbackSwitch"):
        assert root.findChild(QObject, name) is not None, name
    field = root.findChild(QObject, "settingsDeeplKeyField")
    backend.deeplApiKey = "abc:fx"
    assert field.property("text") == "abc:fx" and backend.config.api_keys.deepl_api_key == "abc:fx"
    switch = root.findChild(QObject, "engineFallbackSwitch")
    assert switch.property("checked") is True
    backend.allowEngineFallback = False
    assert switch.property("checked") is False
    assert backend.config.translation_settings.allow_engine_fallback is False
    root.close()
    engine.deleteLater()


def test_the_command_line_takes_a_deepl_key(tmp_path, monkeypatch):
    from src import cli_main
    from src.utils.config import ConfigManager

    config = ConfigManager(config_file=str(tmp_path / "config.json"))
    config.api_keys.deepl_api_key = ""
    cli_main._apply_ai_overrides(config, "deepl", SimpleNamespace(api_key="k:fx", model=None, base_url=None))
    assert config.api_keys.deepl_api_key == "k:fx"
    config.api_keys.deepl_api_key = ""
    monkeypatch.setenv("DEEPL_API_KEY", "env:fx")
    cli_main._apply_ai_overrides(config, "deepl", SimpleNamespace(api_key=None, model=None, base_url=None))
    assert config.api_keys.deepl_api_key == "env:fx"
