# -*- coding: utf-8 -*-
"""The copied Unity code reports events by key; this turns them into the app's log, bar and dialogs."""
from __future__ import annotations

from typing import Any, Callable

from src.games.unity.progress import NOTIFICATION_LEVELS, ProgressEvent, ProgressLogFilter

# Events the user must see even when the log is not open.
_DIALOGS = frozenset({"pipeline.anti_mod_detected", "installer.delayed_start_after_crash"})


def message(config: Any, key: str, **params: Any) -> str:
    """``installer.done`` is the log text ``unity_installer_done``."""
    return config.get_log_text("unity_" + key.replace(".", "_"), key, **params)


def reporter(config: Any, log: Callable[[str, str], None], progress: Callable[[int, int, str], None],
             warn: Callable[[str, str], None]) -> Callable[[ProgressEvent], None]:
    wanted = ProgressLogFilter()

    def report(event: ProgressEvent) -> None:
        text = message(config, event.key, **event.message_params())
        level = NOTIFICATION_LEVELS.get(event.key, "info")
        if event.total > 0:
            progress(event.current, event.total, text)
        if wanted.should_log(event):
            log(level, text)
        if event.key in _DIALOGS:
            warn("Unity", text)

    return report
