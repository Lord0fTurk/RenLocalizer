"""scripts/parity.py: the before/after comparison the 3.0.0 refactor is checked with."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "parity.py"


@pytest.fixture(scope="module")
def parity():
    spec = importlib.util.spec_from_file_location("parity", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(root: Path, rel: str, text: str = "x") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _game(root: Path) -> Path:
    _write(root, "game/options.rpy", 'define config.name = _("Night Garden")\n')
    _write(root, "game/script.rpy",
           'define e = Character("Eileen")\n\nlabel start:\n'
           '    e "Good morning, how are you today?"\n'
           '    menu:\n        "Open the door":\n            pass\n')
    _write(root, "game/images/bg.png", "not really a picture")
    return root


def test_diff_reports_added_removed_and_changed(parity):
    old = {"a": "1", "b": "1", "c": "1"}
    new = {"a": "1", "b": "2", "d": "1"}
    assert parity.diff(old, new) == ["~ b", "- c", "+ d"]


def test_snapshot_ignores_diagnostics_caches_and_run_state(parity, tmp_path):
    for rel in ("game/tl/turkish/script.rpy", "game/tl/.diagnostics/turkish/report.json",
                "game/tl/turkish/translation_cache.json", "game/cache/bytecode.rpyb",
                "run_state.json", ".parity-copy"):
        _write(tmp_path, rel)
    assert list(parity.snapshot(tmp_path)) == ["game/tl/turkish/script.rpy"]


def test_snapshot_ignores_the_random_name_of_the_decompile_folder(parity, tmp_path):
    for name, temp in (("a", "7anw7df3"), ("b", "_m9qepqc")):
        _write(tmp_path / name, "game/tl/turkish/x.rpy",
               f"    # ..\\..\\renlocalizer_unrpyc_{temp}\\script.rpy:4\n")
    assert parity.snapshot(tmp_path / "a") == parity.snapshot(tmp_path / "b")


def test_copy_skips_media_and_marks_the_copy(parity, tmp_path):
    source = _game(tmp_path / "source")
    dest = tmp_path / "copy"
    assert parity.main(["copy", "--source", str(source), "--dest", str(dest)]) == 0
    assert (dest / ".parity-copy").is_file()
    assert (dest / "game" / "script.rpy").is_file()
    assert not (dest / "game" / "images" / "bg.png").exists()


def test_copy_refuses_a_folder_that_is_not_empty(parity, tmp_path):
    source = _game(tmp_path / "source")
    dest = tmp_path / "copy"
    _write(dest, "something.txt")
    assert parity.main(["copy", "--source", str(source), "--dest", str(dest)]) != 0


def test_run_refuses_a_folder_without_the_copy_marker(parity, tmp_path):
    game = _game(tmp_path / "real-game")
    before = parity.snapshot(game)
    assert parity.main(["run", "--game", str(game), "--out", str(tmp_path / "out.json")]) != 0
    assert parity.snapshot(game) == before
    assert not (tmp_path / "out.json").exists()


def test_two_runs_on_fresh_copies_are_identical(parity, tmp_path):
    source = _game(tmp_path / "source")
    results = []
    for name in ("one", "two"):
        copy = tmp_path / name
        parity.main(["copy", "--source", str(source), "--dest", str(copy)])
        out = tmp_path / f"{name}.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "run", "--game", str(copy), "--out", str(out)],
            capture_output=True, encoding="utf-8", errors="replace", timeout=120,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        results.append(out)
    translated = (tmp_path / "one" / "game" / "tl" / "turkish").rglob("*.rpy")
    assert any("[!!! Good morning" in p.read_text(encoding="utf-8-sig") for p in translated)
    assert parity.main(["compare", str(results[0]), str(results[1])]) == 0
