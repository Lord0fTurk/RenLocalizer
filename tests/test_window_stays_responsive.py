"""The window answers while a game is being read in the background."""
import os
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.backend.app_backend import AppBackend
from src.backend.developer_backend import DeveloperBackend
from src.games.renpy.extract.parser import RenPyParser

ROOT = Path(__file__).resolve().parents[1]


def test_the_window_waits_only_briefly_for_its_turn():
    source = (ROOT / "run.py").read_text(encoding="utf-8")
    assert 0 < source.index("sys.setswitchinterval(0.0005)") < source.index("app = QApplication(sys.argv)")


def test_scripts_are_read_one_after_the_other(tmp_path, monkeypatch):
    """Eight readers were no faster than one, and a click had to queue behind all of them."""
    game = tmp_path / "game"
    game.mkdir()
    for n in range(8):
        (game / f"s{n}.rpy").write_text(f'label l{n}:\n    "Hello number {n}."\n', encoding="utf-8")
    parser, readers = RenPyParser(), set()
    read = parser.extract_with_deep_scan
    monkeypatch.setattr(parser, "extract_with_deep_scan",
                        lambda *args, **kw: (readers.add(threading.get_ident()), read(*args, **kw))[1])
    shown = []
    found = parser.extract_from_directory_with_deep_scan(
        game, progress_callback=lambda *args: (shown.append(args[0]), 1 / 0))
    assert len(readers) == 1 and len(found) == 8
    assert shown == list(range(1, 9))      # a progress display that fails costs no file


def test_the_developer_page_looks_for_each_file_once(tmp_path):
    (tmp_path / "script.rpy").write_text("", encoding="utf-8")
    page = DeveloperBackend(SimpleNamespace())
    guard = {"samples": [{"file_path": "script.rpy", "line_number": n, "original_preview": "x"} for n in range(500)]}
    with patch.object(DeveloperBackend, "_find_openable_paths", wraps=DeveloperBackend._find_openable_paths) as find:
        page._build_items(None, guard, str(tmp_path), str(tmp_path / "tl"))
        assert find.call_count == 1
        assert len(page._all_items) == 500
        assert page._all_items[499]["filePath"] == os.path.join(str(tmp_path), "script.rpy")
        page._build_items(None, guard, str(tmp_path), str(tmp_path / "tl"))
    assert find.call_count == 2      # a refresh sees files that came or went


def test_the_tests_do_not_ask_github_for_updates():
    assert os.environ["RENLOCALIZER_SKIP_STARTUP_UPDATE_CHECK"]
    app = SimpleNamespace(config=SimpleNamespace(app_settings=SimpleNamespace(check_for_updates=True)))
    with patch("src.backend.app_backend.threading.Thread") as thread:
        AppBackend.checkForUpdates(app, False)
    thread.assert_not_called()
