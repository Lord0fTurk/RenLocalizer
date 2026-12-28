"""Round-trip safety and extraction regression tests for RubyParser & marshal_binary_patcher."""
from __future__ import annotations

import io
import tempfile
import unittest
import zlib
from pathlib import Path

import rubymarshal.classes as rmc
import rubymarshal.reader as rmr
import rubymarshal.writer as rmw

from src.games.rpgmaker.parsers.marshal_binary_patcher import patch_marshal_file
from src.games.rpgmaker.parsers.restricted_ruby_unmarshaller import RubyDeserializationSecurityError
from src.games.rpgmaker.parsers.ruby_parser import RubyParser


def _write_marshal(path: Path, obj: object) -> bytes:
    buf = io.BytesIO()
    rmw.write(buf, obj)
    raw = buf.getvalue()
    path.write_bytes(raw)
    return raw


def _make_event_cmd(code: int, parameters: list, indent: int = 0) -> rmc.RubyObject:
    return rmc.RubyObject(
        "RPG::EventCommand",
        {"@code": code, "@indent": indent, "@parameters": parameters},
    )


class RubyParserRoundtripTests(unittest.TestCase):
    def test_vxa_ivar_false_preserves_symlinks_when_upgraded_to_utf8(self) -> None:
        # Second string shares the `:E` symbol via symlink (`;\x07`) and has trailing attributes.
        actor = rmc.RubyObject(
            "RPG::Actor",
            {
                "@name": rmc.RubyString("Hero", {"E": False}),
                "@nickname": rmc.RubyString("Kid", {"E": False}),
                "@id": 7,
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            actors_path = Path(tmp) / "Actors.rvdata2"
            _write_marshal(actors_path, [None, actor])

            parser = RubyParser()
            entries = parser.extract_text(str(actors_path))
            paths = {p: t for p, t, _tag in entries}
            self.assertEqual("Hero", paths["1.@name"])
            self.assertEqual("Kid", paths["1.@nickname"])

            patched = parser.apply_translation(
                str(actors_path),
                {
                    "1.@name": "Kahraman Şövalye",
                    "1.@nickname": "Genç Çırak İğne",
                },
            )
            self.assertIsInstance(patched, bytes)

            reloaded = rmr.load(io.BytesIO(patched))
            self.assertEqual(2, len(reloaded))
            reloaded_actor = reloaded[1]
            self.assertEqual("RPG::Actor", reloaded_actor.ruby_class_name)
            self.assertEqual("Kahraman Şövalye", str(reloaded_actor.attributes["@name"]))
            self.assertEqual("Genç Çırak İğne", str(reloaded_actor.attributes["@nickname"]))
            self.assertEqual(7, reloaded_actor.attributes["@id"])

    def test_vxa_explicit_encoding_patched_to_utf8_without_symbol_drift(self) -> None:
        # Marshal stream with explicit `:encoding => "Shift_JIS"` on first string
        # and a trailing RubyObject using another symbol (`@hp`).
        sjis_bytes = "勇者".encode("shift_jis")
        stream = bytearray(b"\x04\x08")
        stream += b"o:\x0fRPG::Actor\x07"
        stream += b":\n@name"
        stream += b'I"' + bytes([len(sjis_bytes) + 5]) + sjis_bytes
        stream += b"\x06:\x0dencoding"
        stream += b'"\x0eShift_JIS'
        stream += b":\x08@hpi\x0f"  # @hp = 10

        raw = bytes(stream)
        patched = patch_marshal_file(raw, {"@name": "Kahraman Çağrı"})
        self.assertIsNotNone(patched)

        reloaded = rmr.load(io.BytesIO(patched))
        self.assertEqual("RPG::Actor", reloaded.ruby_class_name)
        self.assertEqual("Kahraman Çağrı", str(reloaded.attributes["@name"]))
        self.assertEqual(10, reloaded.attributes["@hp"])

    def test_xp_non_ivar_strings_stay_non_ivar_and_avoid_interning_collision(self) -> None:
        # Two identical short strings ("HP") at different paths in non-IVAR Marshal stream.
        raw = (
            b"\x04\x08"
            b"[\x07"
            b'"\x07HP'
            b'"\x07HP'
        )
        patched = patch_marshal_file(raw, {"0": "Can", "1": "Sağlık"})
        self.assertIsNotNone(patched)
        # Non-IVAR strings must never inject IVAR (`I`) or symbol bytes (`:`)
        self.assertNotIn(b"I", patched[2:])
        self.assertNotIn(b":", patched[2:])

        reloaded = rmr.load(io.BytesIO(patched))
        self.assertEqual(b"Can", reloaded[0])
        self.assertEqual("Sağlık".encode("utf-8"), reloaded[1])

    def test_xp_101_401_unified_bundle_and_trailing_line_clearing(self) -> None:
        cmds = [
            _make_event_cmd(101, ["古い一行目".encode("utf-8")]),
            _make_event_cmd(401, ["古い二行目".encode("utf-8")]),
            _make_event_cmd(401, ["古い三行目".encode("utf-8")]),
            _make_event_cmd(0, []),
        ]
        ev = rmc.RubyObject("RPG::Event", {"@id": 1, "@name": "EV001", "@pages": [rmc.RubyObject("RPG::Event::Page", {"@list": cmds})]})
        game_map = rmc.RubyObject("RPG::Map", {"@events": {1: ev}})

        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "Map001.rxdata"
            _write_marshal(map_path, game_map)

            parser = RubyParser()
            entries = parser.extract_text(str(map_path))
            bundled = [e for e in entries if "_bundled_" in e[0]]
            self.assertEqual(1, len(bundled))
            bundle_path, bundle_text, _tag = bundled[0]
            self.assertIn("0_bundled_2", bundle_path)
            self.assertIn("古い一行目", bundle_text)
            self.assertIn("古い三行目", bundle_text)

            # Shorter 1-line translation must clear lines 1 and 2 instead of leaving Japanese text
            patched = parser.apply_translation(str(map_path), {bundle_path: "Tek satırlık çeviri"})
            self.assertIsInstance(patched, bytes)

            reloaded = rmr.load(io.BytesIO(patched))
            reloaded_cmds = reloaded.attributes["@events"][1].attributes["@pages"][0].attributes["@list"]
            self.assertEqual(b"Tek sat\xc4\xb1rl\xc4\xb1k \xc3\xa7eviri", reloaded_cmds[0].attributes["@parameters"][0])
            self.assertEqual(b"", reloaded_cmds[1].attributes["@parameters"][0])
            self.assertEqual(b"", reloaded_cmds[2].attributes["@parameters"][0])

    def test_db_names_not_dropped_when_matching_asset_stems_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Graphics" / "Battlers").mkdir(parents=True)
            (root / "Graphics" / "Battlers" / "Slime.png").write_bytes(b"png")
            (root / "Audio" / "SE").mkdir(parents=True)
            (root / "Audio" / "SE" / "Save.ogg").write_bytes(b"ogg")
            data_dir = root / "Data"
            data_dir.mkdir()

            enemies_path = data_dir / "Enemies.rvdata2"
            _write_marshal(
                enemies_path,
                [
                    None,
                    rmc.RubyObject("RPG::Enemy", {"@name": rmc.RubyString("Slime", {"E": True})}),
                    rmc.RubyObject("RPG::Enemy", {"@name": rmc.RubyString("Warrior", {"E": True})}),
                ],
            )
            system_path = data_dir / "System.rvdata2"
            _write_marshal(
                system_path,
                rmc.RubyObject(
                    "RPG::System",
                    {
                        "@game_title": rmc.RubyString("Test RPG", {"E": True}),
                        "@terms": rmc.RubyObject(
                            "RPG::System::Terms",
                            {"@commands": [rmc.RubyString("Save", {"E": True})]},
                        ),
                    },
                ),
            )

            parser = RubyParser()
            enemy_entries = parser.extract_text(str(enemies_path))
            enemy_texts = {t for _p, t, _tag in enemy_entries}
            self.assertIn("Slime", enemy_texts)
            self.assertIn("Warrior", enemy_texts)

            sys_entries = parser.extract_text(str(system_path))
            sys_texts = {t for _p, t, _tag in sys_entries}
            self.assertIn("Save", sys_texts)

    def test_choices_do_not_duplicate_402_and_sync_nested_branches(self) -> None:
        cmds = [
            _make_event_cmd(102, [[rmc.RubyString("Yes", {"E": True}), rmc.RubyString("No", {"E": True})], 1], indent=0),
            _make_event_cmd(402, [0, rmc.RubyString("Yes", {"E": True})], indent=0),
            _make_event_cmd(102, [[rmc.RubyString("Confirm", {"E": True})], 0], indent=1),
            _make_event_cmd(402, [0, rmc.RubyString("Confirm", {"E": True})], indent=1),
            _make_event_cmd(404, [], indent=1),
            _make_event_cmd(404, [], indent=0),
            _make_event_cmd(0, []),
        ]
        ev = rmc.RubyObject("RPG::Event", {"@id": 1, "@name": "EV001", "@pages": [rmc.RubyObject("RPG::Event::Page", {"@list": cmds})]})
        game_map = rmc.RubyObject("RPG::Map", {"@events": {1: ev}})

        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "Map002.rvdata2"
            _write_marshal(map_path, game_map)

            parser = RubyParser()
            entries = parser.extract_text(str(map_path))
            extracted_paths = {p for p, _t, _tag in entries}
            self.assertIn("@events.1.@pages.0.@list.0.@parameters.0.0", extracted_paths)
            self.assertIn("@events.1.@pages.0.@list.0.@parameters.0.1", extracted_paths)
            self.assertIn("@events.1.@pages.0.@list.2.@parameters.0.0", extracted_paths)
            # 402 branch headers must not be extracted as separate entries
            self.assertFalse(any(".@parameters.1" in p for p in extracted_paths))

            patched = parser.apply_translation(
                str(map_path),
                {
                    "@events.1.@pages.0.@list.0.@parameters.0.0": "Evet",
                    "@events.1.@pages.0.@list.0.@parameters.0.1": "Hayır",
                    "@events.1.@pages.0.@list.2.@parameters.0.0": "Onayla",
                },
            )
            reloaded = rmr.load(io.BytesIO(patched))
            reloaded_cmds = reloaded.attributes["@events"][1].attributes["@pages"][0].attributes["@list"]
            self.assertEqual("Evet", str(reloaded_cmds[1].attributes["@parameters"][1]))
            self.assertEqual("Onayla", str(reloaded_cmds[3].attributes["@parameters"][1]))

    def test_last_raw_bytes_does_not_bleed_across_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            file_a = Path(tmp) / "Map001.rvdata2"
            file_b = Path(tmp) / "Map002.rvdata2"
            _write_marshal(file_a, [None, rmc.RubyObject("RPG::Actor", {"@name": rmc.RubyString("Alpha", {"E": True})})])
            data_b = [None, rmc.RubyObject("RPG::Actor", {"@name": rmc.RubyString("Beta", {"E": True})})]
            _write_marshal(file_b, data_b)

            parser = RubyParser()
            parser.extract_text(str(file_a))
            # Apply to file_b while passing original_data — must NOT patch file_a bytes!
            patched_b = parser.apply_translation(str(file_b), {"1.@name": "Yeni Beta"}, original_data=data_b)
            reloaded_b = rmr.load(io.BytesIO(patched_b))
            self.assertEqual("Yeni Beta", str(reloaded_b[1].attributes["@name"]))

    def test_ruby_script_tokenizer_handles_cjk_char_offsets_without_duplicates(self) -> None:
        script_code = '# 日本語コメント\nmsg = "Hello world"\nmsg2 = "Goodbye world"\n'
        compressed = zlib.compress(script_code.encode("utf-8"))
        scripts_payload = [[1, rmc.RubyString("Main", {"E": True}), compressed]]

        with tempfile.TemporaryDirectory() as tmp:
            scripts_path = Path(tmp) / "Scripts.rvdata2"
            _write_marshal(scripts_path, scripts_payload)

            parser = RubyParser()
            parser.allow_script_translation = True
            entries = parser.extract_text(str(scripts_path))
            self.assertEqual(2, len(entries))
            translations = {
                entries[0][0]: "Merhaba dünya",
                entries[1][0]: "Hoşça kal dünya",
            }
            updated = parser.apply_translation(str(scripts_path), translations)
            new_code = zlib.decompress(updated[0][2]).decode("utf-8")
            self.assertIn('# 日本語コメント', new_code)
            self.assertIn('"Merhaba dünya"', new_code)
            self.assertIn('"Hoşça kal dünya"', new_code)

    def test_dangerous_ruby_class_triggers_security_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            evil_path = Path(tmp) / "Evil.rvdata2"
            _write_marshal(evil_path, rmc.RubyObject("Kernel::Exploit", {"@cmd": "id"}))

            parser = RubyParser()
            with self.assertRaises(RubyDeserializationSecurityError):
                parser.extract_text(str(evil_path))
