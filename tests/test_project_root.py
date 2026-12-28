"""The folder that holds game/, also when the game's own folder is called Game."""
from src.utils.path_manager import resolve_project_root


def test_a_game_folder_called_game_is_the_root(tmp_path):
    root = tmp_path / "Game"
    (root / "game").mkdir(parents=True)
    assert resolve_project_root(str(root)) == str(root)
    assert resolve_project_root(str(root / "game")) == str(root)
