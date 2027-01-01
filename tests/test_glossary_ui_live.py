# -*- coding: utf-8 -*-
"""Live offscreen Qt/QML tests for GlossaryPage actions and GlossaryBackend."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest
from PyQt6 import sip
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickItem

from src.backend.app_backend import AppBackend
from src.backend.developer_backend import DeveloperBackend
from src.backend.editor_backend import EditorBackend
from src.translation import TranslationResult


def _walk_items(node):
    yield node
    if isinstance(node, QQuickItem):
        for child in node.childItems():
            yield from _walk_items(child)
    for child in node.children():
        if not isinstance(child, QQuickItem):
            yield from _walk_items(child)


@pytest.fixture
def qml_engine():
    """A QML engine that is destroyed while the objects it binds to still exist.

    Left to the garbage collector, an engine can outlive its backend and the next
    processEvents() then crashes (seen with PyQt6 6.8 and 6.9 on Linux).
    """
    app = QGuiApplication.instance() or QGuiApplication([])
    engine = QQmlApplicationEngine()
    yield engine
    sip.delete(engine)
    app.processEvents()


def test_glossary_add_button_opens_dialog_without_qml_errors(tmp_path: Path, monkeypatch, qml_engine):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")

    app = QGuiApplication.instance() or QGuiApplication([])
    warnings = []
    engine = qml_engine
    engine.warnings.connect(lambda ws: warnings.extend([w.toString() for w in ws]))

    backend = AppBackend(parent=app)  # must outlive the engine, see qml_engine
    backend.config.glossary_path = str(tmp_path / "glossary.json")
    backend.config.glossary = {}
    engine.rootContext().setContextProperty("appBackend", backend)
    engine.rootContext().setContextProperty("editorBackend", EditorBackend(backend, parent=backend))
    engine.rootContext().setContextProperty("developerBackend", DeveloperBackend(backend, parent=backend))
    engine.load(QUrl.fromLocalFile(os.path.abspath("src/gui/qml/Main.qml")))
    assert engine.rootObjects()
    root = engine.rootObjects()[0]
    warnings.clear()

    root.setProperty("navIndex", 4)
    app.processEvents()

    add_btn = next(
        obj
        for obj in _walk_items(root.contentItem())
        if "Button" in obj.metaObject().className()
        and str(obj.property("text") or "") in ("Add a word", "Sözcük ekle")
    )
    add_btn.clicked.emit()
    app.processEvents()

    assert warnings == [], f"Unexpected QML warnings on Add Term click: {warnings}"

    from PyQt6.QtCore import QObject

    dialogs = [
        obj
        for obj in root.findChildren(QObject)
        if "GlossaryAddDialog" in obj.metaObject().className() and bool(obj.property("visible"))
    ]
    assert dialogs, "Add a word dialog did not open after clicking Add Term"


def test_glossary_update_fill_and_batch_translate(tmp_path: Path):
    app = QGuiApplication.instance() or QGuiApplication([])
    backend = AppBackend(parent=app)  # must outlive the engine, see qml_engine
    backend.config.glossary_path = str(tmp_path / "glossary.json")
    backend.config.glossary = {"Knight": "", "Castle": ""}

    toasts = []
    backend.glossary.glossaryToast.connect(lambda msg, kind: toasts.append((msg, kind)))

    # Inline source rename preserves target.
    backend.glossary.addGlossaryItem("Knight", "Şövalye")
    backend.glossary.updateGlossaryItem("Knight", "Paladin", "Şövalye")
    assert "Knight" not in backend.config.glossary
    assert backend.config.glossary["Paladin"] == "Şövalye"

    # Fill empty with source emits toast.
    backend.glossary.fillEmptyGlossaryWithSource()
    assert backend.config.glossary["Castle"] == "Castle"
    assert toasts and toasts[-1][1] == "success"

    # Batch translate empty terms with mocked GoogleTranslator.
    backend.config.glossary = {"Hero": "", "Dragon": ""}
    seen_batches = []

    class _FakeGoogleTranslator:
        def __init__(self, config_manager=None, proxy_manager=None):
            self.proxy_manager = proxy_manager

        async def translate_batch(self, requests):
            seen_batches.append((len(requests), self.proxy_manager))
            return [
                TranslationResult(
                    original_text=req.text,
                    translated_text=f"TR_{req.text}",
                    source_lang=req.source_lang,
                    target_lang=req.target_lang,
                    engine=req.engine,
                    success=True,
                )
                for req in requests
            ]

        async def close(self):
            return None

    with patch("src.translation.google.GoogleTranslator", _FakeGoogleTranslator):
        backend.glossary._translate_empty_glossary_thread()

    app.processEvents()
    assert backend.glossary.isTranslating is False
    assert backend.config.glossary == {"Hero": "TR_Hero", "Dragon": "TR_Dragon"}
    assert seen_batches == [(2, backend.proxy_manager)]
    assert toasts[-1][1] == "success"


def test_long_glossary_shows_a_scroll_bar(tmp_path: Path, monkeypatch, qml_engine):
    app = QGuiApplication.instance() or QGuiApplication([])
    engine = qml_engine
    backend = AppBackend(parent=app)  # must outlive the engine, see qml_engine
    backend.config.glossary_path = str(tmp_path / "glossary.json")
    backend.config.glossary = {f"Term {i}": "" for i in range(60)}
    engine.rootContext().setContextProperty("appBackend", backend)
    engine.rootContext().setContextProperty("editorBackend", EditorBackend(backend, parent=backend))
    engine.rootContext().setContextProperty("developerBackend", DeveloperBackend(backend, parent=backend))
    engine.load(QUrl.fromLocalFile(os.path.abspath("src/gui/qml/Main.qml")))
    root = engine.rootObjects()[0]
    root.setProperty("navIndex", 4)
    for _ in range(20):
        app.processEvents()

    bars = [
        obj for obj in _walk_items(root.contentItem())
        if "RlScrollBar" in obj.metaObject().className() and obj.isVisible()
    ]
    assert len(bars) == 1
    bar = bars[0]
    assert 0 < bar.property("size") < 1 and bar.height() > 100
    assert bar.x() == bar.parentItem().width() - bar.width()


def test_dashboard_warns_about_a_translation_made_by_others(tmp_path: Path, monkeypatch, qml_engine):
    app = QGuiApplication.instance() or QGuiApplication([])
    engine = qml_engine
    backend = AppBackend(parent=app)  # must outlive the engine, see qml_engine
    monkeypatch.setattr(backend.config, "save_config", lambda *a, **k: True)
    engine.rootContext().setContextProperty("appBackend", backend)
    engine.rootContext().setContextProperty("editorBackend", EditorBackend(backend, parent=backend))
    engine.rootContext().setContextProperty("developerBackend", DeveloperBackend(backend, parent=backend))
    engine.load(QUrl.fromLocalFile(os.path.abspath("src/gui/qml/Main.qml")))
    root = engine.rootObjects()[0]
    items = list(_walk_items(root.contentItem()))
    notice = next(i for i in items if i.objectName() == "authorTranslationNotice")
    page = next(i for i in items if i.metaObject().indexOfProperty("projectPathField") >= 0)
    page.property("projectPathField").setProperty("text", "Demo")

    def settle():
        for _ in range(20):
            app.processEvents()

    backend._target_language = "turkish"
    backend._project_info_gen = 7
    info = {"ok": True, "path": "", "notices": [], "tl_languages": ["turkish"], "tl_author_languages": ["turkish"]}
    backend._on_project_info_ready(7, info)
    settle()
    assert notice.isVisible() and notice.width() > 0 and notice.height() > 0
    if os.environ.get("RL_SHOT"):
        root.grabWindow().save(os.environ["RL_SHOT"])

    backend._target_language = "german"
    backend.existingTranslationChanged.emit()
    settle()
    assert not notice.isVisible()
