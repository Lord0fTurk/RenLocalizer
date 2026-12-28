"""Things a look at every page found: missing controls, blank lines, texts left in English."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "src" / "gui" / "qml" / "pages"
LOCALES = sorted((ROOT / "locales").glob("*.json"))


def texts(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_narrow_window_can_translate_from_scratch():
    page = (PAGES / "DashboardPage.qml").read_text(encoding="utf-8")
    assert page.count("fromScratchDialog.open()") == 1  # one layout for every window size


def test_a_game_written_in_place_does_not_name_an_empty_folder():
    page = (PAGES / "DashboardPage.qml").read_text(encoding="utf-8")
    assert page.count('"dash_output_goes"') == 1  # one function decides which sentence fits
    assert '"dash_output_in_place"' in page


def test_the_log_follows_the_theme():
    # A darker step of a white card is a dark grey block in the light theme.
    assert "Qt.darker" not in (PAGES / "LogPage.qml").read_text(encoding="utf-8")


@pytest.mark.parametrize("path", [p for p in LOCALES if p.stem != "en"], ids=lambda p: p.stem)
def test_update_texts_are_translated(path):
    english, translated = texts(ROOT / "locales" / "en.json"), texts(path)
    keys = [key for key in english if re.match(r"update_|check_updates|current_version|cache_cleared|dash_output", key)]
    same = {key for key in keys if translated[key] == english[key]}
    assert same - {"update_download_btn"} == set()  # "Download" is also the Italian and Portuguese word
