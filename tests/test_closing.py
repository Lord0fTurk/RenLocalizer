# -*- coding: utf-8 -*-
"""Closing the program while work goes on in the background."""
import threading
import time
from pathlib import Path

from src.backend.closing import wait_for_threads


def test_closing_waits_for_work_that_is_about_to_end():
    done = []
    threading.Thread(target=lambda: (time.sleep(0.2), done.append(True)), daemon=True).start()
    wait_for_threads(10)
    assert done == [True]


def test_closing_does_not_wait_for_ever():
    stop = threading.Event()
    threading.Thread(target=stop.wait, daemon=True).start()
    started = time.monotonic()
    wait_for_threads(0.2)
    stop.set()
    assert 0.1 < time.monotonic() - started < 5


def test_the_program_outlives_its_background_work():
    """Qt objects deleted under a running thread end the process with a crash instead of an exit."""
    source = (Path(__file__).resolve().parents[1] / "run.py").read_text(encoding="utf-8")
    assert source.index("_KEPT_UNTIL_EXIT.append(app)") < source.index("backend = AppBackend(parent=app)")
    assert source.index("exit_code = app.exec()") < source.index("wait_for_threads()")
