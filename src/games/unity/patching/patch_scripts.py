# -*- coding: utf-8 -*-
"""Install/uninstall scripts and README shipped inside an exported patch.

The patch folder mirrors the game folder (``BepInEx/...``, ``<Game>_Data/...``,
proxy DLLs), so it doubles as its own manifest: the installer walks every file
in it, keeps a file it would overwrite as ``<name>.ul_orig`` (or leaves an empty
``<name>.ul_new`` marker when the file is new) and copies the patch file over;
the uninstaller walks the same list and restores each backup or deletes each
marked file. The markers make a second install harmless (the patch's own files
are never mistaken for originals), and a player who already uses BepInEx for
other mods gets their own ``winhttp.dll`` and BepInEx core back on uninstall.

The Windows work is done by one PowerShell script that the ``.bat`` files start
(``patch_scripts_windows``); Linux and Steam Deck get shell scripts (``patch_scripts_posix``).
"""

from __future__ import annotations

from pathlib import Path

from src.games.unity.hook_layout import safe_lang_segment
from src.games.unity.patching.patch_scripts_posix import INSTALL_SH, UNINSTALL_SH
from src.games.unity.patching.patch_scripts_windows import BAT_LAUNCHER, PATCH_PS1, PS1_BODY
from src.games.unity.file_ops import safe_write
from src.version import VERSION

_LANG_TOKEN = "__LANG__"

# Files of the patch itself that are never copied into the game.
PATCH_TOOL_FILES: tuple[str, ...] = (
    "Install_Patch.bat", "Uninstall_Patch.bat", "Yama_Kur.bat", "Yama_Kaldir.bat",
    "Install_Patch.sh", "Uninstall_Patch.sh", "Yama_Kur.sh", "Yama_Kaldir.sh",
    PATCH_PS1, "README.txt", "BENI_OKU.txt",
)

_README = """=======================================================
  __GAME__ - Offline Patch [__LANG__]
  Powered by RenLocalizer __VERSION__
=======================================================

[TR] KURULUM TALİMATLARI:
1. ZIP dosyasını oyunun ana klasörüne (oyunun .exe dosyasının yanına) çıkarın;
   içinden çıkan yama klasörü oyun klasörünün içinde durmalıdır.
2. Yama klasöründeki 'Yama_Kur.bat' dosyasına çift tıklayın.
3. Oyunu her zamanki gibi başlatın. Yama tamamen internetsiz (offline) çalışır.
4. Kaldırmak için aynı klasördeki 'Yama_Kaldir.bat' dosyasını çalıştırın; yamanın
   değiştirdiği dosyalar (başka modlarınıza ait olanlar dahil) eski hâline döner.
   Ardından yama klasörünü silebilirsiniz.

[TR] STEAM DECK / LINUX (PROTON) KULLANICILARI:
1. Yama klasörünü oyunun içine kopyalayın.
2. Terminal açıp 'bash Install_Patch.sh' (veya 'bash Yama_Kur.sh') çalıştırın.
3. Steam'de oyuna sağ tıklayıp Özellikler > Başlatma Seçenekleri kutusuna şunu yapıştırın:
   WINEDLLOVERRIDES="winhttp=n,b" %command%
4. Oyunu başlatın!

[EN] INSTALLATION INSTRUCTIONS:
1. Extract the ZIP into the game's main folder (next to the game .exe); the patch
   folder it contains must sit inside the game folder.
2. Double-click 'Install_Patch.bat' inside the patch folder.
3. Launch your game normally. The patch runs 100% offline.
4. To remove it, run 'Uninstall_Patch.bat' from the same folder; every file the
   patch replaced (including files of your other mods) is restored. You can then
   delete the patch folder.

[EN] STEAM DECK / LINUX (PROTON) USERS:
1. Copy the patch folder into the game folder.
2. Open terminal and run 'bash Install_Patch.sh'.
3. In Steam, right-click game > Properties > Launch Options and paste:
   WINEDLLOVERRIDES="winhttp=n,b" %command%
4. Launch the game!
"""


def _crlf(text: str) -> str:
    """Windows line endings for batch and README files."""
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def _launcher(action: str, target_lang: str) -> str:
    """A ``.bat`` file that starts the PowerShell script for one action."""
    lang = safe_lang_segment(target_lang).upper()
    return _crlf(BAT_LAUNCHER.replace(_LANG_TOKEN, lang).replace("__ACTION__", action))


def _powershell_script(target_lang: str) -> str:
    """The script that installs or removes the patch on Windows."""
    tools = ", ".join(f"'{name}'" for name in PATCH_TOOL_FILES)
    lang = safe_lang_segment(target_lang).upper()
    return _crlf(PS1_BODY.replace(_LANG_TOKEN, lang).replace("__TOOLS__", tools))


def _sh_script(body: str, target_lang: str) -> str:
    """Linux shell script with POSIX LF line endings."""
    lang = safe_lang_segment(target_lang).upper()
    return body.replace(_LANG_TOKEN, lang).replace("__TOOLS__", " ".join(PATCH_TOOL_FILES)).replace("\r\n", "\n")


def write_scripts(patch_dir: Path, target_lang: str) -> None:
    """Write the 1-click install and uninstall scripts for Windows and Linux."""
    install, uninstall = _launcher("Install", target_lang), _launcher("Uninstall", target_lang)
    install_sh, uninstall_sh = _sh_script(INSTALL_SH, target_lang), _sh_script(UNINSTALL_SH, target_lang)
    for name, content in (
        (PATCH_PS1, _powershell_script(target_lang)),
        ("Yama_Kur.bat", install), ("Install_Patch.bat", install),
        ("Yama_Kaldir.bat", uninstall), ("Uninstall_Patch.bat", uninstall),
        ("Yama_Kur.sh", install_sh), ("Install_Patch.sh", install_sh),
        ("Yama_Kaldir.sh", uninstall_sh), ("Uninstall_Patch.sh", uninstall_sh),
    ):
        safe_write(patch_dir / name, content, encoding="utf-8", make_backup=False)


def write_readme(patch_dir: Path, game_name: str, target_lang: str) -> None:
    """Write the bilingual README with installation instructions."""
    safe_lang = safe_lang_segment(target_lang).upper()
    content = _crlf(
        _README.replace("__GAME__", game_name).replace(_LANG_TOKEN, safe_lang).replace("__VERSION__", VERSION)
    )
    for name in ("BENI_OKU.txt", "README.txt"):
        safe_write(patch_dir / name, content, encoding="utf-8-sig", make_backup=False)
