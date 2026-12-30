<p align="center">
  <img src=".github/assets/ui/hero.svg" alt="RenLocalizer: play Ren'Py, Godot, Unity and RPG Maker games in your own language. Drop in the game, pick a language, press Translate.">
</p>

<p align="center">
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Windows-x64.zip"><img src=".github/assets/ui/card-get-windows.svg" alt="Download for Windows"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-macOS-arm64.dmg"><img src=".github/assets/ui/card-get-macos.svg" alt="Download for macOS (Apple Silicon)"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Linux-x64.AppImage"><img src=".github/assets/ui/card-get-linux.svg" alt="Download the Linux AppImage"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases/latest/download/RenLocalizer-Linux-x64.tar.gz"><img src=".github/assets/ui/card-get-linux-portable.svg" alt="Download the portable Linux tar.gz"></a>
</p>

<p align="center">
  Free and open source. 135 languages. The game keeps working.
</p>

<p align="center">
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/Lord0fTurk/RenLocalizer?style=flat-square&label=latest&labelColor=18191b&color=0891b2"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/Lord0fTurk/RenLocalizer/total?style=flat-square&labelColor=18191b&color=0891b2"></a>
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
  <img src=".github/assets/demo.gif" width="760" alt="A game is loaded into RenLocalizer, translated into Turkish, and reviewed in the editor">
</p>

<a id="how-it-works"></a>

## <img src=".github/assets/ui/icon-rocket.svg" alt=""> How it works

One small window that does one thing at a time. Download the package for your platform and run RenLocalizer. On Linux, launch the AppImage or extract the `.tar.gz` and run `RenLocalizer.sh`.

<table>
  <tr>
    <td width="36%">
      <h3><img src=".github/assets/ui/step-1.svg" alt="1."> Drop in your game</h3>
      Drag the game's folder onto the window, or use <b>Choose folder</b> / <b>Choose game file</b>. The program finds out by itself how the game was made.
    </td>
    <td><img src=".github/assets/step-1-game.png" width="520" alt="The first page: which game do you want to translate, with the supported engines named"></td>
  </tr>
  <tr>
    <td>
      <h3><img src=".github/assets/ui/step-2.svg" alt="2."> Pick a language</h3>
      Search 135 languages. Google Translate is the default and needs no account.
    </td>
    <td><img src=".github/assets/step-2-language.png" width="520" alt="A game is loaded and the searchable target language list is open"></td>
  </tr>
  <tr>
    <td>
      <h3><img src=".github/assets/ui/step-3.svg" alt="3."> Translate and play</h3>
      Press <b>Translate</b>. When it is ready, press <b>Start the game</b>. If something looks wrong, the same page leads you to the tool that helps.
    </td>
    <td><img src=".github/assets/step-3-play.png" width="520" alt="The finished page: Start the game, the lines that stayed in the original, and help for common problems"></td>
  </tr>
</table>

> [!TIP]
> Game got an update? Run it again. Lines that were already translated are reused, and only the new ones are sent.

### <img src=".github/assets/ui/icon-sparkles.svg" alt=""> New in 3.0

- **Four engines, one app:** Ren'Py, Godot, Unity and RPG Maker / WOLF.
- **A simpler window.** Technical settings wait behind **Developer settings**, and the page tells you they are there.
- **Help where you need it:** squares instead of letters, an error message, the old language. Each leads to a fix.
- **Coming from GodotLocalizer, UnityLocalizer or RPGMLocalizer?** Their settings, keys and finished translations can be taken over. Their folders are only read.

<a id="which-games-can-it-translate"></a>

## <img src=".github/assets/ui/icon-box.svg" alt=""> Which games can it translate?

The program recognises the engine by itself. Each card opens that engine's page in the wiki.

<p align="center">
  <a href="https://github.com/Lord0fTurk/RenLocalizer/wiki/RenPy-Games"><img src=".github/assets/ui/card-renpy.svg" alt="Ren'Py 7 and 8"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/wiki/Godot-Games"><img src=".github/assets/ui/card-godot.svg" alt="Godot 3 and 4"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/wiki/Unity-Games"><img src=".github/assets/ui/card-unity.svg" alt="Unity, Mono and IL2CPP"></a>
  <a href="https://github.com/Lord0fTurk/RenLocalizer/wiki/RPG-Maker-Games"><img src=".github/assets/ui/card-rpgmaker.svg" alt="RPG Maker and WOLF RPG Editor"></a>
</p>

| Game made with | How the translation gets into the game |
| :--- | :--- |
| **Ren'Py 7 and 8** | Ren'Py translation files in `game/tl/` |
| **Godot 3 and 4** | A small patch next to the game, or a full copy. Encrypted games need their key. |
| **Unity**, Windows and Linux builds | BepInEx and XUnity.AutoTranslator, downloaded into the game folder on the first translation |
| **RPG Maker MV / MZ** | A patch folder; the game's own text files are not changed |
| **RPG Maker XP / VX / VX Ace, WOLF** | The data files are changed; the originals are kept in the app's data folder |

**On Linux:** start a translated Unity game with **Start the game** in the app, or with `run_bepinex.sh` in the game folder. Started any other way, it stays untranslated. In Steam, set the launch options to `./run_bepinex.sh %command%`.

**Mac versions of games (`.app`):** only Ren'Py for now.

**To undo it:** **Tools › Remove the translation**, for every engine.

The same text editor, glossary, translation memory and translation services work for all of them. Packed archives of RPG Maker XP–VX Ace (`.rgss*`) and WOLF (`.wolf`) have to be unpacked first; the app tells you when that is the case.

