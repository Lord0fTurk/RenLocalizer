"""Linux/BSD exports: embedded PCK in an ELF section, binary discovery and launcher lookup."""

import tempfile
import unittest
from pathlib import Path

from godot_packs import build_elf, build_pck

from src.games.godot.pck.reader import PCKReader
from src.games.godot.project import find_launcher, pick_game_file


class TestElfEmbeddedPck(unittest.TestCase):
    def test_pck_section_is_found_for_every_elf_flavour(self) -> None:
        for bits, order in ((64, "<"), (32, "<"), (64, ">")):
            with tempfile.TemporaryDirectory() as tmp:
                pck = build_pck(Path(tmp) / "inner.pck")
                binary = Path(tmp) / "Game.x86_64"
                binary.write_bytes(build_elf(pck, bits, order))
                reader = PCKReader(binary)
                reader.open()
                self.assertTrue(reader.is_embedded, (bits, order))
                self.assertEqual(reader.read_file_bytes("res://a.txt", verify_md5=True), b"data", (bits, order))

    def test_plain_elf_without_pack_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "tool"
            binary.write_bytes(b"\x7fELF" + b"\x02\x01\x01" + b"\x00" * 200)
            with self.assertRaises(ValueError):
                PCKReader(binary).open()


class TestLinuxDiscovery(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_pipeline_picks_the_elf_binary_that_carries_a_pack(self) -> None:
        pck = build_pck(self.dir / "inner.pck")
        (self.dir / "inner.pck").unlink()
        (self.dir / "Game.x86_64").write_bytes(build_elf(pck))
        (self.dir / "helper").write_bytes(b"\x7fELF" + b"\x00" * 64)
        (self.dir / "readme.txt").write_text("hi")
        self.assertEqual(pick_game_file(self.dir).name, "Game.x86_64")

    def test_launcher_is_found_next_to_the_pck(self) -> None:
        (self.dir / "Game.pck").write_bytes(b"GDPC")
        (self.dir / "Other.x86_64").write_bytes(b"\x7fELF" + b"\x00" * 16)
        (self.dir / "Game.x86_64").write_bytes(b"\x7fELF" + b"\x00" * 16)
        (self.dir / "notes.txt").write_text("x")
        self.assertEqual(find_launcher(self.dir / "Game.pck").name, "Game.x86_64")

    def test_shell_launcher_and_missing_launcher(self) -> None:
        (self.dir / "Game.pck").write_bytes(b"GDPC")
        self.assertIsNone(find_launcher(self.dir / "Game.pck"))
        (self.dir / "Game.sh").write_text("#!/bin/sh\n")
        self.assertEqual(find_launcher(self.dir / "Game.pck").name, "Game.sh")


if __name__ == "__main__":
    unittest.main()
