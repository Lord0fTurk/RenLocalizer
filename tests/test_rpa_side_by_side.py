"""New files of an archive are copied on a few threads; the result is the same as one by one."""
import threading
import zlib

import pytest

import src.games.renpy.archive.rpa_parser as rpa
from src.games.renpy.archive.extraction_ledger import ExtractionLedger
from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter
from tests.test_rpa_game_updates import _rpa


def test_files_are_copied_side_by_side(tmp_path, monkeypatch):
    _rpa(tmp_path / "a.rpa", {"one.png": b"1", "two.png": b"2"})
    both_at_work = threading.Barrier(2, timeout=60)
    write = rpa.RPAParser._write_entry.__func__

    def waiting(cls, *args):
        both_at_work.wait()
        return write(cls, *args)

    monkeypatch.setattr(rpa.RPAParser, "_write_entry", classmethod(waiting))
    assert rpa.RPAParser().extract_archive(tmp_path / "a.rpa", tmp_path)
    assert [(tmp_path / name).read_bytes() for name in ("one.png", "two.png")] == [b"1", b"2"]


def test_every_file_and_its_record_are_right(tmp_path):
    files = {f"images/{i % 7}/{i}.webp": bytes([i % 256]) * (i * 37) for i in range(300)}
    _rpa(tmp_path / "a.rpa", files)
    assert UnrpaAdapter().extract_game(tmp_path)
    assert not (tmp_path / "a.rpa").exists()  # no reader still holds it open
    assert all((tmp_path / name).read_bytes() == data for name, data in files.items())
    assert ExtractionLedger(tmp_path).files == {n: [len(d), zlib.crc32(d)] for n, d in files.items()}
    assert sum(path.is_file() for path in (tmp_path / "images").rglob("*")) == len(files)  # nothing half-written


def test_a_file_that_cannot_be_written_costs_only_itself(tmp_path, monkeypatch):
    _rpa(tmp_path / "a.rpa", {f"{i}.png": b"x" * i for i in range(20)})
    write = rpa.RPAParser._write_entry.__func__

    def full_disk(cls, handle, out_path, parts, prefix):
        if out_path.name == "7.png":
            raise OSError("No space left on device")
        return write(cls, handle, out_path, parts, prefix)

    monkeypatch.setattr(rpa.RPAParser, "_write_entry", classmethod(full_disk))
    assert not UnrpaAdapter().extract_game(tmp_path)
    assert (tmp_path / "a.rpa").exists()  # it holds the only copy of 7.png
    assert len(list(tmp_path.glob("*.png"))) == 19
    assert "7.png" not in ExtractionLedger(tmp_path).files


@pytest.mark.parametrize("overwrite", [False, True])
def test_the_same_name_twice_keeps_its_order(tmp_path, overwrite):
    _rpa(tmp_path / "a.rpa", {"Script.rpy": b"first", "x//../Script.rpy": b"second", "other.rpy": b"o"})
    parser = rpa.RPAParser()
    assert parser.extract_archive(tmp_path / "a.rpa", tmp_path, overwrite=overwrite)
    assert (tmp_path / "Script.rpy").read_bytes() == (b"second" if overwrite else b"first")
    assert parser.last_result.skipped_existing == (0 if overwrite else 1)


@pytest.mark.parametrize("name", ["../e", "..\\e", "a/../../e", "..", ".. /e", "a/.. /.. /e", "a/.. /e", "..../e", "a/.."])
def test_a_name_that_leaves_the_folder_is_refused(tmp_path, name):
    _rpa(tmp_path / "in" / "a.rpa", {name: b"X", "fine.rpy": b"f"})
    before = {path for path in tmp_path.rglob("*")}
    parser = rpa.RPAParser()
    parser.extract_archive(tmp_path / "in" / "a.rpa", tmp_path / "in" / "game")
    new = {path for path in tmp_path.rglob("*") if path.is_file()} - before
    assert all(path.is_relative_to(tmp_path / "in" / "game") for path in new)
    assert (tmp_path / "in" / "game" / "fine.rpy").read_bytes() == b"f"
    assert not rpa._is_plain_path(name.replace("\\", "/"))
