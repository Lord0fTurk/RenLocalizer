"""Regressions found by comparing with Ren'Py's own translation template and by
breaking updates on purpose (locked files, interrupted copies, renamed scripts)."""
import logging
import pickle
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path
from unittest import mock

import pytest

from src.games.renpy.extract.parser import RenPyParser, say_clauses, say_tail_of
from src.games.renpy.extract.rpyc_reader import ASTTextExtractor, FakeMenu
from src.games.renpy.extract.tl_parser import TLParser
from src.utils import update_checker
from src.utils.config import ConfigManager
from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter
from src.utils.updater import apply as apply_mod

LOG = logging.getLogger("test")


@pytest.fixture
def config(tmp_path):
    return ConfigManager(str(tmp_path / "config.json"))


def entries_of(config, tmp_path, source):
    script = tmp_path / "script.rpy"
    script.write_text(source, encoding="utf-8")
    return RenPyParser(config).extract_with_deep_scan(script)


# --- parser -----------------------------------------------------------------

CHOICES = [
    "Route: {color=[color_siren]}SIREN{/color}",
    "Relationship path for Ann: {color=[c]}ROMANCE{/color}",
    "Category: Math",
    "(More... 1/3)",
    "return x",
]


def test_every_menu_choice_is_extracted(config, tmp_path):
    body = "".join(f'        "{text}" (hint=[tag]) if ready:\n            pass\n' for text in CHOICES)
    entries = entries_of(config, tmp_path, "label start:\n    menu:\n" + body)
    by_text = {e["text"]: e for e in entries}
    for text in CHOICES:
        assert by_text[text]["text_type"] == "menu" and by_text[text]["marked"], text


def test_choices_after_a_label_inside_a_choice(config, tmp_path):
    entries = entries_of(config, tmp_path, (
        "label start:\n    menu:\n        \"First\":\n            call x from back\n"
        "        \"Category: Math\":\n            pass\n"))
    assert "Category: Math" in {e["text"] for e in entries}


def test_choice_percent_is_written_the_way_renpy_looks_it_up(config, tmp_path):
    entries = entries_of(config, tmp_path, 'label start:\n    menu:\n        "Level: 60%%" if a:  # b\n            pass\n')
    assert [e["text"] for e in entries] == ["Level: 60%"]


def test_dictionary_keys_are_not_choices(config, tmp_path):
    entries = entries_of(config, tmp_path, 'init python:\n    d = {\n        "some_key": 1,\n    }\n')
    assert "some_key" not in {e["text"] for e in entries}


def test_compiled_menu_choices(config):
    menu = FakeMenu()
    menu.items = [(text, "True", []) for text in CHOICES] + [("Level: 60%%", "True", [])]
    reader = ASTTextExtractor(config)
    reader._process_node(menu, "label:start")
    found = {e.text: e.marked for e in reader.extracted}
    assert found == {**{text: True for text in CHOICES}, "Level: 60%": True}


def test_triple_quoted_dialogue_is_one_line_per_paragraph(config, tmp_path):
    entries = entries_of(config, tmp_path, (
        'label start:\n    e happy """\n    First one.\n\n    Second one\n    goes on.\n    """ (size=3)\n'
        '    e "Next line."\n'))
    assert [(e["text"], e["character"], e.get("say_attrs"), e.get("say_tail") or None) for e in entries] == [
        ("First one.", "e", " happy", " (size=3)"),
        ("Second one goes on.", "e", " happy", " (size=3)"),
        ("Next line.", "e", None, None),
    ]


def test_docstrings_are_not_dialogue(config, tmp_path):
    entries = entries_of(config, tmp_path, (
        'label start:\n    python:\n        """Hidden words here."""\n        x = 1\n    e "Shown line."\n'))
    assert not [e for e in entries if e.get("say_block")]
    assert "Shown line." in {e["text"] for e in entries}


@pytest.mark.parametrize("line, speaker, tail, identifier", [
    ('e "Hi there." (what_size = 20)', "e", " (what_size=20)", None),
    ('e "Hi there." (what_suffix=" :)")', "e", ' (what_suffix=" :)")', None),
    ('e "Hi there." with vpunch nointeract', "e", " nointeract with vpunch", None),
    ('e "Hi there." id my_id', "e", " id my_id", "my_id"),
    ('chars[0] "Hi there."', "chars[0]", None, None),
    ('e r"Hi there."', "e", None, None),
])
def test_say_forms(config, tmp_path, line, speaker, tail, identifier):
    entry, = entries_of(config, tmp_path, f"label start:\n    {line}\n")
    assert (entry["text"], entry["character"]) == ("Hi there.", speaker)
    assert (entry.get("say_tail") or None, entry.get("identifier"), entry.get("say_attrs")) == (tail, identifier, None)


