"""
Tests for rpa_parser.py — native RPA archive extraction + security hardening.

Covers:
  - _RestrictedRPAUnpickler.find_class() allowlist / security blocking
  - _safe_loads_rpa_index() restricted path + graceful fallback
  - End-to-end RPA-3.0 archive round-trip extraction
"""

import io
import os
import pickle
import sys
import zlib
from pathlib import Path

import pytest

from src.games.renpy.archive.rpa_parser import (
    RPAParser,
    _RestrictedRPAUnpickler,
    _safe_loads_rpa_index,
    _archive_index_keystream,
    _archive_index_xor,
    extract_rpa,
)


# ============================================================================
# Restricted unpickler — allowlist + security
# ============================================================================

class TestRestrictedRPAUnpickler:
    def test_allows_common_builtins(self):
        up = _RestrictedRPAUnpickler(io.BytesIO())
        assert up.find_class("builtins", "dict") is dict
        assert up.find_class("builtins", "list") is list
        assert up.find_class("builtins", "tuple") is tuple
        assert up.find_class("builtins", "bytes") is bytes
        assert up.find_class("builtins", "str") is str

    def test_allows_python2_builtins(self):
        up = _RestrictedRPAUnpickler(io.BytesIO())
        assert up.find_class("__builtin__", "unicode") is str
        assert up.find_class("__builtin__", "long") is int

    def test_blocks_disallowed_global(self):
        up = _RestrictedRPAUnpickler(io.BytesIO())
        with pytest.raises(pickle.UnpicklingError):
            up.find_class("os", "system")

    def test_blocks_arbitrary_module(self):
        up = _RestrictedRPAUnpickler(io.BytesIO())
        with pytest.raises(pickle.UnpicklingError):
            up.find_class("subprocess", "Popen")


class TestSafeLoadsRpaIndex:
    def test_loads_normal_dict_index(self):
        # A realistic RPA index: {filename: [(offset, length, prefix), ...]}
        index = {"images/bg.png": [(100, 2048, b"")], "script.rpyc": [(3000, 512, b"\x00\x01")]}
        data = pickle.dumps(index)
        result = _safe_loads_rpa_index(data)
        assert result == index

    def test_blocks_malicious_pickle_via_safe_loads(self):
        # A pickle that would execute os.system must NOT be executed —
        # _safe_loads_rpa_index must strictly raise UnpicklingError without fallback.
        class Evil:
            def __reduce__(self):
                return (os.system, ("echo pwned",))

        payload = pickle.dumps(Evil())
        with pytest.raises(pickle.UnpicklingError, match="Disallowed global"):
            _safe_loads_rpa_index(payload)

    def test_loads_complex_legitimate_index(self):
        index = {"archive/sub/file.rpy": [(1024, 2048, b"prefix_key")]}
        assert _safe_loads_rpa_index(pickle.dumps(index)) == index


# ============================================================================
# End-to-end archive round-trip
# ============================================================================

def _build_rpa3(tmp_path: Path, files: dict) -> Path:
    """Build a minimal valid RPA-3.0 archive and return its path."""
    # First pass: assemble body + index, then finalize header with offsets.
    header = b"RPA-3.0 " + b"0" * 16 + b" " + b"0" * 8 + b"\n"
    body_start = len(header)
    body = b""
    index = {}
    for name, content in files.items():
        start = body_start + len(body)
        body += content
        index[name] = [(start, len(content), b"")]

    key = 0
    index_pickle = zlib.compress(pickle.dumps(index))
    index_offset = body_start + len(body)
    header = (
        b"RPA-3.0 "
        + format(index_offset, "016x").encode("ascii")
        + b" "
        + format(key, "08x").encode("ascii")
        + b"\n"
    )

    rpa_path = tmp_path / "archive.rpa"
    rpa_path.write_bytes(header + body + index_pickle)
    return rpa_path


