"""Godot as the app sees it: options, run, editor, tools and removal."""

import json
import zipfile
from pathlib import Path

import pytest
from godot_packs import build_elf, build_pck
from godot_run import make_config, run_godot
from test_godot_langpack import make_game as make_pack_game

import src.games.registry as registry
from src.editor.run_record import RunRecord
from src.games.base import RunFailed, ToolContext
from src.games.describe import describe_game
from src.games.godot.module import GODOT
from src.games.godot.patcher.bootstrap_script import TRANSLATIONS_RES_PATH
from src.games.godot.pck.reader import PCKReader
from src.games.godot.pck.writer import PCKWriter
from src.utils.path_manager import run_record_file

KEY = "00112233445566778899aabbccddeeff" * 2
SCENE = (b'[node name="A" type="Label"]\ntext = "Hello World"\n[node name="B" type="Button"]\ntext = "Start Game"\n')
WORDS = {"Hello World": "Merhaba Dünya", "Start Game": "Oyunu Başlat"}
OURS = {"godotlocalizer_patch.pck", "godotlocalizer_bootstrap.gd", "godotlocalizer_patch.json", "override.cfg"}


@pytest.fixture
def config(tmp_path):
    return make_config(tmp_path / "data")


@pytest.fixture
def game(tmp_path):
    folder = tmp_path / "My Game"
    folder.mkdir()
    write_pack(folder / "Game.pck", {"res://menu.tscn": SCENE})
    return folder


def write_pack(path, files, encrypted="", version=(4, 2, 0)):
    writer = PCKWriter(path, engine_version=version, encryption_key=KEY if encrypted else None,
                       encrypt_directory=encrypted == "directory")
    for name, data in files.items():
        writer.add_bytes(name, data, encrypted=bool(encrypted))
    writer.build()
    return path


def names(folder):
    return {path.relative_to(folder).as_posix() for path in Path(folder).rglob("*") if path.is_file()}


def patch_file(folder, name=TRANSLATIONS_RES_PATH, pack="godotlocalizer_patch.pck"):
    reader = PCKReader(folder / pack)
    reader.open()
    return reader.read_file_bytes(name)


def messages(folder):
    return json.loads(patch_file(folder))["messages"]


# ── A run ────────────────────────────────────────────────────────────────

def test_extract_write_revert_round_trip(game, config):
    before = (game / "Game.pck").read_bytes()
    result = run_godot(game, WORDS, config=config)
    assert result.success, result.message
    assert result.texts == ["Hello World", "Start Game"]
    assert names(game) == OURS | {"Game.pck"}
    assert messages(game) == WORDS
    assert 'text = "Merhaba Dünya"'.encode() in patch_file(game, "res://menu.tscn")

    done = GODOT.revert(game, config)
    assert names(game) == {"Game.pck"} and (game / "Game.pck").read_bytes() == before
    assert names(done.backup) == OURS and done.files == len(OURS)


def test_the_same_text_is_sent_once_and_reaches_every_place(tmp_path, config):
    write_pack(tmp_path / "Game.pck", {"res://a.tscn": SCENE, "res://b.tscn": SCENE})
    result = run_godot(tmp_path, WORDS, config=config)
    assert len(result.texts) == 2 and len({line.id for line in result.lines}) == 2
    for scene in ("res://a.tscn", "res://b.tscn"):
        assert "Oyunu Başlat".encode() in patch_file(tmp_path, scene)


def test_already_patched_game_reads_the_original_text(game, config):
    first = run_godot(game, WORDS, config=config)
    second = run_godot(game, {"Hello World": "Hallo Welt"}, "german", config=config)
    assert second.texts == first.texts and [line.id for line in second.lines] == [line.id for line in first.lines]
    assert messages(game) == {"Hello World": "Hallo Welt"}
    assert json.loads((game / "godotlocalizer_patch.json").read_text(encoding="utf-8"))["locale"] == "de"
    assert (game / "override.cfg").read_text(encoding="utf-8").count("GodotLocalizerBootstrap") <= 2


def test_language_pack_games_use_the_pack_route(tmp_path, config):
    folder = tmp_path / "Cards"
    folder.mkdir()
    make_pack_game(folder)
    before = names(folder)
    result = run_godot(folder, lambda text: None if "[" in text else f"TR {text}", config=config)
    assert result.success, result.message
    card = json.loads((folder / "external/mods/lang_tr/cards/card_a.json").read_text(encoding="utf-8"))
    assert card["properties"]["card_name"] == "TR Blade"
    assert not (folder / "godotlocalizer_patch.pck").exists() and not (folder / "override.cfg").exists()
    assert GODOT.has_translation(folder, "turkish", None) and not GODOT.has_translation(folder, "german", None)

    GODOT.revert(folder, config)
    assert names(folder) == before


