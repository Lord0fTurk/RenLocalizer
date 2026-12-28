"""The top bar: every page, the version, the guide and support links, in every language."""
from __future__ import annotations

import os
import sys
from pathlib import Path

QML = Path(__file__).resolve().parents[1] / "src" / "gui" / "qml"
LANGUAGES = sorted(path.stem for path in (QML.parents[2] / "locales").glob("*.json"))


def test_everything_in_the_top_bar_fits_the_smallest_window(run_qml_check):
    run_qml_check("_check_top_bar")


def _check_top_bar(_tmp_path: Path):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6 import sip
    from PyQt6.QtCore import QPointF, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine
    from PyQt6.QtQuick import QQuickItem, QQuickWindow  # noqa: F401  (their types)
    from PyQt6.QtWidgets import QApplication

    from src.backend.app_backend import AppBackend
    from src.backend.developer_backend import DeveloperBackend
    from src.backend.editor_backend import EditorBackend

    app = QApplication(sys.argv[:1])
    backend = AppBackend(parent=app)
    backend.config.app_settings.check_for_updates = False
    engine = QQmlApplicationEngine(app)
    keep = [EditorBackend(backend, parent=app), DeveloperBackend(backend, parent=app)]
    engine.rootContext().setContextProperty("appBackend", backend)
    engine.rootContext().setContextProperty("editorBackend", keep[0])
    engine.rootContext().setContextProperty("developerBackend", keep[1])
    engine.addImportPath(str(QML))
    engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
    root = engine.rootObjects()[0]
    root.show()

    def named(name):
        found, stack = [], [root.contentItem()]
        while stack:
            item = stack.pop()
            stack.extend(item.childItems())
            if item.objectName() == name and item.isVisible():
                found.append(item)
        return found

    problems = []
    try:
        for developer in (False, True):
            backend.config.app_settings.developer_mode = developer
            backend.developerModeChanged.emit()
            for language in LANGUAGES:
                backend.setUILanguage(language)
                root.setProperty("isTranslating", True)
                for width in (760, 860, 1320):
                    root.setProperty("width", width)
                    for _ in range(15):
                        app.processEvents()
                    names = ["versionLabel", *(f"nav_{i}" for i in (0, 5, 4, 3, 2, 1, *((6,) if developer else ()))),
                             "workingIndicator", "guideLink", "supportLink"]
                    right = 0.0
                    for name in names:
                        items = named(name)
                        if len(items) != 1:
                            problems.append(f"{language} {width} {name}: {len(items)} shown")
                            continue
                        left = items[0].mapToScene(QPointF(0, 0)).x()
                        if backend.rightToLeft:  # read from the right edge
                            left = width - left - items[0].width()
                        if left < right - 0.5 or left + items[0].width() > width:
                            problems.append(f"{language} {width} dev={developer} {name}: {left:.0f} after {right:.0f}")
                        right = left + items[0].width()
        assert named("versionLabel")[0].property("text") == backend.version
    finally:
        sip.delete(engine)
    assert not problems, "\n".join(problems)
