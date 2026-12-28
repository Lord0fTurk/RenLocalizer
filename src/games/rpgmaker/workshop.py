# -*- coding: utf-8 -*-
"""The file handling of one RPG Maker game: collecting, writing back, reports."""
from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional

from src.games.rpgmaker.backup import BackupManager
from src.games.rpgmaker.collect import CollectMixin
from src.games.rpgmaker.coverage import CoverageMixin
from src.games.rpgmaker.engine_profiler import EngineProfiler, ProjectProfile
from src.games.rpgmaker.hendrix import HendrixMixin
from src.games.rpgmaker.parsers.js_ast_extractor import JavaScriptAstAuditExtractor
from src.games.rpgmaker.write_back import WriteBackMixin
from src.pipeline.signals import Signal

logger = logging.getLogger(__name__)


class Workshop(CollectMixin, CoverageMixin, WriteBackMixin, HendrixMixin):
    """*settings* are the values of the engine's options plus ``project_path``, ``source_lang``, ``target_lang``."""

    def __init__(self, settings: Dict[str, Any], cancelled: Callable[[], bool] = lambda: False,
                 backup_dir: Optional[str] = None) -> None:
        self.settings = settings
        self.cancelled = cancelled
        self.log_message = Signal("log_message")                # (level, message)
        self.progress_updated = Signal("progress_updated")      # (done, total, text)
        self.logger = logger
        self.js_ast_audit_extractor = JavaScriptAstAuditExtractor()
        self.backup_manager = BackupManager(backup_dir) if backup_dir else None
        self._progress_throttle_ms = 250
        self._parsed_data_cache: Dict[str, Any] = {}
        self._pending_patch_font_path: Optional[str] = None
        self._pending_patch_font_family: Optional[str] = None
        self._project_profile: Optional[ProjectProfile] = None

    @property
    def should_stop(self) -> bool:
        return self.cancelled()

    def profile(self) -> Optional[ProjectProfile]:
        """What kind of game it is; None when that cannot be told."""
        try:
            self._project_profile = EngineProfiler(self.settings["project_path"]).profile()
        except Exception as exc:        # a broken project file must not stop the run: the profile only tunes it
            self.logger.warning("Engine profiling failed: %s", exc)
        return self._project_profile
