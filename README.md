<p align="center">
  <img src="icon.png" width="112" alt="RenLocalizer logo">
</p>

<h1 align="center">RenLocalizer</h1>

<p align="center">
  <b>Play Ren'Py, Godot, Unity and RPG Maker games in your own language.</b><br>
  Drop in the game, pick a language, press Translate.<br>
  Free, open source, 135 languages, and the game keeps working.
</p>

<p align="center">
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Windows-x64.zip"><img alt="Download for Windows" src="https://img.shields.io/badge/Windows-Download-06B6D4?style=for-the-badge&logo=windows&logoColor=white"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Linux-x64.AppImage"><img alt="Download Linux AppImage" src="https://img.shields.io/badge/Linux-AppImage-06B6D4?style=for-the-badge&logo=linux&logoColor=white"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Linux-x64.tar.gz"><img alt="Download Linux portable tar.gz" src="https://img.shields.io/badge/Linux-Portable%20tar.gz-06B6D4?style=for-the-badge&logo=linux&logoColor=white"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-macOS-arm64.dmg"><img alt="Download for macOS (Apple Silicon)" src="https://img.shields.io/badge/macOS%20(Apple%20Silicon)-Download-06B6D4?style=for-the-badge&logo=apple&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/Lord0fTurk/RenLocalizer?style=flat-square&label=latest&color=111827"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/Lord0fTurk/RenLocalizer/total?style=flat-square&color=111827"></a>
  <img alt="Ren'Py, Godot, Unity, RPG Maker and WOLF RPG Editor" src="https://img.shields.io/badge/games-Ren'Py%20%C2%B7%20Godot%20%C2%B7%20Unity%20%C2%B7%20RPG%20Maker%20%C2%B7%20WOLF-111827?style=flat-square">
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#which-games-can-it-translate">Games</a> ·
  <a href="#which-translation-service-should-i-use">Services</a> ·
  <a href="#why-your-game-keeps-working">Why it's safe</a> ·
  <a href="#questions">Questions</a> ·
  <a href="https://github.com/Lord0fTurk/RenLocalizer/wiki">Wiki</a> ·
  <a href="CHANGELOG.md">What's new</a>
</p>

<p align="center">
  <img src=".github/assets/demo.gif" width="860" alt="A game is loaded into RenLocalizer, translated into Turkish, and reviewed in the editor">
</p>

---

## How it works

One small window that does one thing at a time. Download the package for your platform and run RenLocalizer. On Linux, launch the AppImage or extract the `.tar.gz` and run `RenLocalizer.sh`.

<table>
  <tr>
    <td width="36%">
      <h3>1. Drop in your game</h3>
      Drag the game's folder onto the window, or use <b>Choose folder</b> / <b>Choose game file</b>. The program finds out by itself how the game was made.
    </td>
    <td><img src=".github/assets/step-1-game.png" width="520" alt="The first page: which game do you want to translate, with the supported engines named"></td>
  </tr>
  <tr>
    <td>
      <h3>2. Pick a language</h3>
      Search 135 languages. Google Translate is the default and needs no account.
    </td>
    <td><img src=".github/assets/step-2-language.png" width="520" alt="A game is loaded and the searchable target language list is open"></td>
  </tr>
  <tr>
    <td>
      <h3>3. Translate and play</h3>
      Press <b>Translate</b>. When it is ready, press <b>Start the game</b>. If something looks wrong, the same page leads you to the tool that helps.
    </td>
    <td><img src=".github/assets/step-3-play.png" width="520" alt="The finished page: how many lines were translated, Start the game, and help for common problems"></td>
  </tr>
</table>

> [!TIP]
> Game got an update? Run it again. Lines that were already translated are reused, and only the new ones are sent.

### New in 3.0

- **Four engines, one app:** Ren'Py, Godot, Unity and RPG Maker / WOLF.
- **A simpler window.** Technical settings wait behind **Developer settings**, and the page tells you they are there.
- **Help where you need it:** squares instead of letters, an error message, the old language. Each leads to a fix.
- **Coming from GodotLocalizer, UnityLocalizer or RPGMLocalizer?** Their settings, keys and finished translations can be taken over. Their folders are only read.

---

## Which games can it translate?

<p align="center">
  <img src=".github/assets/engines.png" width="860" alt="The Translate page with an RPG Maker game loaded: the engine is named under the game">
</p>