def test_unknown_say_clauses_are_refused():
    assert say_clauses(" nonsense") is None and say_clauses(" (a") is None
    assert say_tail_of('e "Hi" nonsense') == ""


def test_tl_lines_with_quoted_arguments_are_read_and_kept(tmp_path):
    tl = tmp_path / "script.rpy"
    tl.write_text('translate turkish start_1:\n\n    # e "Hi." (color="#fff")\n    e "" (color="#fff")\n', encoding="utf-8")
    parser = TLParser()
    parsed = parser.parse_file(str(tl))
    assert [e.original_text for e in parsed.entries] == ["Hi."]


def test_character_names_stay_out_of_the_compiled_reader(config):
    reader = ASTTextExtractor(config)
    reader._extract_from_code_obj('e = Character("Old Man", color="#fff")\nx = "Some shown words"', 1)
    assert [e.text for e in reader.extracted] == ["Some shown words"]


# --- game updates -----------------------------------------------------------

def write_rpa(path: Path, files: dict) -> None:
    body, index = b"", {}
    for name, data in files.items():
        index[name] = [(34 + len(body), len(data))]
        body += data
    path.write_bytes(b"RPA-3.0 %016x %08x\n" % (34 + len(body), 0) + body + zlib.compress(pickle.dumps(index, 2)))


def scripts(game: Path) -> list:
    return sorted(p.relative_to(game).as_posix() for p in game.rglob("*.rpy*"))


OLD, NEW = b"label day1:\n    return\n", b"label day1:\n    pass\n"


def test_script_moved_by_a_game_update_does_not_stay_twice(tmp_path):
    write_rpa(tmp_path / "scripts.rpa", {"day1.rpy": OLD, "keep.rpy": b"# k"})
    assert UnrpaAdapter().extract_game(tmp_path)
    (tmp_path / "day1.rpyc").write_bytes(b"compiled by the game")
    write_rpa(tmp_path / "scripts.rpa", {"ch/day1.rpy": NEW, "keep.rpy": b"# k"})
    assert UnrpaAdapter().extract_game(tmp_path)
    assert scripts(tmp_path) == ["ch/day1.rpy", "keep.rpy"]


def test_changed_script_and_other_archives_are_left_alone(tmp_path):
    write_rpa(tmp_path / "scripts.rpa", {"day1.rpy": OLD, "day2.rpy": OLD})
    write_rpa(tmp_path / "extra.rpa", {"bonus.rpy": OLD})
    assert UnrpaAdapter().extract_game(tmp_path)
    (tmp_path / "day1.rpy").write_bytes(b"# edited by the user")
    write_rpa(tmp_path / "scripts.rpa", {"day3.rpy": NEW})
    assert UnrpaAdapter().extract_game(tmp_path)
    assert scripts(tmp_path) == ["bonus.rpy", "day1.rpy", "day3.rpy"]


def test_nothing_is_removed_when_an_archive_could_not_be_read(tmp_path):
    write_rpa(tmp_path / "scripts.rpa", {"day1.rpy": OLD})
    assert UnrpaAdapter().extract_game(tmp_path)
    write_rpa(tmp_path / "scripts.rpa", {"day2.rpy": NEW})
    (tmp_path / "broken.rpa").write_bytes(b"RPA-3.0 broken")
    assert not UnrpaAdapter().extract_game(tmp_path)
    assert scripts(tmp_path) == ["day1.rpy", "day2.rpy"]
    (tmp_path / "broken.rpa").unlink()
    write_rpa(tmp_path / "other.rpa", {"x.rpy": NEW})
    assert UnrpaAdapter().extract_game(tmp_path)
    assert scripts(tmp_path) == ["day2.rpy", "x.rpy"]


# --- application updates ----------------------------------------------------

def package(root: Path, version: str) -> None:
    (root / "_internal").mkdir(parents=True)
    for number in range(5):
        (root / "_internal" / f"m{number}.dll").write_text(version)
    (root / "RenLocalizer.exe").write_text(version)


