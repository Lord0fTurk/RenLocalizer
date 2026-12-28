"""Tests for unified RPGM code protection, glossary matching, Google remnants, and pipeline hardening."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from shop import make_shop
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.text_segmenter import (
    clean_text,
    reassemble,
    segment_text,
)


class _CorruptListJsonParser:
    """Fake parser whose output structurally mutates JSON list length."""

    def apply_translation(self, fp: str, changes: dict, original_data: Any = None):
        return []


class _CorruptWolfParser:
    """Fake parser returning corrupted binary bytes for a .mps file."""

    def apply_translation(self, fp: str, changes: dict, original_data: Any = None):
        return b"NOT_A_VALID_WOLF_MAP"


class CodeProtectionAndPipelineTests(unittest.TestCase):



    def test_code_only_reassemble_and_empty_segment_split_preservation(self) -> None:
        code_only = r"\C[2]\V[1]"
        segs = segment_text(code_only)
        self.assertEqual(code_only, reassemble("", segs))

        # Empty leading TEXT preserved when exact separator count matches
        clean, multi_segs = clean_text(r"A\C[1]B")
        self.assertEqual("A|||TXTSEG|||B", clean)
        self.assertEqual(r"\C[1]İkinci", reassemble("|||TXTSEG|||İkinci", multi_segs))





    def test_pipeline_visu_wordwrap_and_prewrite_json_and_wolf_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            map_path = root / "Map001.json"
            map_data = {
                "displayName": "Town",
                "events": [
                    None,
                    {
                        "id": 1,
                        "name": "NPC",
                        "pages": [
                            {
                                "conditions": {"switch1Valid": False},
                                "list": [
                                    {"code": 101, "indent": 0, "parameters": ["Actor1", 0, 0, 2, "Guide"]},
                                    {"code": 401, "indent": 0, "parameters": ["First line of box one."]},
                                    {"code": 401, "indent": 0, "parameters": ["Second line of box one."]},
                                    {"code": 101, "indent": 0, "parameters": ["", 0, 0, 2, ""]},
                                    {"code": 401, "indent": 0, "parameters": ["First line of box two."]},
                                    {"code": 105, "indent": 0, "parameters": [2, False]},
                                    {"code": 405, "indent": 0, "parameters": ["Scroll line."]},
                                    {"code": 0, "indent": 0, "parameters": []},
                                ],
                            }
                        ],
                    },
                ],
            }
            map_path.write_text(json.dumps(map_data), encoding="utf-8")

            parser = JsonParser()
            entries = parser.extract_text(str(map_path))
            pipeline = make_shop(
                {"use_cache": False, "backup_enabled": False, "visustella_wordwrap": True}
            )
            # Deliberately leave _parsed_data_cache empty so disk fallback must load original JSON
            translations = {
                (str(map_path), "events.1.pages.0.list.1.parameters.0"): "Birinci kutunun ilk satırı.",
                (str(map_path), "events.1.pages.0.list.2.parameters.0"): "Birinci kutunun ikinci satırı.",
                (str(map_path), "events.1.pages.0.list.4.parameters.0"): "İkinci kutunun ilk satırı.",
                (str(map_path), "events.1.pages.0.list.6.parameters.0"): "Kayan metin satırı.",
            }
            pipeline._save_translations({str(map_path): (parser, entries)}, translations)

            saved = json.loads(map_path.read_text(encoding="utf-8"))
            cmds = saved["events"][1]["pages"][0]["list"]
            self.assertEqual("<WordWrap>Birinci kutunun ilk satırı.", cmds[1]["parameters"][0])
            self.assertEqual("Birinci kutunun ikinci satırı.", cmds[2]["parameters"][0])
            self.assertEqual("<WordWrap>İkinci kutunun ilk satırı.", cmds[4]["parameters"][0])
            self.assertEqual("Kayan metin satırı.", cmds[6]["parameters"][0])

            # Corrupt JSON payload must be blocked by pre-write validation even with empty cache
            bad_json_path = root / "Items.json"
            original_items_text = '[{"id": 1, "name": "Potion"}]'
            bad_json_path.write_text(original_items_text, encoding="utf-8")
            pipeline_bad = make_shop({"use_cache": False, "backup_enabled": False})
            logs: list[tuple[str, str]] = []
            pipeline_bad.log_message.connect(lambda lvl, msg: logs.append((lvl, msg)))
            pipeline_bad._save_translations(
                {str(bad_json_path): (_CorruptListJsonParser(), [("0.name", "Potion", "name")])},
                {(str(bad_json_path), "0.name"): "İksir"},
            )
            self.assertEqual(original_items_text, bad_json_path.read_text(encoding="utf-8"))
            self.assertTrue(any("Pre-write validation failed" in msg for _lvl, msg in logs))

            # Corrupt WOLF .mps bytes must be blocked before writing to disk
            wolf_map = root / "Map001.mps"
            original_mps = b"ORIGINAL_MPS_BYTES"
            wolf_map.write_bytes(original_mps)
            wolf_logs: list[tuple[str, str]] = []
            pipeline_bad.log_message.connect(lambda lvl, msg: wolf_logs.append((lvl, msg)))
            pipeline_bad._save_translations(
                {str(wolf_map): (_CorruptWolfParser(), [("0", "Hi", "dialogue")])},
                {(str(wolf_map), "0"): "Merhaba"},
            )
            self.assertEqual(original_mps, wolf_map.read_bytes())
            self.assertTrue(any("Pre-write WOLF validation failed" in msg for _lvl, msg in wolf_logs))



if __name__ == "__main__":
    unittest.main()
