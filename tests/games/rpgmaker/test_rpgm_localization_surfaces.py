"""Tests for external localization surface discovery, Remtairy loc parser, and code protection."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from shop import make_shop
from src.games.rpgmaker.parser_factory import get_parser
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.parsers.remtairy_loc_parser import (
    RemtairyLocParser,
    is_remtairy_loc_file,
    remtairy_target_filenames,
    resolve_remtairy_language,
)
from src.games.rpgmaker.validation import Validator


def _write_plugins_js(js_dir: Path, plugins: list[dict]) -> Path:
    js_dir.mkdir(parents=True, exist_ok=True)
    plugins_js = js_dir / "plugins.js"
    plugins_js.write_text(
        f"var $plugins =\n{json.dumps(plugins, ensure_ascii=False)};\n",
        encoding="utf-8",
    )
    return plugins_js


def _create_remtairy_loc_tree(www_dir: Path) -> Path:
    loc_dir = www_dir / "loc"
    loc_dir.mkdir(parents=True, exist_ok=True)
    (loc_dir / "RemDesc_EN.json").write_text(
        json.dumps(
            {
                "testing": {"text": ["test"]},
                "skill_1_desc": {
                    "text": [
                        r"\C[2]Deals %1 fire damage.",
                        r"\REM_DESC[skill_1_sub]",
                    ]
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (loc_dir / "RemDesc_JP.json").write_text(
        json.dumps({"skill_1_desc": {"text": ["炎ダメージを与える。"]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (loc_dir / "RemDesc_RU.json").write_text(
        json.dumps({"skill_1_desc": {"text": ["Наносит урон огнём."]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (loc_dir / "RemMap_EN.json").write_text(
        json.dumps(
            {
                "map1_intro": {
                    "text": [
                        "",
                        r"\#The guard steps into the corridor.",
                    ]
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (loc_dir / "RemMap_JP.json").write_text(
        json.dumps({"map1_intro": {"text": ["看守が廊下に入った。"]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (loc_dir / "RemMap_RU.json").write_text(
        json.dumps({"map1_intro": {"text": ["Охранник входит в коридор."]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (loc_dir / "RemLines.json").write_text(
        json.dumps(
            {
                "testing": {"en": ["test line"], "jp": ["テスト行"]},
                "sample copy": {"en": ["copy line"], "jp": ["コピー"]},
                "guard_taunt_1": {
                    "en": [r"\fb\C[5]Stand back, prisoner!"],
                    "jp": [r"\fb\C[5]下がれ、囚人！"],
                    "kr": ["물러서라!"],
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (loc_dir / "RemLines_RU.json").write_text(
        json.dumps({"guard_taunt_1": {"text": ["Назад, заключённый!"]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (loc_dir / "RemEff.json").write_text(
        json.dumps({"skill_114_effect": {"text": [r"\REM_DESC[peffect_1]"]}}, ensure_ascii=False),
        encoding="utf-8",
    )
    return loc_dir


class LocalizationSurfacesTests(unittest.TestCase):
    def test_remtairy_loc_skipped_and_logged_when_plugin_missing_or_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            www_dir = Path(tmp) / "www"
            data_dir = www_dir / "data"
            data_dir.mkdir(parents=True)
            (data_dir / "Map001.json").write_text("{}", encoding="utf-8")
            _create_remtairy_loc_tree(www_dir)
            _write_plugins_js(
                www_dir / "js",
                [{"name": "RemtairyTextManager", "status": False, "parameters": {"RemLanguage": "1"}}],
            )

            pipeline = make_shop({"use_cache": False, "backup_enabled": False})
            logs: list[tuple[str, str]] = []
            pipeline.log_message.connect(lambda lvl, msg: logs.append((lvl, msg)))

            files = pipeline._collect_files(str(data_dir))
            basenames = {os.path.basename(p) for p in files}
            self.assertNotIn("RemDesc_EN.json", basenames)
            self.assertNotIn("RemMap_EN.json", basenames)
            self.assertNotIn("RemLines.json", basenames)
            self.assertTrue(
                any("Skipped unrecognized external JSON folder 'loc'" in msg for _lvl, msg in logs)
            )

    def test_remtairy_surface_collects_only_active_language_and_skips_remeff(self) -> None:
        self.assertEqual("EN", resolve_remtairy_language("auto", "1"))
        self.assertEqual("JP", resolve_remtairy_language("auto", "0"))
        self.assertEqual("RU", resolve_remtairy_language("ru", "1"))
        self.assertEqual(("RemDesc_EN.json", "RemMap_EN.json", "RemLines.json"), remtairy_target_filenames("EN"))

        with tempfile.TemporaryDirectory() as tmp:
            www_dir = Path(tmp) / "www"
            data_dir = www_dir / "data"
            data_dir.mkdir(parents=True)
            (data_dir / "Map001.json").write_text("{}", encoding="utf-8")
            _create_remtairy_loc_tree(www_dir)
            _write_plugins_js(
                www_dir / "js",
                [{"name": "RemtairyTextManager", "status": True, "parameters": {"RemLanguage": "1"}}],
            )

            # 1) auto + RemLanguage=1 -> EN files only
            pipe_en = make_shop({"source_lang": "auto", "use_cache": False, "backup_enabled": False})
            files_en = pipe_en._collect_files(str(data_dir))
            en_names = {os.path.basename(p) for p in files_en}
            self.assertTrue({"RemDesc_EN.json", "RemMap_EN.json", "RemLines.json"}.issubset(en_names))
            self.assertNotIn("RemEff.json", en_names)
            self.assertNotIn("RemDesc_JP.json", en_names)
            self.assertNotIn("RemDesc_RU.json", en_names)
            self.assertEqual("EN", pipe_en.settings.get("remtairy_language"))

            # 2) auto + RemLanguage=0 -> JP files
            _write_plugins_js(
                www_dir / "js",
                [{"name": "RemtairyTextManager", "status": True, "parameters": {"RemLanguage": "0"}}],
            )
            pipe_jp = make_shop({"source_lang": "auto", "use_cache": False, "backup_enabled": False})
            files_jp = pipe_jp._collect_files(str(data_dir))
            jp_names = {os.path.basename(p) for p in files_jp}
            self.assertTrue({"RemDesc_JP.json", "RemMap_JP.json", "RemLines.json"}.issubset(jp_names))
            self.assertNotIn("RemDesc_EN.json", jp_names)
            self.assertEqual("JP", pipe_jp.settings.get("remtairy_language"))

            # 3) Explicit source_lang="ru" overrides RemLanguage="1"
            pipe_ru = make_shop({"source_lang": "ru", "use_cache": False, "backup_enabled": False})
            files_ru = pipe_ru._collect_files(str(data_dir))
            ru_names = {os.path.basename(p) for p in files_ru}
            self.assertTrue({"RemDesc_RU.json", "RemMap_RU.json", "RemLines_RU.json"}.issubset(ru_names))
            self.assertNotIn("RemDesc_EN.json", ru_names)
            self.assertEqual("RU", pipe_ru.settings.get("remtairy_language"))

    def test_remtairy_loc_parser_roundtrip_and_sibling_language_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            www_dir = Path(tmp) / "www"
            loc_dir = _create_remtairy_loc_tree(www_dir)

            self.assertTrue(is_remtairy_loc_file(str(loc_dir / "RemDesc_EN.json")))
            self.assertFalse(is_remtairy_loc_file(str(loc_dir / "RemEff.json")))

            # RemDesc_EN
            desc_path = str(loc_dir / "RemDesc_EN.json")
            desc_parser = get_parser(desc_path, {"remtairy_language": "EN", "source_lang": "en"})
            self.assertIsInstance(desc_parser, RemtairyLocParser)
            desc_entries = desc_parser.extract_text(desc_path)
            self.assertEqual(
                [("skill_1_desc.text.0", r"\C[2]Deals %1 fire damage.", "description")],
                desc_entries,
            )
            orig_desc = json.loads(Path(desc_path).read_text(encoding="utf-8"))
            updated_desc = desc_parser.apply_translation(
                desc_path, {"skill_1_desc.text.0": r"\C[2]%1 ateş hasarı verir."}
            )
            self.assertTrue(Validator.validate_json_roundtrip(orig_desc, updated_desc).is_valid)
            self.assertEqual(r"\REM_DESC[skill_1_sub]", updated_desc["skill_1_desc"]["text"][1])

            # RemMap_EN
            map_path = str(loc_dir / "RemMap_EN.json")
            map_parser = get_parser(map_path, {"remtairy_language": "EN", "source_lang": "en"})
            map_entries = map_parser.extract_text(map_path)
            self.assertEqual(
                [("map1_intro.text.1", r"\#The guard steps into the corridor.", "message_dialogue")],
                map_entries,
            )
            updated_map = map_parser.apply_translation(
                map_path, {"map1_intro.text.1": r"\#Muhafız koridora adım atar."}
            )
            self.assertEqual("", updated_map["map1_intro"]["text"][0])
            self.assertEqual(r"\#Muhafız koridora adım atar.", updated_map["map1_intro"]["text"][1])

            # RemLines: sibling jp/kr arrays must stay untouched
            lines_path = str(loc_dir / "RemLines.json")
            lines_parser = get_parser(lines_path, {"remtairy_language": "EN", "source_lang": "en"})
            lines_entries = lines_parser.extract_text(lines_path)
            self.assertEqual(
                [("guard_taunt_1.en.0", r"\fb\C[5]Stand back, prisoner!", "message_dialogue")],
                lines_entries,
            )
            orig_lines = json.loads(Path(lines_path).read_text(encoding="utf-8"))
            updated_lines = lines_parser.apply_translation(
                lines_path, {"guard_taunt_1.en.0": r"\fb\C[5]Geri çekil, mahkum!"}
            )
            self.assertTrue(Validator.validate_json_roundtrip(orig_lines, updated_lines).is_valid)
            self.assertEqual(orig_lines["guard_taunt_1"]["jp"], updated_lines["guard_taunt_1"]["jp"])
            self.assertEqual(orig_lines["guard_taunt_1"]["kr"], updated_lines["guard_taunt_1"]["kr"])


    def test_external_locale_folder_filters_source_language_and_respects_plugin_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            www_dir = Path(tmp) / "www"
            data_dir = www_dir / "data"
            data_dir.mkdir(parents=True)
            (data_dir / "Map001.json").write_text("{}", encoding="utf-8")

            custom_dir = www_dir / "custom_i18n"
            (custom_dir / "en").mkdir(parents=True)
            (custom_dir / "ja").mkdir(parents=True)
            (custom_dir / "en" / "ui.json").write_text('{"start": "Start Game"}', encoding="utf-8")
            (custom_dir / "ja" / "ui.json").write_text('{"start": "ゲーム開始"}', encoding="utf-8")
            (custom_dir / "en.pak").write_bytes(b"PAK_BINARY")

            _write_plugins_js(
                www_dir / "js",
                [
                    {
                        "name": "DKTools_Localization",
                        "status": True,
                        "parameters": {"Locale folder": "custom_i18n", "Standard Language": "en"},
                    }
                ],
            )

            pipeline = make_shop({"source_lang": "en", "use_cache": False, "backup_enabled": False})
            files = pipeline._collect_files(str(data_dir))
            normalized = {os.path.normpath(p) for p in files}
            self.assertIn(os.path.normpath(str(custom_dir / "en" / "ui.json")), normalized)
            self.assertNotIn(os.path.normpath(str(custom_dir / "ja" / "ui.json")), normalized)
            self.assertNotIn(os.path.normpath(str(custom_dir / "en.pak")), normalized)

            parser = get_parser(str(custom_dir / "en" / "ui.json"), pipeline.settings)
            self.assertIsInstance(parser, JsonParser)
            self.assertEqual([("start", "Start Game", "system")], parser.extract_text(str(custom_dir / "en" / "ui.json")))

    def test_json_parser_filters_multi_language_locale_dicts_and_skips_unrecognized_story_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            www_dir = Path(tmp) / "www"
            data_dir = www_dir / "data"
            data_dir.mkdir(parents=True)
            (data_dir / "Map001.json").write_text("{}", encoding="utf-8")

            lang_dir = www_dir / "languages"
            lang_dir.mkdir(parents=True)
            locale_json = lang_dir / "strings.json"
            locale_json.write_text(
                json.dumps({"title": {"en": "Start", "ja": "開始"}}, ensure_ascii=False),
                encoding="utf-8",
            )

            story_dir = www_dir / "story"
            story_dir.mkdir()
            (story_dir / "ch1.json").write_text('{"intro": "Chapter 1"}', encoding="utf-8")

            pipeline = make_shop({"source_lang": "en", "use_cache": False, "backup_enabled": False})
            logs: list[tuple[str, str]] = []
            pipeline.log_message.connect(lambda lvl, msg: logs.append((lvl, msg)))

            files = pipeline._collect_files(str(data_dir))
            normalized = {os.path.normpath(p) for p in files}
            self.assertIn(os.path.normpath(str(locale_json)), normalized)
            self.assertNotIn(os.path.normpath(str(story_dir / "ch1.json")), normalized)
            self.assertTrue(
                any("Skipped unrecognized external JSON folder 'story'" in msg for _lvl, msg in logs)
            )

            parser = JsonParser(source_lang="en")
            entries = parser.extract_text(str(locale_json))
            self.assertEqual([("title.en", "Start", "system")], entries)
            updated = parser.apply_translation(str(locale_json), {"title.en": "Başlat"})
            self.assertEqual({"title": {"en": "Başlat", "ja": "開始"}}, updated)


if __name__ == "__main__":
    unittest.main()
