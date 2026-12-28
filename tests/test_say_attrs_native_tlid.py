# -*- coding: utf-8 -*-
"""Tests for preserving Ren'Py say image attributes in .rpy parsing and Native TLID generation."""

import hashlib
from pathlib import Path

from src.games.renpy.extract.parser import RenPyParser, say_attrs_of
from src.games.renpy.extract.extraction import generate_native_tlid_content
from src.utils.config import ConfigManager


def test_say_attrs_of_extracts_valid_attributes():
    assert say_attrs_of('    MC shysmile "Hello"', "MC") == " shysmile"
    assert say_attrs_of('    MC happy -blush @ wink "Hello"', "MC") == " happy -blush @ wink"
    assert say_attrs_of('    MC "Hello"', "MC") == ""
    assert say_attrs_of('    "Shop Owner" "Hello"', '"Shop Owner"') == ""


def test_rpy_say_attributes_preserved_in_native_tlid(tmp_path: Path):
    game_dir = tmp_path / "game"
    game_dir.mkdir(parents=True)
    rpy_file = game_dir / "eves.rpy"
    rpy_file.write_text(
        'label ERP_1_Overhear:\n'
        '    MC shysmile "I... I think you look cool on that poster..."\n',
        encoding="utf-8",
    )

    cfg = ConfigManager(str(tmp_path / "cfg.json"))
    cfg.translation_settings.output_mode = "native"
    parser = RenPyParser(cfg)
    entries = parser.extract_text_entries(rpy_file)
    assert len(entries) == 1
    assert entries[0]["character"] == "MC"
    assert entries[0].get("say_attrs") == " shysmile"

    content = generate_native_tlid_content(entries, str(game_dir), lang_name="turkish")
    expected_hash = hashlib.md5(
        'MC shysmile "I... I think you look cool on that poster..."\r\n'.encode("utf-8")
    ).hexdigest()[:8]
    assert f"translate turkish ERP_1_Overhear_{expected_hash}:" in content
    assert '# MC shysmile "I... I think you look cool on that poster..."' in content
    assert '    MC shysmile ""' in content


def test_parameterized_labels_produce_correct_native_tlid(tmp_path: Path):
    game_dir = tmp_path / "game"
    game_dir.mkdir(parents=True)
    rpy_file = game_dir / "FoodieToobs.rpy"
    rpy_file.write_text(
        'label EVENT_LandladyCookingLunch():\n'
        '    An "Why thank you Mussy, it should be ready soon."\n'
        '\n'
        'label FUNC_CookingInProgress(IsLunch, IsAttendingMeal):\n'
        '    An "Still simmering."\n',
        encoding="utf-8",
    )

    cfg = ConfigManager(str(tmp_path / "cfg2.json"))
    cfg.translation_settings.output_mode = "native"
    parser = RenPyParser(cfg)
    assert parser.hidden_label_re.match("label secret(x) hide:")
    assert not parser.label_def_re.match("label secret(x) hide:")

    entries = parser.extract_text_entries(rpy_file)
    content = generate_native_tlid_content(entries, str(game_dir), lang_name="turkish")
    assert "translate turkish EVENT_LandladyCookingLunch_" in content
    assert "translate turkish FUNC_CookingInProgress_" in content
    assert "translate turkish start_" not in content