class TestExtractArchive:
    def test_rpa3_round_trip(self, tmp_path):
        files = {
            "game/script.rpy": b"label start:\n    \"Hello world\"\n",
            "game/images/logo.png": b"\x89PNG\r\n\x1a\nfakeimagedata",
        }
        rpa_path = _build_rpa3(tmp_path, files)
        out_dir = tmp_path / "out"

        parser = RPAParser()
        assert parser.extract_archive(rpa_path, out_dir) is True

        for name, content in files.items():
            extracted = out_dir / name
            assert extracted.exists(), f"missing {name}"
            assert extracted.read_bytes() == content

    def test_convenience_function(self, tmp_path):
        files = {"readme.txt": b"RenLocalizer test"}
        rpa_path = _build_rpa3(tmp_path, files)
        out_dir = tmp_path / "out2"
        assert extract_rpa(rpa_path, out_dir) is True
        assert (out_dir / "readme.txt").read_bytes() == b"RenLocalizer test"

    def test_missing_file_returns_false(self, tmp_path):
        parser = RPAParser()
        assert parser.extract_archive(tmp_path / "nope.rpa", tmp_path) is False

    def test_rpa_path_traversal_blocked(self, tmp_path):
        """Zip Slip / path traversal in RPA file names must be blocked."""
        files = {
            "../../escaped_secret.txt": b"MALICIOUS_PAYLOAD",
            "safe_folder/game.rpy": b"SAFE_CONTENT",
        }
        rpa_path = _build_rpa3(tmp_path, files)
        out_dir = tmp_path / "extracted_game"
        escaped_file = tmp_path / "escaped_secret.txt"

        parser = RPAParser()
        assert parser.extract_archive(rpa_path, out_dir) is False

        # Malicious file outside out_dir must NOT exist
        assert not escaped_file.exists()
        # Safe file must exist
        assert (out_dir / "safe_folder" / "game.rpy").exists()
        assert (out_dir / "safe_folder" / "game.rpy").read_bytes() == b"SAFE_CONTENT"

    def test_hhh_obfuscated_rpa_round_trip(self, tmp_path):
        """Test extraction of custom/obfuscated RPA (HHH-1.0 header + SHA-256 keystream XOR)."""
        files = {
            "game/scripts/story.rpyc": b"\x00\x01\x02fake_rpyc_data",
            "game/scripts/options.rpyc": b"renpy_options_binary",
        }
        key = 0x27EB4993
        # Assemble body + index
        header_placeholder = b"HHH-1.0 " + b"0" * 16 + b" " + b"0" * 8 + b"\n"
        body_start = len(header_placeholder)
        body = b""
        index = {}
        for name, content in files.items():
            start = body_start + len(body)
            body += content
            index[name] = [(start ^ key, len(content) ^ key, b"")]

        compressed_index = zlib.compress(pickle.dumps(index))
        xored_index = _archive_index_xor(compressed_index, key)
        index_offset = body_start + len(body)
        header = (
            b"HHH-1.0 "
            + format(index_offset, "016x").encode("ascii")
            + b" "
            + format(key, "08x").encode("ascii")
            + b"\n"
        )

        rpa_path = tmp_path / "custom_hhh.rpa"
        rpa_path.write_bytes(header + body + xored_index)
        out_dir = tmp_path / "out_hhh"

        parser = RPAParser()
        assert parser.extract_archive(rpa_path, out_dir) is True

        for name, content in files.items():
            extracted = out_dir / name
            assert extracted.exists(), f"missing {name}"
            assert extracted.read_bytes() == content


class TestArchiveDeobfuscation:
    def test_keystream_xor_roundtrip(self):
        key = 0x12345678
        data = b"Hello, RenLocalizer obfuscation test payload!" * 10
        xored = _archive_index_xor(data, key)
        assert xored != data
        restored = _archive_index_xor(xored, key)
        assert restored == data

    def test_keystream_deterministic(self):
        key = 0xDEADBEEF
        ks1 = _archive_index_keystream(key, 64)
        ks2 = _archive_index_keystream(key, 64)
        assert ks1 == ks2
        assert len(ks1) == 64



@pytest.mark.parametrize("blocked", [True, False])
def test_native_game_extraction_only_removes_fully_extracted_archives(tmp_path, monkeypatch, blocked):
    from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

    archive = _build_rpa3(tmp_path, {"script.rpy": b"dialogue", "asset.txt": b"asset"})
    original = archive.read_bytes()
    if blocked:
        (tmp_path / "asset.txt").mkdir()

    assert UnrpaAdapter().extract_game(tmp_path) is not blocked
    assert (tmp_path / "script.rpy").read_bytes() == b"dialogue"
    assert not list(tmp_path.glob("*.tmp"))
    if blocked:
        assert archive.read_bytes() == original
    else:
        assert not archive.exists()


def _place(dest: Path, files: dict) -> Path:
    """Build an RPA-3.0 archive at ``dest`` (name and folder of the caller's choosing)."""
    scratch = dest.parent / "_scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    built = _build_rpa3(scratch, files)
    dest.parent.mkdir(parents=True, exist_ok=True)
    built.replace(dest)
    return dest


