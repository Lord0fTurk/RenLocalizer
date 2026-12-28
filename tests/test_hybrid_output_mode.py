# -*- coding: utf-8 -*-
"""Tests for Hybrid output mode (Native TLID dialogues + UI-only strings.json)."""

import json
from pathlib import Path

from src.games.renpy.write.saving import generate_strings_json, manage_runtime_hook
from src.games.renpy.extract.tl_parser import TranslationEntry, TranslationFile
from src.utils.config import ConfigManager, TranslationSettings


def test_translation_settings_accepts_hybrid_output_mode():
    ts = TranslationSettings(output_mode="hybrid")
    assert ts.output_mode == "hybrid"


def test_hybrid_mode_writes_only_non_dialogue_strings_to_strings_json(tmp_path: Path):
    cfg = ConfigManager(str(tmp_path / "cfg.json"))
    cfg.translation_settings.output_mode = "hybrid"
    cfg.translation_settings.enable_runtime_hook = True

    tl_dir = tmp_path / "game" / "tl" / "turkish"
    tl_dir.mkdir(parents=True)

    tl_file = TranslationFile(
        file_path=str(tl_dir / "script.rpy"),
        language="turkish",
        entries=[
            TranslationEntry(
                original_text="Hello there, friend!",
                translated_text="Merhaba arkadaşım!",
                file_path=str(tl_dir / "script.rpy"),
                line_number=10,
                entry_type="dialogue",
            ),
            TranslationEntry(
                original_text="Buy school supplies and uniforms.",
                translated_text="Okul malzemeleri ve üniforma satın alın.",
                file_path=str(tl_dir / "script.rpy"),
                line_number=20,
                entry_type="string",
            ),
        ],
    )

    count = generate_strings_json(
        [tl_file],
        str(tl_dir),
        extra_translations={
            "Hello there, friend!": "Merhaba arkadaşım!",
            "Find school transportation.": "Okul ulaşımı bulun.",
        },
        config=cfg,
    )
    assert count is not None and count >= 2

    payload = json.loads((tl_dir / "strings.json").read_text(encoding="utf-8"))
    translations = payload["translations"]
    assert "Hello there, friend!" not in translations
    assert translations["Buy school supplies and uniforms."] == "Okul malzemeleri ve üniforma satın alın."
    assert translations["Find school transportation."] == "Okul ulaşımı bulun."


def test_manage_runtime_hook_installs_in_hybrid_and_removes_in_native(tmp_path: Path):
    proj = tmp_path / "Game"
    game_dir = proj / "game"
    tl_dir = game_dir / "tl" / "turkish"
    tl_dir.mkdir(parents=True)
    (tl_dir / "strings.json").write_text('{"translations": {"OK": "Tamam"}}', encoding="utf-8")

    cfg = ConfigManager(str(tmp_path / "cfg.json"))
    cfg.translation_settings.enable_runtime_hook = True
    logs = []

    cfg.translation_settings.output_mode = "hybrid"
    manage_runtime_hook(str(proj), "turkish", cfg, lambda lvl, msg: logs.append((lvl, msg)))
    assert (game_dir / "zzz_renlocalizer_runtime.rpy").is_file()

    cfg.translation_settings.output_mode = "native"
    manage_runtime_hook(str(proj), "turkish", cfg, lambda lvl, msg: logs.append((lvl, msg)))
    assert not (game_dir / "zzz_renlocalizer_runtime.rpy").exists()


