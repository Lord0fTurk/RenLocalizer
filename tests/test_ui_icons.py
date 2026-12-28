# -*- coding: utf-8 -*-
"""
The interface draws its icons with a Lucide subset font (components/Icons.qml,
fonts/RenLocalizerIcons.ttf), not with emoji: emoji look different on every OS,
need an emoji font on Linux, and doubled up when a locale string and the QML
both added one. These tests keep the icon set consistent.
"""
import glob
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
QML_ROOT = os.path.join(ROOT, "src", "gui", "qml")
ICONS_QML = os.path.join(QML_ROOT, "components", "Icons.qml")
ICON_FONT = os.path.join(QML_ROOT, "fonts", "RenLocalizerIcons.ttf")

ICON_DEF_RE = re.compile(r'readonly property string (\w+): "\x5cu([0-9a-f]{4})"')  # x5c: the backslash of the QML escape
# Pictographs, and symbols written with the emoji variation selector (⚠️, ✏️ ...)
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF]|[\u2600-\u27BF]\uFE0F")


def _qml_files():
    return glob.glob(os.path.join(QML_ROOT, "**", "*.qml"), recursive=True)


def _icon_defs():
    with open(ICONS_QML, encoding="utf-8") as fh:
        return {name: int(code, 16) for name, code in ICON_DEF_RE.findall(fh.read())}


def test_every_icon_used_in_qml_is_defined():
    """A misspelled Icons.<name> is undefined in QML and draws nothing, silently."""
    defined = set(_icon_defs()) | {"family", "loader"}
    missing = []
    for path in _qml_files():
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                for name in re.findall(r"\bIcons\.(\w+)", line.split("//", 1)[0]):
                    if name not in defined:
                        missing.append(f"{os.path.relpath(path, QML_ROOT)}:{lineno}: Icons.{name}")
    assert not missing, "Unknown icons (add them in scripts/build_icon_font.py):\n" + "\n".join(missing)


def test_icon_font_contains_every_icon():
    from fontTools.ttLib import TTFont

    font = TTFont(ICON_FONT)
    cmap = font.getBestCmap()
    absent = [name for name, code in _icon_defs().items() if code not in cmap]
    assert not absent, f"Icons.qml codes missing from the font: {absent}"
    assert font["name"].getDebugName(1) == "RenLocalizer Icons"
    assert os.path.exists(os.path.join(QML_ROOT, "fonts", "LUCIDE_LICENSE.txt"))


MESSAGE_EMOJI_RE = re.compile("[\U0001F000-\U0001FFFF\u2139\u23E9-\u23FA\u2600-\u27BF\u2B00-\u2BFF]")


def test_qml_draws_icons_not_emoji():
    offenders = []
    for path in _qml_files():
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                code = line.split("//", 1)[0]
                if EMOJI_RE.search(code):
                    offenders.append(f"{os.path.relpath(path, QML_ROOT)}:{lineno}: {line.strip()[:110]}")
    assert not offenders, "Emoji in QML (use Icon / IconLabel with Icons.<name>):\n" + "\n".join(offenders)


def test_no_text_carries_an_emoji():
    """The interface draws its own icons, and the log shows the kind of an entry itself."""
    def values(node, name=""):
        if isinstance(node, dict):
            for key, value in node.items():
                yield from values(value, f"{name}.{key}" if name else key)
        elif isinstance(node, str):
            yield name, node

    offenders = []
    for path in sorted(glob.glob(os.path.join(ROOT, "locales", "*.json"))):
        with open(path, encoding="utf-8") as fh:
            offenders += [f"{os.path.basename(path)}: {name} = {text[:40]!r}"
                          for name, text in values(json.load(fh)) if MESSAGE_EMOJI_RE.search(text)]
    assert not offenders, "Texts with an emoji:\n" + "\n".join(offenders)


def test_messages_written_in_the_code_carry_no_emoji():
    offenders = []
    for folder in ("backend", "games", "pipeline"):
        for path in glob.glob(os.path.join(ROOT, "src", folder, "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, 1):
                    if re.search(r"emit\(|_t\(|_tell\(|_msg = |msg = |title = |log_\w+\"", line) and MESSAGE_EMOJI_RE.search(line):
                        offenders.append(f"{os.path.relpath(path, ROOT)}:{lineno}: {line.strip()[:110]}")
    assert not offenders, "\n".join(offenders)
