"""A text the game itself compares keeps both its sides alike, or a door never opens again."""
import json

import pytest
import rubymarshal.reader
import rubymarshal.writer
from rubymarshal.classes import RubyObject

from rpg_run import _command, _json, mv_like, ruby, run_rpg

from src.games.rpgmaker.compared import compared_in, without_compared
from src.games.rpgmaker.parsers import wolf_binary as wolf


def shout(text):
    return "ZZ " + text


def _p(code, *parameters):
    return {"code": code, "indent": 0, "parameters": list(parameters)}


def _mv(tmp_path, commands, plugin=""):
    game = mv_like(tmp_path / "Game", "mv")
    web = game / "www"
    _json(web / "data" / "Actors.json", [None, {"id": 1, "name": "Harold", "nickname": "", "profile": "", "note": ""}])
    _json(web / "data" / "Items.json", [None, {"id": 1, "name": "Potion", "description": "Heals a bit.", "note": ""},
                                        {"id": 2, "name": "Rope", "description": "Long.", "note": ""}])
    _json(web / "data" / "CommonEvents.json", [None, {"id": 1, "name": "ev", "list": [*commands, _p(0)]}])
    (web / "js" / "plugins" / "Quest.js").write_text(plugin, encoding="utf-8")
    result = run_rpg(game, shout)
    assert result.success, result.message

    def data(name):
        written = web / "rpgmlocalizer_patch" / "overlay" / "data" / name
        return json.loads((written if written.exists() else web / "data" / name).read_text(encoding="utf-8"))
    return data, result


def test_the_condition_on_a_name_follows_the_name(tmp_path):
    data, result = _mv(tmp_path, [_p(111, 4, 1, 1, "Harold"), _p(320, 1, "Harold"), _p(111, 4, 1, 1, "Nobody"),
                                  _p(111, 4, 1, 0)])
    commands = data("CommonEvents.json")[1]["list"]
    assert data("Actors.json")[1]["name"] == "ZZ Harold"
    assert commands[0]["parameters"] == [4, 1, 1, "ZZ Harold"]
    assert commands[1]["parameters"] == [1, "ZZ Harold"]
    assert commands[2]["parameters"] == [4, 1, 1, "Nobody"]
    assert "Nobody" not in result.texts


def test_a_name_a_plugin_asks_for_stays_everywhere(tmp_path):
    data, result = _mv(tmp_path, [_p(111, 4, 1, 1, "Harold"), _p(320, 1, "Harold"), _p(101, "", 0, 0, 2),
                                  _p(401, "Potion"), _p(355, 'var i = $dataItems.find(i => i.name === "Potion");')],
                       'if ($gameActors.actor(1).name() === "Harold") { x(); }')
    commands = data("CommonEvents.json")[1]["list"]
    assert data("Actors.json")[1]["name"] == "Harold"
    assert commands[0]["parameters"][3] == commands[1]["parameters"][1] == "Harold"
    items = data("Items.json")
    assert [items[1]["name"], items[2]["name"]] == ["Potion", "ZZ Rope"]
    assert items[1]["description"] == "ZZ Heals a bit."
    assert commands[3]["parameters"] == ["ZZ Potion"]                 # a line people read is no comparison
    assert any("Harold" in message and "Potion" in message for _level, message in result.log)


def test_an_example_in_the_help_of_a_plugin_holds_nothing_back(tmp_path):
    data, _result = _mv(tmp_path, [], """/*:
 * @help
 *   $gameActors.actor(1).name() === "Harold"
 */
// $gameActors.actor(1).name() === "Harold"
var x = 1; /* short */ if ($dataItems[1].name === "Potion") { x(); }""")
    assert data("Actors.json")[1]["name"] == "ZZ Harold"
    assert data("Items.json")[1]["name"] == "Potion"