def test_an_official_language_pack_is_not_replaced(tmp_path, config):
    make_pack_game(tmp_path)
    result = run_godot(tmp_path, lambda text: "DE " + text, "german", config=config)
    assert not result.success
    assert result.message == config.get_ui_text("godot_pack_official").replace("{lang}", "de")


@pytest.mark.parametrize("kind", ["directory", "files"])
def test_encrypted_game_asks_for_the_key(tmp_path, config, kind):
    write_pack(tmp_path / "Game.pck", {"res://menu.tscn": SCENE}, encrypted=kind)
    info = describe_game(str(tmp_path), config)
    assert info["ok"] and info["problem"] == "game_problem_godot_key"
    assert [notice["key"] for notice in info["notices"]] == ["game_problem_godot_key"]
    result = run_godot(tmp_path, WORDS, config=config)
    assert not result.success and result.message == config.get_ui_text("game_problem_godot_key")

    result = run_godot(tmp_path, WORDS, config=config, pck_key=KEY)
    assert result.success, result.message
    assert messages(tmp_path) == WORDS


@pytest.mark.parametrize("key", ["ff" * 32, "not a key"])
@pytest.mark.parametrize("kind", ["directory", "files"])
def test_wrong_key_is_named(tmp_path, config, kind, key):
    write_pack(tmp_path / "Game.pck", {"res://menu.tscn": SCENE}, encrypted=kind)
    result = run_godot(tmp_path, WORDS, config=config, pck_key=key)
    assert not result.success and result.message == config.get_ui_text("godot_key_wrong")


def test_custom_signature_is_explained(tmp_path, config):
    pck = build_pck(tmp_path / "inner.pck").replace(b"GDPC", b"KCVK", 1)
    (tmp_path / "inner.pck").unlink()
    (tmp_path / "Game.x86_64").write_bytes(build_elf(pck))
    result = run_godot(tmp_path, WORDS, config=config)
    assert not result.success and result.message == config.get_ui_text("game_problem_godot_custom")


def test_a_game_without_text_says_so(tmp_path, config):
    write_pack(tmp_path / "Game.pck", {"res://a.png": b"\x89PNG"})
    result = run_godot(tmp_path, WORDS, config=config)
    assert not result.success and result.message == config.get_ui_text("game_no_text_found")


def test_a_failed_write_keeps_the_previous_translation(game, config, monkeypatch):
    run_godot(game, WORDS, config=config)
    before = {name: (game / name).read_bytes() for name in names(game)}

    def broken(self):
        raise PermissionError("in use")

    monkeypatch.setattr(PCKWriter, "build", broken)
    result = run_godot(game, {"Hello World": "Selam"}, config=config)
    assert not result.success and "in use" in result.message
    assert {name: (game / name).read_bytes() for name in names(game)} == before


# ── Options ──────────────────────────────────────────────────────────────

def test_options_fit_the_pages():
    options = {option.id: option for option in GODOT.options()}
    assert {"bilingual_mode", "json_text_keys"} == {key for key, option in options.items() if option.place == "run"}
    assert options["pck_key"].kind == "secret" and options["pck_key"].required_when == "game_problem_godot_key"
    assert {"patch_strategy", "font_path", "rtl_static_shaping", "gdre_path"} <= set(options)


def test_both_languages_on_screen(game, config):
    run_godot(game, WORDS, config=config, bilingual_mode=True)
    assert messages(game)["Start Game"] == "Oyunu Başlat\n(Start Game)"
    run_godot(game, WORDS, config=config, bilingual_mode=True, bilingual_template="{source} / {target}")
    assert messages(game)["Start Game"] == "Start Game / Oyunu Başlat"


def test_a_full_copy_of_the_package(game, config):
    result = run_godot(game, WORDS, config=config, patch_strategy="repack")
    assert result.success, result.message
    assert names(game) == {"Game.pck", "Game_Patched.pck"}
    assert "Oyunu Başlat".encode() in patch_file(game, "res://menu.tscn", "Game_Patched.pck")
    assert run_godot(game, WORDS, config=config, patch_strategy="repack").texts == ["Hello World", "Start Game"]
    GODOT.revert(game, config)
    assert names(game) == {"Game.pck"}


def test_godot_3_gets_shaped_right_to_left_text(tmp_path, config):
    for version, shaped in (((3, 5, 0), True), ((4, 2, 0), False)):
        folder = tmp_path / str(version[0])
        folder.mkdir()
        write_pack(folder / "Game.pck", {"res://menu.tscn": SCENE}, version=version)
        run_godot(folder, {"Hello World": "مرحبا"}, "arabic", config=config)
        assert messages(folder)["Hello World"] == ("ﺎﺒﺣﺮﻣ" if shaped else "مرحبا")
        run_godot(folder, {"Hello World": "مرحبا"}, "arabic", config=config, rtl_static_shaping=False)
        assert messages(folder)["Hello World"] == "مرحبا"