| Game made with | How the translation gets into the game | To undo |
| :--- | :--- | :--- |
| **Ren'Py 7 and 8** | Ren'Py translation files in `game/tl/` | **Tools › Remove the translation** or `revert` |
| **Godot 3 and 4** | A small patch next to the game, or a full copy. Encrypted games need their key. | **Tools › Remove the translation** or `revert` |
| **Unity** (Mono and IL2CPP, Windows and Linux builds) | BepInEx and XUnity.AutoTranslator, downloaded into the game folder on the first translation | **Tools › Remove the translation** or `revert` |
| **RPG Maker MV / MZ** | A patch folder; the game's own text files are not changed | **Tools › Remove the translation** or `revert` |
| **RPG Maker XP / VX / VX Ace, WOLF RPG Editor** | The data files are changed; the originals are kept in the app's data folder | **Tools › Remove the translation** or `revert` |

The same text editor, glossary, translation memory and translation services work for all of them. Packed archives of RPG Maker XP–VX Ace (`.rgss*`) and WOLF (`.wolf`) have to be unpacked first; the app tells you when that is the case.

> [!NOTE]
> Support for Unity and RPG Maker / WOLF is new and has been tested with small sample games, not yet with many real ones. Keep a copy of your game and [report what goes wrong](https://github.com/Lord0fTurk/RenLocalizer/issues).

---

## Which translation service should I use?

| If you want… | Use | What you need |
| :--- | :--- | :--- |
| **Free and instant** | Google Translate or Bing | Nothing. Both work without an account or key. |
| **The best quality** | DeepSeek, Gemini or OpenAI | An API key from that service. DeepSeek costs very little; Gemini has a free tier. |
| **Offline and private** | Local LLM | A `.gguf` model file, or Ollama / LM Studio. Nothing leaves your computer. |

AI engines read lines as a scene, with who is speaking to whom, so tone, gender and relationships stay consistent.

<details>
<summary><b>All services compared</b></summary>
<br>

| Service | Needs | Cost | Notes |
| :--- | :--- | :--- | :--- |
| Google Translate | Nothing | Free | The default. Rotates between several endpoints to avoid limits. |
| Bing / Microsoft Edge | Nothing | Free | Separate from Google's limits; falls back to Google if it fails. |
| DeepL | API key | Free tier / paid | Strong for European languages. |
| NVIDIA Riva | Free `nvapi-` key | Free | A translation model; falls back to Google for languages it lacks. |
| DeepSeek | API key | Low | Strong quality for the price. |
| Google Gemini | API key | Free tier / paid | Large context window. |
| OpenRouter | API key | Varies | One key for hundreds of models (`vendor/model` names). Nothing else to set up. |
| OpenAI | API key | Paid | Also works with any other OpenAI-compatible service through a custom base URL. |
| Local LLM, built-in runner | A `.gguf` file | Free | RenLocalizer downloads and runs llama.cpp for you. No other install. |
| Local LLM, Ollama / LM Studio | The app running | Free | Uses the model you already have loaded. Includes a profile for translation models such as Hy-MT. |
| LibreTranslate | Your own server | Free | Self-hosted. |

</details>

---

## Why your game keeps working

Most translation tools treat game text like plain text, and the game breaks on the first damaged code. RenLocalizer protects the code of each engine separately. For Ren'Py:

<table>
  <tr>
    <td width="50%" valign="top">
      <b>Code stays code</b><br>
      Text tags like <code>{b}</code> and <code>{color=…}</code> and variables like <code>[player_name]</code> are locked before translation and checked afterwards. A line that comes back broken is retried; if it still fails, the original is kept instead of crashing the game.
    </td>
    <td width="50%" valign="top">
      <b>Real Ren'Py translation files</b><br>
      Writes the standard <code>game/tl/</code> files, with the same line IDs Ren'Py's own translation generator produces. No duplicate-string errors.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <b>Packed and compiled games</b><br>
      Reads compiled <code>.rpyc</code> scripts when there is no source, and unpacks <code>.rpa</code> archives, including some custom-protected ones.
    </td>
    <td valign="top">
      <b>Every script, every direction</b><br>
      Fonts that show empty boxes can be swapped for one that covers your language, and Arabic, Persian and Hebrew are shown right-to-left.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <b>Names stay names</b><br>
      Character names are left alone by default, and a glossary keeps your own terms the same in every line.
    </td>
    <td valign="top">
      <b>You have the last word</b><br>
      The <b>Texts</b> page lists every line with its original. Search, filter, fix, or translate a line again; your edits are kept by later runs.
    </td>
  </tr>
</table>

<p align="center">
  <img src=".github/assets/editor.png" width="860" alt="The Texts page: original and translated lines, with the selected line open for editing">
</p>

---

## Questions

### How do I update RenLocalizer?

| Package | Update method |
| :--- | :--- |
| Windows x64 ZIP | Install updates from inside RenLocalizer. |
| Linux x64 portable `.tar.gz` | Install updates from inside RenLocalizer when the extracted folder is writable. |
| Linux AppImage and macOS DMG | RenLocalizer opens the release page so you can download and install the new package manually. |

Install the latest version manually when upgrading from 2.9.1 or older. For in-app updates, RenLocalizer verifies the download and restores the previous version if the new version fails to start.

<details>
<summary><b>The game still starts in English.</b></summary>
<br>

For Ren'Py, **Settings › Games › Start the game in the translated language** is on by default. If you turned it off, or the game forces its own language, open **Tools › Language Activation**. Games with their own language menu also list it in their preferences.
</details>

<details>
<summary><b>Some lines are still in English.</b></summary>
<br>

Names, sound effects and short exclamations are often the same in every language, so they are kept. The finished page shows how many lines were translated, kept, or held back to protect the game. Open **Texts** to translate any of them by hand. To translate speaker names in Ren'Py games too, turn on **Settings › Games › Translate Character & Speaker Names**.
</details>

<details>
<summary><b>A Godot game does not start after translating.</b></summary>
<br>

Some games check their texts at start and close when a translation is longer than they allow. Start the game once, then use **Tools › The game does not start**. It reads the game's error log and puts the original back exactly there.
</details>

<details>
<summary><b>Does it change my game files or saves?</b></summary>
<br>

Your saves are not touched. How each engine's translation is written and undone is listed under [Which games can it translate?](#which-games-can-it-translate). For Ren'Py, the translation goes to `game/tl/<language>/` plus a few small files starting with `zzz_` in `game/`. If the scripts are packed in `.rpa` archives, they are unpacked and the archives are removed to save disk space (you can turn that off in **Settings › Games**).

> [!IMPORTANT]
> Keep a copy of the game folder before your first translation.
</details>

<details>
<summary><b>Windows warns me, or my antivirus flags the app.</b></summary>
<br>

The app is not code-signed, so Windows SmartScreen may show a warning: click **More info › Run anyway**. Some antivirus programs flag apps packaged with PyInstaller by mistake. All release builds are compiled publicly via **GitHub Actions** directly from this repository — if you want to be sure, you can inspect the open-source code yourself (or review it with any AI tool) and [run it from source](#for-power-users) instead.
</details>

<details>
<summary><b>macOS says the app is damaged or can't be opened.</b></summary>
<br>

The macOS download needs an **Apple Silicon Mac (M1 or later) running macOS 13 or newer**. On an Intel Mac, [run it from source](#for-power-users). To check your chip, open the Apple menu › About This Mac.

macOS blocks apps that are not notarized. Move RenLocalizer to Applications, then do one of these:

- **macOS 15 Sequoia:** open the app once, then go to **System Settings › Privacy & Security**, scroll down and click **Open Anyway**. Control-click › Open no longer works on Sequoia.
- **Any version:** run this once in Terminal, then open the app normally:

```bash
xattr -cr /Applications/RenLocalizer.app
```

If it still does not open, [report it](https://github.com/Lord0fTurk/RenLocalizer/issues) with your macOS version, your chip and the exact message.
</details>

<details>
<summary><b>Which games work?</b></summary>
<br>

See the [table of engines](#which-games-can-it-translate). Ren'Py games work on Windows, Linux and macOS, including macOS `.app` games, games that ship only compiled `.rpyc` files, and games packed in `.rpa` archives.
</details>

More help is in the [Wiki](https://github.com/Lord0fTurk/RenLocalizer/wiki). Found a bug? [Open an issue](https://github.com/Lord0fTurk/RenLocalizer/issues).

---

## For power users

<details>
<summary><b>Command line</b></summary>
<br>

The release includes `RenLocalizerCLI` next to the app. From source, use `python run_cli.py`. It reads the same settings as the app; flags override them.

```bash
# Translate to Turkish with Google (the defaults)
python run_cli.py translate "C:\Games\MyVisualNovel\game.exe"

# Translate to Russian with DeepSeek
python run_cli.py translate "C:\Games\MyVisualNovel\game.exe" -e deepseek -t ru --api-key YOUR_KEY

# Translate to German with a local model, scanning deeper for hidden strings
python run_cli.py translate "C:\Games\MyVisualNovel\game.exe" -e local_llm -t de --deep-scan

# See which engine a game uses, and remove a translation
python run_cli.py inspect "C:\Games\SomeGame"
python run_cli.py revert "C:\Games\SomeGame"

# Choose an engine option for this run (inspect lists the names)
python run_cli.py translate "C:\Games\SomeGame" --option bilingual_mode=true

# Make a Ren'Py game start in an already translated language
python run_cli.py activate-language "C:\Games\MyVisualNovel" --lang turkish

# Step-by-step menu
python run_cli.py --interactive
```

Run `python run_cli.py translate --help` for every option.
</details>

<details>
<summary><b>Run from source</b></summary>
<br>

Requires Python 3.11 or newer.

```bash
git clone https://github.com/Lord0fTurk/RenLocalizer.git
cd RenLocalizer
python -m venv .venv
```

Activate the environment: `.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on Linux and macOS. Then:

```bash
pip install -r requirements.txt
python run.py
```
</details>

<details>
<summary><b>How the protection works</b></summary>
<br>

- **Placeholders:** before a line is sent, Ren'Py syntax is swapped for placeholders the engine leaves alone: Unicode bracket tokens for Google and Bing, `<ph id="N">` tags for AI engines.
- **Restoration:** placeholders are put back in several passes, from exact matches to repairs of tokens an engine changed or moved. Text tags that come back in the wrong order are swapped back when that is safe.
- **Integrity check:** a line with missing placeholders, leaked tokens, mismatched `%` specifiers or tags Ren'Py would refuse is retried, then kept in the original.
- **Batch formats for AI:** scene (with speakers), JSON, XML, or one line per request for small and translation-only models.
- **Output modes:** Hybrid (default: native `translate` blocks for dialogue, plus a small `strings.json` hook for Python and interface text), Native only, or `strings.json` only. The choice is a developer setting.
</details>

---

## Support the project

RenLocalizer is free and built in spare time. If it saved you an evening, you can help:

- Star the repository, so others can find it.
- [Support the developer on Patreon](https://www.patreon.com/cw/LordOfTurk).
- Report bugs and ideas in [Issues](https://github.com/Lord0fTurk/RenLocalizer/issues), or read [CONTRIBUTING.md](CONTRIBUTING.md) to send a change.

---

## License and credits

RenLocalizer is released under the [GNU General Public License v3.0](LICENSE).

It builds on these open-source projects:

| Project | License | Used for |
| :--- | :---: | :--- |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT | Built-in GGUF runner. The official `llama-server` build is downloaded on request (verified by SHA256) and managed by RenLocalizer; it is **not** bundled with the release. |
| [PyQt6 / Qt](https://www.qt.io) | GPL-3.0 / LGPL-3.0 | Desktop interface (QML) |
| [Lucide](https://lucide.dev) | ISC | Interface icons. A subset of the Lucide icon font ships in `src/gui/qml/fonts/` with its license (`LUCIDE_LICENSE.txt`). |
| [rpycdec](https://pypi.org/project/rpycdec/) | MIT | Complementary `.rpyc` decompilation |
| [rich](https://github.com/Textualize/rich) | MIT | Command-line interface |
| [UnityPy](https://github.com/K0lb3/UnityPy) | MIT | Reading Unity asset files |
| [BepInEx](https://github.com/BepInEx/BepInEx) | LGPL-2.1 | Unity mod loader, downloaded into the game on request; **not** bundled |
| [XUnity.AutoTranslator](https://github.com/bbepis/XUnity.AutoTranslator) | MIT | Shows the translation in Unity games, downloaded on request; **not** bundled |
| [Tree-sitter](https://github.com/tree-sitter/tree-sitter) and its JavaScript grammar | MIT | Reading RPG Maker plugin code |
| [GDRE Tools](https://github.com/GDRETools/gdsdecomp) | MIT | Recovers compiled Godot scripts; downloaded only if you agree, **not** bundled |
| [rubymarshal](https://github.com/d9pouces/RubyMarshal) | WTFPL | RPG Maker XP, VX and VX Ace data files |
| [Lark](https://github.com/lark-parser/lark) | MIT | Grammar parsing |
| [py7zr](https://github.com/miurahr/py7zr) | LGPL-2.1-or-later | `.7z` downloads |
| [python-bidi](https://github.com/MeirKriheli/python-bidi) and [arabic-reshaper](https://github.com/mpcabd/python-arabic-reshaper) | LGPL-3.0 / MIT | Right-to-left text in games that cannot shape it |

Translation services are used through their public endpoints or official SDKs (Google Translate, Microsoft Translator via the Edge endpoint, DeepL, NVIDIA, LibreTranslate, OpenAI, OpenRouter, Google Gemini, DeepSeek).
