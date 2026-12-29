# -*- coding: utf-8 -*-
"""A started game gets the player's environment, not the libraries of our Linux package."""
import src.backend.app_backend as app_backend
from src.utils.child_env import game_environment

APP = "/tmp/.mount_RenLoc"
BUNDLE = f"{APP}/usr/bin/RenLocalizer"
APPIMAGE = {
    "HOME": "/home/me", "APPDIR": APP, "LD_LIBRARY_PATH": f"{BUNDLE}/_internal:{BUNDLE}:/opt/lib",
    "LD_LIBRARY_PATH_ORIG": f"{BUNDLE}:/opt/lib", "QT_PLUGIN_PATH": f"{BUNDLE}/PyQt6/Qt6/plugins",
    "QML2_IMPORT_PATH": f"{BUNDLE}/PyQt6/Qt6/qml", "FONTCONFIG_PATH": f"{BUNDLE}/fonts",
    "QT_QUICK_BACKEND": "software", "LIBGL_ALWAYS_SOFTWARE": "1", "RENLOCALIZER_GL_RETRY": "1",
}


def _clean(env, platform="linux", frozen=True):
    return game_environment(env, platform=platform, frozen=frozen, executable=f"{BUNDLE}/RenLocalizer")


def test_the_appimage_leaves_nothing_behind():
    env = _clean(APPIMAGE)
    assert env["LD_LIBRARY_PATH"] == "/opt/lib" and env["HOME"] == "/home/me"
    assert not {"LD_LIBRARY_PATH_ORIG", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH", "FONTCONFIG_PATH",
                "LIBGL_ALWAYS_SOFTWARE", "QT_QUICK_BACKEND"} & env.keys()
    assert BUNDLE not in "".join(env.values())


def test_a_library_path_of_ours_alone_disappears():
    # The AppImage writes "<ours>:" when the player had none; an empty entry would mean the current folder.
    env = _clean({"LD_LIBRARY_PATH": f"{BUNDLE}/_internal", "LD_LIBRARY_PATH_ORIG": f"{BUNDLE}:"})
    assert "LD_LIBRARY_PATH" not in env


def test_the_players_own_settings_stay():
    own = {"LIBGL_ALWAYS_SOFTWARE": "1", "QT_PLUGIN_PATH": "/usr/lib/qt6/plugins", "FONTCONFIG_PATH": "/etc/fonts"}
    env = _clean(own)
    assert {name: env.get(name) for name in own} == own


def test_other_systems_and_the_source_are_left_alone():
    assert _clean(APPIMAGE, platform="win32") == APPIMAGE
    assert _clean(APPIMAGE, frozen=False) == APPIMAGE


def test_the_start_button_uses_it(tmp_path, monkeypatch):
    game = tmp_path / "game.x86_64"
    game.write_bytes(b"x")
    started = []
    monkeypatch.setattr(app_backend, "game_environment", lambda: {"CLEAN": "1"})
    monkeypatch.setattr(app_backend.subprocess, "Popen", lambda command, **options: started.append((command, options)))

    class Backend:
        _project_info = {"launcher": str(game)}
        logMessage = type("Signal", (), {"emit": staticmethod(lambda *args: None)})

        @staticmethod
        def _t(key, default):
            return default

    assert app_backend.AppBackend.launchGame(Backend()) is True
    assert started[0][0] == [str(game)] and started[0][1]["env"] == {"CLEAN": "1"}
