# -*- coding: utf-8 -*-
"""``--self-check``: try every part a packaged build can silently lose.

Libraries here are imported only when a game needs them, so a build without one
starts normally and fails on the first game of that kind. This asks each of them
for something real instead, and needs no game, network or setting.
"""
from __future__ import annotations

import multiprocessing
import subprocess
from pathlib import Path
from typing import Callable, List, Tuple

_SOURCE = Path(__file__).resolve().parent  # inside _internal/ in a packaged build


def _engines() -> None:
    from src.games.registry import GAME_TYPES, load_module

    for game_type in GAME_TYPES:
        load_module(game_type)


def _interface() -> None:
    needed = [_SOURCE / "gui" / "qml" / "Main.qml", _SOURCE.parent / "locales" / "en.json"]
    missing = [str(path) for path in needed if not path.is_file()]
    if missing:
        raise FileNotFoundError(", ".join(missing))


def _unity_data() -> None:
    import UnityPy  # noqa: F401
    from TypeTreeGeneratorAPI import TypeTreeGenerator
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.helpers.UnityVersion import UnityVersion

    get_typetree_node(1, UnityVersion.from_str("2021.3.0f1"))  # reads UnityPy's data file
    TypeTreeGenerator("2021.3.0f1")                            # loads the native library


def _xunity_plugin() -> None:
    plugin = _SOURCE / "games" / "unity" / "hook_manager" / "xunity_wrapper" / "XUnity.AutoTranslator.Plugin.BepInEx.dll"
    if not plugin.is_file():
        raise FileNotFoundError(str(plugin))


def _answer(queue) -> None:
    queue.put("ready")


def _worker_process() -> None:
    context = multiprocessing.get_context("spawn")  # how Unity asset files are read
    queue = context.Queue()
    process = context.Process(target=_answer, args=(queue,), daemon=True)
    process.start()
    try:
        queue.get(timeout=60)
    finally:
        process.join(10)
        if process.is_alive():
            process.terminate()


def _javascript_reader() -> None:
    from src.games.rpgmaker.parsers.js_worker_command import js_worker

    command, folder = js_worker("--validate")
    done = subprocess.run(command, cwd=folder, input=b'var greeting = "hello";', capture_output=True,
                          timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if done.returncode != 0 or b'"valid": true' not in done.stdout:
        raise RuntimeError(f"exit code {done.returncode}: {done.stderr.decode('utf-8', 'replace')[-300:]}")


def _packages() -> None:
    import arabic_reshaper
    import google.genai  # noqa: F401  (loaded on first use, so a missing one would show late)
    import lark  # noqa: F401
    import lz4.block  # noqa: F401
    import openai  # noqa: F401
    import py7zr  # noqa: F401
    import rubymarshal.reader  # noqa: F401
    from bidi.algorithm import get_display
    from cryptography.hazmat.primitives.ciphers import Cipher  # noqa: F401
    from py3langid.langid import LanguageIdentifier, MODEL_FILE

    try:
        from compression import zstd  # noqa: F401  (Python 3.14+)
    except ImportError:
        import zstandard  # noqa: F401
    get_display(arabic_reshaper.reshape("سلام"))
    LanguageIdentifier.from_model_file(MODEL_FILE)


CHECKS: List[Tuple[str, Callable[[], None]]] = [
    ("interface files", _interface),
    ("game engines", _engines),
    ("libraries and their data", _packages),
    ("Unity asset data", _unity_data),
    ("Unity game plugin", _xunity_plugin),
    ("helper process", _worker_process),
    ("JavaScript reader", _javascript_reader),
]


def run(write: Callable[[str], None] = print) -> int:
    """One line per part; 0 when all of them work."""
    failed = 0
    for name, check in CHECKS:
        try:
            check()
        except Exception as exc:  # the point is to report whatever it is
            failed += 1
            write(f"FAIL  {name}: {type(exc).__name__}: {exc}")
        else:
            write(f"ok    {name}")
    return 1 if failed else 0


def run_from_command_line() -> int:
    """For the launchers; the windowed program has no console to write to."""
    return run(lambda line: print(line, flush=True))
