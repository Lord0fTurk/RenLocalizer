"""Note fields hold what plugins read. Only what a tag's own name calls text may be translated."""
import json

import pytest
import rpg_run

from rpg_run import make_config, mv_like, run_rpg
from src.games.base import TranslationOutcome
from src.games.rpgmaker.parsers.json_parser import JsonParser

# Taken from the shapes real games use: every one of these is read by a plugin.
COMMANDS = [
    "<fgName:!Clouds1>\n<fgLoopX:1>\n<fgName_b:!Clouds2>",
    "<Tags: EnemyAttackSkill>",
    "<Tags: NoTreeReq, AccessoryEdict>",
    "<target action>\naction animation: target, mirror\naction effect\nrem line: ENEMY_LINE\n</target action>",
    "<setup action>\naction common event\n</setup action>",
    "<AI Priority>\nAlways: Skill 1351\n</AI Priority>",
    "<Set Sts Data>\nskill: 2015,2016\ncost gold: 600\n</Set Sts Data>",
    "<AI Attack Skills: 1247,1248,1249>",
    "<Battlername Num: 1,2,3>",
    "<Special Selection Name: Table_Left_Side>",
    "<WPATK Plus: +1.75>",
    "<Passive Condition: Below Half Health Points>",
    "<Text Color: Bright Red Glow>",
    "<Message Sound: Battle Cry Long>",
    "<Custom Collapse Effect>\nfade out slowly now\n</Custom Collapse Effect>",
    "<Category: 伝説>",
    "skill 1023",
    "<REM MAP ID: 17>\nreminder for the team\n<fgSx:1>",
]

PLAYER_TEXT = [
    ("<Help Description: A sharp blade>", "A sharp blade"),
    ("<SGDescription:Restores a little health>", "Restores a little health"),
    ("<REM DESC EN>\nIncrease resist for 1 turn.\n</REM DESC EN>", "Increase resist for 1 turn."),
    ("<REM NAME EN>\nThe Royal Cloak\n</REM NAME EN>", "The Royal Cloak"),
    ("<REM MESSAGE1 EN>\n%1 attacks!\n</REM MESSAGE1 EN>", "%1 attacks!"),
    ("<Display Name: Old Iron Key>", "Old Iron Key"),
    ("<Medieval Lore>\nForged in ancient fire.\n</Medieval Lore>", "Forged in ancient fire."),
    ("<図鑑説明:森に住む小さな魔物。>", "森に住む小さな魔物。"),
    ("<Bestiary: It hides under the old bridge.>", "It hides under the old bridge."),
    ("A gift from the old king.", "A gift from the old king."),
]


def _game(tmp_path, note):
    data = tmp_path / "www" / "data"
    data.mkdir(parents=True)
    for name in ("img/parallaxes/!Clouds1.png", "img/parallaxes/!Clouds2.png", "img/pictures/Old Iron Key 2.png"):
        path = tmp_path / "www" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
    path = data / "Items.json"
    path.write_text(json.dumps([None, {"id": 1, "name": "", "description": "", "note": note}]), encoding="utf-8")
    return path


def _notes(path):
    parser = JsonParser(translate_notes=True)
    return parser, [(key, text) for key, text, _tag in parser.extract_text(str(path)) if "@NOTETAG_" in key]


@pytest.mark.parametrize("note", COMMANDS)
def test_what_a_plugin_reads_is_not_translated(tmp_path, note):
    assert _notes(_game(tmp_path, note))[1] == []


@pytest.mark.parametrize("note, text", PLAYER_TEXT)
def test_what_the_player_reads_still_is(tmp_path, note, text):
    path = _game(tmp_path, note)
    parser, found = _notes(path)
    assert [t for _k, t in found] == [text]
    assert parser.apply_translation(str(path), {found[0][0]: "ÇEVİRİ"})[1]["note"] == note.replace(text, "ÇEVİRİ")


def test_a_file_name_in_a_text_tag_stays(tmp_path):
    assert _notes(_game(tmp_path, "<Description Text: Old Iron Key 2>"))[1] == []


def test_an_older_run_cannot_put_a_translated_command_back(tmp_path):
    """The editor keeps earlier runs: their translated commands are refused, their real text still lands."""
    note = "<fgName:!Clouds1>\n<Tags: EnemyAttackSkill>\n<Help Description: A sharp blade>"
    path = _game(tmp_path, note)
    # Numbered as every version up to now has numbered them.
    old = {f"1.note.@NOTETAG_{i}": t for i, t in enumerate(("!Bulutlar1", "Saldırı", "Keskin bir kılıç"))}
    assert JsonParser(translate_notes=True).apply_translation(str(path), old)[1]["note"] == note.replace(
        "A sharp blade", "Keskin bir kılıç")


# ── A second run over the patch of an earlier one ───────────────────────

def _map(note, name=""):
    return {"displayName": name, "note": note, "events": []}


def _overlay(game, name):
    return game / "www" / "rpgmlocalizer_patch" / "overlay" / "data" / name


@pytest.fixture
def patched(tmp_path):
    """A game whose patch holds what an older version wrote: a translated command."""
    game = mv_like(tmp_path / "game", "mv")
    for name, shown in (("Map002.json", ""), ("Map003.json", "Harbour Town")):
        (game / "www" / "data" / name).write_text(json.dumps(_map("<Help Description: A sharp blade>", shown)), encoding="utf-8")
    config = make_config(tmp_path / "data")
    run_rpg(game, lambda text: "TR " + text, config, translate_notes=True)
    for name, shown in (("Map002.json", ""), ("Map003.json", "Harbour Town")):
        assert _overlay(game, name).is_file()
        (game / "www" / "data" / name).write_text(json.dumps(_map("<fgName:!Clouds1>", shown)), encoding="utf-8")
        _overlay(game, name).write_text(json.dumps(_map("<fgName:!Bulutlar1>", "TR")), encoding="utf-8")
    return game, config


def test_the_old_copy_of_a_file_without_texts_leaves_the_patch(patched):
    game, config = patched
    run_rpg(game, lambda text: "TR " + text, config, translate_notes=True)
    assert not _overlay(game, "Map002.json").exists()
    assert "Map002" not in (game / "www" / "rpgmlocalizer_patch" / "manifest.json").read_text(encoding="utf-8")
    assert "!Clouds1" in _overlay(game, "Map003.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("why", ["failed", "not_reached"])
def test_a_line_without_an_answer_keeps_the_old_copy(patched, monkeypatch, why):
    game, config = patched
    waiting = {why: {"www/data/Map003.json::displayName"}}
    monkeypatch.setattr(rpg_run, "TranslationOutcome", lambda **found: TranslationOutcome(**found, **waiting))
    run_rpg(game, lambda text: None if text == "Harbour Town" else "TR " + text, config, translate_notes=True)
    assert _overlay(game, "Map003.json").is_file()