> [!NOTE]
> Support for Godot, Unity and RPG Maker / WOLF is new. It has been tried with a few real games (Godot 4, Unity Mono, RPG Maker MV and MZ); Unity IL2CPP, RPG Maker XP–VX Ace and WOLF only with small samples. Keep a copy of your game and [report what goes wrong](https://github.com/Lord0fTurk/RenLocalizer/issues).

<a id="which-translation-service-should-i-use"></a>

## <img src=".github/assets/ui/icon-languages.svg" alt=""> Which translation service should I use?

| If you want… | Use | What you need |
| :--- | :--- | :--- |
| <img src=".github/assets/ui/icon-languages.svg" alt=""> **Free&nbsp;and&nbsp;instant** | Google Translate or Bing | Nothing. Both work without an account or key. |
| <img src=".github/assets/ui/icon-key.svg" alt=""> **The&nbsp;best&nbsp;quality** | DeepSeek, Gemini or OpenAI | An API key from that service. DeepSeek costs very little; Gemini has a free tier. |
| <img src=".github/assets/ui/icon-cpu.svg" alt=""> **Offline&nbsp;and&nbsp;private** | Local LLM | A `.gguf` model file, or Ollama / LM Studio. Nothing leaves your computer. |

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

<a id="why-your-game-keeps-working"></a>

## <img src=".github/assets/ui/icon-shield-check.svg" alt=""> Why your game keeps working

Most translation tools treat game text like plain text, and the game breaks on the first damaged code. RenLocalizer protects the code of each engine separately. For Ren'Py:

<table>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/assets/ui/icon-code.svg" alt=""> <b>Code stays code</b><br>
      Text tags like <code>{b}</code> and <code>{color=…}</code> and variables like <code>[player_name]</code> are locked before translation and checked afterwards. A line that comes back broken is retried; if it still fails, the original is kept instead of crashing the game.
    </td>
    <td width="50%" valign="top">
      <img src=".github/assets/ui/icon-book-open.svg" alt=""> <b>Real Ren'Py translation files</b><br>
      Writes the standard <code>game/tl/</code> files, with the same line IDs Ren'Py's own translation generator produces. No duplicate-string errors.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <img src=".github/assets/ui/icon-box.svg" alt=""> <b>Packed and compiled games</b><br>
      Reads compiled <code>.rpyc</code> scripts when there is no source, and unpacks <code>.rpa</code> archives, including some custom-protected ones.
    </td>
    <td valign="top">
      <img src=".github/assets/ui/icon-type.svg" alt=""> <b>Every script, every direction</b><br>
      Fonts that show empty boxes can be swapped for one that covers your language, and Arabic, Persian and Hebrew are shown right-to-left.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <img src=".github/assets/ui/icon-book-a.svg" alt=""> <b>Names stay names</b><br>
      Character names are left alone by default, and a glossary keeps your own terms the same in every line.
    </td>
    <td valign="top">
      <img src=".github/assets/ui/icon-pencil-line.svg" alt=""> <b>You have the last word</b><br>
      The <b>Texts</b> page lists every line with its original. Search, filter, fix, or translate a line again; your edits are kept by later runs.
    </td>
  </tr>
</table>

<p align="center">
  <img src=".github/assets/editor.png" width="838" alt="The Texts page: original and translated lines, with the selected line open for editing">
</p>

<a id="questions"></a>

## <img src=".github/assets/ui/icon-circle-question-mark.svg" alt=""> Questions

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

For Ren'Py, **Settings › Games › Start the game in the translated language** is on by default. If you turned it off, or the game forces its own language, open **Tools › Language the game starts in**. Games with their own language menu also list it in their preferences.
</details>

<details>
<summary><b>Some lines are still in English.</b></summary>
<br>

Names, sound effects and short exclamations are often the same in every language, so they are kept. The finished page leads you to the lines that were held back to protect the game, and its **Details** count the rest. Open **Texts** to translate any of them by hand. To translate speaker names in Ren'Py games too, turn on **Settings › Games › Translate the names of characters**.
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

See the [table of engines](#which-games-can-it-translate). Ren'Py games work on Windows, Linux and macOS, including macOS `.app` games (the other engines' `.app` games are not recognized yet), games that ship only compiled `.rpyc` files, and games packed in `.rpa` archives.
</details>

More help is in the [Wiki](https://github.com/Lord0fTurk/RenLocalizer/wiki). Found a bug? [Open an issue](https://github.com/Lord0fTurk/RenLocalizer/issues).

<a id="for-power-users"></a>

## <img src=".github/assets/ui/icon-terminal.svg" alt=""> For power users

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

<a id="support-the-project"></a>

## <img src=".github/assets/ui/icon-heart.svg" alt=""> Support the project

RenLocalizer is free and built in spare time. If it saved you an evening, you can help:

- Star the repository, so others can find it.
- [Support the developer on Patreon](https://www.patreon.com/cw/LordOfTurk).
- Report bugs and ideas in [Issues](https://github.com/Lord0fTurk/RenLocalizer/issues), or read [CONTRIBUTING.md](.github/CONTRIBUTING.md) to send a change.

<a id="license-and-credits"></a>

## <img src=".github/assets/ui/icon-book-open.svg" alt=""> License and credits

RenLocalizer is released under the [GNU General Public License v3.0](LICENSE).

It builds on these open-source projects:

| Project | License | Used for |
| :--- | :---: | :--- |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT | Built-in GGUF runner. The official `llama-server` build is downloaded on request (verified by SHA256) and managed by RenLocalizer; it is **not** bundled with the release. |
| [PyQt6 / Qt](https://www.qt.io) | GPL-3.0 / LGPL-3.0 | Desktop interface (QML) |
| [Lucide](https://lucide.dev) | ISC | Interface icons. A subset of the Lucide icon font ships in `src/gui/qml/fonts/` with its license (`LUCIDE_LICENSE.txt`). The pictures of this page use them too. |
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
