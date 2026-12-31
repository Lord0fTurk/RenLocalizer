"""A sentence broken over several rows of a message box is translated as one sentence."""
from __future__ import annotations

import json

import pytest

import rubymarshal.reader

from rpg_run import _command, _json, make_config, mv_like, ruby, run_rpg
from src.games.base import Line, TranslationOutcome
from src.games.rpgmaker.constants import SAFE_INTERNAL_MERGE
from src.games.rpgmaker.messages import cells, fit, is_forced, messages_of
from src.games.rpgmaker.module import RPGMAKER
from src.pipeline.runner import GameRunner

WALLS = ["The walls on every side of the hall glowed pale,", "with dark stains scattered about."]
WHOLE = " ".join(WALLS)
TURKISH = "Salonun dört yanındaki duvarlar solgun solgun parlıyordu, üzerlerine koyu lekeler saçılmıştı."


def _message(*rows, name=""):
    return [{"code": 101, "indent": 0, "parameters": ["", 0, 0, 2, name]},
            *({"code": 401, "indent": 0, "parameters": [row]} for row in rows)]


def _mv(folder, *messages):
    game = mv_like(folder, "mv")
    commands = [command for rows in messages for command in _message(*rows)]
    _json(game / "www" / "data" / "CommonEvents.json", [None, {"id": 1, "name": "", "list": commands}])
    return game


def _shown(game):
    file = game / "www" / "rpgmlocalizer_patch" / "overlay" / "data" / "CommonEvents.json"
    commands = json.loads(file.read_text(encoding="utf-8"))[1]["list"]
    return [command["parameters"][0] for command in commands if command["code"] == 401]


def test_mv_sends_the_sentence_whole_and_fills_the_same_rows(tmp_path):
    game = _mv(tmp_path / "Game", WALLS, ["Mayor", " (Who is there?)"])
    result = run_rpg(game, {WHOLE: TURKISH, "Mayor": "Başkan"}, make_config(tmp_path / "data"))
    assert WHOLE in result.texts and "Mayor" in result.texts and " (Who is there?)" in result.texts
    rows = _shown(game)
    assert len(rows) == 4 and rows[2:] == ["Başkan", " (Who is there?)"]
    assert " ".join(rows[:2]) == TURKISH and all(cells(row) <= 50 for row in rows)
    assert result.stats["translated"] == 2 and result.stats["total"] == len(result.lines)


def test_a_longer_translation_gets_more_rows_and_a_shorter_one_leaves_nothing_behind(tmp_path):
    long = TURKISH + " " + TURKISH
    game = _mv(tmp_path / "Game", WALLS, [WALLS[0], "with dark stains on them."])
    run_rpg(game, {WHOLE: long, WALLS[0] + " with dark stains on them.": "Lekeli"}, make_config(tmp_path / "data"))
    rows = _shown(game)
    assert rows[1].count("\n") >= 1 and " ".join(" ".join(rows[:2]).split()) == long
    assert all(cells(part) <= 50 for row in rows for part in row.split("\n"))
    assert rows[2:] == ["Lekeli", " "]


@pytest.mark.parametrize("suffix", [".rvdata2", ".rxdata", ".rvdata"])
def test_old_engines_do_the_same(tmp_path, suffix):
    game = ruby(tmp_path / "Game", suffix)
    file = game / "Data" / f"Map001{suffix}"
    with file.open("rb") as handle:
        data = rubymarshal.reader.load(handle)

    def commands(tree):
        event = next(iter(tree.attributes["@events"].values()))
        return event.attributes["@pages"][0].attributes["@list"]

    rows = [_command(101, WALLS[0]), _command(401, WALLS[1])] if suffix == ".rxdata" else \
        [_command(101, "", 0, 0, 2), _command(401, WALLS[0]), _command(401, WALLS[1])]
    commands(data)[:] = [*rows, _command(0)]
    with file.open("wb") as handle:
        rubymarshal.writer.write(handle, data)
    result = run_rpg(game, {WHOLE: TURKISH}, make_config(tmp_path / "data"))
    assert WHOLE in result.texts
    with file.open("rb") as handle:
        texts = [str(command.attributes["@parameters"][0]) for command in commands(rubymarshal.reader.load(handle))
                 if command.attributes["@code"] in (101, 401) and command.attributes["@parameters"][0]]
    assert len(texts) == 2 and " ".join(texts) == TURKISH