def test_data_fields_that_clearly_hold_sentences_are_found_alone(tmp_path, config):
    cards = [{"id": f"c{i}", "card_text": f"Deal {i} damage to the nearest enemy"} for i in range(8)]
    write_pack(tmp_path / "Game.pck", {"res://data/cards.json": json.dumps({"cards": cards}).encode()})
    result = run_godot(tmp_path, lambda text: "TR " + text, config=config)
    assert len(result.texts) == 8
    assert b"TR Deal 3 damage" in patch_file(tmp_path, "res://data/cards.json")
    assert any("card_text" in message for _level, message in result.log)


def test_unclear_data_fields_are_named_not_translated(tmp_path, config):
    from test_godot_preflight import AMBIGUOUS
    write_pack(tmp_path / "Game.pck", {"res://menu.tscn": SCENE, "res://data/l.json": json.dumps(AMBIGUOUS).encode()})
    result = run_godot(tmp_path, WORDS, config=config)
    assert result.texts == ["Hello World", "Start Game"]
    assert any("shout" in message for _level, message in result.log)
    assert len(run_godot(tmp_path, WORDS, config=config, json_text_keys="shout").texts) == 18


# ── Card, editor, removal ────────────────────────────────────────────────

def test_the_card_shows_the_game(game, config):
    (game / "Game.exe").write_bytes(b"MZ")
    info = describe_game(str(game), config)
    assert info["ok"] and info["name"] == "Game" and info["engine_version"] == "4.2.0"
    assert info["launcher"] == str(game / "Game.exe") and info["notices"] == []
    assert registry.is_available("godot") and GODOT.count_lines(game, config) == 2


def test_an_updated_game_is_noticed(game, config):
    run_godot(game, WORDS, config=config)
    assert describe_game(str(game), config)["notices"] == []
    write_pack(game / "Game.pck", {"res://menu.tscn": SCENE + b"\n"})
    assert [notice["key"] for notice in describe_game(str(game), config)["notices"]] == ["godot_game_updated"]


def test_the_editor_saves_into_the_game(game, config):
    run_godot(game, WORDS, config=config)
    source = GODOT.editor_source(game, config)
    rows = [{**row, "id": index} for index, row in enumerate(source.load("turkish"))]
    row = next(row for row in rows if row["original"] == "Start Game")
    saved = source.save("turkish", [{**row, "translated": "Başla"}])
    assert saved.saved_ids == [row["id"]] and not saved.conflicts and not saved.errors
    assert messages(game) == {"Hello World": "Merhaba Dünya", "Start Game": "Başla"}
    assert source.save("turkish", [{**row, "translated": "Yeniden"}]).conflicts == []


def test_revert_removes_only_our_files(game, config):
    (game / "override.cfg").write_text("[display]\nwindow/size/width=1280\n", encoding="utf-8")
    (game / "patch.pck").write_bytes(b"dlc of the game")
    before = names(game)
    run_godot(game, WORDS, config=config)
    done = GODOT.revert(game, config, "turkish")
    assert names(game) == before
    cfg = (game / "override.cfg").read_text(encoding="utf-8")
    assert "window/size/width=1280" in cfg and "GodotLocalizer" not in cfg
    assert "GodotLocalizer" in (Path(done.backup) / "override.cfg").read_text(encoding="utf-8")
    with pytest.raises(RunFailed, match="no translation"):
        GODOT.revert(game, config)


def test_revert_of_another_language_changes_nothing(game, config):
    run_godot(game, WORDS, config=config)
    before = names(game)
    with pytest.raises(RunFailed):
        GODOT.revert(game, config, "german")
    assert names(game) == before


def test_a_patch_by_the_old_app_can_be_removed(game, config):
    run_godot(game, WORDS, config=config)
    Path(run_record_file(config, str(game), "turkish", "godot")).unlink()   # the old app kept no record
    assert GODOT.translated_languages(game, None) == ["turkish"]
    assert describe_game(str(game), config)["tl_languages"] == ["turkish"]  # the game card and `inspect`
    GODOT.revert(game, config, "turkish")
    assert names(game) == {"Game.pck"}