def versions(root: Path) -> set:
    return {p.read_text() for p in [root / "RenLocalizer.exe", *(root / "_internal").iterdir()]}


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows locks open files")
@pytest.mark.parametrize("released, expected", [(True, "OLD"), (False, "NEW")])
def test_rollback_never_leaves_a_mixed_installation(tmp_path, monkeypatch, released, expected):
    backup = tmp_path / "_update_backup"
    package(tmp_path, "NEW")
    package(backup, "OLD")
    monkeypatch.setattr(apply_mod, "_RENAME_RETRY_S", 5.0 if released else 0.3)
    handle = open(tmp_path / "_internal" / "m3.dll", "rb")
    timer = threading.Timer(0.6, handle.close)
    if released:
        timer.start()
    try:
        assert apply_mod.restore_from_backup(tmp_path, backup) is released
    finally:
        timer.cancel()
        handle.close()
    assert versions(tmp_path) == {expected} and len(list((tmp_path / "_internal").iterdir())) == 5
    if not released:
        assert versions(backup) == {"OLD"}


def test_rollback_never_uses_longer_paths_than_the_unpacked_update(tmp_path, monkeypatch):
    backup = tmp_path / "_update_backup"
    package(tmp_path, "NEW")
    package(backup, "OLD")
    parked = []
    real_rename = apply_mod._rename

    def rename(source, dest):
        if Path(source) == tmp_path / "_internal":
            parked.append(Path(dest))
        real_rename(source, dest)

    monkeypatch.setattr(apply_mod, "_rename", rename)
    assert apply_mod.restore_from_backup(tmp_path, backup)
    assert len(parked) == 1
    assert len(str(parked[0])) <= len(str(tmp_path / "_update_staging" / "payload" / "_internal"))
    assert versions(tmp_path) == {"OLD"}


def test_installed_files_are_untouched_until_every_copy_is_ready(tmp_path, monkeypatch):
    payload = tmp_path / "_update_staging" / "payload"
    package(tmp_path, "OLD")
    package(payload, "NEW")
    real_replace, real_copy, during_copy = apply_mod.os.replace, apply_mod.shutil.copytree, []

    def replace(source, dest):
        if Path(source) == payload / "_internal":
            raise PermissionError("the helper runs from here")
        real_replace(source, dest)

    def copytree(source, dest, **kwargs):
        during_copy.append(versions(tmp_path))
        return real_copy(source, dest, **kwargs)

    monkeypatch.setattr(apply_mod.os, "replace", replace)
    monkeypatch.setattr(apply_mod.shutil, "copytree", copytree)
    apply_mod._swap_directory_payload(payload, tmp_path, tmp_path / "_update_backup", LOG)
    assert during_copy == [{"OLD"}]
    assert versions(tmp_path) == {"NEW"} and versions(tmp_path / "_update_backup") == {"OLD"}


def test_unresponsive_update_is_stopped_with_its_children(tmp_path):
    marker = tmp_path / "alive"
    child = f"import time, pathlib\nwhile True:\n    pathlib.Path({str(marker)!r}).write_text(str(time.time())); time.sleep(0.1)"
    # The parent has no console, so Windows would open a terminal window for the child.
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    parent = f"import subprocess, sys; subprocess.call([sys.executable, '-c', {child!r}], creationflags={no_window})"
    process = subprocess.Popen([sys.executable, "-c", parent], **apply_mod._detached_popen_kwargs())
    deadline = time.monotonic() + 120
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    assert marker.exists()
    apply_mod._kill_process_tree(process)
    assert process.poll() is not None
    time.sleep(0.5)
    before = marker.read_text()
    time.sleep(0.6)
    assert marker.read_text() == before


@pytest.mark.parametrize("url, text, expected", [
    ("https://github.com/x/releases/tag/2.9.3", "", "2.9.3"),
    ("https://github.com/x/releases", 'href="/x/releases/tag/2.10.0-beta1" href="/x/releases/tag/v2.9.3"', "v2.9.3"),
])
def test_release_page_fallback_ignores_prereleases(url, text, expected):
    answers = [mock.Mock(status_code=403), mock.Mock(status_code=200, url=url, text=text)]
    with mock.patch.object(update_checker.requests, "get", side_effect=answers) as get:
        assert update_checker._fetch_latest_release()[0] == expected
    assert get.call_args.args[0].endswith("/releases/latest")
