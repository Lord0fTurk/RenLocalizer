"""The 3.0.0 folder layout: nothing left behind, every module importable."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

_spec = importlib.util.spec_from_file_location("move_map", ROOT / "scripts" / "move_map.py")
move_map = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(move_map)


def _python_folders():
    return sorted({path.parent for path in SRC.rglob("*.py")})


def test_no_file_remains_at_an_old_path():
    """A file at an old path would be packaged twice (the spec collects all of src).

    GitHub main is uploaded by hand, so a moved file stays there until it is
    deleted; CI then fails here before a release is built from both copies.
    ``python scripts/move_map.py --list-deletions`` lists what to delete.
    """
    left = []
    for old in move_map.MOVES:
        base = ROOT / Path(*old.split("."))
        for candidate in (base.with_suffix(".py"), base / "__init__.py"):
            if candidate.is_file() and candidate != SRC / "__init__.py":
                left.append(candidate.relative_to(ROOT).as_posix())
    assert left == []


def test_every_new_module_exists():
    missing = [new for new in move_map.MOVES.values()
               if not (ROOT / Path(*new.split("."))).with_suffix(".py").is_file()
               and not (ROOT / Path(*new.split(".")) / "__init__.py").is_file()]
    assert missing == []


def test_every_package_has_init():
    assert [str(f.relative_to(ROOT)) for f in _python_folders() if not (f / "__init__.py").is_file()] == []


def test_folder_names_are_lower_case():
    names = {part for folder in _python_folders() for part in folder.relative_to(ROOT).parts}
    assert [name for name in names if name != name.lower()] == []


def test_every_module_imports_on_its_own():
    """Each module imports with nothing of src loaded before it, so no import order hides a cycle."""
    modules = sorted(".".join(p.relative_to(ROOT).with_suffix("").parts).removesuffix(".__init__")
                     for p in SRC.rglob("*.py"))
    code = (
        "import importlib, sys, traceback\n"
        "failed = []\n"
        f"for name in {modules!r}:\n"
        "    for loaded in [m for m in sys.modules if m == 'src' or m.startswith('src.')]:\n"
        "        del sys.modules[loaded]\n"
        "    try:\n"
        "        importlib.import_module(name)\n"
        "    except Exception as exc:\n"
        "        failed.append(f'{name}: {type(exc).__name__}: {exc}')\n"
        "print('\\n'.join(failed)); sys.exit(bool(failed))\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                          encoding="utf-8", errors="replace", timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_paths_computed_from_a_moved_file_still_point_at_the_program_root():
    sys.path.insert(0, str(ROOT))
    from src.games.renpy.tools.external_tm import ExternalTMStore

    assert Path(ExternalTMStore(tm_dir="tm").tm_dir) == ROOT / "tm"


def test_language_tables_do_not_form_a_cycle():
    """src/fonts is shared; it must not depend on a game."""
    offenders = [p.name for p in (SRC / "fonts").glob("*.py") if "src.games" in p.read_text(encoding="utf-8")]
    assert offenders == []


def test_deletion_list_names_the_old_folders_and_files():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "move_map.py"), "--list-deletions"],
                          capture_output=True, encoding="utf-8", timeout=60)
    assert proc.returncode == 0, proc.stderr
    listed = proc.stdout.splitlines()
    assert listed == ["src/core/", "src/tools/", "src/utils/data_transfer.py", "src/utils/extraction_ledger.py",
                      "src/utils/rpa_parser.py", "src/utils/unrpa_adapter.py", "src/utils/unrpyc_adapter.py"]
    assert not any((ROOT / path).is_file() or list((ROOT / path).rglob("*.py")) for path in listed)


def test_git_ignores_no_source_file():
    """An ignore rule for the Ren'Py SDK ("renpy/") also hid new files in src/games/renpy."""
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    proc = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--", "src", "tests", "scripts"],
                          cwd=ROOT, capture_output=True, encoding="utf-8", timeout=60)
    assert [p for p in proc.stdout.splitlines() if p.endswith((".py", ".qml"))] == []