def test_runtime_hook_bullet_prefix_lookup():
    import textwrap
    from src.games.renpy.write.runtime_hook_template import render_runtime_hook

    rendered = render_runtime_hook("turkish")
    assert 'for _bp in ("- ", "• ", "* ", "> ", "– ", "— "):' in rendered

    lines = rendered.splitlines()
    start = next(i for i, l in enumerate(lines) if "def _rl_replace_text(text):" in l)
    end = next(i for i, l in enumerate(lines[start:], start) if "# SCREEN HARVESTING" in l)
    snippet = textwrap.dedent("\n".join(lines[start:end]))
    ns = {
        "_rl_loaded": True,
        "_rl_miss_set": set(),
        "_rl_miss_limit": 500,
        "_rl_mru_cache": {},
        "_rl_mru_update": lambda k, v: None,
        "_rl_stats_mru_hits": 0,
        "_rl_prev_replace_text": None,
        "_rl_translations": {"Buy school supplies and uniforms.": "Okul malzemeleri ve üniforma satın alın."},
        "_rl_translations_ci": {},
        "_rl_alias_cache": {},
        "_rl_apply_case": lambda s, t: t,
        "_rl_fix_punct_spacing": lambda s: s,
    }
    exec(compile(snippet, "<hook>", "exec"), ns)
    replace_text = ns["_rl_replace_text"]

    assert replace_text("- Buy school supplies and uniforms.") == "- Okul malzemeleri ve üniforma satın alın."
    assert replace_text("• Buy school supplies and uniforms.") == "• Okul malzemeleri ve üniforma satın alın."
    assert replace_text("  - Buy school supplies and uniforms.") == "  - Okul malzemeleri ve üniforma satın alın."
    assert replace_text("- Unknown task") == "- Unknown task"


def test_runtime_hook_unwraps_nested_strings_json(tmp_path: Path):
    import json as _json
    import io as _io
    import textwrap
    from src.games.renpy.write.runtime_hook_template import render_runtime_hook

    rendered = render_runtime_hook("turkish")
    sj = tmp_path / "strings.json"
    sj.write_text(
        _json.dumps({
            "translations": {"Buy school supplies.": "Okul malzemeleri."},
            "dynamic": {},
        }),
        encoding="utf-8",
    )
    lines = rendered.splitlines()
    start = next(i for i, l in enumerate(lines) if "def _rl_load_translations():" in l)
    end = next(i for i, l in enumerate(lines[start + 1:], start + 1) if l.startswith("    def "))
    snippet = textwrap.dedent("\n".join(lines[start:end]))
    ns = {
        "_rl_find_strings_json": lambda: str(sj),
        "_rl_io": _io,
        "_rl_json": _json,
        "_rl_get_active_language": lambda: "turkish",
        "_rl_normalize_lookup_text": lambda s: s.strip().lower(),
        "_rl_is_ascii": lambda s: all(ord(c) < 128 for c in s),
        "_rl_apply_runtime_language_direction": lambda lang: None,
        "_rl_translations": {},
        "_rl_translations_ci": {},
        "_rl_translations_norm": {},
        "_rl_phrase_variants": [],
        "_rl_phrase_index": {},
        "_rl_loaded": False,
        "_rl_loaded_language": "",
        "_rl_template_map": [],
        "_rl_template_prefix_index": {},
        "_rl_template_suffix_index": {},
        "_rl_template_general": [],
        "_rl_mru_cache": {},
        "_rl_alias_cache": {},
        "_rl_miss_set": set(),
    }
    exec(compile(snippet, "<hook_load>", "exec"), ns)
    assert ns["_rl_load_translations"]() is True
    assert ns["_rl_loaded"] is True
    assert ns["_rl_translations"] == {"Buy school supplies.": "Okul malzemeleri."}


def test_hybrid_default_preserves_saved_output_choices(tmp_path: Path):
    config_file = tmp_path / "config.json"
    assert ConfigManager(str(config_file)).translation_settings.output_mode == "hybrid"

    for saved_mode in ("native", "strings", "hybrid"):
        config_file.write_text(
            json.dumps({"translation_settings": {"output_mode": saved_mode}}),
            encoding="utf-8",
        )
        assert ConfigManager(str(config_file)).translation_settings.output_mode == saved_mode


def test_invalid_output_mode_falls_back_to_hybrid():
    assert TranslationSettings(output_mode="unknown").output_mode == "hybrid"
