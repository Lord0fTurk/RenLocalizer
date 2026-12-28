"""New archives next to files extracted earlier: game updates, patches and priority."""
import pickle
import zlib

import pytest

from src.games.renpy.archive.extraction_ledger import LEDGER_NAME
from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter


def _rpa(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    body, index, offset = b"", {}, 34
    for name, data in files.items():
        index[name] = [(offset, len(data), b"")]
        body += data
        offset += len(data)
    path.write_bytes(b"RPA-3.0 %016x %08x\n" % (offset, 0) + body + zlib.compress(pickle.dumps(index, 2)))


@pytest.mark.parametrize("delete", [True, False])
def test_update_replaces_only_what_we_extracted(tmp_path, delete):
    archive = tmp_path / "scripts.rpa"
    _rpa(archive, {"script.rpyc": b"old", "patched.rpyc": b"old", "same.rpyc": b"same"})
    adapter = UnrpaAdapter()
    assert adapter.extract_game(tmp_path, delete_archives=delete) and not adapter.last_conflicts
    (tmp_path / "patched.rpyc").write_bytes(b"user patch")

    _rpa(archive, {"script.rpyc": b"new version", "patched.rpyc": b"new version", "same.rpyc": b"same", "added.rpyc": b"a"})
    assert adapter.extract_game(tmp_path, delete_archives=delete)

    assert (tmp_path / "script.rpyc").read_bytes() == b"new version"
    assert (tmp_path / "added.rpyc").exists()
    assert (tmp_path / "patched.rpyc").read_bytes() == b"user patch"
    assert adapter.last_conflicts == {"scripts.rpa": ["patched.rpyc"]}
    assert archive.exists()  # it holds the only copy of the refused version

    assert adapter.extract_game(tmp_path, delete_archives=delete)
    assert archive.exists() and not adapter.last_conflicts  # reported once


def test_files_of_unknown_origin_are_kept_with_the_archive(tmp_path):
    (tmp_path / "script.rpyc").write_bytes(b"from an older release")
    _rpa(tmp_path / "scripts.rpa", {"script.rpyc": b"new"})
    adapter = UnrpaAdapter()
    assert adapter.extract_game(tmp_path)
    assert (tmp_path / "script.rpyc").read_bytes() == b"from an older release"
    assert adapter.last_conflicts and (tmp_path / "scripts.rpa").exists()


def test_compiled_file_follows_its_updated_source(tmp_path):
    _rpa(tmp_path / "a.rpa", {"s.rpyc": b"c1", "s.rpy": b"1"})
    adapter = UnrpaAdapter()
    adapter.extract_game(tmp_path)
    (tmp_path / "s.rpyc").write_bytes(b"recompiled by Ren'Py")
    _rpa(tmp_path / "a.rpa", {"s.rpyc": b"c2", "s.rpy": b"2"})
    adapter.extract_game(tmp_path)
    assert (tmp_path / "s.rpyc").read_bytes() == b"c2" and not adapter.last_conflicts


@pytest.mark.parametrize("loser,winner", [
    ("archive.rpa", "archive-patch.rpa"), ("Patch.rpa", "archive.rpa"), ("archive.rpa", "sub/a.rpa"),
])
def test_the_archive_renpy_would_use_wins(tmp_path, loser, winner):
    _rpa(tmp_path / loser, {"script.rpyc": b"loser"})
    _rpa(tmp_path / winner, {"script.rpyc": b"winner"})
    adapter = UnrpaAdapter()
    assert adapter.extract_game(tmp_path)
    assert (tmp_path / "script.rpyc").read_bytes() == b"winner"
    assert not adapter.last_conflicts and not list(tmp_path.rglob("*.rpa"))


def test_damaged_record_is_ignored(tmp_path):
    (tmp_path / LEDGER_NAME).write_text("{", encoding="utf-8")
    _rpa(tmp_path / "a.rpa", {"s.rpy": b"1"})
    assert UnrpaAdapter().extract_game(tmp_path)
    assert (tmp_path / "s.rpy").exists()


def test_file_stored_in_several_parts_is_joined(tmp_path):
    body = b"hello world"
    index = {"s.txt": [(34, 6), (40, 5)]}
    (tmp_path / "a.rpa").write_bytes(
        b"RPA-3.0 %016x %08x\n" % (45, 0) + body + zlib.compress(pickle.dumps(index, 2)))
    assert UnrpaAdapter().extract_game(tmp_path)
    assert (tmp_path / "s.txt").read_bytes() == body