def test_wolf_rows_inside_one_text_keep_the_name_above():
    text = "Guard:\n" + "\n".join(WALLS)
    [message] = messages_of([("a.mps", "k", text, "dialogue")], lambda kind: 50)
    assert message.text == f"Guard:\n{WHOLE}"
    laid = message.lay_out(f"Muhafız:\n{TURKISH}")["k"]
    assert laid.startswith("Muhafız:\n") and " ".join(laid.split("\n")[1:]) == TURKISH
    assert message.lay_out("bir satır")["k"] == "bir satır"        # the service lost a row: written as it came


@pytest.mark.parametrize("row, following, forced", [
    (WALLS[0], WALLS[1], True),
    ("When you have time, talk to the mayor at the", "reception", True),
    ("Mira", " (Who is there?)", False),
    ("Mira:", "hello there", False),
    ("Bread", "Milk", False),
    ("It is late.", "Let us go home.", False),
    ("今日はとても良い天気なので、みんなで海へ行こうと", "思っています。", True),
    ("ミラ", "「だれかいるの？」", False),
    ("もう遅いですね。そろそろ帰りましょうか。", "明日も早いです。", False),
])
def test_only_breaks_that_fit_the_box_are_joined(row, following, forced):
    assert is_forced(row, following, 50) is forced


def test_japanese_rows_are_joined_without_a_space_and_chinese_fits_the_box():
    rows = ["今日はとても良い天気なので、みんなで海へ行こうと", "思っています。"]
    entries = [("M.json", f"1.list.{at}.parameters.0", row, "message_dialogue") for at, row in enumerate(rows)]
    [message] = messages_of(entries, lambda kind: 50)
    assert message.text == "".join(rows)
    laid = fit("墙" * 60, WALLS, 50)
    assert len(laid) == 2 and all(cells(part) <= 50 for row in laid for part in row.split("\n"))


def test_paragraphs_under_one_key_stay_apart():
    text = SAFE_INTERNAL_MERGE.join(["Mira", *WALLS])
    [message] = messages_of([("M.rvdata2", "l.1_bundled_3", text, "message_dialogue")], lambda kind: 50)
    assert message.text == SAFE_INTERNAL_MERGE.join(["Mira", WHOLE])
    laid = message.lay_out(SAFE_INTERNAL_MERGE.join(["Mira", TURKISH]))["l.1_bundled_3"].split(SAFE_INTERNAL_MERGE)
    assert len(laid) == 3 and " ".join(laid[1:]) == TURKISH


def test_the_record_of_an_older_run_is_saved_row_by_row(tmp_path):
    """The editor must not write the translation of one row over the whole message."""
    game = _mv(tmp_path / "Game", WALLS)
    config = make_config(tmp_path / "data")
    runner = GameRunner(config, None)
    runner.configure(RPGMAKER, game, target_language="turkish", options=RPGMAKER.run_options(config))
    ids = [f"www/data/CommonEvents.json::1.list.{at}.parameters.0" for at in (1, 2)]
    extraction = runner.session.reload([Line(id=key, text=row) for key, row in zip(ids, WALLS)])
    assert {line.id: line.text for line in extraction.lines if line.id in ids} == dict(zip(ids, WALLS))
    runner.session.write(extraction, TranslationOutcome(translations={ids[0]: "Duvarlar", ids[1]: "lekeli"}))
    assert _shown(game) == ["Duvarlar", "lekeli"]
