"""Round-trip regression tests for JS AST span extraction/replacement and validation."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.games.rpgmaker.parsers.game_registry import _collect_json_keys
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.validation import Validator


class JsScriptRoundtripTests(unittest.TestCase):
    def test_355_655_script_block_replaces_only_safe_sink_leaving_se_intact(self) -> None:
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
                                {"code": 355, "indent": 0, "parameters": ['AudioManager.playSe({name: "Decision1", volume: 90});']},
                                {"code": 655, "indent": 0, "parameters": ['$gameMessage.add("Hello traveler!");']},
                                {"code": 0, "indent": 0, "parameters": []},
                            ],
                        }
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "Map001.json"
            map_path.write_text(json.dumps(map_data, ensure_ascii=False), encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(map_path))
            script_entries = [e for e in entries if "@JS" in e[0]]
            self.assertEqual(1, len(script_entries))
            self.assertEqual("Hello traveler!", script_entries[0][1])

            updated = parser.apply_translation(str(map_path), {script_entries[0][0]: "Merhaba yolcu!"})
            cmds = updated["events"][1]["pages"][0]["list"]
            self.assertIn('"Decision1"', cmds[0]["parameters"][0])
            self.assertEqual('$gameMessage.add("Merhaba yolcu!");', cmds[1]["parameters"][0])

    def test_duplicate_string_replaces_only_drawtext_not_comparison_and_handles_utf8(self) -> None:
        js_src = (
            "// 日本語コメントと日本語\n"
            'if (cmd === "Attack") {\n'
            '  this.drawText("Attack", 0, 0);\n'
            "}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            js_path = Path(tmp) / "UI_BattleMenu.js"
            js_path.write_text(js_src, encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(js_path))
            self.assertEqual(1, len(entries))
            self.assertEqual("Attack", entries[0][1])

            updated_js = parser.apply_translation(str(js_path), {entries[0][0]: "Saldırı"})
            self.assertIn('if (cmd === "Attack")', updated_js)
            self.assertIn('this.drawText("Saldırı", 0, 0);', updated_js)
            self.assertIn("// 日本語コメントと日本語", updated_js)

    def test_short_cjk_and_single_word_ui_sinks_extract_and_roundtrip(self) -> None:
        js_src = (
            'Window_Command.prototype.makeCommandList = function() {\n'
            '  this.addCommand("攻撃", "attack");\n'
            '  this.addCommand("Continue", "continue");\n'
            '  $gameMessage.setSpeakerName("Alice");\n'
            '  $gameMessage.setChoices(["Yes", "No"], 0, 1);\n'
            "};\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            js_path = Path(tmp) / "UI_TitleMenu.js"
            js_path.write_text(js_src, encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(js_path))
            extracted_texts = [t for _p, t, _tag in entries]
            self.assertEqual(["攻撃", "Continue", "Alice", "Yes", "No"], extracted_texts)

            translations = {
                entries[0][0]: "Saldır",
                entries[1][0]: "Devam Et",
                entries[2][0]: "Alis",
                entries[3][0]: "Evet",
                entries[4][0]: "Hayır",
            }
            updated_js = parser.apply_translation(str(js_path), translations)
            self.assertIn('this.addCommand("Saldır", "attack");', updated_js)
            self.assertIn('this.addCommand("Devam Et", "continue");', updated_js)
            self.assertIn('$gameMessage.setSpeakerName("Alis");', updated_js)
            self.assertIn('$gameMessage.setChoices(["Evet", "Hayır"], 0, 1);', updated_js)

    def test_game_registry_collect_json_keys_with_utf8_content(self) -> None:
        payload = json.dumps(
            {
                "日本語ラベル": "こんにちは世界",
                "TürkçeAnahtar": {"alt_anahtar": "Değer şğıçöü"},
            },
            ensure_ascii=False,
        )
        keys: set[str] = set()
        _collect_json_keys(payload, keys)
        self.assertEqual({"日本語ラベル", "TürkçeAnahtar", "alt_anahtar"}, keys)

    def test_validators_catch_js_syntax_errors_and_non_zero_list_items(self) -> None:
        self.assertTrue(Validator.validate_js_syntax('this.drawText("Merhaba", 0, 0);').is_valid)
        bad_js = Validator.validate_js_syntax('this.drawText("Merhaba", ;')
        self.assertFalse(bad_js.is_valid)

        orig_db = [None, {"id": 1, "name": "Slime", "note": ""}]
        broken_db = [None, {"id": 1, "name": "Balçık"}]
        self.assertFalse(Validator.validate_json_structure(orig_db, broken_db))
