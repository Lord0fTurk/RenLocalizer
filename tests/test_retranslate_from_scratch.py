# -*- coding: utf-8 -*-
"""Tests for 'Retranslate from scratch' mode (backup, rollback, cache/TM bypass)."""

import json
import sys
from pathlib import Path

import pytest

from src.core.pipeline.backup import (
    backup_tl_language_dir,
    has_existing_tl_files,
    restore_tl_backup,
)
from src.core.pipeline.orchestrator import TranslationPipeline
from src.core.tl_parser import TranslationEntry, TranslationFile
from src.core.translators.base import (
    BaseTranslator,
    TranslationEngine,
    TranslationRequest,
    TranslationResult,
)
from src.core.translators.manager import TranslationManager
from src.utils.config import ConfigManager


class _TaggingTranslator(BaseTranslator):
    """Test translator that tags every translated line with its engine label."""

    def __init__(self, tag: str) -> None:
        super().__init__()
        self.tag = tag
        self.calls: list[str] = []

    async def translate_single(self, request: TranslationRequest) -> TranslationResult:
        self.calls.append(request.text)
        return TranslationResult(
            original_text=request.text,
            translated_text=f"{self.tag}: {request.text}",
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            engine=request.engine,
            success=True,
        )

    async def translate_batch(self, requests: list[TranslationRequest]) -> list[TranslationResult]:
        return [await self.translate_single(r) for r in requests]

    def get_supported_languages(self):
        return {"en": "English", "tr": "Turkish"}


def _make_config(tmp_path: Path) -> ConfigManager:
    cfg = ConfigManager(str(tmp_path / "config.json"))
    cfg.data_dir = str(tmp_path / "data")
    cfg.translation_settings.use_cache = True
    cfg.translation_settings.use_global_cache = True
    cfg.translation_settings.use_external_tm = False
    cfg.translation_settings.enable_runtime_hook = False
    cfg.translation_settings.auto_protect_character_names = False
    return cfg


def test_backup_and_restore_round_trip(tmp_path: Path):
    tl_dir = tmp_path / "game" / "tl" / "turkish"
    tl_dir.mkdir(parents=True)
    rpy = tl_dir / "script.rpy"
    rpy.write_text('translate turkish strings:\n    old "Hello"\n    new "Merhaba"\n', encoding="utf-8")

    assert has_existing_tl_files(tl_dir)
    backup_dir = backup_tl_language_dir(tl_dir, tmp_path / "data", "proj1", "turkish")
    assert backup_dir is not None
    # Backup must live outside game/tl/ so Ren'Py never scans it.
    assert "game" not in backup_dir.parts

    # Simulate a partial/corrupted overwrite during a cancelled run.
    rpy.write_text('translate turkish strings:\n    old "Hello"\n    new ""\n', encoding="utf-8")
    extra = tl_dir / "partial.rpy"
    extra.write_text("# partial\n", encoding="utf-8")

    assert restore_tl_backup(backup_dir, tl_dir) is True
    assert 'new "Merhaba"' in rpy.read_text(encoding="utf-8")
    assert not extra.exists()


def test_collect_entries_queues_already_translated_lines_only_in_from_scratch(tmp_path: Path):
    cfg = _make_config(tmp_path)
    tm = TranslationManager(cfg)
    pipeline = TranslationPipeline(cfg, tm)

    tl_file = TranslationFile(
        file_path=str(tmp_path / "script.rpy"),
        language="turkish",
        entries=[
            TranslationEntry(
                original_text="Hello there.",
                translated_text="Merhaba orada.",
                file_path=str(tmp_path / "script.rpy"),
                line_number=10,
                entry_type="dialogue",
            ),
            TranslationEntry(
                original_text="Goodbye now.",
                translated_text="Şimdi hoşça kal.",
                file_path=str(tmp_path / "script.rpy"),
                line_number=20,
                entry_type="dialogue",
            ),
        ],
    )

    pipeline.retranslate_from_scratch = False
    normal_entries, _ = pipeline._collect_entries_to_translate([tl_file])
    assert normal_entries == []

    pipeline.retranslate_from_scratch = True
    scratch_entries, _ = pipeline._collect_entries_to_translate([tl_file])
    assert len(scratch_entries) == 2
    assert all(e.translated_text == "" for e in scratch_entries)


def test_from_scratch_bypasses_cross_engine_cache_and_dedups_within_session(tmp_path: Path):
    cfg = _make_config(tmp_path)
    tm = TranslationManager(cfg)
    engine_b = _TaggingTranslator("EngineB")
    tm.add_translator(TranslationEngine.GOOGLE, engine_b)

    # Seed cross-engine cache with an old translation from another engine.
    tm._cache[(TranslationEngine.DEEPL.value, "en", "tr", "Good morning!")] = TranslationResult(
        original_text="Good morning!",
        translated_text="Eski motor çevirisi",
        source_lang="en",
        target_lang="tr",
        engine=TranslationEngine.DEEPL,
        success=True,
    )

    tl_dir = tmp_path / "game" / "tl" / "turkish"
    tl_dir.mkdir(parents=True)
    rpy = tl_dir / "dialogue.rpy"
    rpy.write_text(
        'translate turkish strings:\n'
        '\n'
        '    old "Good morning!"\n'
        '    new "Eski motor çevirisi"\n'
        '\n'
        '    old "Good morning!"\n'
        '    new "Eski motor çevirisi"\n',
        encoding="utf-8",
    )

    pipeline = TranslationPipeline(cfg, tm)
    pipeline.configure(
        game_exe_path=str(tl_dir),
        target_language="turkish",
        source_language="en",
        engine=TranslationEngine.GOOGLE,
        is_tl_mode=True,
        retranslate_from_scratch=True,
    )
    results = []
    pipeline.finished.connect(results.append)
    pipeline.run()

    assert results and results[0].success is True
    # Must have bypassed the old DeepL cache and called EngineB once (deduped in-session).
    assert engine_b.calls == ["Good morning!"]
    updated = rpy.read_text(encoding="utf-8")
    assert "EngineB: Good morning!" in updated
    assert "Eski motor çevirisi" not in updated


