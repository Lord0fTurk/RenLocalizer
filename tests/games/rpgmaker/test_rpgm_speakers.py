"""The name box of an MZ message reaches the engine as the line's speaker."""
import json

from rpg_run import make_config, mv_like, run_rpg


def _command(code, *parameters):
    return {"code": code, "indent": 0, "parameters": list(parameters)}


def test_message_lines_carry_the_name_box(tmp_path):
    game = mv_like(tmp_path / "My Game", "mz")
    path = game / "data" / "Map001.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["events"][1]["pages"][0]["list"] = [
        _command(101, "", 0, 0, 2, r"\C[2]Old Man\C[0]"), _command(401, "Where are we going?"),
        _command(401, "I cannot walk much further."),
        _command(101, "", 0, 0, 2, ""), _command(401, "The wind is cold tonight."),
        _command(101, "", 0, 0, 2, r"\N[1]"), _command(401, "I will carry you."),
        _command(0),
    ]
    path.write_text(json.dumps(data), encoding="utf-8")
    result = run_rpg(game, {}, make_config(tmp_path / "data"))
    speakers = {line.text: line.speaker for line in result.lines}
    assert speakers["Where are we going?"] == speakers["I cannot walk much further."] == "Old Man"
    assert speakers["The wind is cold tonight."] == "" and speakers["I will carry you."] == ""
    assert not any(line.protect_speaker for line in result.lines if line.speaker)


def test_message_lines_carry_the_name_tag(tmp_path):
    """MV plugins write the name into the line itself: \\n<Mayor>Good work."""
    game = mv_like(tmp_path / "My Game", "mv")
    (game / "www" / "data" / "Actors.json").write_text(
        json.dumps([None, {"id": 1, "name": "Harold", "nickname": "", "profile": ""}]), encoding="utf-8")
    path = game / "www" / "data" / "Map001.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["events"][1]["pages"][0]["list"] = [
        _command(101, "", 0, 0, 2), _command(401, r"\n<\c[29]Mayor>Good work, my friend."),
        _command(401, "Here is your reward for today."),
        _command(101, "", 0, 0, 2), _command(401, "The square is empty now."),
        _command(101, "", 0, 0, 2), _command(401, r"\N<\N[1]>You are far too kind."),
        _command(101, "", 0, 0, 2), _command(401, r"\n<\V[5]>Somebody is at the door."),
        _command(0),
    ]
    path.write_text(json.dumps(data), encoding="utf-8")
    result = run_rpg(game, {}, make_config(tmp_path / "data"))
    speakers = {line.text.split(">")[-1]: line.speaker for line in result.lines}
    assert speakers["Good work, my friend."] == speakers["Here is your reward for today."] == "Mayor"
    assert speakers["You are far too kind."] == "Harold"
    assert speakers["The square is empty now."] == "" and speakers["Somebody is at the door."] == ""