def _raw_archive(path: Path, header_fmt: bytes, index_bytes: bytes, body: bytes, key: int = 0) -> Path:
    """RPA archive from a hand-made index pickle; header_fmt gets (offset, key)."""
    header_len = len(header_fmt % (0, key))
    offset = header_len + len(body)
    path.write_bytes((header_fmt % (offset, key)) + body + zlib.compress(index_bytes))
    return path


class TestLooseFilesWin:
    """Ren'Py reads the loose file before the archive, so extraction must keep it."""

    def test_existing_file_is_not_overwritten(self, tmp_path):
        rpa = _place(tmp_path / "game" / "scripts.rpa", {"script.rpyc": b"OLD", "other.rpy": b"x"})
        (tmp_path / "game" / "script.rpyc").write_bytes(b"PATCHED")

        parser = RPAParser()
        assert parser.extract_archive(rpa, tmp_path / "game") is True

        assert (tmp_path / "game" / "script.rpyc").read_bytes() == b"PATCHED"
        assert (tmp_path / "game" / "other.rpy").read_bytes() == b"x"
        assert (parser.last_result.extracted, parser.last_result.skipped_existing) == (1, 1)

    def test_overwrite_can_be_requested(self, tmp_path):
        rpa = _place(tmp_path / "game" / "a.rpa", {"script.rpyc": b"OLD"})
        (tmp_path / "game" / "script.rpyc").write_bytes(b"PATCHED")
        assert RPAParser().extract_archive(rpa, tmp_path / "game", overwrite=True) is True
        assert (tmp_path / "game" / "script.rpyc").read_bytes() == b"OLD"

    def test_a_folder_in_the_way_is_still_an_error(self, tmp_path):
        rpa = _place(tmp_path / "game" / "a.rpa", {"asset.txt": b"x"})
        (tmp_path / "game" / "asset.txt").mkdir()
        assert RPAParser().extract_archive(rpa, tmp_path / "game") is False

    def test_empty_archive_is_not_a_failure(self, tmp_path):
        rpa = _place(tmp_path / "game" / "empty.rpa", {})
        assert RPAParser().extract_archive(rpa, tmp_path / "game") is True


class TestAdapterFollowsRenpy:
    def test_sub_folder_archive_is_extracted_into_game_root(self, tmp_path):
        from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

        game = tmp_path / "game"
        rpa = _place(game / "sub" / "patch.rpa", {"images/bg.png": b"PNG"})

        assert UnrpaAdapter().extract_game(game) is True
        assert (game / "images" / "bg.png").read_bytes() == b"PNG"
        assert not (game / "sub" / "images").exists()
        assert not rpa.exists()

    def test_the_archive_sorting_last_wins_like_in_renpy(self, tmp_path):
        from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

        game = tmp_path / "game"
        _place(game / "a_fix.rpa", {"script.rpyc": b"FROM_A_FIX"})
        _place(game / "scripts.rpa", {"script.rpyc": b"FROM_SCRIPTS"})

        assert UnrpaAdapter().extract_game(game) is True
        assert (game / "script.rpyc").read_bytes() == b"FROM_SCRIPTS"

    def test_loose_patch_survives_extraction(self, tmp_path):
        from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

        game = tmp_path / "game"
        game.mkdir()
        (game / "script.rpyc").write_bytes(b"PATCHED")
        _place(game / "scripts.rpa", {"script.rpyc": b"OLD"})

        assert UnrpaAdapter().extract_game(game) is True
        assert (game / "script.rpyc").read_bytes() == b"PATCHED"

    def test_archives_are_kept_when_deleting_is_off(self, tmp_path):
        from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

        game = tmp_path / "game"
        rpa = _place(game / "scripts.rpa", {"script.rpy": b"x"})
        original = rpa.read_bytes()

        assert UnrpaAdapter().extract_game(game, delete_archives=False) is True
        assert (game / "script.rpy").read_bytes() == b"x"
        assert rpa.read_bytes() == original


