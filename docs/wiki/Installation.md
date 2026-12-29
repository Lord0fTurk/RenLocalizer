![Installation][title-installation]

Download the file for your system from the [Releases page](https://github.com/Lord0fTurk/RenLocalizer/releases/latest).

## ![][icon-monitor] Windows

1. Download `RenLocalizer-Windows-x64.zip`.
2. Extract the whole folder.
3. Run `RenLocalizer.exe`.

**Windows shows a warning?** The program is not code-signed. Choose **More info**, then **Run anyway**.

**The window stays empty or does not open?** Run `RenLocalizer_SafeGraphics.bat`.

## ![][icon-terminal] Linux

1. Download `RenLocalizer-Linux-x64.AppImage`.
2. Make it executable: `chmod +x RenLocalizer-Linux-x64.AppImage`
3. Run it.

Portable version: extract `RenLocalizer-Linux-x64.tar.gz` and run `RenLocalizer.sh`.

## ![][icon-laptop] macOS

Apple Silicon, macOS 13 or newer.

1. Download `RenLocalizer-macOS-arm64.dmg`.
2. Drag the app to Applications.
3. Open it once, then allow it in **System Settings › Privacy & Security › Open Anyway**.

The app is not notarized, so macOS asks. This command does the same as step 3:

```bash
xattr -cr /Applications/RenLocalizer.app
```

## ![][icon-refresh-cw] Updating

- **Windows ZIP and Linux portable:** the program installs updates by itself when you agree.
- **AppImage and DMG:** the program opens the download page.
- **From 2.9.1 or older:** install the new version by hand.

**Did you use GodotLocalizer, UnityLocalizer or RPGMLocalizer?** The program offers to take over their settings, keys and finished translations. You can also do it later in **Settings › General**. Their folders are only read.

## ![][icon-folder] Where your settings are kept

- **Windows:** `%APPDATA%\RenLocalizer`
- **Linux:** `~/.local/share/RenLocalizer`
- **macOS:** `~/Library/Application Support/RenLocalizer`

On Windows and Linux, API keys go to the system's credential store, not into the settings file.

**Portable copy:** put an empty file named `.portable` next to the program. Everything, API keys too, is then kept in that folder.

## ![][icon-code] From source

Python 3.11 or newer.

```bash
git clone https://github.com/Lord0fTurk/RenLocalizer.git
cd RenLocalizer
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux, macOS: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Next: [[translate your first game|Quick-Start]]

[title-installation]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/title-installation.svg
[icon-monitor]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-monitor.svg
[icon-terminal]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-terminal.svg
[icon-laptop]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-laptop.svg
[icon-refresh-cw]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-refresh-cw.svg
[icon-folder]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-folder.svg
[icon-code]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-code.svg
