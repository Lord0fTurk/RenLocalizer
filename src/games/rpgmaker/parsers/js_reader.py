# -*- coding: utf-8 -*-
"""One helper process that reads JavaScript files in turn.

Starting it costs a few hundred milliseconds, and a game has a hundred plugins. It stays a process of its
own, so a crash in the native parser takes the helper down and not the app; the next file gets a new one.
"""
from __future__ import annotations

import atexit
import json
import subprocess
import threading
from typing import Optional

from .js_worker_command import js_worker

_lock = threading.Lock()
_process: Optional[subprocess.Popen] = None


def ask(mode: str, code: str, timeout: float) -> object:
    """The helper's answer for *code*. *mode* is "spans" or "validate".

    OSError when the helper cannot start or dies, ValueError on a broken answer,
    subprocess.TimeoutExpired when it takes longer than *timeout* seconds.
    """
    global _process
    source = code.encode("utf-8", errors="replace")
    with _lock:
        if _process is None or _process.poll() is not None:
            _stop()
            command, folder = js_worker("--serve")
            _process = subprocess.Popen(
                command, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        process = _process
        timed_out = threading.Event()

        def stop_waiting() -> None:
            timed_out.set()
            process.kill()

        timer = threading.Timer(timeout, stop_waiting)
        timer.start()
        try:
            process.stdin.write(f"{mode} {len(source)}\n".encode("ascii") + source)
            process.stdin.flush()
            length = int(process.stdout.readline())
            answer = process.stdout.read(length)
            if len(answer) != length:
                raise OSError("the JavaScript helper stopped in the middle of an answer")
            return json.loads(answer.decode("utf-8"))
        except (OSError, ValueError) as exc:
            _stop()
            if timed_out.is_set():
                raise subprocess.TimeoutExpired("JavaScript helper", timeout) from exc
            raise OSError(f"the JavaScript helper failed: {exc}") from exc
        finally:
            timer.cancel()


def close() -> None:
    """End the helper: after a run, so that nothing keeps the program's files open."""
    with _lock:
        _stop()


def _stop() -> None:
    global _process
    process, _process = _process, None
    if process is None:
        return
    process.kill()
    process.wait()
    for stream in (process.stdin, process.stdout):
        try:
            stream.close()
        except OSError:
            pass  # the pipe of a dead process


atexit.register(close)