class TestFormats:
    def test_alt_1_0_header(self, tmp_path):
        """ALT-1.0: 'ALT-1.0 <key ^ 0xDABE8DF0> <offset>'."""
        key = 0x1234ABCD
        content = b"alt data"
        header_len = len(b"ALT-1.0 " + b"0" * 8 + b" " + b"0" * 16 + b"\n")
        index = {"alt.rpy": [(header_len ^ key, len(content) ^ key, b"")]}
        offset = header_len + len(content)
        header = b"ALT-1.0 %08x %016x\n" % (key ^ 0xDABE8DF0, offset)
        assert len(header) == header_len
        rpa = tmp_path / "alt.rpa"
        rpa.write_bytes(header + content + zlib.compress(pickle.dumps(index)))

        assert RPAParser().extract_archive(rpa, tmp_path / "out") is True
        assert (tmp_path / "out" / "alt.rpy").read_bytes() == content

    def test_python2_index_with_non_ascii_name(self, tmp_path):
        """A Python 2 'str' name holding UTF-8 bytes made the whole archive unreadable."""
        import struct

        name = "çeviri.rpy".encode("utf-8")
        content = b"merhaba"
        header_fmt = b"RPA-3.0 %016x %08x\n"
        header_len = len(header_fmt % (0, 0))
        entry = (b"(" + b"J" + struct.pack("<i", header_len) + b"J" + struct.pack("<i", len(content))
                 + b"U\x00" + b"t")
        index = (b"\x80\x02}(" + b"T" + struct.pack("<i", len(name)) + name
                 + b"](" + entry + b"eu.")
        rpa = _raw_archive(tmp_path / "py2.rpa", header_fmt, index, content)

        assert RPAParser().extract_archive(rpa, tmp_path / "out") is True
        assert (tmp_path / "out" / "çeviri.rpy").read_bytes() == content

    def test_protocol_2_pickle_with_a_bytes_prefix(self, tmp_path):
        """Python 3 writes bytes into protocol-2 pickles through _codecs.encode."""
        header_fmt = b"RPA-3.0 %016x %08x\n"
        header_len = len(header_fmt % (0, 0))
        body = b"-rest"
        index = pickle.dumps({"p.rpy": [(header_len, len(body) + 5, b"head-")]}, protocol=2)
        assert b"_codecs" in index
        rpa = _raw_archive(tmp_path / "p.rpa", header_fmt, index, body)

        assert RPAParser().extract_archive(rpa, tmp_path / "out") is True
        assert (tmp_path / "out" / "p.rpy").read_bytes() == b"head--rest"

    def test_other_codecs_calls_stay_blocked(self):
        import codecs

        class Reduce:
            def __reduce__(self):
                return (codecs.encode, ("a", "hex_codec"))

        payload = pickle.dumps(Reduce(), protocol=2)
        assert b"_codecs" in payload
        with pytest.raises(pickle.UnpicklingError, match="Unsupported _codecs.encode"):
            _safe_loads_rpa_index(payload)

    def test_header_pointing_outside_the_file_is_refused_cheaply(self, tmp_path):
        rpa = tmp_path / "junk.rpa"
        rpa.write_bytes(b"XYZ-1.0 ffffffffffffffff 00000000\n" + b"\0" * 1024)
        assert RPAParser().extract_archive(rpa, tmp_path / "out") is False


@pytest.mark.skipif(sys.platform != "win32", reason="Requires Windows file sharing")
def test_native_extraction_leaves_a_locked_existing_file_alone(tmp_path):
    from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter

    archive = _build_rpa3(tmp_path, {"script.rpy": b"dialogue", "asset.txt": b"new"})
    target = tmp_path / "asset.txt"
    target.write_bytes(b"existing")

    with target.open("rb"):
        assert UnrpaAdapter().extract_game(tmp_path) is True

    assert (tmp_path / "script.rpy").read_bytes() == b"dialogue"
    assert target.read_bytes() == b"existing"
    assert archive.exists()  # the only copy of the other asset.txt
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("delete", [True, False])
def test_pipeline_extraction_follows_the_delete_setting(tmp_path, delete):
    from types import SimpleNamespace

    from src.games.renpy.extract.extraction import run_extraction

    game = tmp_path / "game"
    rpa = _place(game / "scripts.rpa", {"script.rpy": b"x"})
    config = SimpleNamespace(
        app_settings=SimpleNamespace(delete_rpa_after_extract=delete),
        get_log_text=lambda key, **kw: key,
    )

    assert run_extraction(str(tmp_path), config, lambda *a: None, lambda *a: None) is True
    assert (game / "script.rpy").read_bytes() == b"x"
    assert rpa.exists() is (not delete)


def test_delete_rpa_setting_defaults_to_on_and_has_text_in_every_language():
    import json

    from src.utils.config import AppSettings

    assert AppSettings().delete_rpa_after_extract is True
    for path in sorted((Path(__file__).resolve().parent.parent / "locales").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("delete_rpa_title") and data.get("delete_rpa_desc"), path.name
        assert "unrpa" not in json.dumps(data.get("pipeline_logs", data)).replace("unrpa_adapter", ""), path.name
