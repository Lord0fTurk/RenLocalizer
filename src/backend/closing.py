# -*- coding: utf-8 -*-
"""Leaving the program while background work is still going on."""
from __future__ import annotations

import threading
import time


def wait_for_threads(seconds: float = 2.0) -> None:
    """Give background threads up to *seconds* in all to end.

    They report through signals of the interface's objects. Sending one while the
    object is being deleted crashes the process, and Python's own check comes too early to see it.
    """
    deadline = time.monotonic() + seconds
    for thread in threading.enumerate():
        if thread is not threading.current_thread() and thread is not threading.main_thread():
            thread.join(max(0.0, deadline - time.monotonic()))