def test_removal_that_fails_leaves_the_translation_whole(game, config, monkeypatch):
    run_godot(game, WORDS, config=config)
    before = {name: (game / name).read_bytes() for name in names(game)}
    from src.games import removal
    real, calls = removal.shutil.move, []

    def sometimes(source, target):
        calls.append(source)
        if len(calls) == 2:
            raise PermissionError("in use")
        return real(source, target)

    monkeypatch.setattr(removal.shutil, "move", sometimes)
    with pytest.raises(RunFailed):
        GODOT.revert(game, config)
    assert {name: (game / name).read_bytes() for name in names(game)} == before


def test_the_record_notices_foreign_changes(game, config):
    run_godot(game, WORDS, config=config)
    record = RunRecord(Path(run_record_file(config, str(game), "turkish", "godot")))
    assert len(record.read()) == 2 and record.changed_outputs() == []
    (game / "godotlocalizer_patch.pck").write_bytes(b"x")
    assert record.changed_outputs() == [str(game / "godotlocalizer_patch.pck")]


# ── Tools ────────────────────────────────────────────────────────────────

def tool(action, game, config, picked=""):
    return GODOT.run_tool(action, ToolContext(game, config, "turkish", str(picked)))


def test_every_tool_action_is_known(game, config, tmp_path):
    actions = [action for spec in GODOT.tools() for action in spec.actions]
    assert {action.id for action in actions} == {
        "godot_fix_start", "godot_unpack", "godot_font_check", "godot_export", "godot_install", "godot_gdre"}
    assert next(action for action in actions if action.id == "godot_gdre").confirm[0]


def test_unpack_writes_outside_the_game(game, config, tmp_path):
    result = tool("godot_unpack", game, config, tmp_path)
    target = tmp_path / "Game_files"
    assert result.level == "success" and (target / "menu.tscn").read_bytes() == SCENE
    assert names(game) == {"Game.pck"}


def test_share_a_patch_and_install_it_elsewhere(game, config, tmp_path):
    with pytest.raises(RunFailed):
        tool("godot_export", game, config, tmp_path)     # nothing translated yet
    run_godot(game, WORDS, config=config)
    tool("godot_export", game, config, tmp_path)
    archive = tmp_path / "Game_tr_patch.zip"
    assert "install.bat" in zipfile.ZipFile(archive).namelist()

    other = tmp_path / "Other copy"
    other.mkdir()
    (other / "Game.pck").write_bytes((game / "Game.pck").read_bytes())
    assert tool("godot_install", other, config, archive).level == "success"
    assert messages(other) == WORDS
    with pytest.raises(RunFailed):
        tool("godot_install", other, config, game / "Game.pck")    # not a patch package


def test_font_check(game, config, tmp_path):
    from test_godot_pipeline_phases import make_font
    font = tmp_path / "f.ttf"
    make_font(font, "abc")
    assert tool("godot_font_check", game, config, font).level == "warning"


def test_unpack_stays_inside_the_chosen_folder(tmp_path, config):
    folder = tmp_path / "g"
    folder.mkdir()
    write_pack(folder / "Game.pck", {"res://ok.txt": b"ok", "res://../../outside.txt": b"no"})
    result = tool("godot_unpack", folder, config, tmp_path / "out")
    assert result.level == "warning" and (tmp_path / "out" / "Game_files" / "ok.txt").is_file()
    assert not list(tmp_path.rglob("outside.txt"))


@pytest.mark.parametrize("content", ["null", "[]", "[" * 100000 + "]" * 100000, '{"properties": '],
                         ids=["null", "list", "deep", "cut"])
def test_a_damaged_data_file_is_skipped_and_named(tmp_path, config, content):
    folder = tmp_path / "Packs"
    make_pack_game(folder)
    write_pack(folder / "Game.pck", {"res://menu.tscn": SCENE})
    (folder / "external" / "data" / "cards" / "card_bad.json").write_text(content, encoding="utf-8")
    result = run_godot(folder, {}, config=config)
    assert result.success, result.message
    assert any(level == "warning" and "card_bad.json" in message for level, message in result.log), result.log


@pytest.mark.parametrize("content", ["", "null", "[]"])
def test_a_damaged_pack_description_stops_before_translating_and_is_named(tmp_path, config, content):
    folder = tmp_path / "Packs"
    make_pack_game(folder)
    write_pack(folder / "Game.pck", {"res://menu.tscn": SCENE})
    (folder / "external" / "mods" / "lang_de" / "mod_info.json").write_text(content, encoding="utf-8")
    result = run_godot(folder, {}, config=config)
    assert not result.success and "mod_info.json" in result.message and not result.lines, result.message


def test_a_cut_off_package_says_it_cannot_be_read(game, config):
    pack = game / "Game.pck"
    pack.write_bytes(pack.read_bytes()[: pack.stat().st_size // 2])
    result = run_godot(game, {}, config=config)
    assert not result.success and "could not be read" in result.message, result.message
