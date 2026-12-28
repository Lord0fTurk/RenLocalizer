# -*- coding: utf-8 -*-
"""Text assets in legacy encodings, unreadable objects, regional tables and the limited second scan."""

from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.games.unity.engine_profiler import UnityGameProfile
from src.games.unity.harvesters import harvest_collector
from src.games.unity.harvesters.asset_harvester import AssetHarvester
from src.games.unity.harvesters.harvest_collector import HarvestCollector
from src.games.unity.harvesters.harvest_stats import FileStat, HarvestStats
from src.games.unity.harvesters.typetree_text import collect_display_strings, i2_strings
from src.games.unity.parsers.loc_table import detect_layout


def _object(kind: str, read: Any) -> Any:
    return SimpleNamespace(type=SimpleNamespace(name=kind), path_id=1, read=read)


def _text_asset(script: Any) -> Any:
    return _object("TextAsset", lambda: SimpleNamespace(m_Script=script, m_Name="story"))


def _as_unitypy(raw: bytes) -> str:
    return raw.decode("utf-8", errors="surrogateescape")


@pytest.mark.parametrize("codec, lang, text", [
    ("cp932", "ja", "おかえりなさい、旅人さん。\n村への道は長くて危険です。"),
    ("gb18030", "zh-CN", "欢迎回来，旅行者。\n通往村庄的道路漫长而危险。"),
    ("utf-16", "en", "Welcome back traveler\nThe road is long"),
    ("cp1252", "fr", "Où est le château ?\nLà-bas, près de la forêt."),
])
@pytest.mark.parametrize("wrap", [bytes, _as_unitypy])
def test_text_assets_are_read_in_their_own_encoding(codec: str, lang: str, text: str, wrap: Any) -> None:
    found = AssetHarvester.extract_strings_from_object(_text_asset(wrap(text.encode(codec))), lang)
    assert found == text.splitlines()


def test_binary_payloads_are_reported_not_harvested() -> None:
    stats = HarvestStats()
    payload = bytes(range(256)) * 20
    assert AssetHarvester.extract_strings_from_object(_text_asset(_as_unitypy(payload)), "ja", None, stats) == []
    assert stats.texts_undecoded == ["story"]


def test_a_legacy_text_asset_makes_its_file_language_sensitive() -> None:
    stats = HarvestStats()
    AssetHarvester.extract_strings_from_object(_text_asset("Où est le château ?".encode("cp1252")), "en", None, stats)
    assert stats.language_sensitive


@pytest.mark.parametrize("error", [struct.error("short"), IndexError("x"), AssertionError()])
def test_an_unreadable_object_costs_only_itself(error: Exception) -> None:
    def fail() -> None:
        raise error

    stat = FileStat("a")
    assert AssetHarvester.extract_strings_from_object(_object("TextMesh", fail), "en", stat) == []
    assert stat.unreadable_objects == 1


# --- Regional versions ---


def _table(locale: str, text: str) -> dict[str, Any]:
    return {"m_LocaleId": {"m_Code": locale}, "m_TableData": [{"m_Localized": text}]}


def _harvest_tables(source: str, *tables: dict[str, Any]) -> list[str]:
    stats = HarvestStats()
    stats.file_strings["f"] = [s for t in tables for s in collect_display_strings(t, source, stats)]
    return stats.asset_strings()


def test_other_script_tables_are_used_only_without_an_exact_one() -> None:
    hans, hant = _table("zh-Hans", "欢迎"), _table("zh-TW", "歡迎")
    assert _harvest_tables("zh-CN", hans, hant) == ["欢迎"]
    assert _harvest_tables("zh-TW", hant, hans) == ["歡迎"]
    assert _harvest_tables("zh-CN", hant) == ["歡迎"]
    assert _harvest_tables("en", _table("en-US", "Hi"), _table("en-GB", "Hello")) == ["Hello", "Hi"]


def test_i2_picks_the_exact_column_and_only_text_terms() -> None:
    source = {
        "mLanguages": [{"Name": "Chinese (Traditional)", "Code": "zh-TW"}, {"Name": "Chinese (Simplified)", "Code": "zh-CN"}],
        "mTerms": [
            {"Term": "a", "TermType": 0, "Languages": ["歡迎", "欢迎"]},
            {"Term": "font", "TermType": 1, "Languages": ["ArialTC", "ArialSC"]},
            {"Term": "old", "Languages": ["開始", "开始"]},
        ],
    }
    assert i2_strings(source, "zh-CN") == ["欢迎", "开始"]
    assert i2_strings(source, "zh-TW") == ["歡迎", "開始"]


def test_csv_layout_prefers_the_exact_region() -> None:
    header = ["Key", "zh-TW", "zh-CN", "pt-PT", "pt-BR"]
    layout = detect_layout(header, "zh-CN", "pt-BR")
    assert layout is not None and (layout.source_col, layout.target_col) == (2, 4)
    other = detect_layout(["Key", "English", "pt-PT"], "en", "pt-BR")
    assert other is not None and other.target_col is None


# --- Second scan ---


def test_only_language_sensitive_files_are_scanned_again(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[tuple[str, Any]] = []
    contents = {
        "en": {"level0": ["OK", "Play"], "tables": ["OK", "Welcome"]},
        "ja": {"level0": ["OK", "Play"], "tables": ["ようこそ"]},
    }

    def scan(data_dir: Path, lang: str, *_a: Any, stats: HarvestStats, only: Any = None, **_k: Any) -> list[str]:
        calls.append((lang, only))
        for name, texts in contents[lang].items():
            if only is None or name in only:
                stats.files.append(FileStat(name, path=name, language_sensitive=name == "tables"))
                stats.file_strings[name] = texts
        stats.tables_matched += 1
        return stats.asset_strings()

    monkeypatch.setattr(harvest_collector.AssetHarvester, "harvest_data_dir", scan)
    monkeypatch.setattr(harvest_collector, "create_typetree_generator", lambda _profile: None)
    code_reads = []
    monkeypatch.setattr(HarvestCollector, "_harvest_code", staticmethod(lambda _p: code_reads.append(1) or ["Code text"]))
    profile = UnityGameProfile(game_path=tmp_path, data_dir=tmp_path)
    first = HarvestCollector(source_lang="en").collect(profile)
    second = HarvestCollector(source_lang="ja").recollect(profile, first)
    assert calls == [("en", None), ("ja", frozenset({"tables"}))] and len(code_reads) == 1
    assert sorted(second.strings) == ["Code text", "OK", "Play", "ようこそ"]
    assert len(second.stats.files) == 2 and second.stats.tables_matched == 1


def test_taking_statistics_leaves_nothing_behind() -> None:
    stats = HarvestStats(tables_matched=2, file_strings={"a": ["x"]})
    part = stats.take()
    assert part.tables_matched == 2 and part.file_strings == {"a": ["x"]}
    assert stats == HarvestStats()


@pytest.mark.parametrize("launcher", ["run.py", "run_cli.py"])
def test_worker_process_does_not_import_qt(launcher: str) -> None:
    """A spawned scan worker imports the launcher again: no window, and a frozen worker takes over at once."""
    root = Path(__file__).resolve().parents[3]
    code = f"import runpy, sys; runpy.run_path({launcher!r}, run_name='__mp_main__'); print('PyQt6' in sys.modules)"
    done = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, timeout=60)
    assert done.stdout.strip() == "False", done.stderr
    source = (root / launcher).read_text(encoding="utf-8")
    assert -1 < source.find("multiprocessing.freeze_support()") < source.find("def ")
    assert source.find("multiprocessing.freeze_support()") < source.find("from src.")
