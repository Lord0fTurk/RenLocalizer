# Installation

Download from the [Releases page](https://github.com/Lord0fTurk/RenLocalizer/releases/latest).

| System | File | Start |
| :--- | :--- | :--- |
| Windows x64 | `RenLocalizer-Windows-x64.zip` | Extract, then run `RenLocalizer.exe` |
| Linux x64 | `RenLocalizer-Linux-x64.AppImage` | `chmod +x`, then run it |
| Linux x64 portable | `RenLocalizer-Linux-x64.tar.gz` | Extract, then run `RenLocalizer.sh` |
| macOS (Apple Silicon, macOS 13+) | `RenLocalizer-macOS-arm64.dmg` | Drag to Applications |

## Windows

The program is not code-signed, so SmartScreen may warn you: **More info › Run anyway**. If the window stays empty or does not open, run `RenLocalizer_SafeGraphics.bat`.

## macOS

The app is not notarized. Either open it once and allow it in **System Settings › Privacy & Security › Open Anyway**, or run:

```bash
xattr -cr /Applications/RenLocalizer.app
```

## From source

Python 3.11 or newer.

```bash
git clone https://github.com/Lord0fTurk/RenLocalizer.git
cd RenLocalizer
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux, macOS: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

## Where your settings are kept

| System | Folder |
| :--- | :--- |
| Windows | `%APPDATA%\RenLocalizer` |
| macOS | `~/Library/Application Support/RenLocalizer` |
| Linux | `~/.local/share/RenLocalizer` |

For a portable copy, put an empty file named `.portable` next to the program; everything is then kept in that folder. On Windows and Linux, API keys are stored in the system's credential store, not in the settings file (a portable copy keeps them in its own folder).

## Updating

Windows ZIP and Linux portable install updates from inside the program. AppImage and DMG open the release page. Upgrading from 2.9.1 or older: install the new version by hand.

**Coming from GodotLocalizer, UnityLocalizer or RPGMLocalizer?** The program offers to take over their settings, keys and finished translations. You can also do it later in **Settings › General**. Their folders are only read.

Next: [[Quick-Start]]
