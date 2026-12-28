"""What the three adapters share.

Each adapter runs one of the apps 3.0.0 replaces, from its reference copy in
Projeler/, on a disposable copy of a game. It writes down the texts the app sent
to its engine and the files it put into the game, so the new code can be
compared with it. Nothing is written into Projeler/ and nothing goes online.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import socket
import sys
import tempfile
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent.parent
MARK = "§"  # what the fake engine puts before a text


def _parity():
    """scripts/parity.py by path: in this process ``src`` is the old app's package."""
    spec = importlib.util.spec_from_file_location("parity", ROOT / "scripts" / "parity.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _go_offline() -> None:
    """Only this computer can be reached: asyncio talks to itself over 127.0.0.1."""
    def guarded(original):
        def connect(self, address):
            if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1"):
                raise OSError("The comparison runs offline.")
            return original(self, address)
        return connect

    def no_lookup(host, *_args, **_kwargs):
        raise OSError(f"The comparison runs offline ({host}).")

    socket.socket.connect = guarded(socket.socket.connect)  # type: ignore[method-assign]
    socket.socket.connect_ex = guarded(socket.socket.connect_ex)  # type: ignore[method-assign]
    socket.getaddrinfo = no_lookup


def main(project: str, data_dir_env: str, run: Callable[[Path, str, list[str]], None]) -> int:
    """``run(game, language, texts)`` translates *game* and appends every text it sends to *texts*."""
    parser = argparse.ArgumentParser(description=f"Record what {project} does with a copy of a game.")
    parser.add_argument("--game", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--language", default="tr")
    parser.add_argument("--project", type=Path, default=ROOT / "Projeler" / project)
    args = parser.parse_args()
    parity = _parity()
    game, out = args.game.resolve(), args.out.resolve()
    if not (game / parity.MARKER).is_file():
        print(f"Refusing to write into {game}: it is not a copy made by 'parity.py copy'.", file=sys.stderr)
        return 2

    sys.dont_write_bytecode = True
    _go_offline()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        os.environ.update(APPDATA=data, LOCALAPPDATA=data, XDG_DATA_HOME=data, PYTHONDONTWRITEBYTECODE="1")
        os.environ[data_dir_env] = data
        os.environ[data_dir_env.replace("_DATA_DIR", "_NO_KEYRING")] = "1"
        os.environ["PYTHONPATH"] = str(args.project.resolve())  # its worker processes
        os.chdir(data)
        sys.path.insert(0, str(args.project.resolve()))
        before = parity.stamps(game)
        texts: list[str] = []
        run(game, args.language, texts)
        record = {"texts": sorted(set(texts)), "files": parity.changed_files(game, before)}
        os.chdir(ROOT)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


def fake_manager(manager_class, result_class, texts: list[str]) -> None:
    """GodotLocalizer and UnityLocalizer: answer every batch without an engine, one batch at a time."""
    def translate_batch(self, batch, source_lang="auto", target_lang="tr", engine_type=None):
        texts.extend(batch)
        return [result_class(text, MARK + text, source_lang, target_lang, engine_type, True) for text in batch]

    manager_class.translate_batch = translate_batch
    manager_class.concurrency_for = lambda self, engine: 1
