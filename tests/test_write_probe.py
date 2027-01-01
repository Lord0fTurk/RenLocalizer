# -*- coding: utf-8 -*-
"""Pre-flight writability probe for the game folder (validating stage)."""
import os
import subprocess
import sys

import pytest

from src.utils.path_manager import probe_directory_writable


def test_probe_accepts_writable_dir_and_leaves_no_trace(tmp_path):
    assert probe_directory_writable(str(tmp_path)) is True
    assert list(tmp_path.iterdir()) == []


def test_generated_scripts_are_not_rescanned(tmp_path):
    """Our own zzz_<lang>_language.rpy docstrings were re-extracted on the next run."""
    from src.games.renpy.constants import is_renlocalizer_generated_script
    from src.games.renpy.extract.parser import RenPyParser
    from src.utils.config import ConfigManager
    from src.games.renpy.write.saving import create_language_init_file

    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(
        'label start:\n    "A perfectly normal line of dialogue here."\n    return\n', encoding="utf-8"
    )
    create_language_init_file(str(game), "turkish", ConfigManager(), lambda *a: None)
    assert (game / "zzz_turkish_language.rpy").exists()

    results = RenPyParser(ConfigManager()).extract_from_directory_with_deep_scan(game, include_deep_scan=False)
    assert [p.name for p in results] == ["script.rpy"]

    for name in ("zzz_renlocalizer_runtime.rpy", "zzz_turkish_language.rpyc", "zz_rl_exported_ui.rpy"):
        assert is_renlocalizer_generated_script(name)
    for name in ("script.rpy", "zzz_ending.rpy", "language.rpy"):
        assert not is_renlocalizer_generated_script(name)


def test_probe_rejects_missing_or_non_directory(tmp_path):
    assert probe_directory_writable(str(tmp_path / "missing")) is False
    file_path = tmp_path / "file.txt"
    file_path.write_text("x", encoding="utf-8")
    assert probe_directory_writable(str(file_path)) is False


@pytest.fixture
def refusing_folder(tmp_path):
    """A folder that lets us look but not write, like a game under Program Files."""
    folder = tmp_path / "refusing"
    folder.mkdir()
    if sys.platform == "win32":
        user = os.environ["USERNAME"]
        done = subprocess.run(["icacls", str(folder), "/deny", f"{user}:(OI)(CI)(WD,AD)"], capture_output=True)
        undo = lambda: subprocess.run(["icacls", str(folder), "/remove:d", user], capture_output=True, check=True)  # noqa: E731
    else:
        folder.chmod(0o500)
        done, undo = None, lambda: folder.chmod(0o700)
    try:
        if done is not None and done.returncode:
            pytest.skip("this drive has no permissions")
        try:
            (folder / "probe").write_bytes(b"")
        except OSError:
            yield folder
        else:
            pytest.skip("this account may write everywhere")
    finally:
        undo()


@pytest.mark.parametrize("question", [
    "from src.utils.path_manager import probe_directory_writable as ask",
    "from pathlib import Path; from src.utils.updater.target import _is_dir_writable; ask = lambda f: _is_dir_writable(Path(f))",
    "from src.utils.encoding import save_json_safely; ask = lambda f: save_json_safely(f + '/x.json', {})",
])
def test_a_refusing_folder_is_answered_at_once(refusing_folder, question):
    """tempfile.mkstemp never came back from such a folder on Windows: the app hung when the game was chosen."""
    answer = subprocess.run([sys.executable, "-c", f"import sys; {question}; print('answer', bool(ask(sys.argv[1])))",
                             str(refusing_folder)], capture_output=True, text=True, timeout=120)
    assert "answer False" in answer.stdout, answer.stderr


def test_no_module_uses_the_file_maker_that_can_hang():
    from pathlib import Path

    for file in (Path(__file__).parents[1] / "src").rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        assert "tempfile.mkstemp(" not in text and "NamedTemporaryFile(" not in text, file
