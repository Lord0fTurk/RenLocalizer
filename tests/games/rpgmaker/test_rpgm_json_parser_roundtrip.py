"""Round-trip regression tests for MV/MZ JSON extraction, plugins, notes, and invariants."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.parsers.technical_invariants import JsonTechnicalInvariantVerifier


class JsonParserRoundtripTests(unittest.TestCase):
    def test_troops_all_battle_pages_extracted_and_applied(self) -> None:
        troops = [
            None,
            {
                "id": 1,
                "name": "Boss Troop",
                "pages": [
                    {
                        "conditions": {"turnValid": False, "enemyValid": False, "switchValid": False},
                        "list": [
                            {"code": 401, "indent": 0, "parameters": ["Page 0 battle cry!"]},
                            {"code": 0, "indent": 0, "parameters": []},
                        ],
                    },
                    {
                        "conditions": {"turnValid": True, "turnA": 2},
                        "list": [
                            {"code": 401, "indent": 0, "parameters": ["Turn 2 dialogue!"]},
                            {"code": 0, "indent": 0, "parameters": []},
                        ],
                    },
                    {
                        "conditions": {"enemyValid": True, "enemyHp": 50},
                        "list": [
                            {"code": 401, "indent": 0, "parameters": ["Half HP phase!"]},
                            {"code": 0, "indent": 0, "parameters": []},
                        ],
                    },
                ],
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Troops.json"
            path.write_text(json.dumps(troops, ensure_ascii=False), encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(path))
            texts = {t for _p, t, _tag in entries}
            self.assertEqual({"Page 0 battle cry!", "Turn 2 dialogue!", "Half HP phase!"}, texts)

            updates = {p: f"TR:{t}" for p, t, _tag in entries}
            updated = parser.apply_translation(str(path), updates)
            self.assertEqual("TR:Page 0 battle cry!", updated[1]["pages"][0]["list"][0]["parameters"][0])
            self.assertEqual("TR:Turn 2 dialogue!", updated[1]["pages"][1]["list"][0]["parameters"][0])
            self.assertEqual("TR:Half HP phase!", updated[1]["pages"][2]["list"][0]["parameters"][0])

    def test_nested_choices_skip_402_extraction_and_sync_all_levels(self) -> None:
        map_data = {
            "displayName": "",
            "events": [
                None,
                {
                    "id": 1,
                    "name": "EV001",
                    "pages": [
                        {
                            "conditions": {"switch1Valid": False},
                            "list": [
                                {"code": 102, "indent": 0, "parameters": [["Yes", "No"], 1]},
                                {"code": 402, "indent": 0, "parameters": [0, "Yes"]},
                                {"code": 102, "indent": 1, "parameters": [["Confirm", "Back"], 1]},
                                {"code": 402, "indent": 1, "parameters": [0, "Confirm"]},
                                {"code": 402, "indent": 1, "parameters": [1, "Back"]},
                                {"code": 404, "indent": 1, "parameters": []},
                                {"code": 402, "indent": 0, "parameters": [1, "No"]},
                                {"code": 404, "indent": 0, "parameters": []},
                                {"code": 0, "indent": 0, "parameters": []},
                            ],
                        }
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Map001.json"
            path.write_text(json.dumps(map_data, ensure_ascii=False), encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(path))
            extracted_paths = {p for p, _t, _tag in entries}
            # 402 branch paths (.parameters.1) must not be extracted
            self.assertFalse(any(p.endswith(".parameters.1") for p in extracted_paths))
            self.assertEqual(4, len(entries))

            updated = parser.apply_translation(
                str(path),
                {
                    "events.1.pages.0.list.0.parameters.0.0": "Evet",
                    "events.1.pages.0.list.0.parameters.0.1": "Hayır",
                    "events.1.pages.0.list.2.parameters.0.0": "Onayla",
                    "events.1.pages.0.list.2.parameters.0.1": "Geri",
                },
            )
            cmds = updated["events"][1]["pages"][0]["list"]
            self.assertEqual("Evet", cmds[1]["parameters"][1])
            self.assertEqual("Onayla", cmds[3]["parameters"][1])
            self.assertEqual("Geri", cmds[4]["parameters"][1])
            self.assertEqual("Hayır", cmds[6]["parameters"][1])

    def test_asset_stem_collisions_and_dialogue_pairs_extracted_and_applied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "img" / "enemies").mkdir(parents=True)
            (root / "img" / "enemies" / "Slime.png").write_bytes(b"png")
            (root / "img" / "pictures").mkdir(parents=True)
            (root / "img" / "pictures" / "Wolf.png").write_bytes(b"png")
            (root / "audio" / "se").mkdir(parents=True)
            (root / "audio" / "se" / "Save.ogg").write_bytes(b"ogg")
            data_dir = root / "data"
            data_dir.mkdir()

            enemies_path = data_dir / "Enemies.json"
            enemies_path.write_text(
                json.dumps([None, {"id": 1, "name": "Slime", "description": "", "note": ""}, {"id": 2, "name": "Wolf", "description": "", "note": ""}]),
                encoding="utf-8",
            )
            skills_path = data_dir / "Skills.json"
            skills_path.write_text(
                json.dumps([None, {"id": 1, "name": "Fire2", "description": "Burns foe.", "message1": "", "message2": ""}]),
                encoding="utf-8",
            )
            system_path = data_dir / "System.json"
            system_path.write_text(
                json.dumps({"gameTitle": "Quest", "currencyUnit": "G", "locale": "ja_JP", "terms": {"commands": ["Fight", "Save"]}, "switches": ["", "Flag_01"], "variables": ["", "Var_01"]}),
                encoding="utf-8",
            )
            map_path = data_dir / "Map001.json"
            map_path.write_text(
                json.dumps({
                    "displayName": "Town",
                    "events": [
                        None,
                        {
                            "id": 1,
                            "name": "Sign",
                            "pages": [{
                                "conditions": {"switch1Valid": False},
                                "list": [
                                    {"code": 102, "indent": 0, "parameters": [["Left", "Right", "Yes/No"], 1]},
                                    {"code": 0, "indent": 0, "parameters": []},
                                ],
                            }],
                        },
                    ],
                }),
                encoding="utf-8",
            )

            parser = JsonParser(target_lang="tr")
            enemy_entries = parser.extract_text(str(enemies_path))
            self.assertEqual({"Slime", "Wolf"}, {t for _p, t, _tag in enemy_entries})
            updated_enemies = parser.apply_translation(str(enemies_path), {"1.name": "Balçık", "2.name": "Kurt"})
            self.assertEqual("Balçık", updated_enemies[1]["name"])
            self.assertEqual("Kurt", updated_enemies[2]["name"])

            skill_entries = parser.extract_text(str(skills_path))
            self.assertIn("Fire2", {t for _p, t, _tag in skill_entries})

            sys_entries = parser.extract_text(str(system_path))
            self.assertIn("Save", {t for _p, t, _tag in sys_entries})
            updated_sys = parser.apply_translation(str(system_path), {"terms.commands.1": "Kaydet"})
            self.assertEqual("Kaydet", updated_sys["terms"]["commands"][1])

            map_entries = parser.extract_text(str(map_path))
            self.assertEqual({"Town", "Left", "Right", "Yes/No"}, {t for _p, t, _tag in map_entries})

    def test_resaving_already_translated_structured_file_succeeds(self) -> None:
        # Simulates Editor re-save on a Map/Skill that already holds "Left" or "Potion2".
        skills = [None, {"id": 1, "name": "Potion2", "description": "Left", "message1": "", "message2": ""}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Skills.json"
            path.write_text(json.dumps(skills), encoding="utf-8")

            parser = JsonParser()
            updated = parser.apply_translation(str(path), {"1.name": "İksir II", "1.description": "Sol"})
            self.assertIsNotNone(updated)
            self.assertEqual("İksir II", updated[1]["name"])
            self.assertEqual("Sol", updated[1]["description"])

    def test_system_switches_variables_skipped_and_locale_respects_target_lang(self) -> None:
        system_data = {
            "gameTitle": "Game",
            "currencyUnit": "G",
            "locale": "ja_JP",
            "terms": {"commands": ["Attack"]},
            "switches": ["", "Door Opened", "Boss Defeated"],
            "variables": ["", "Player Gold"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "System.json"
            path.write_text(json.dumps(system_data), encoding="utf-8")

            parser_ru = JsonParser(target_lang="ru")
            entries = parser_ru.extract_text(str(path))
            paths = {p for p, _t, _tag in entries}
            self.assertFalse(any(p.startswith("switches.") or p.startswith("variables.") for p in paths))

            updated_ru = parser_ru.apply_translation(str(path), {"terms.commands.0": "Атака"})
            self.assertEqual("ru_RU", updated_ru["locale"])

            parser_ja = JsonParser(target_lang="ja")
            updated_ja = parser_ja.apply_translation(str(path), {"terms.commands.0": "攻撃"})
            self.assertEqual("ja_JP", updated_ja["locale"])

    def test_specialized_plugins_roundtrip_nested_json_and_skip_disabled(self) -> None:
        plugins_payload = [
            {
                "name": "VisuMZ_1_MessageCore",
                "status": False,
                "parameters": {"Vocab": json.dumps({"MessageText": "Should skip"})},
            },
            {
                "name": "VisuMZ_1_ItemsEquipsCore",
                "status": True,
                "parameters": {"Vocab": json.dumps({"EquipText": "Equip Item"})},
            },
            {
                "name": "CGMZ_Achievements",
                "status": True,
                "parameters": {
                    "Achievements": json.dumps([
                        json.dumps({"Name": "First Steps", "Description": "Walk ten steps."})
                    ])
                },
            },
        ]
        plugins_js_text = f"var $plugins =\n{json.dumps(plugins_payload, ensure_ascii=False)};\n"
        with tempfile.TemporaryDirectory() as tmp:
            js_dir = Path(tmp) / "js"
            js_dir.mkdir()
            plugins_js = js_dir / "plugins.js"
            plugins_js.write_text(plugins_js_text, encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(plugins_js))
            texts = {t for _p, t, _tag in entries}
            self.assertNotIn("Should skip", texts)
            self.assertIn("Equip Item", texts)
            self.assertIn("First Steps", texts)
            self.assertIn("Walk ten steps.", texts)

            updates = {
                p: {
                    "Equip Item": "Eşyayı Kuşan",
                    "First Steps": "İlk Adımlar",
                    "Walk ten steps.": "On adım yürü.",
                }[t]
                for p, t, _tag in entries
            }
            rebuilt_js = parser.apply_translation(str(plugins_js), updates)
            self.assertIsInstance(rebuilt_js, str)
            json_part = rebuilt_js.split("=", 1)[1].strip().rstrip(";")
            reloaded = json.loads(json_part)
            self.assertEqual("Eşyayı Kuşan", json.loads(reloaded[1]["parameters"]["Vocab"])["EquipText"])
            reloaded_ach = json.loads(json.loads(reloaded[2]["parameters"]["Achievements"])[0])
            self.assertEqual("İlk Adımlar", reloaded_ach["Name"])
            self.assertEqual("On adım yürü.", reloaded_ach["Description"])

    def test_mz_plugin_command_uses_command_arg_metadata(self) -> None:
        plugin_src = (
            "/*:\n"
            " * @command ShowBanner\n"
            " * @text Show Banner\n"
            " * @arg title\n"
            " * @text Banner Title\n"
            " * @type string\n"
            " * @arg bgImage\n"
            " * @text Background Image\n"
            " * @type file\n"
            " * @arg duration\n"
            " * @text Duration\n"
            " * @type number\n"
            " */\n"
        )
        map_data = {
            "displayName": "",
            "events": [
                None,
                {
                    "id": 1,
                    "name": "EV001",
                    "pages": [{
                        "conditions": {"switch1Valid": False},
                        "list": [
                            {
                                "code": 357,
                                "indent": 0,
                                "parameters": [
                                    "TestPlugin",
                                    "ShowBanner",
                                    "Show Banner",
                                    {"title": "Quest", "bgImage": "BannerForest", "duration": "60"},
                                ],
                            },
                            {"code": 0, "indent": 0, "parameters": []},
                        ],
                    }],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "js" / "plugins").mkdir(parents=True)
            (root / "js" / "plugins" / "TestPlugin.js").write_text(plugin_src, encoding="utf-8")
            (root / "data").mkdir()
            map_path = root / "data" / "Map001.json"
            map_path.write_text(json.dumps(map_data), encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(map_path))
            texts = {t for _p, t, _tag in entries}
            # Single-word @type string with 'title' hint is extracted; @type file and @type number are skipped
            self.assertIn("Quest", texts)
            self.assertNotIn("BannerForest", texts)
            self.assertNotIn("60", texts)

    def test_spaced_note_tags_and_medieval_lore_extracted_without_touching_code_blocks(self) -> None:
        items = [
            None,
            {
                "id": 1,
                "name": "Blade",
                "description": "",
                "note": (
                    "<Help Description: A sharp blade>\n"
                    "<Custom Death Message>\n%1 fell in battle!\n</Custom Death Message>\n"
                    "<Medieval Lore>\nForged in ancient fire.\n</Medieval Lore>\n"
                    "<Custom Apply Effect>\n$gameVariables.setValue(1, 'unsafe');\n</Custom Apply Effect>\n"
                ),
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Items.json"
            path.write_text(json.dumps(items), encoding="utf-8")

            parser = JsonParser(translate_notes=True)
            entries = parser.extract_text(str(path))
            note_entries = [e for e in entries if "@NOTETAG_" in e[0]]
            note_texts = [t for _p, t, _tag in note_entries]
            self.assertEqual(
                ["A sharp blade", "%1 fell in battle!", "Forged in ancient fire."],
                note_texts,
            )

            updates = {
                note_entries[0][0]: "Keskin bir kılıç",
                note_entries[1][0]: "%1 savaşta düştü!",
                note_entries[2][0]: "Kadim ateşte dövüldü.",
            }
            updated = parser.apply_translation(str(path), updates)
            new_note = updated[1]["note"]
            self.assertIn("<Help Description: Keskin bir kılıç>", new_note)
            self.assertIn("<Custom Death Message>\n%1 savaşta düştü!\n</Custom Death Message>", new_note)
            self.assertIn("<Medieval Lore>\nKadim ateşte dövüldü.\n</Medieval Lore>", new_note)
            self.assertIn("$gameVariables.setValue(1, 'unsafe');", new_note)

    def test_technical_invariant_verifier_checks_large_arrays_and_map_has_picture(self) -> None:
        verifier = JsonTechnicalInvariantVerifier(lambda k: k)
        orig = [{"id": i, "name": f"Item {i}"} for i in range(100)]
        updated = [dict(x) for x in orig]
        updated[80]["id"] = 999  # unapproved mutation past index 50
        allowed = verifier.build_allowed_paths(["80.name"])
        violations = verifier.find_unexpected_changes(orig, updated, allowed)
        self.assertEqual(1, len(violations))
        self.assertEqual("80.id", violations[0].path)

        # Also verify Map 101 face -> 401 /hasPicture tag and plugin comment <Page Condition>
        map_data = {
            "displayName": "",
            "events": [
                None,
                {
                    "id": 1,
                    "name": "NPC",
                    "pages": [
                        {
                            "conditions": {"switch1Valid": False},
                            "list": [
                                {"code": 401, "indent": 0, "parameters": ["Hidden page text"]},
                                {"code": 0, "indent": 0, "parameters": []},
                            ],
                        },
                        {
                            "conditions": {"switch1Valid": False},
                            "list": [
                                {"code": 108, "indent": 0, "parameters": ["<Page Condition: s[5]>"]},
                                {"code": 101, "indent": 0, "parameters": ["Actor1", 0, 0, 2, ""]},
                                {"code": 401, "indent": 0, "parameters": ["Portrait line"]},
                                {"code": 0, "indent": 0, "parameters": []},
                            ],
                        },
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "Map001.json"
            map_path.write_text(json.dumps(map_data), encoding="utf-8")
            parser = JsonParser()
            entries = parser.extract_text(str(map_path))
            by_text = {t: tag for _p, t, tag in entries}
            self.assertIn("Hidden page text", by_text)
            self.assertTrue(by_text["Portrait line"].startswith("message_dialogue/hasPicture"))
