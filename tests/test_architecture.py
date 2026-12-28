"""Who may import whom (design: one app, one shared core)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
ENGINES = ("renpy", "unity", "godot", "rpgmaker")
SHARED = ("translation", "pipeline", "editor", "glossary", "fonts", "utils")


def _imports(folder: Path):
    for path in folder.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                for name in [node.module] + [f"{node.module}.{alias.name}" for alias in node.names]:
                    yield path.relative_to(SRC).as_posix(), node.lineno, name
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    yield path.relative_to(SRC).as_posix(), node.lineno, alias.name


def _engine(name: str) -> str:
    parts = name.split(".")
    return parts[2] if len(parts) > 2 and parts[:2] == ["src", "games"] and parts[2] in ENGINES else ""


def test_shared_code_imports_no_engine():
    assert [hit for folder in SHARED for hit in _imports(SRC / folder) if _engine(hit[2])] == []


def test_the_interface_imports_no_engine():
    """It asks the registry for the selected game's module."""
    assert [hit for hit in _imports(SRC / "backend") if hit[2].startswith(
        ("src.games.renpy", "src.games.unity", "src.games.godot", "src.games.rpgmaker"))] == []


def test_engines_do_not_import_each_other():
    wrong = [hit for engine in ENGINES for hit in _imports(SRC / "games" / engine) if _engine(hit[2]) not in ("", engine)]
    assert wrong == []


def test_engines_know_nothing_about_the_interface():
    assert [hit for hit in _imports(SRC / "games") if hit[2].startswith(("src.backend", "src.cli_main", "PyQt6"))] == []