def test_from_scratch_restores_backup_when_run_fails(tmp_path: Path):
    cfg = _make_config(tmp_path)
    tm = TranslationManager(cfg)
    # No translator registered and engine unavailable -> pipeline fails after backup.
    tl_dir = tmp_path / "game" / "tl" / "turkish"
    tl_dir.mkdir(parents=True)
    rpy = tl_dir / "dialogue.rpy"
    original_content = (
        'translate turkish strings:\n'
        '\n'
        '    old "Good evening!"\n'
        '    new "İyi akşamlar!"\n'
    )
    rpy.write_text(original_content, encoding="utf-8")

    pipeline = TranslationPipeline(cfg, tm)
    pipeline.configure(
        game_exe_path=str(tl_dir),
        target_language="turkish",
        source_language="en",
        engine=TranslationEngine.GOOGLE,
        is_tl_mode=True,
        retranslate_from_scratch=True,
    )

    def _boom(*_args, **_kwargs):
        rpy.write_text("# corrupted mid-run\n", encoding="utf-8")
        raise RuntimeError("simulated network crash")

    pipeline.translate_existing_tl = _boom  # type: ignore[method-assign]
    results = []
    pipeline.finished.connect(results.append)
    pipeline.run()

    assert results and results[0].success is False
    assert rpy.read_text(encoding="utf-8") == original_content


@pytest.mark.skipif(sys.platform != "win32", reason="Requires Windows file sharing")
def test_locked_strings_json_fails_before_export_and_restores_dialogue(tmp_path, monkeypatch):
    from src.core import exporter

    game_dir = tmp_path / "game"
    tl_dir = game_dir / "tl" / "turkish"
    tl_dir.mkdir(parents=True)
    (game_dir / "script.rpy").write_text('label start:\n    "Good morning!"\n    return\n', encoding="utf-8")
    dialogue = tl_dir / "script.rpy"
    dialogue.write_text(
        'translate turkish strings:\n\n    old "Good morning!"\n    new "Eski ceviri."\n',
        encoding="utf-8",
    )
    old_dialogue = dialogue.read_bytes()
    strings = tl_dir / "strings.json"
    old_strings = json.dumps({"translations": {"Legacy runtime string.": "Eski runtime cevirisi."}})
    strings.write_text(old_strings, encoding="utf-8")

    config = _make_config(tmp_path)
    config.translation_settings.output_mode = "strings"
    manager = TranslationManager(config)
    translator = _TaggingTranslator("Fresh")
    manager.add_translator(TranslationEngine.GOOGLE, translator)
    pipeline = TranslationPipeline(config, manager)
    pipeline.configure(
        game_exe_path=str(tmp_path), target_language="turkish", source_language="en",
        engine=TranslationEngine.GOOGLE, auto_unren=False, include_rpyc=False,
        retranslate_from_scratch=True,
    )
    results = []
    exports = []
    pipeline.finished.connect(results.append)
    monkeypatch.setattr(exporter, "export_strings_to_rpy", lambda *args: exports.append(args) or True)

    with strings.open("rb"):
        pipeline.run()

    assert translator.calls
    assert len(results) == 1 and not results[0].success
    assert results[0].stage.value == "error"
    assert str(strings) in results[0].error
    assert not exports
    assert strings.read_text(encoding="utf-8") == old_strings
    assert dialogue.read_bytes() == old_dialogue


@pytest.mark.skipif(sys.platform != "win32", reason="Requires Windows file sharing")
def test_locked_changed_backup_file_leaves_live_files_and_snapshot(tmp_path):
    tl_dir = tmp_path / "tl"
    tl_dir.mkdir()
    strings = tl_dir / "strings.json"
    dialogue = tl_dir / "dialogue.rpy"
    strings.write_text("old json", encoding="utf-8")
    dialogue.write_text("old dialogue", encoding="utf-8")
    snapshot = backup_tl_language_dir(tl_dir, tmp_path / "data", "test", "turkish")
    assert snapshot is not None
    strings.write_text("new json", encoding="utf-8")
    dialogue.write_text("new dialogue", encoding="utf-8")
    extra = tl_dir / "added.rpy"
    extra.write_text("new file", encoding="utf-8")

    with strings.open("rb"):
        assert not restore_tl_backup(snapshot, tl_dir)
        assert strings.read_text(encoding="utf-8") == "new json"
        assert dialogue.read_text(encoding="utf-8") == "old dialogue"
        assert extra.is_file()

    assert restore_tl_backup(snapshot, tl_dir)
    assert strings.read_text(encoding="utf-8") == "old json"
    assert not extra.exists()
