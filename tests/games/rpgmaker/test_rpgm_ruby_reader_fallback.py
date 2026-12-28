"""Scripts whose names are in an old encoding are read without the library's source files."""
import inspect
import zlib

import pytest

from src.games.rpgmaker.parsers import ruby_parser


def number(value):
    if value == 0:
        return b"\0"
    return bytes([value + 5]) if value < 123 else bytes([1, value])


def blob(data):
    return b'"' + number(len(data)) + data


@pytest.fixture
def scripts_file(tmp_path):
    """One script; its title says UTF-8, is cp932 and ends in a broken escape."""
    title = "表示".encode("cp932") + b"\\x"
    code = zlib.compress(b"class A\nend\n")
    row = b"[" + number(3) + b"i" + number(1) + b"I" + blob(title) + number(1) + b":" + number(1) + b"ET" + blob(code)
    path = tmp_path / "Scripts.rvdata2"
    path.write_bytes(b"\x04\x08[" + number(1) + row)
    return path, title, code


def test_the_fallback_needs_no_source_file(scripts_file, monkeypatch):
    path, title, code = scripts_file

    def no_source(*_args):
        raise OSError("could not get source code")

    monkeypatch.setattr(inspect, "getsource", no_source)
    row = ruby_parser.RubyParser()._load_ruby_marshal(str(path))[0]
    assert str(row[1]).encode("latin1") == title
    assert bytes(row[2]) == code