def test_a_value_a_script_compares_is_not_translated_where_it_is_set(tmp_path):
    data, _result = _mv(tmp_path, [_p(355, '$gameVariables.setValue(7, "Open the gate");'),
                                   _p(355, '$gameVariables.setValue(8, "Close the gate");'),
                                   _p(111, 12, '$gameVariables.value(7) == "Open the gate"')])
    commands = data("CommonEvents.json")[1]["list"]
    assert '"Open the gate"' in commands[0]["parameters"][0]
    assert "ZZ Close the gate" in commands[1]["parameters"][0]


@pytest.mark.parametrize("suffix", [".rxdata", ".rvdata", ".rvdata2"])
def test_older_games_keep_a_name_and_its_condition_alike(tmp_path, suffix):
    game = ruby(tmp_path / "Game", suffix)
    event = RubyObject("RPG::CommonEvent", {"@id": 1, "@name": "c", "@list": [
        _command(111, 4, 1, 1, "Harold"), _command(111, 12, '$game_party.members[0].name == "Brian"'), _command(0)]})
    actors = [RubyObject("RPG::Actor", {"@id": at, "@name": name}) for at, name in ((1, "Harold"), (2, "Brian"))]
    for name, value in (("CommonEvents", [None, event]), ("Actors", [None, *actors])):
        with (game / "Data" / f"{name}{suffix}").open("wb") as handle:
            rubymarshal.writer.write(handle, value)
    assert run_rpg(game, shout).success

    def load(name):
        with (game / "Data" / f"{name}{suffix}").open("rb") as handle:
            return rubymarshal.reader.load(handle)
    assert [str(actor.attributes["@name"]) for actor in load("Actors")[1:]] == ["ZZ Harold", "Brian"]
    assert str(load("CommonEvents")[1].attributes["@list"][0].attributes["@parameters"][3]) == "ZZ Harold"


def test_a_wolf_string_and_its_condition_stay_alike(tmp_path):
    def command(cid, *texts):
        return wolf.Command(cid, [1, 2, 3, 0], 0, list(texts))
    page = wolf.Page(0, "", 0, 0, 0, 0, bytes(wolf._CONDITIONS_SIZE), bytes(wolf._MOVEMENT_SIZE), 0, 0, [], [
        command(wolf.CID_STRING_OP, "The gate is open"), command(wolf.CID_STRING_OP, "A quiet morning"),
        command(wolf.CID_STRING_CONDITION, "The gate is open"), command(wolf.CID_MESSAGE, "The gate is open")], 0, 0, 0)
    basic = tmp_path / "Game" / "Data" / "BasicData"
    maps = basic.parent / "MapData"
    basic.mkdir(parents=True)
    maps.mkdir()
    (basic / "Game.dat").write_bytes(b"x")
    (basic.parent.parent / "Game.exe").write_bytes(b"x")
    wolf.WolfMap("", 0, 1, 1, [wolf.Event(0, "EV", 0, 0, [page])], bytes(4 * wolf._MAP_DEFAULT_LAYER_COUNT)).write(maps / "Map001.mps")
    result = run_rpg(tmp_path / "Game", shout)
    assert result.success, result.message
    commands = wolf.WolfMap.read(maps / "Map001.mps").events[0].pages[0].commands
    assert [one.string_args[0] for one in commands] == [
        "The gate is open", "ZZ A quiet morning", "The gate is open", "ZZ The gate is open"]


def test_what_counts_as_a_comparison():
    source = '''if (a.name === "Red Fox") {} if ('Blue Door' != x) {} switch (y) { case "Old Key": }
        var z = "Not compared"; w = {"Key": 1}; plugin.name === "Tool Box";'''
    values, names = compared_in(source)
    assert values == {"Red Fox", "Blue Door", "Old Key", "Tool Box"}
    assert names == {"Red Fox", "Tool Box"}
    assert compared_in('plugin.name === "Tool Box"', plugin=True)[1] == set()
    assert without_compared([], [], "missing") == ([], [], [])
