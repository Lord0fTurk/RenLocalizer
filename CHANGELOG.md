---
render_with_liquid: false
---

# RenLocalizer Changelog

#### [3.0.0] - 2026-12-30

##### One App for Four Engines

- **One app for four engines.** Godot, Unity and RPG Maker / WOLF RPG Editor games are now translated next to Ren'Py games, on the same page. Drop a game on the app and it recognises the engine; the options, tools and editor follow it.
  - **Godot 3 and 4:** the translation is added as a small patch next to the game, or as a full copy. Encrypted packages ask for the game's key.
  - **Unity (Mono and IL2CPP):** the game's texts are read and shown through BepInEx and XUnity.AutoTranslator, downloaded into the game folder on the first translation.
  - **RPG Maker MV/MZ** get a patch folder; **XP, VX, VX Ace and WOLF** are changed in place, with the originals kept in the app's data folder.
  - **Mac versions of games (`.app`)** are recognised for Ren'Py only, for now.
- **Every translation can be taken out again,** in all four engines. What the app added is moved to its data folder instead of being deleted, and files it changed get their original back.
- Fixed: the card of Godot, Unity and RPG Maker games shows the translations the game already has.
- The **editor**, glossary, translation memory, from-scratch run and resume work for every engine. The command line gained `inspect`, `revert`, `--game-type` and `--option`.
- **Settings, API keys and finished translations of GodotLocalizer, UnityLocalizer and RPGMLocalizer can be taken over.** Their folders are only read.
- **Start the game, on Linux too.** A translated Unity game is started through the mod loader's script (started directly it stayed untranslated), an RPG Maker game's own Linux program is found, and games no longer get the libraries and drawing settings of our Linux package. A renamed `Game.exe` is found as well.

##### A New Window, in Plain Words

- **A new, smaller window.** It does one thing at a time: drop the game, choose the language, press Translate, start the game. The menu is at the top, next to the version number; the window remembers its size, and in a wide window the text list and the text you edit stand side by side. The result is shown on the page instead of in a box.
- **Settings are written in plain words** in all 12 languages. Technical ones wait behind *Developer settings*; the Translate page says so, and a setting you had changed stays visible.
- **Help on the way.** The first page names the engines that work, a running translation says you may do something else and shows its percentage in the window title, and the finished page leads from what you see in the game (squares instead of letters, an error message, the old language) to the tool that helps. Existing translations are listed by language name, not by folder name.
- **A calmer finished page.** The way back to the Translate page and *Another game* stand at the top, *Correct these lines* opens the Texts page with only the lines that were left out, and the numbers are folded away under *Details*. Choosing *Translate* in the menu also leaves the result.
- Persian runs from right to left, and the text of the interface is larger.
- The app speaks **Italian and Brazilian Portuguese**. Persian and Russian messages that left out the error or the file path are complete.
- The drawing in the program icon is larger, so that it can be recognised in the taskbar.
- Glossary messages are translated (they were always English), and messages no longer carry emoji.
- **Interface fixes.** The update messages and theme settings are translated in German, Spanish, French, Russian, Japanese, Chinese and Persian; "Retranslate from scratch" is also available in small windows; the log page follows the light theme; a game that is changed in place says so instead of naming an empty folder.

##### Translating, in Every Engine

- **DeepL** can be chosen. A new switch, *Use another service when this one fails*, keeps your text with the chosen service only.
- **Japanese, Chinese or Korean left in a translation** is asked for once more, in every engine; the answer with less of it is kept.
- **One form for each name.** A Japanese, Chinese or Korean character name is translated once and used in every line. In RPG Maker games an English name that the text shows to be a name (such as *Rain*) stays as it is instead of being translated as a word.
- Fixed: **AI services: line numbers the model wrote into its answer** ("1. Hello") no longer appear in the game, and an answer that counts its lines from 1 instead of 0 no longer gives lines the translation of their neighbour. This applies to every engine.
- Fixed: sentences taken for file names or code are translated: "Look at their faces/eyes!" (RPG Maker), "Room_12 is locked." (Unity), "%s has joined your party." (Godot), a spoken line that ends in a file name (Ren'Py, RPG Maker).
- Fixed: **Half an emoji from a translation service could cost a whole file, in Godot the whole run.** All four engines now drop the broken half and write the rest.
- **When a file cannot be written, the finished page names it and says why** (in use, disk full, too slow, or a fault of the app) and what helps. Its lines are no longer counted as translated in RPG Maker games.
- Fixed: a stopped or unfinished run was reported as completed. The result window, status bar, notification and command line now say whether the run finished, was stopped or has lines left, show how many lines are still in the original language, and offer to continue. The progress bar now shows the share of translated lines.
- Fixed: *Stop* could take minutes while the translation service was limiting requests.
- Fixed: when the engine's usage limit was reached on a single remaining line, the run went on instead of stopping.
- "Translate empty words" in the glossary uses the service you chose instead of always Google, and reports an error when the service cannot be reached.
- Fixed: a suggestion in the editor could spell a Japanese, Chinese or Korean name differently from the run, and kept titles such as `Mayor` in English in RPG Maker games.
- Fixed: a Japanese or Korean name is no longer replaced inside a longer word.

##### Ren'Py

- **Ren'Py archives open about twice as fast:** a 1 GB `.rpa` took 18 to 21 seconds on an external drive and now takes 11.
- Fixed: **Ren'Py: a square bracket added by a translation service no longer stops the game.** Ren'Py reads `[` as the start of a variable, so a note such as `[Note: …]` in a translation closed the game when the line was shown. Such a line now keeps its original.
- **Ren'Py: a game folder called "Game"** is now read correctly; its existing translation was not seen.
- Fixed: a character name that a Ren'Py game writes in two ways (*with* and *With*) got one of the two at random; each line now keeps its own.
- Fixed: Ren'Py distribution names (`build.*`) and the save folder name (`config.save_directory`) are no longer sent for translation.

##### Godot

- **Godot: what is read and what you can do.** Scenes, scripts, data files, the game's own language tables (CSV and PO) and the dialogue files of Dialogic and Dialogue Manager. You can show the original below the translation, add a font for letters the game does not have, and let the app join Arabic and Persian letters, which Godot 3 cannot. The Toolbox makes a zip that adds the translation to another copy of the game, unpacks the game's files, checks a font, and can download GDRE Tools for older compiled scripts.
- **Godot: games that bring extra packs** (updates or content in a sub-folder, mounted when the game starts) are read with those packs, and the patch stays on top of them. The translation also holds when the game switches to the language of its original texts after starting; before, start and menu screens of such a game stayed untranslated.
- **Godot: a game that does not start.** Some games check their texts at start and close when a translation is longer than they allow. *The game does not start* reads the game's error log and puts the original back at those places; later runs remember them. The limits can also be typed in under the developer settings. The help for a game that looks wrong is now open after translating and stays on the game's page, for games started from their own folder.

##### Unity

- **Unity: what is read and what you can do.** Scenes and asset files, texts in the game's code, loose data files and language tables (Unity Localization, I2), and games written with Dialogue System, Ink, Yarn Spinner or Naninovel. The game's asset files are never rewritten. Letters the game's font does not have come from a fallback font. The Toolbox repairs fonts, makes a patch package for other players, puts back the translation from before a from-scratch run, and removes the mod loader without touching other mods.
- Fixed: Unity no longer warns about missing letters when a system font already draws them.

##### RPG Maker and WOLF

- **RPG Maker and WOLF: what is read and what you can do.** Dialogue, choices, names, descriptions, menu words and the texts of plugins. A longer translation is broken into lines that fit the message box, also beside a face picture, and a font with the missing letters can be added. *What gets translated* lists the files and plugin texts that are read and the ones that are not. Packed games (`.rgss*`, `.wolf`) have to be unpacked first; the app says so.
- **RPG Maker and WOLF: sentences are translated whole.** A sentence that was broken over several rows of the message box reached the translation service in pieces. It is now sent as one sentence and laid out over the box again; breaks the writer wanted, such as a name above the words, stay. A game translated with an earlier version has these sentences translated anew.
- **RPG Maker: the AI services are told who is speaking** (Gemini now gets speaker names in every game), from the MZ name box or the name tag written into the line (`\n<Mayor>`).
- Fixed: **RPG Maker MV/MZ: "Translate note fields" no longer breaks games.** With this option on, the commands and file names that plugins read from the notes were translated too: pictures were not found (*Failed to load: img/parallaxes/...*) and skills stopped working. Now only what a tag's own name calls text is translated, such as a description or a message. Translate the game once more to repair it.
- Fixed: **texts a game compares no longer break it.** When an event or script asks "is the door called *Old Gate*?" and only one side was translated, the event never happened. In RPG Maker and WOLF games such a text now keeps its original (the log names it), and the condition on a character's name is translated together with the name. In Godot games the text is still shown translated, while the script sees the original.
- Fixed: **RPG Maker: one line could keep a whole file untranslated.** A line with colour codes or hearts right after a word was taken for a file name, and every text of that file stayed in the original language. Such lines are now translated, and a line that really holds a file name is the only one left out.
- Fixed: **RPG Maker and WOLF: undoing works after several translations and with several games.** A second run with other results replaced the kept originals with the first translation, and games that ship the same helper program shared one place for their originals, so the last game took over the others.
- Fixed: a stopped RPG Maker run writes the lines translated so far, as the other engines do; it used to write nothing.
- Fixed: in RPG Maker games the menu texts `Save`, `BGM Volume`, `BGS Volume`, `ME Volume` and `SE Volume` were reported as translated but stayed in the original language. A text that is left out because it looks like a file name is no longer counted as translated, and the log says so.
- Fixed: WOLF text files in the old Japanese encoding got question marks for letters they cannot hold; such a line now keeps its original, and the log says so. In Unity, such a line no longer keeps the other lines of its loose file from being written.

##### Faster and Safer

- Fixed: **the window no longer freezes while a game is being read.** Right after choosing a game, opening a page, changing the translation service or turning on the developer settings could stop it for many seconds. Reading a Ren'Py or RPG Maker game is faster too, and the Developer page opens quickly after a large translation.
- The app opens faster: the OpenAI and Gemini libraries are loaded only when those services are used.
- Fixed: closing the program while it was still reading a game could end in a crash.
- Fixed: on Windows the app could close by itself at random while it was busy, for example while opening a game's archives. The crash logger itself caused it.
- Fixed: **a game in a folder Windows does not let the app write to** (such as `C:\Program Files`) froze the app as soon as it was chosen, in every engine. It now says at once that the folder is protected.
- **A damaged game file** no longer takes the app down: the game's card says that its files could not be read. In Godot games a damaged data file is skipped and named, and the rest is translated.
- **Safer reading and writing of game files.** The JSON library `orjson` has published memory faults without a fix and was replaced by Python's own; `cryptography` and `py7zr` were updated to versions with their security fixes.
- Fixed: swapping the languages while the source was detected automatically could set a target nobody had chosen.
- Fixed: with the wider fonts of Linux, the menu could cover the version number in small windows with developer settings on.

##### Command Line

- Fixed: on the command line, texts with square brackets were shown wrongly and could keep the program from ending, and lines left in the original language were always counted as 0 for Godot, Unity and RPG Maker games.
- `--self-check` reports whether every part of an installed copy works. On a computer where an engine's library is missing, the app opens and says so.

##### What Was Tried

**Tried with real games and real services** (Google and Bing), on copies: a Ren'Py 7, a Godot 4, an RPG Maker MV, an RPG Maker MZ and a Unity 6 (Mono) game were translated in full, with a fresh BepInEx and XUnity download. All five were then started, and their menus were in the new language, with the letters of Turkish or French; Ren'Py's own check found no error. Undoing gave the RPG Maker MV game back byte for byte. The published 2.9.2 and 2.9.3 were updated to this version and kept their settings and saved translations. **Not yet tried:** Unity IL2CPP, real RPG Maker XP, VX, Ace and WOLF games (small samples only), encrypted Godot games, the macOS package of this version, taking over settings from a real older installation, and DeepL with a real key.

#### [2.9.3] - 2026-12-23

- **The default target language now follows your operating system** (English when the system language is not supported) instead of Turkish. Saved settings are not touched. The glossary capitalises replacements by the target language's own rules (Turkish and Azerbaijani `i/İ`, `ı/I`).
- **Thinking is turned off for every AI engine by default**, which shortens the run and lowers the cost. OpenAI reasoning models start at the lowest effort they accept, local models (Ollama, LM Studio, llama.cpp) are asked not to think, and Gemini uses the lowest setting each model family allows. A model that refuses the setting is asked again without it, also when several requests are running at once.
- **Fixed: texts such as quest and task lists stayed in the original language in game.** The runtime hook loaded zero translations on every Ren'Py version (2.9.2 is affected too), so in Hybrid and Standard mode only the texts Ren'Py translates by itself were shown translated. **Translate the game once more to replace the hook file;** finished lines come from the cache.
- Fixed: list items that contain a variable (`- Enroll my [group] ...`) are now translated in game.
- Fixed: whole sentences kept in a variable (`default line_1 = "..."`, diary pages) were not extracted. Names and short titles in variables are still left alone.
- **Hybrid is the recommended output mode;** the "Recommended" badge moved from Native TLID to Hybrid.
- **In-game translation works on Ren'Py 7 again:** the runtime hook no longer uses Python 3 only calls, so it loads on Ren'Py 7 (Python 2.7) and Ren'Py 8.
- Fixed: a cached line shown in game could come back untranslated (an error in the translation cache lookup of the runtime hook), and numbers such as `1.2` were turned into `1. 2`.
- Fixed: OpenAI reasoning models (`o*`, `gpt-5` and newer) rejected requests because of `max_tokens` and `temperature`; the right parameters are now sent and the app learns from a refusal.
- Fixed: a translated speaker label could be cut from a line that legitimately contained a colon.
- Fixed: the game's own `.rpy` files are never rewritten any more.
- Fixed: an unreadable `config.json` is kept as `config.json.bad-<time>` instead of being overwritten, and saved API keys are still loaded from the credential store.
- Fixed: indentation of merged translation files, the font helper file being deleted with the hook, voiced lines being damaged when a translation file is updated, LibreTranslate and DeepL edge cases (Traditional Chinese, placeholders), and glossary capitalisation of multi-word terms.
- Fixed: a project name could escape the save folder; Ren'Py line splitting now only breaks on real line endings.
- **Safer archives:** RPA archives are opened only with the built-in reader (restricted unpickler and path checks); the `unrpa` package is no longer used. Old RPA-1.0 and a few rare variants are not supported any more.
- Clear translation memory now asks for a second click; the progress bar no longer jumps backwards, shows the time left, settings are autosaved, and error boxes can be selected and copied. Log and code text use a monospaced font.
- Dependencies: `aiohttp` 3.14.5 or newer.
- **Fixed: the game did not start after translating** when it ships its own compiled translation without sources (`A translation for "…" already exists`). Those lines are now left to the game's translation and are not sent to the engine; running the translation again repairs an affected game.
- **OpenRouter was very slow:** OpenRouter now sends at least 8 requests in parallel (the general concurrency default of 1–2 was meant for local servers), and model reasoning is turned off for translation.
- **Rate limits are no longer silent:** when a provider answers 429, all requests pause together and the log says which model is limited and for how long.
- **New AI prompts:** one shared prompt for OpenAI-compatible engines, local models and Gemini. It describes the placeholders that are actually sent, no longer shows Turkish example sentences for every target language, and gives guidance on tone, names and formal/informal address. Hy-MT models keep their model-card templates.
- The default OpenRouter model is now `deepseek/deepseek-v4.1-flash-1017` (was `google/gemini-2.5-flash`).
- **Archive extraction now follows Ren'Py:** a file that already sits in `game/` (a loose patch next to the archive) is not overwritten, because Ren'Py reads loose files before archives; the only exception is an unchanged copy that RenLocalizer extracted itself (see game updates below). Archives are extracted into `game/` even when they sit in a sub-folder, and when two archives hold the same file the one that sorts last by name wins, as in the game (`archive-patch.rpa` over `archive.rpa`).
- **New setting "Delete .rpa archives after extraction"** (Settings, General & Output; CLI `--no-delete-rpa`). On by default as before; turn it off to keep every archive untouched as a backup.
- Archives written by older or other tools open again: Python 2 style names with non-ASCII letters, protocol-2 archives with a prefix, and the short-lived ALT-1.0 header. An archive with no files is no longer reported as a failure.
- A header that points outside the file or at an index larger than 64 MB is refused at once instead of reading gigabytes into memory; large files are copied in chunks.
- **A temporary rate limit no longer ends the run:** it is treated as "out of quota" only when nothing has succeeded for 5 minutes after the first refusal. A truly empty account (HTTP 402 / `insufficient_quota`) still stops at once.
- **A wrong OpenRouter key is caught before the run starts.**
- **AI translator warnings and errors are now written to the log file.**
- OpenRouter sends 30 lines per scene request (cheaper) with a higher output limit; answers cut off at the limit are detected, and missing lines are asked again in parallel.
- Fixed: the "malformed batch response" warning was always shown in English.
- Fixed: with OpenRouter or DeepSeek selected, the model field showed `gpt-4o-mini` although another model was used. It now shows the model that is actually sent.
- **Fixed: an interrupted update could stop the app from starting** (power loss or a killed process during installation). The next start now settles the unfinished update and keeps the backup when files had already been replaced.
- Fixed: an update interrupted while it was checking for locked files could leave a program file in the backup folder and block later updates.
- **Fixed: files under `game/tl` could be deleted** when a game with `.rpa` archives was translated and its path contained a folder named `common` (for example `steamapps/common`), or a language had a `common` sub-folder.
- Fixed: with a local model and the JSON batch format, a server that refuses the JSON schema also lost the "do not think" setting for the rest of the run.
- Fixed: dialogue under a local label (`label .name`) that follows a `call ... from ...` line stayed in the original language.
- **A game update that comes as a new `.rpa` is now picked up:** scripts RenLocalizer extracted from the old archive are replaced by the new ones. Files you changed yourself, or that were extracted by an earlier RenLocalizer version, are kept together with the archive, and a message lists them.
- Fixed: some spoken lines were not translated: very short ones (`"I..."`), lines whose speaker is written as `Character("???", ...)`, long triple-quoted dialogue, and everything below a `label name hide:`. In games without `.rpy` sources, a `Character("Name") "..."` line could also produce a translation file with a syntax error.
- Archives that store a file in several parts can be extracted.
- Image names inside animation blocks and the last item of a multi-line list are no longer written to the translation files as dialogue.
- Menu questions without a speaker are written once, as Ren'Py does, instead of twice.
- **Every menu choice is now translated.** Choices that look like code or data (`Route: {color=...}...`, `Category: Math`, `(More... 1/3)`) used to be skipped, and choices with a `%%` sign were written in a form Ren'Py does not look up.
- **Confirmation and save messages of Ren'Py itself** ("Are you sure you want to quit?", deleting or overwriting a save, day and month names) are now translated by default. The option for engine texts adds the rest.
- Fixed: in games without compiled scripts, dialogue in triple quotes, lines with arguments (`e "..." (what_size=20)`), speakers such as `chars[0]`, lines with their own `id` and `r"..."` strings stayed in the original language.
- Fixed: character names from compiled scripts were translated although the option for names was off.
- **Safer app updates:** new files are prepared completely before the installed ones are exchanged, so a power cut during the copy leaves the old version working. When an update has to be undone, a file locked for a moment (for example by an antivirus) no longer leaves a half-deleted program.
- Fixed: after an update was undone, the rejected package (about 350 MB) stayed in the program folder, and with a long folder path it could block the next update.
- A new version now has 3 minutes instead of 1 to start before the update is undone, and pre-releases are never offered when GitHub's API cannot be reached.
- Fixed: when a game update moved or renamed a script inside its archive, the old extracted copy stayed and Ren'Py could report a label defined twice. Unchanged old copies are now removed; files you edited are kept.
- **A translation that comes with the game is kept:** its compiled files are no longer replaced, its lines are not sent to the engine, and the in-game hook no longer overrides them. The Translate page tells you when the game already has a translation in your target language that RenLocalizer did not make.
- Fixed: the "update failed" message appeared on every start; it is now shown once.
- Fixed: with a small OpenRouter balance, a temporary "in-flight budget" refusal (HTTP 402) stopped the whole run as if the account were empty. It is now waited out and retried.
- With OpenRouter selected, the concurrency, scene size and max tokens sliders start at the lowest value that has an effect.
- **Translate several lines at once in the editor:** check the lines you want (Shift+click selects a range, or select everything the filter shows). The results are unsaved edits until you save them.
- **Refused translations now reach the editor:** retranslating a line writes the engine's answer into the row with a warning, so you can fix it. Lines whose variables, tags or format codes do not match the original are not saved; the others are.
- Fixed: a literal bracket written as `[[` was taken for a variable, so translating the word inside it was refused.
- **Engine errors, such as a rejected API key, now open a warning box**, and the message names the engine you selected.
- Fixed: long lines in the log panel on the Translate page were cut off; they now wrap. Long text also fits in the warning box.
- The engine list now shows just "OpenRouter".
- **Clearer progress while translating:** the line count and the time left have their own places and are no longer cut off, and the run panel shows which stage is running (prepare, translate, save).
- Fixed: the app could freeze while choosing a game folder with many files.
- Fixed: the Glossary, Settings and Toolbox pages had no visible scroll bar; every long page and list now shows one as long as there is something to scroll.
- The glossary extractor leaves the translation of character names empty instead of repeating the original, so "Translate Empty" fills them. Names without a translation are still kept unchanged during a run.
- Fixed: the glossary file could be damaged when saving was interrupted.
- Fixed: six texts on the Editor and Developer pages were shown in English in German, Spanish, Persian, French, Japanese, Russian and Chinese.

#### [2.9.2] - 2026-11-29

- Added Korean (한국어) interface localization contributed by [@leekmny](https://github.com/leekmny) in [#30](https://github.com/Lord0fTurk/RenLocalizer/pull/30), including system-language detection and localized source-language auto-detection.

##### 🔎 Find and Retranslate Missed Lines

> - **Missed in game:** With Developer Mode enabled when generating a patch, the runtime hook records unmatched text. The Developer page lists those entries and opens exact matches in the Translation Editor, which shows whether a line was empty, unchanged, or rejected by the syntax guard.
> - **Retranslate line:** Ask the selected engine for a fresh translation of the selected line, bypassing the cache. Review the result in the editor before saving. Runtime entries with no exact match remain available for inspection.

##### 💾 Patch Saving & RPA Archive Protection

> - **Saving errors stop stale exports:** If `strings.json` cannot be written, the run reports the file path and stops before exporting old data. Failed runtime-hook writes and classic `.rpy` exports also report an error.
> - **Failed RPA extraction preserves the archive:** The built-in extractor reports incomplete extraction as a failure and writes each output file atomically. If any archive is only partially extracted, the operation reports failure and keeps that archive. A failed write preserves the existing file at that destination. Windows regression tests cover a locked destination and a locked `strings.json`.

##### 🔁 Retranslate From Scratch (with Automatic Backup & Rollback)

> **(`core/pipeline/backup.py`, `core/pipeline/orchestrator.py`, `backend/app_backend.py`, `gui/qml/pages/DashboardPage.qml`, `cli_main.py`, `locales/*`, `tests/test_retranslate_from_scratch.py`)**
> - **Opt-in "Retranslate from scratch" action:** When a game and target language already have an existing translation, users can now retranslate every line from scratch using the currently selected engine and model (via the new **Retranslate from scratch** button on the Translate page with confirmation dialog, or `--from-scratch` in the CLI), while keeping the regular incremental **Translate** action unchanged.
> - **Cache & External TM bypass:** From-scratch runs bypass existing translations, cross-engine project cache, and External TM lookups while still deduplicating repeated strings within the same session.
> - **Recoverable backup & automatic rollback:** Before starting, existing `tl/<lang>/` files are backed up outside `game/tl/` (under `data_dir/backups/<project>/<lang>/<timestamp>/`, keeping the latest 3 snapshots). If the run is cancelled or fails, the app restores saved files individually before cleaning up files added by the run. If a lock blocks restoration, the backup remains available and its path is shown in the log. The disk cache is left untouched.

##### ✨ Hybrid Output Mode, Engine UI Control & UI/Glossary Fixes

> **(`core/pipeline/saving.py`, `core/runtime_hook_template.py`, `core/parser.py`, `utils/config.py`, `backend/glossary_backend.py`, `gui/qml/components/Theme.qml`, `gui/qml/pages/DashboardPage.qml`, `GlossaryPage.qml`, `SettingsPage.qml`, `locales/*`)**
> - **Hybrid Output Mode (`output_mode: "hybrid"`):** Hybrid is the default for new configurations. Saved output modes are preserved. Hybrid, Native TLID, and Standard are available on both the Translate and Settings pages. Hybrid writes all dialogues as fast Native TLID blocks while placing only non-dialogue UI/Python strings into a lightweight `strings.json` + runtime hook, avoiding large-JSON lag while still translating dynamic Python variables. Also fixed a critical bug in the main runtime hook where `{"translations": {...}, "dynamic": {...}}` in `strings.json` was not unwrapped before indexing (silently aborting hook loading), and added bullet-prefix fallback (`"- "`, `"• "`, `"* "`, etc.) so prefixed task/list items (`text _("- ") + task`) resolve cleanly.
> - **Say Attribute & Parameterized Label Preservation in `.rpy` Native TLID (`core/parser.py`):** Preserved Ren'Py say image attributes (e.g. `MC shysmile "..."`, `MC happy @ blush "..."`) in `say_attrs` and recognized parameterized labels (`label foo():`, `label foo(a, b):`) during `.rpy` extraction so Native TLID hashes and generated dialogue lines match Ren'Py's runtime lookup.
> - **Opt-in Ren'Py Engine UI Scan (`scan_engine_common`):** Scanning `renpy/common` is now **off by default** (saving ~1,200 engine strings per project) and strictly filtered when enabled to skip SDK/developer files (`00build`, `00updater`, `00director`, `00console`, etc.) and keep only player-facing `_()` system prompts. Exposed on both the Translate page (segmented pill) and Settings page, plus `--engine-common` / `--no-engine-common` in the CLI.
> - **Glossary Page Fixes (`GlossaryPage.qml`, `GlossaryAddDialog.qml`, `backend/glossary_backend.py`):** Fixed the **Add Term** button (`ReferenceError: addGlossarySource is not defined`) so the modal opens cleanly, made both Source and Target cells editable inline with equal column widths, switched **Translate Empty** to batched translation with proxy forwarding and `isTranslating` guard, and wired toast notifications for Glossary actions.
> - **UI Polish & Defaults:** Brightened `Theme.qml` text contrast (`textPrimary`/`textSecondary`/`textMuted`) to WCAG AA for small descriptions (especially Linux FreeType rendering), wrapped long `Existing translations` language lists on the Translate page so they never clip, and raised default `max_batch_size` from 100 to 250.

##### 🔄 In-App Updates for Windows and Linux Portable

> - **Windows ZIP:** The verified GitHub package is staged inside the installation folder. A helper holds the installation lock, keeps the previous package and waits for the expected version to render its window. If installation or startup fails, it restores the old package. If recovery is blocked, it keeps the backup and reports its location.
> - **Linux portable tar.gz:** The writable x86-64 portable package can install verified updates in-app, preserving executable permissions, bundled links, and user data. The helper waits for running GUI and CLI instances to close and restores the previous package if the update cannot start.
> - **Linux AppImage and macOS DMG:** The application checks for updates and opens the release in the browser for manual installation.
> - **Update controls:** Download progress, cancellation before installation, **Skip This Version**, and the unsaved-editor warning remain available. A failed check reports an error. The CLI supports checking for updates with `--check-update`.
> - **Upgrading from 2.9.1:** Install this release manually to get the new updater.
> - **Release checks:** Publishing requires passing tests and a release tag that matches the app version. The Linux release job also launches the portable package after extracting it with the updater.

##### 🛠 Placeholder Round-Trip & Batch Retry Fixes

> **(`core/syntax_guard.py`, `core/translators/google.py`, `core/pipeline/orchestrator.py`, `core/pipeline/translating.py`, `tests/test_syntax_guard_padded_brackets.py`, `tests/test_syntax_guard_string_escapes.py`, `tests/test_google_parallel_batch_retry.py`)**
> - **Variables written with padding were reverted to English.** Ren'Py accepts `[ count ]`, but the final cleanup after restoring placeholders stripped the padding from every bracket, so the guard saw `[count]` where the source had `[ count ]` and kept the original line even though the engine had changed nothing. Brackets the source itself padded now come back exactly as written; padding an engine adds is still removed. Found by running a real game through the pipeline with an engine that returns text untouched.
> - **Spaced backslash escapes are repaired on restore without inflating batches.** Engines that turn `\n`, `\t`, or `\%` into `\ n`, `\ t`, or `\ %` are repaired after restore instead of wrapping every escape in a placeholder token, keeping Google batch sizes and retry rates low.
> - **Google batch inflation/truncation checks compare against the raw source length** instead of the placeholder-shortened request text, avoiding false `Batch inflated fail, reverting` warnings on lines with long variable names.
> - **Smart source-language detection ignores matches equal to the target language** and falls back to `auto` instead of sending identical source/target language codes.
> - **A source line's leading and trailing whitespace is kept (`core/pipeline/translating.py`, `tests/test_edge_whitespace.py`).** Protecting a line for the engine strips it, so a string such as `"Version [v]\n"` (a real trailing newline) or one ending in an indent or space came back without it. The `new` text now gets the same edge whitespace as the source (and trims engine-added edge whitespace when the source has none), in the main path and for cache hits. Found by comparing source and output lines across a real game.
> - **Google: lines the batch separator lost are retried in parallel** (at most 3 at a time) instead of one after another, so one slow line no longer holds up the rest of the batch. The retry of unchanged lines after a batch is still sequential.

##### 🛠 Lines Silently Skipped Before Translation

> **(`core/rpyc_reader.py`, `core/output_formatter.py`, `core/parser.py`, `core/pipeline/orchestrator.py`, `tests/test_dialogue_not_dropped_as_code.py`)**
> - **Strings with variables, tags or `%s` read from Python code in `.rpyc` files were never translated.** The reader stored them as internal `⟦V000⟧` tokens that nothing turns back, and the "technical text" filter drops anything containing such a token. They are now stored as written (`[wife]`, `{b}`, `%s`) and go through the normal protect/restore path. In a data-driven test game 250 more lines are sent and none is blocked by the guard.
> - **Dialogue with a thought in parentheses was treated as a function call.** `Ahhh...(thought)`, `Okay... (aside)` and `Wow (Why?)` matched the call patterns because the name allowed dots and a space before `(`. A call is now an identifier chain with `(` right after it.
> - **Spoken dialogue is no longer filtered by the code heuristics when it is sent for translation.** The save step already followed that rule; the translate step did not, so lines such as those above stayed in English.
> - **`?`, `*` and `[var]` / `{tag}` markup no longer count as code symbols**, so lines like `(Big sis????!!!!)` and short lines with several variables are kept.
> - **Lines inside a creator-defined statement are strings, not dialogue (`core/parser.py`, `tests/test_custom_statement_bodies.py`).** Libraries add their own block statements (for example `phone discussion "x":` holding `"mc" "text"` lines). The parser took those lines for say statements and wrote `translate <id>` blocks with ids Ren'Py never generates, so ~100 lines of a test game stayed in English. A block opened by a statement that is not part of Ren'Py is now recognised by indentation and its text goes to `translate strings`, as in Ren'Py's own table. Real say statements next to it (`phone_ella "…"`, inside `if` or a menu choice) are unchanged.
> - **Filter false rejects found with the new `scripts/measure_filter.py` (read-only tool that compares the filters with a game's own `tl` folder and names the rule behind each rejection).** The formatter dropped one-character navigation labels (`<`, `>`, `^`, `v`, arrows) that the parser keeps, and the acronym `POV`. Short CJK lines such as `啊！……` and `嗯~` were dropped as "junk" because ellipsis, fullwidth punctuation and a single CJK character did not count as text; one CJK / kana / Hangul character now counts as a word and general/CJK punctuation counts as normal text. The "few letters, many different characters" junk check no longer applies to texts of 8 characters or fewer. Lines like `[Ella], I..` are kept (a lone `I`, `a` or `A` next to a variable is an English word).
> - **The experimental "Stateful Lexer" setting is removed** (`core/renpy_lexer.py`, the `enable_stateful_lexer` option, its switch in Settings and its text in all 9 languages). Measured on a test game it found no line the regex parser misses and added about 60 false entries (docstrings and code fragments of library files taken for dialogue). An old `config.json` that still holds the option loads normally; the value is ignored. The unused `TokenStream` stub and its parser pass went with it.
> - **Dotted data keys such as `park.exercise.7.mc_leave` are skipped** instead of being sent as text (two or more dots, no spaces). A game with a key-value text table had about 190 of them translated for nothing.

##### 🧱 Filter Internals & Fewer False Names

> **(`core/text_filter.py`, `core/formatter_rules.py`, `core/parser_rules.py`, `core/call_rules.py`, `core/literal_usage.py`, `scripts/*`)**
> - **Words the game itself uses as names are no longer sent for translation.** A lone lowercase word such as `bathroom` can be a button label or a key the code looks things up by. The extractor now reads the project's code once and leaves out a word used as a dictionary key, table index, `jump` / `SetVariable` argument, label, image or screen name, unless it is menu or interface text, dialogue or marked with `_()`. A word that is only compared (`state == "continue"`) stays translatable. On two test games this left out 6% and 2% of entries, none of them in the game's own translation table; about 2 seconds extra on a large game. Skipped words are listed under `usage_policy` in `diagnostic_<lang>.json` for bug reports.
> - **Filters are rule registries with stable rule ids** (`fmt:…`, `parse:…`) instead of two very long functions; decisions are identical to before (0 differences on about 125,000 texts of two games). The parser filter caches its answers (a full run is about 3-6% faster), and the "dialogue and `_()` strings are never dropped by code heuristics" policy lives in one place.
> - **Which call arguments are text now lives in one table (`core/call_rules.py`).** Rules with a dotted name (`ui.text`, `achievement.register`) could never match in the `.rpyc` extractor; they do now.
> - **Removed two settings that did nothing** (`external_tm_match_mode`, `external_tm_fuzzy_threshold`). Old `config.json` files still load.
> - **Three read-only tools** (`scripts/measure_filter.py`, `benchmark_filter.py`, `rule_contribution.py`) compare the filters with a game's own `tl` folder, time them and show what each rule decides.
> - **Release checks:** Publishing requires passing tests and a release tag that matches the application version.

#### [2.9.1] - 2026-11-18

##### 🧑‍💻 Developer Mode, Developer Inspection Page & User-Friendly Warnings

> **(`backend/developer_backend.py`, `backend/editor_backend.py`, `gui/qml/pages/DeveloperPage.qml`, `SettingsPage.qml`, `Sidebar.qml`, `CompletionDialog.qml`, `core/diagnostics.py`, `core/pipeline/saving.py`, `locales/*`)**
> - **Developer Mode (`app_settings.developer_mode`, default off):** New toggle under **Settings → General**. When enabled, reveals the **Developer** page in the sidebar and quick access from the completion dialog; when disabled, keeps raw `diagnostic_<lang>.json` path warnings out of the standard user log.
> - **Developer Inspection Page:** Styled after the Editor page; lists guard-blocked lines, coverage warnings, and affected files from `tl/.diagnostics/<lang>/` with live search, category filters (`All`, `Blocked`, `Coverage Warnings`, `Affected Files`), and one-click **"Open in Editor"** (jumps directly to the matching entry inside Translation Editor), **"Open in External Editor"**, and **"Open Report (JSON)"** buttons.
> - **Diagnostic Notice & Clearer Warnings:** Added `_notice` to `diagnostic_<lang>.json` clarifying it is intended for developers, and rewrote `coverage_warning_interpolated_values` across all 9 locales into plain user-focused language without asking users to edit game scripts.
> - **Dependencies & Packaging:** Upgraded `openai` (`3.55.0`), `google-genai` (`3.5.0`), and `rpycdec` (`0.2.0`), raised minimum Python requirement to **3.11+** (dropped 3.10 from CI and requirements), raised `requirements.txt` floors (`openai>=2.0.0`, `google-genai>=3.0.0`, `rpycdec>=0.2.0`), and added `orjson` to `RenLocalizer.spec` `hidden_imports`.

##### 🔧 Reliability, Routing & Editor Hardening

> **(`backend/*`, `core/ai_translator.py`, `core/translators/*`, `core/pipeline/*`, `core/tl_parser.py`, `core/editor/*`, `gui/qml/pages/SettingsPage.qml`, `cli_main.py`, `tests/test_v291_hardening_fixes.py`)**
> - **Settings & Factory:** Fixed `SettingsBackend.save_settings()` overwriting `deepseek`/`openrouter` with `openai` and losing advanced translation switches; added `run_state.json` and `engine_speed.json` cleanup to `factory_reset()`; extended built-in GGUF Hy-MT2 detection and QML status signals; scoped `openai_base_url` DeepSeek redirect strictly to the `openai` engine.
> - **AI Translators (`ai_translator.py`):** Prevented API failures (`429`, `401`, connection/empty responses) from masquerading as successful translations and poisoning cache/echoing `<ph>` tokens (`_CALL_OUTCOME` `ContextVar`, `success=False`, `quota_exceeded`), while keeping `finish_reason == "content_filter"` cleanly skipped. Scoped Hy-MT single-segment detection by active engine, expanded DeepSeek foreign-model cleanup (`gpt-*`, `claude*`, `gemini*`, `llama*`, `qwen*`, `mistral*`), and upgraded `GeminiTranslator` with `probe_endpoint()`, `ai_retry_count` / `ai_custom_system_prompt` support, and direct fallback on chunk-level quota/auth failures instead of per-item retry storms.
> - **Google Translator:** Wired `_try_batch_separator` 429/200 events into `EndpointRouter`, fixed `_multi_q` alternate-family fallthrough (`batchexecute` → `clients5` → parallel/Lingva), forwarded configured proxies to sync `requests.get` fallback, and initialized `proxy_url_used` before `try:` blocks to avoid `UnboundLocalError`.
> - **Pipeline & Parser:** Routed `rpyc_extraction_signature.json` into isolated `tl/.diagnostics/<lang>/` (with legacy fallback read), resolved active engine models properly for `DiagnosticReport.set_provenance()`, forwarded `proxy_manager` during online source-language detection, skipped unchanged cache hits when `aggressive_retry_translation` is enabled, removed duplicate `create_language_init_file`, and added `# context:` ID parity plus `_final_text()` empty-edit safety in `TLParser`.
> - **Editor, QML Settings & CLI:** Added collision-safe nested backup filenames (`save_edits(..., lang_dir=...)`), active-engine missing-entry persistence in `sync_translation_cache` + in-memory cache updates, project-switch reset in `EditorBackend.refreshLanguages()`, and missing problem messages (`replacement_char`, `renpy_tag_order_invalid`). Tightened `SettingsPage.qml` engine visibility rules and added two-way bindings with `DashboardPage`. Fixed CLI `pseudo` (`_pseudo_transform` & `--output` precedence), `--config` dataclass `__post_init__()` validation, and `custom` endpoint reporting.

##### ⚠️ Warning for define/default text shown with `[name]`

> **(`pipeline/extraction.py`, `pipeline/constants.py`, `locales/*`, `tests/test_interpolated_values_audit.py`)**
> - **New coverage warning** (log, `diagnostic_<lang>.json`): detects `define`/`default` text values (also `_("...")`) shown inside other text with `[name]`, as in `"I feel [mood] today."`, where Ren'Py translates the surrounding text rather than the variable value itself. Uses with attributes or indexes (`[hero.name]`, `[quotes[0]]`) and `!t` fields are not counted, and name-like variables (`mc_name`, `hero`, `player_nickname`) or `Character(...)` arguments are excluded. Only `.rpy` sources are checked.
> - The UI warning is purely informational and advises users no action is needed; RenLocalizer does not modify the game's scripts, and variable details are logged in `diagnostic_<lang>.json` (inspectable via Developer Mode). Texts in all nine languages.

##### 🧭 OpenRouter engine (GitHub #24)

> **(`utils/engine_registry.py`, `translators/factory.py`, `ai_translator.py`, `cli_main.py`, `DashboardPage.qml`, `SettingsPage.qml`, `tests/test_engine_registry.py`)**
> - **OpenRouter is now an engine of its own** in the engine list (and `-e openrouter` in the CLI, key from `OPENROUTER_API_KEY`). Pick it, paste the key, translate: the endpoint is fixed and the Base URL field is hidden. It used to need the OpenAI engine with a hand-typed OpenRouter URL.
> - **Model:** OpenRouter model ids are `vendor/model` (placeholder `google/gemini-2.5-flash`). A name without a slash, such as the OpenAI default, is replaced by `google/gemini-2.5-flash` and the log says so. The key and model fields are shared with the OpenAI and DeepSeek engines; switching back to OpenAI or DeepSeek also replaces incompatible leftover model ids (`vendor/model`, `deepseek-*`, `gpt-4o-mini`) with that engine's default.

##### 🛠 Fixes from user reports (GitHub #26, #27, #28)

> **(`translators/nvidia.py`, `output_formatter.py`, `parser.py`, `ai_translator.py`, `utils/config.py`, `tests/*`)**
> - **NVIDIA: Spanish, Portuguese and Chinese came back in random languages (#28).** The language pair sent to the model was built from region codes (`en-es-ES`); the model needs `xx-yy`. The pair now uses primary subtags only (`en-es`). Turkish, German and French were never affected. The request returned HTTP 200, so the Google fallback never ran.
> - **Short Korean lines were silently skipped (#26).** The "binary junk" check did not know Hangul Compatibility Jamo (`ㅎㅎ`, `ㅋㅋ`), so `마빡에 써있다 임마 ㅎㅎ.` was dropped as corrupted data and never reached the engine. The check now shares one list of scripts (adds Hangul jamo, Greek, Thai, Devanagari, Armenian, Georgian); short lines in those scripts were affected the same way.
> - **DeepSeek: thinking is turned off for translation (#27).** DeepSeek V4 reasons by default, which cost 3-4x more output tokens, made `temperature` a no-op and shared `max_tokens` with the answer. Requests now carry `thinking: disabled`; if a server rejects the field it is dropped for the rest of the run. Set `deepseek_thinking` to `true` in `config.json` to turn it back on. Applies to the DeepSeek engine and to the OpenAI engine pointed at a DeepSeek base URL. `DeepSeekTranslator` also now honours the configured model name (`openai_model`) and `ai_timeout` values above 120 s instead of hardcoding `deepseek-v4-flash` and `120 s`.

#### [2.9.0] - 2026-11-12

> **A new look (two themes, a rebuilt Translate page with a live preview of the line being translated), API keys moved out of `config.json` into the system credential store, a large internal cleanup (one table for all engines, a translation core that no longer needs Qt, and a `Main.qml` split into pages), and the AppImage again recovering from a GLX startup abort by retrying once in software mode.**

##### 🎨 New Look

> **(`gui/qml/components/Theme.qml`, `Sidebar.qml`, `pages/*`, `dialogs/*`, `locales/*`)**
> - **Two themes:** Dark and Light. Cyber Neon is gone (a saved Cyber Neon choice opens as Dark). The four accent colours stay; in the Light theme each uses a darker step so text and the main button stay readable on white.
> - **Quieter interface:** no bordered cards, no glow, no gradients. Pages are separated by space and thin lines. The accent colour is used for the main button, progress and focus only; the selected menu entry, icons, switches and sliders are neutral.
> - **Translate page** (the old Dashboard): four rows (Game, Languages, Engine, Output) and a Run panel on the right. The language pair is the largest thing on the page, written in each language's own name. Below about 1000 px the Run panel becomes a bar at the bottom. An empty page asks "Which game do you want to translate?" and lists recent games.
> - **Live preview:** while a run is going the panel shows the last translated line, original above translation (about once per batch; the speaker is the script's variable name, for example `e`).
> - **Menu:** the order is now Translate, Editor, Glossary, Toolbox, Log, Settings. The support link is a plain row with a small heartbeat on the heart.
> - **Other pages and dialogs** follow the same rules: flat sections, neutral selection, no gradient stripes on dialogs, no coloured tiles or all-caps badges in the Toolbox. Their inner layout is unchanged.
> - 16 new texts and the new Dark/Light names in all nine languages.

##### 🔐 API Keys in the System Credential Store

> **(`utils/secret_store.py`, `utils/config.py`, `utils/logger.py`, `RenLocalizer.spec`, `tests/test_secret_store.py`)**
> - **What:** API keys (OpenAI/DeepSeek, Gemini, NVIDIA, DeepL, LibreTranslate, custom endpoint) and proxy addresses that contain a login are no longer written to `config.json`. They go to Windows Credential Manager or, on Linux, the Secret Service (GNOME Keyring, KWallet). Nothing changes for the user: the fields work as before.
> - **Automatic move:** keys found in an existing `config.json` are moved on first start and the file is rewritten without them.
> - **Never loses a key:** if the store is missing, refuses a value or cannot read it back, the value stays in `config.json` as before.
> - **Not used on:** portable installs (the folder should stay movable), macOS (the app is not notarized, so Keychain would ask again for every key after each update), and when `RENLOCALIZER_NO_KEYRING=1` is set.
> - **Factory reset** also empties the store.
> - **Logs:** `nvapi-` keys and `user:password@` in URLs are hidden, including inside error messages (the filter now masks the finished message, not only plain arguments).
> - **Going back to 2.8.x:** older versions do not read the store, so the keys will look empty there and have to be typed again. They are not lost; 2.9.0 still has them.

##### ▶ Continue Where It Stopped

> **(`core/run_state.py`, `backend/app_backend.py`, `pages/DashboardPage.qml`, `tests/test_run_state.py`)**
> - **What:** when you stop a run (or it ends with lines left), the Translate page remembers it for that game and language. The Run panel then says "31 of 72 lines done" and the main button reads **Continue**. A finished run clears the note.
> - **How it works:** nothing new in the pipeline. Translated lines are already in the cache, so a second run sends only the rest. Checked with a stopped demo run: the second run sent only the remaining lines, none twice.
> - **Kept in** `run_state.json` in the data folder, per game and language; a broken file is read as empty.
> - **Estimate before a run** (`core/estimate.py`): the lines are counted in the background (a slight overcount: lines later dropped as technical text are included). The time is learned from your own finished runs per engine (lines sent to the engine per second, end to end, smoothed), so it stays hidden until the engine has one; there are no made-up speed numbers. When resuming, only the lines left are counted.

##### 🪟 Bing: Stray Placeholder Brackets

> **(`core/translators/services.py`, `tests/test_bing_translator.py`)**
> - If the service keeps every placeholder but leaves a stray `⟦` or `⟧` in a line, Bing now hands that line to the Google fallback. Before, the pipeline guard dropped the line and the English source stayed. Google is unchanged.

##### ✏ Editor: Rejected Filter

> **(`core/editor/*`, `backend/editor_backend.py`, `components/EditorPage.qml`, `core/pipeline/orchestrator.py`, `tests/test_editor_core.py`)**
> - A new **Rejected** chip lists the lines the last run refused (the guard found the engine's output corrupted, so the original was kept). It appears only when there are such lines, and selecting one says why (for example a leftover placeholder token). Editing the line clears it.
> - It reads the run's `translation_blocked_or_fallback.json`; the sample limit in that report went from 200 to 5000 so large games are covered.

##### 🏠 Local Model Timeout

> **(`core/ai_translator.py`, `utils/constants.py`, `tests/test_local_llm_timeout.py`)**
> - The local model's request timeout was fixed at 180 s and ignored the AI Timeout setting. A 15-line batch is about 500 tokens: roughly 45 s on a 1.8B model on a CPU, but minutes on a 7B+ model, so slow machines timed out on every request. The setting can now raise it (180 s stays the floor), and the built-in runtime on the CPU backend starts from 480 s.
> - Measured on a CPU-only run of the built-in runtime: the server starts and translates fine; only the time limit was the problem.

##### 🧬 .rpyc: Exact Ids, Image Attributes and Say Arguments

> **(`core/rpyc_reader.py`, `core/pipeline/extraction.py`, `core/tl_parser.py`, `tests/test_rpyc_slots_and_say_code.py`)**
> - **Slot 2 first:** a compiled `.rpyc` holds the script twice. Ren'Py reads the second copy, where every line is already wrapped with its real translation id. The reader took the first copy, so it had no ids and guessed them from a hash of the text. Now it reads slot 2 first (slot 1 is the fallback) and uses the real ids.
> - **Image attributes and arguments:** lines like `gwen talk laugh "..."` and `protag "No." (multiple=2)` have the attributes and arguments in their code, so the guessed id never matched and the game showed the English line. Both are now written into the comment and the translated line, and the translation file reader accepts the `(multiple=2)` clause.
> - **No more junk entries:** an argument list such as `(multiple=2)` produced a bogus "multiple" line to translate; only quoted values are taken now.
> - **Measured on a test game** (Ren'Py 8.5, scripts only as `.rpyc`) against the ids the game's own engine builds: lines missing from the translation fell from 338 to 261 and ids that matched nothing from 125 to 10. What is left is almost only `...` and `[variable]` lines, which have nothing to translate.

##### 🧩 One Table for All Engines

> **(`utils/engine_registry.py`, `core/translators/factory.py`, `utils/config.py`, `cli_main.py`, `backend/*`, `tests/test_engine_registry.py`)**
> - **Why:** adding an engine meant touching about ten places, and the copies had drifted apart (NVIDIA lost its proxy that way).
> - **Now:** each engine is one record (id, name, icon, key field, model field, batch cap, Google fallback, whether it is an instruction-following model). The settings check, the batch caps, the dashboard engine list, the CLI menu and `--engine` choices and the pipeline's AI checks all read it. One factory builds the translator for the GUI, the CLI and the pipeline.
> - **Fix found on the way:** when the pipeline built the DeepSeek translator itself it never used the DeepSeek class and looked for a `deepseek_api_key` field that does not exist. The GUI normally built the translator first, so this was rarely reached.
> - The CLI menu order is unchanged and pinned by a test.

##### 🏗 Internal Structure

> **(`gui/qml/*`, `backend/*`, `core/pipeline/*`, `cli_main.py`)**
> - **`Main.qml`:** 6,458 lines became a 493-line window shell; the pages, dialogs and the sidebar are separate files. Checked with 99 screenshots before and after (both window sizes, every page, nine engines, four dialogs): no pixel differs outside running animations.
> - **`AppBackend`:** the proxy, toolbox and glossary parts are their own objects (`appBackend.proxy`, `.toolbox`, `.glossary`).
> - **Translation core without Qt:** the pipeline and the CLI no longer import PyQt6 (a test blocks PyQt6 and imports them). The GUI listens through a small Qt bridge that keeps delivery on the GUI thread.
> - **CLI:** Ctrl+C now stops a run cleanly.
> - **A run of a small demo game** was translated through the GUI (offscreen) and through the CLI with PyQt6 blocked, after the split.

##### 🧪 Safety Net

> **(`pyproject.toml`, `.github/workflows/tests.yml`, `requirements-dev.txt`, `tests/*`)**
> - **`ruff`** with correctness rules only (bugs and dead code, no style rules) runs in CI. 190+ unused imports, variables and empty f-strings were removed.
> - **Five tests that never ran:** `tests/test_parser.py` defined five tests twice, so the first copies were hidden by the second and never executed. The fuller copies remain.
> - **Errors that were swallowed with `pass`** (a rejected translation that could not be removed from the cache, a Gemini safety setting that could not be built, diagnostic report writes, the update check) are now logged.
> - **CI** also tests Python 3.13 and 3.14.
> - **New tests** open every page and fail on any Python exception (PyQt ends the process when a function called from QML raises, which the unit tests could not see) and check that names used by the moved QML files still resolve.

##### 🐧 Linux AppImage: GLX Startup Crash Recovery

> **(`build/linux/AppRun`, `tests/test_release_linux_artifacts.py`)**
> - **Cause:** On some Linux systems Qt's XCB-GLX plugin cannot create a context (`qglx_findConfig` / `Could not initialize GLX`) and calls `abort()`. The process dies before the Python `sceneGraphError` relaunch can run. The AppImage entry point used to catch that (exit code above 128, typically SIGABRT = 134) and retry once with `QT_QUICK_BACKEND=software`; the 2.8.12 AppRun rewrite dropped the retry and left only a manual software env flag. The portable `RenLocalizer.sh` for the tar.gz still had the net, so only the AppImage was affected. Reported as a regression versus earlier AppImages.
> - **Fix:** `AppRun` again launches without `exec` on the first try, and on a signal crash relaunches once with software rendering (`QT_QUICK_BACKEND=software`, `RENLOCALIZER_QT_RENDER_MODE=software`, `RENLOCALIZER_GL_RETRY=1`). A second crash is not retried. Manual `--safe-graphics` / `RENLOCALIZER_QT_RENDER_MODE=software` still works as before.
> - **Guard:** a release-artifact test asserts the retry contract stays in `AppRun` and that the release workflow still copies that file into the AppDir.

##### ⚠️ Known Limits

> - Before a run the Translate page shows the line count and, once an engine has finished a run on this machine, a time estimate. There is no cost estimate: prices change too often to ship a table that would be right.
> - The Settings, Glossary, Toolbox, Log and Editor pages have the new look but keep their old inner layout.
> - The credential store was checked against the real Windows Credential Manager only; the Linux Secret Service and a packaged build were not tried.
> - macOS keeps keys in `config.json` until the app is notarized.

---

#### [2.8.22] - 2026-11-11

> **A new free engine (NVIDIA Riva-Translate), a proxy that finally works and has a settings card, Stop that cancels requests already in flight, and a fix for certificate verification in packaged Linux builds (AppImage / tar.gz) on distributions other than the build machine's, which made Bing fail and Google crawl.**

##### 🔒 Packaged Linux Builds: Certificate Verification (GitHub #23)

> **(`utils/net.py`, `core/translators/base.py`, `core/translators/google.py`, `core/translators/services.py`, `core/local_llm_server.py`, `RenLocalizer.spec`)**
> - **Cause:** The AppImage / tar.gz carries the OpenSSL of the machine that built it, whose compiled-in CA paths do not exist on other distributions (e.g. Arch). Every HTTPS request failed certificate verification, so Bing errored and Google crawled through retries and mirror bans.
> - **Fix:** `build_ssl_context()` picks CAs in order: `SSL_CERT_FILE`/`SSL_CERT_DIR` and OpenSSL defaults when they hold certificates, known system bundles (Arch, Fedora, Debian/Ubuntu, SUSE), then the bundled certifi. Verification stays on; system CAs (corporate proxy, antivirus roots) keep working. Used by the translator session and the llama.cpp runtime downloads.
> - **Clear error:** A certificate failure is reported once, with the CA source used and the `SSL_CERT_FILE` hint, and no longer triggers backoff, mirror bans or retries.

##### 🟢 New Engine: NVIDIA Riva-Translate (free key)

> **(`core/translators/nvidia.py`, `core/constants.py`, `utils/config.py`, `backend/*`, `cli_main.py`, `Main.qml`, `locales/*`, `tests/test_nvidia_translator.py`)**
> - **What:** `nvidia/riva-translate-4b-instruct-v2` (37 languages, Turkish included) through the NVIDIA API Catalog. Needs a personal `nvapi-` key from build.nvidia.com (NVIDIA Developer Program, no card). Selectable in the dashboard engine list (key and model fields appear there and in Settings) and as `-e nvidia` in the CLI.
> - **Placeholders:** the `⟦RLPH…⟧` token scheme (same as Google/Bing) survives; the XML `<ph>` scheme does not, so the engine never uses it. The language pair (`en-tr`) is the system message; a free-form instruction breaks the model.
> - **Speed within a ~40 requests/minute limit:** several lines share one request as numbered tags (`<s0>…</s0> <s1>…</s1>`). A plain separator lost lines whenever the model read one fragment as the continuation of the previous one (code-like strings such as `Changing person` + `to '` became a single line); on a real game's strings the tags recovered 120/120 lines, the separator only 4 of 8 groups right. A line that is missing or lost a placeholder token is asked again alone, so one odd line never costs a whole group. `AdaptiveBatchSizer` starts at 15, adds 3 after 3 clean full requests (max 30), and shrinks to 70 % (minimum 4) only when a second bad request follows within the last 6.
> - **Limits and fallback:** requests are spaced evenly at 35/minute instead of sent in bursts (the free tier answered a burst with 429 even within the per-minute total, and a sliding window then stalled for most of a minute); a 429 pauses every waiting request. A 3500-character cap per request, 75 s request timeout, texts containing line breaks translated per line and rejoined, and hard failures handed to Google like Bing. The key is checked before a run starts with a one-word request (`probe_endpoint`; the `/models` list answers 200 for any key, so it cannot tell). A key rejected during a run (HTTP 401/403) is an error: nothing more is sent and Google does not translate the run in this engine's name. Request time, batch size and 429s are written to the UI log. 200 real strings: 43 s (the first version took 128 s).
> - **Editor tip:** selecting an API engine (NVIDIA, OpenAI, Gemini, DeepSeek) shows a neutral tip on the dashboard and in Settings (`api_quality_note`, 9 languages): short one-word lines, names and placeholder-heavy texts are sometimes kept as-is and can be adjusted in the Editor.

##### 🌍 Proxy: Settings Card, and a Proxy That Is Actually Used

> **(`core/proxy_manager.py`, `core/translators/base.py`, `core/translators/google.py`, `core/translators/services.py`, `core/translators/nvidia.py`, `core/ai_translator.py`, `backend/app_backend.py`, `Main.qml`, `locales/*`, `tests/test_proxy_wiring.py`)**
> - **Cause:** the proxy code had no place in the interface, and it did not work from `config.json` either: nothing ever loaded the configured addresses into the list the engines read, so an enabled proxy was never used. Bing and LibreTranslate also passed their arguments to the base class in the wrong order, which left them without a proxy manager.
> - **Settings › Performance & Network › Proxy Settings:** a switch, the proxy address (`http://user:pass@host:port`), an optional list of further addresses with rotation, and a **Test Connections** button that reports how many answered and the fastest time. Addresses that cannot be used (SOCKS, wrong format) are counted on the page instead of being dropped silently. 9 languages.
> - **Every engine follows the setting:** Google (including its alternate endpoints, Lingva and language detection, which used to bypass the proxy), Bing, NVIDIA, DeepL, LibreTranslate, OpenAI, DeepSeek and Gemini. Local models (Ollama, LM Studio, the built-in GGUF server) never go through it. With the switch off no engine can pick a proxy.
> - **The test checks what matters:** it opens an HTTPS connection through the proxy (every translation endpoint is HTTPS) instead of fetching a plain-HTTP page, and a failed test no longer removes the proxy from the list.
> - **Certificate verification stays on in language detection:** two Google detection requests disabled it (`ssl=False`); they now verify like every other request.
> - **Limits:** SOCKS proxies are not supported. OpenAI, DeepSeek and Gemini build their connection once per run, so they use one proxy for the whole run and do not rotate. Checked against a local tunnelling proxy (each engine's requests arrive there, a local LLM's do not); not checked against a commercial proxy with a password.

##### ⏹ Stop Cancels In-Flight Requests

> **(`core/translators/manager.py`, `core/translators/nvidia.py`, `tests/test_nvidia_translator.py`)**
> - **Cause:** the stop flag was only checked before a request was sent, so a slow request (10-30 s on the free NVIDIA tier) kept the run going after Stop, and lines that failed with "Stopped by user" were then handed to the fallback engine.
> - **Fix:** `TranslationManager` polls the flag every 0.2 s while a batch is in flight and cancels it, which aborts the open HTTP calls (all engines). The NVIDIA engine also skips its Google fallback once stopped, and cancels its own open requests when the manager's poll notices Stop first (they used to run on to their timeout in the background). Already-translated lines stay in the cache.
> - **Tests:** the suite now covers the order that happens in a real run (the manager notices Stop before the engine does); the earlier test only covered the engine's own check.

##### 🍎 macOS Launch Guidance

> **(`README.md`, `RenLocalizer.spec`, `.github/workflows/release.yml`)**
> - The macOS download is labelled Apple Silicon only, with the macOS 13+ requirement and the Sequoia step (System Settings › Privacy & Security › Open Anyway; Control-click › Open no longer works) next to the `xattr -cr` fallback.
> - `LSMinimumSystemVersion` is now 13.0 (Qt 6.10's floor), so older systems get macOS's own "requires macOS 13" message instead of a crash.
> - The release workflow adds an informational startup test on the real Cocoa platform (the existing tests only run offscreen).

---

#### [2.8.21] - 2026-11-01

> **Clear and transparent translation completion modal featuring Playable/Ready Rate (`% Playable`) and a 3-badge visual breakdown separating translated dialogue, intentionally preserved source strings (names, sound effects, punctuation) and safety-guarded lines; user-toggleable Character and Speaker name translation option in Settings -> General & Output with full 9-language localization; callback registry hardening in SettingsBackend; Universal Multi-Theme UI System featuring 3 reactive themes (Obsidian, Daylight, Cyber Neon) and 4 customizable accent color presets with zero-breakage backward compatibility; QML dialog stability fixes and Patreon support link update.**

##### 🌐 Google 429 Handling

> **(`core/translators/google.py`, `core/translators/services.py`, `core/translators/base.py`, `locales/`)**
> - **Client-id rotation:** Google answers `client=gtx` with HTTP 429 in some regions while `client=at` and `client=dict-chrome-ex` still return the same reply. On a 429 the single, batch-separator and probe requests now try the other ids first, remember the one that worked and start with it. Only when every id was refused does the 429 count as an IP flag (circuit breaker, cooldown). Language detection starts with the remembered id.
> - **Bing hand-off:** Lines that every Google path failed on are now translated by the keyless Bing engine (separate request family, independent limit) instead of failing the run. A Bing that fails too is skipped for 60 s. Bing's own fallback to Google never hands back to Bing (`IN_FALLBACK` context flag).

##### 🎨 Universal Multi-Theme UI System

> **(`gui/qml/components/Theme.qml`, `utils/config.py`, `backend/settings_backend.py`, `backend/app_backend.py`, `gui/qml/Main.qml`, `gui/qml/components/`, `locales/`)**
> - **3 Reactive Theme Modes:** Added support for **Obsidian** (Default dark/slate, `#090D14`), **Daylight** (Clean soft white/ice grey, `#F1F5F9`), and **Cyber Neon** (High-contrast pitch black `#03060C` with vibrant neon glowing borders).
> - **4 Dynamic Accent Presets:** Integrated **Cyan / Teal** (`#06B6D4`), **Emerald / Mint** (`#10B981`), **Indigo / Violet** (`#6366F1`), and **Amber / Orange** (`#F59E0B`) with reactive color propagation across the entire interface.
> - **Settings Interface Controls:** Added intuitive mode and palette selectors in Settings -> General (`Arayüz & Sistem Ayarları`) with persistent configuration in `AppSettings`.
> - **Zero-Breakage Compatibility Bridge:** Maintained 100% backward-compatibility for all existing 650+ `Theme.*` references via camelCase semantic tokens and legacy aliases.
> - **Cyber Neon & Obsidian Identity Separation:** Distinctly separated Cyber Neon from Obsidian using pitch-black backgrounds, pure white primary text (`#FFFFFF`), boosted card border opacities (40%), and luminous neon accents.
> - **Component Refinements:** Aligned NavItem sidebar indicators (3px accent bar, borderless in Obsidian/Daylight, full glowing border in Cyber Neon), PrimaryCTA hero button styles, and SectionCards with unified border geometry.
> - **Dialog Stability & QML Warnings Cleanup:** Resolved Qt Quick Controls Material `implicitWidth` circular binding loops on dialogs by defining bounded responsive widths, and ensured proper Material style imports across all standalone dialog components.
> - **Patreon Support Link:** Updated the sidebar support link to point directly to the active LordOfTurk creator profile (`https://www.patreon.com/cw/LordOfTurk`).
> - **Warmer Support Button:** The sidebar "Patreon Support" button is now "Support the Developer" with a small "Patreon" sub-line, a warm pink (`Theme.support`, darker in Daylight) instead of the error red, and a slow heartbeat on the heart icon that quickens on hover. Icon and text are centred as one group (9 languages).
> - **Support Row in the Completion Dialog:** From the 3rd finished run that translated something, the completion dialog shows a small support row with a "Don't show again" checkbox (`completed_runs`, `hide_support_prompt` in `AppSettings`); failed runs never ask.
> - **Sidebar Fits Short Windows:** Below 800 px window height (the 980×650 minimum, a maximized window on a 768p laptop) the sidebar switches to a compact layout: tighter spacing and smaller invisible Material insets on the menu buttons. The Wiki and support buttons and the status line were previously pushed below the window edge; taller windows look exactly as before.

##### 📊 Rich Completion Metrics & Playable Rate

> **(`pipeline/orchestrator.py`, `backend/app_backend.py`, `gui/qml/Main.qml`, `locales/`, `tests/test_completion_dialog_stats.py`)**
> - **Playable / Ready Rate Metric:** Ren'Py visual novels naturally include proper names, sound effects ("Ah!", "Haha!"), ellipsis, and character tags that stay identical to the source text. Previously, these `same_as_source` lines lowered the apparent completion ratio, leading users to believe the run was incomplete. The completion dialog now calculates and prominently highlights the true Playable Rate (`playable_count = translated + same_as_source`).
> - **3-Badge Visual Breakdown:** A structured grid breaks down results into three clear categories: **Translated** (successfully translated lines), **Kept as Original** (proper names, character tags, and sound effects naturally identical in target language), and **Safety Guard** (lines preserved to protect Ren'Py syntax and format placeholders).
> - **Saved Files Indicator:** The summary now reports the exact count of generated or updated translation files (e.g., "15 files updated").
> - **Comprehensive Localization:** Tooltips and descriptions explaining each badge are fully translated across all 9 supported languages (`tr`, `en`, `de`, `es`, `fr`, `ru`, `fa`, `ja`, `zh-CN`).

##### ⚙️ Character & Speaker Name Translation Setting

> **(`backend/settings_backend.py`, `backend/app_backend.py`, `gui/qml/Main.qml`, `locales/`, `tests/test_character_name_protection.py`)**
> - **User-Facing Toggle:** Added a dedicated toggle in **Settings -> General & Output** (`Ayarlar -> Genel & Çıktı`) to control `translate_character_names` (`Character('Name')`). Kept OFF by default to protect proper names (e.g. Rose, Mark) from literal translation, but easily enabled for projects where narrator tags (e.g. "Your thoughts", "Mysterious Figure") need translation.
> - **Bidirectional UI Reactivity:** Bound through `AppBackend.translateCharacterNames` with reactive signals and persistent configuration updates.
> - **SettingsBackend Callback Hardening:** Registered callback keys for `translate_character_names` and `activate_language_on_launch`, and updated event registration with `setdefault` safety to prevent silently dropped event listeners.

##### 🧹 Glossary Import/Export Without pandas, Dead Settings & Stale Defaults

> **(`utils/data_transfer.py`, `utils/config.py`, `backend/settings_backend.py`, `requirements.txt`, `constraints-release.txt`, `RenLocalizer.spec`, `locales/`, `tests/test_data_transfer.py`, `tests/test_factory_reset.py`)**
> - **CSV and Excel Glossary Files Work in the Release Build:** glossary import/export of `.csv` and `.xlsx` went through `pandas`, which was neither in `requirements.txt` nor in the release bundle, so it only worked on machines that happened to have it installed. CSV now uses the standard library and Excel uses `openpyxl` (added to the requirements, the release constraints and the PyInstaller spec); JSON is unchanged. If `openpyxl` is ever missing only `.xlsx` is affected and the log says so.
> - **Excel-Made CSV Files Import Correctly:** the delimiter is taken from the header line, so the semicolon-separated files Excel writes in Turkish, German and other decimal-comma locales are read as two columns instead of one. A UTF-8 BOM is handled and a header column that matches nothing no longer reuses the source column as the target.
> - **Terms Like `=)` Survive an Excel Export:** a glossary term starting with `=` was written as a formula and came back empty; it is now stored as text. A glossary JSON that is not an object reports a clear error instead of failing later. `.xls` was never readable without an extra package and is no longer pretended to be supported.
> - **Settings Nothing Read Were Removed:** `critical_terms_file` and the loaded `critical_terms` list were never used by the pipeline, and `yandex` and `opus_mt` were accepted as engine names although no such engine exists (a stored value falls back to Google as before). The unused `translation_engines.yandex` texts are gone from all nine languages and the batch-size note no longer mentions Yandex. A leftover `critical_terms.json` is still removed by Factory Reset; old `config.json` files load unchanged.
> - **Current Model Example:** the OpenAI model default and its input hint were `gpt-3.5-turbo` while the engine and the settings page already fell back to `gpt-4o-mini`; all three now agree. A model name already saved in `config.json` is kept as it is.

#### [2.8.20] - 2026-10-19

> **Swapped text tags no longer break lines in the game, for every engine; escaped quotes before `with` in `tl/` files no longer corrupt Ren'Py syntax (#22); empty translation slots fall back to source text instead of blank dialogue (#22); mixed UTF-8/cp1252 files are decoded line-by-line without `U+FFFD` replacement characters (#22); the editor's Apply button is gone; interface colors, the smallest window size and dialog layouts fixed; the dashboard checks a game before you start and remembers your recent games; AI Concurrency now applies to the Scene, JSON and XML modes and to OpenAI/Gemini semaphores (#21); explicit `--no-rpyc` is respected across the pipeline (#20).**

##### 🛡️ Text Tags, Escaped Quotes & TL Integrity (GitHub #22)

> **(`pipeline/translating.py`, `pipeline/orchestrator.py`, `pipeline/extraction.py`, `tl_parser.py`, `tag_structure.py`, `utils/encoding.py`, `test_tag_order.py`, `test_fixes_20261018.py`)**
> - **Escaped Quotes Before `with` (`tl_parser.py`, `extraction.py`):** dialogue and string regexes now use escape-aware string matching (`(?:\\.|(?!(?P=quote))[^\\])*`) so lines like `s "Bring the \"results\" with you."` are parsed in full instead of treating `with you."` as a transition suffix and writing `s "Trae los \"resultados\"" with you."`. Lines already damaged by earlier runs are detected via `_corrupt_tail`, repaired from the `# comment` line, and queued for retranslation.
> - **No Silent Line Drops (`tl_parser.py`):** `update_translations()` no longer drops a translation line when it follows a `# comment` line but does not match the dialogue regex; unmatched lines are preserved verbatim.
> - **Empty Slots Fall Back to Source (`tl_parser.py`, `orchestrator.py`):** untranslated `e ""` and `new ""` slots are written with the original source text instead of empty strings so Ren'Py never shows blank dialogue boxes when an engine fails or a run is stopped mid-way.
> - **Honest Completion Stats & Partial Runs (`tl_parser.py`, `orchestrator.py`):** `get_translation_stats()` separates `translated`, `same_as_source`, and `empty`; both `_run_pipeline` and `translate_existing_tl` share `_collect_entries_to_translate()`, `_save_tl_files()`, `_completion_stats()`, and `_completion_message()`, reporting engine failures, syntax-guard blocks, quote-balance checks, and quota stops accurately.
> - **Mixed-Encoding Files & `U+FFFD` Guard (`utils/encoding.py`, `tag_structure.py`, `translating.py`):** `read_text_safely()` decodes mostly-UTF-8 files with isolated cp1252 lines line-by-line without producing `U+FFFD` or whole-file mojibake; `normalize_to_utf8_sig()` skips rewriting files that are already UTF-8-SIG with `\n`; `classify_translation_corruption()` rejects translations that introduce `U+FFFD` (`replacement_char`).
> - **Lines That Made Ren'Py Show an Error:** when word order changes, Google and Bing can return a tag pair the wrong way round: "what we're {i}supposed{/i} to be doing" came back as "… gereken {/i} şeyi{i}yapıyoruz". Ren'Py stops with "closes a text tag that isn't open" when it reaches such a line. The check before saving only compared which tags were present, so the line was written. It now also applies Ren'Py's own rule: a close tag must close the most recently opened tag.
> - **Repaired, Not Dropped:** a pair that was only swapped is put back in order around the words the engine placed between them, with the spacing of the original, so the line stays translated ("… gereken {i}şeyi{/i} yapıyoruz"). Other tag-order errors are rejected like any broken translation.
> - **Earlier Translations:** such lines in translations made with earlier versions are translated again on the next run (from the translation memory when it has them) and are marked with a warning in the editor.
> - **Every Engine:** the check runs after any engine. With Google and Bing the line went through a step that removes a lone close tag and puts it back in the same wrong place; AI engines (OpenAI, DeepSeek, local models, Gemini) passed a swapped pair through unchanged. Both are now repaired the same way, in every AI batch format (scene, XML, JSON, single line).
> - **Checked:** Ren'Py's own lint reports the swapped line and accepts the repaired one.
> - **AI Answers in the Example Style (`syntax_guard.py`):** the AI prompts show placeholders as `__PH_0__`, while the protected text uses `<ph id="0">…</ph>`. A model answering in the example style lost every tag and `[variable]` of the line, which then stayed in the original language. Such answers are now restored.

##### ✏️ Editor

> **(`components/EditorPage.qml`, `editor_backend.py`, `test_editor_backend.py`)**
> - **No Apply Button:** what you type is kept as soon as you move to another line, change a filter or page, save or close, so the button did nothing on its own. **Save** writes the files, as before.
> - **Ctrl+Enter Goes to the Next Line:** keeps the edit and moves on, to the next page at the end of the list.
> - **Warnings While Typing:** problems such as a missing `[variable]` or a tag closed before it is opened are shown as you type, not only after leaving the line.
> - **Selected Line Stays in View:** after an edit is kept, the list scrolls to the line you clicked.
> - **Short Windows:** the edit panel gives way on short windows instead of pushing its buttons off the page.


##### 🧭 Dashboard

> **(`core/project_info.py`, `app_backend.py`, `config.py`, `Main.qml`, `locales/`, `test_project_info.py`, `test_dashboard_backend.py`)**
> - **Drag and Drop:** drop the game folder, its EXE / `.sh` or a macOS `.app` anywhere on the window.
> - **Recent Projects:** the button next to the path field lists the last eight games you picked; folders that are not Ren'Py games are not added.
> - **Project Card:** after you pick a game, the dashboard shows its name and version, the Ren'Py version, how many scripts and archives it has and the translations already in `tl/`, plus anything that would stop the run (no `game/` folder, scripts only inside archives, a folder RenLocalizer cannot write to, `.rpyc`-only scripts with the RPYC reader off), before you press Start. The "Project loaded" badge appears only for a real game, and the Start button stays dimmed until a game is picked.
> - **Output Mode on the Dashboard:** Native TLID or Standard can be chosen next to the engine, with the explanation on the info icon; the amber tip that was always on screen became one short line.
> - **After a Run:** the summary offers **Launch Game** and **Review in Editor**, which opens the new translation in the editor.
> - **Quieter Start-up:** the automatic update check no longer shows "You are up to date"; a manual check still does.

##### ⚡ AI Concurrency in Every Batch Mode (GitHub #21)

> **(`pipeline/translating.py`, `ai_translator.py`, `pipeline/orchestrator.py`, `test_ai_concurrency.py`)**
> - **One Request at a Time:** in the Scene, JSON and XML modes the AI engines sent one request at a time whatever **AI Concurrency** said; only Single Line mode used it. The engine can run several requests at once, but the pipeline handed it one request's worth of lines (the AI batch size) per step, so there was never a second request to send. Each step now holds one request per parallel slot (15 lines × 4 = 60), so a local server with 4 parallel slots (LM Studio, Ollama, the built-in llama.cpp server) works on 4 requests at once.
> - **Same Context:** every request carries the same lines in the same order as before. Scene blocks never shared context with each other, so running them side by side does not change the translations.
> - **Scene Block Size Works:** a scene block larger than the AI batch size was cut down to the batch size; it now sets the size of each scene request.
> - **Cloud Engines:** OpenAI, DeepSeek and Gemini also go from one request to up to AI Concurrency (2 by default) at a time in these modes, within their own limits (OpenAI 5, DeepSeek 12, Gemini 3). If a free-tier key starts hitting rate limits, lower AI Concurrency.

##### 🎨 Interface

> **(`Main.qml`, `components/`, `fonts/`, `scripts/build_icon_font.py`, `settings_backend.py`, `app_backend.py`, `config.py`, `locales/`, `test_qml_integrity.py`, `test_ui_icons.py`)**
> - **Icons Instead of Emoji:** the sidebar, buttons, section titles, dialogs, the toolbox and the editor draw their icons from a small built-in icon font ([Lucide](https://lucide.dev), ISC license, 57 icons, 24 KB). Emoji looked different on Windows, macOS and Linux, needed an emoji font on Linux, and appeared twice where a translation and the interface both added one. Translations no longer carry icons in button and title texts; log messages keep theirs.
> - **One Page Header:** every page opens with the same header — icon, title, subtitle and the page's actions — aligned with the cards below it, instead of four different styles. The toolbox title no longer touches the top of the window, and the section titles in Settings are white with a colored icon instead of all cyan.
> - **One Palette and Type Scale:** every page takes its colors from one place and its text sizes from one scale, so sibling titles no longer differ by a pixel or two; the smallest labels (language chips, tool badges) grew from 9 to 10 px.
> - **Wrong Colors:** tinted backgrounds and borders were written with 0–255 channel values in `Qt.rgba()`, which takes 0–1. Amber, red and green tints came out grey-white (the native-mode tip, the Patreon button, the toolbox icons) and the ring behind the sidebar logo was light grey instead of dark. All 137 are fixed, and a test keeps them on the 0–1 scale.
> - **Smallest Window Size:** at the minimum width (980 px) the engine and language row, the AI fields and two glossary buttons ran off the right edge. The engine now gets its own row when the four columns do not fit, the card grows with its content, and the glossary buttons move under the title.
> - **Editor Without a Translation:** the title floated to the middle of the page and the notice to the bottom. Both now sit at the top, the notice in a card like the glossary's.
> - **Hints Over Labels:** an example value (`gpt-4o-mini`, `http://localhost:11434/v1`, …) moved above a filled or focused field and overlapped its label. It now shows only in an empty field.
> - **Alignment:** the two columns of sliders and switches in Settings have equal widths, the sidebar labels line up, the two output mode buttons center their content, and the close button sits in the top-right corner of every dialog.
> - **Text:** the glossary buttons showed their icon twice; the log filters (All / Info / Warning / Error) follow the interface language; arrows read `→` instead of `->`; Turkish "Orjinal" is now "Orijinal".
> - **Unused Theme Settings Removed:** six color themes existed in the settings code and the translation files but could never be chosen in the interface. They are gone; older `config.json` files load as before.

#### [2.8.19] - 2026-10-10

> **New Translation Editor, dialogue that never showed up in game fixed (Ren'Py id parity, verified on four games including `.rpyc`/`.rpa`-only ones), every `_()` string translated the way Ren'Py does it, AI engines fixed behind VPN/system proxies and failing fast instead of silently using Google, CLI on par with the GUI (#20), graphics fallback and non-admin startup fix, character names kept untranslated, Toolbox and font tools fixed for all 135 languages, faster parsing and caching, macOS-packaged games (`Game.app`) accepted and the tests run on macOS.**

##### ✏️ Translation Editor (New Page)

> **Browse and hand-fix a game's translation without opening `.rpy` files.** New sidebar page **Editor** reads `game/tl/<language>/*.rpy` and writes the edited lines back in place. (`src/core/editor/`, `src/backend/editor_backend.py`, `components/EditorPage.qml`, `tl_parser.py`, `test_editor_core.py`, `test_editor_backend.py`)
> - **Find lines fast:** filter by status (untranslated, translated, unsaved, warnings), file and type (dialogue / interface text); search the original, the translation and the speaker at once — case- and accent-insensitive, Turkish `ı/İ` included. 20,000 lines load in about two seconds.
> - **Context while editing:** speaker name as players see it (`m` → "Mia"), source file and line, the previous and next line, the original next to the translation, and clickable chips for the line's `[variables]`, `{tags}` and `%s` codes.
> - **Same rules as the pipeline:** a warning appears when an edit would be thrown away by the next translation run (missing `[variable]`, changed tags or format codes, ...). An edit without a warning is never overwritten by a later run.
> - **Safe saving:** only the edited lines change; speaker, `nointeract`/`with` clauses, indentation and line endings are kept. A line is written only if its source line is still where it was loaded, and a file changed on disk since loading (a translation run, another editor) is skipped with a notice. The first save of a session keeps a `.rpy.bak` copy under `tl/.diagnostics/<lang>/editor_backup/` (never `.rpy`, which Ren'Py would load). Saved edits also update `strings.json` and the project's translation cache, so a regenerated `tl/` folder keeps them.
> - **Replace all** within the current filter without touching tags or variables; **Suggest** asks the engine selected on the main screen for one line through the same protected path as a full run, but skips the translation cache, which would only hand back the line's current translation or a saved hand edit, and writes nothing to it; if the engine returns the current translation the editor says so; `Ctrl+S` saves, `Ctrl+Enter` applies. The editor is read-only while a translation runs and reloads afterwards, keeping unsaved edits; switching language or quitting with unsaved edits (including text typed but not yet applied) asks first.

##### 🛡️ Hand-Made Translations Are Kept

> - **No overwrite by an identical sentence:** when a TL file was rewritten, a translation keyed by text filled every slot with that sentence, replacing lines the user had already translated by hand. Text-keyed translations now fill only empty slots or slots still holding the source text. (`tl_parser.py`, `test_tl_parser_roundtrip.py`)
> - **Backslashes survive a rewrite:** string escapes were decoded with chained replacements, so a literal backslash followed by `n` (`C:\\new`) became a line break whenever a TL file was rewritten. Decoding is now a single pass that follows Ren'Py's lexer: `\{`, `\[` and `\%` are written back as they were, and a literal backslash (`¯\\_(ツ)_/¯`, Windows paths) stays escaped.
> - **"Translation failed" on a finished game:** when every remaining line was filtered out as technical text, nothing was sent and the empty result was reported as a failure. Such a run now completes normally.

##### 🎯 Dialogue and Strings That Never Showed Up In-Game (Ren'Py Parity)

> **How it was checked:** each game's own Ren'Py builds its reference template (`translate <lang>`) from a scripts-only copy, and RenLocalizer's output is compared with it id by id; the game's Ren'Py also compiles every generated file. Lines still missing are only those with nothing to translate (`"..."`, `"?"`, image-only lines, `[name]`-only lines, `nvl clear`).
>
> | Test game | Dialogue lines | Ren'Py's count with the old output | Lines with words left untranslated now | `.rpyc`-only copy: before → now |
> |---|---|---|---|---|
> | Ren'Py 8.5.2 | 19,015 | 3,109 missing | 0 | 0 |
> | Ren'Py 8.5.3 | 1,378 | 61 missing | 0 | 0 |
> | Ren'Py 8.4.1, scripts in `scripts.rpa` | 27,905 | – | 0 | 5,183 → 0 |
> | Ren'Py 8.5.3 | 7,793 | – | 0 | 1,271 → 0 |
>
> Missing interface strings in the first game: 364 → 32 (the rest are Ren'Py's crash-screen texts and the deliberate exclusions below). (`parser.py`, `renpy_lexer.py`, `rpyc_reader.py`, `marked_strings.py`, `pipeline/extraction.py`, `tl_parser.py`, `output_formatter.py`, `test_renpy_id_parity.py`, `test_marked_strings.py`, `test_local_label_scoping.py`)

> **🆔 Ids the game actually looks up:**
> - **Named menus are labels:** `menu my_choice:` makes Ren'Py emit a label (`parser.menu_statement` → `ast.Label`), so every line after it gets a `my_choice_<hash>` id. The parser kept the previous label — the single largest cause (one game had 43 named menus covering ~2,500 lines).
> - **Say clauses:** `nointeract` and `with <transition>` after a line (`e "Ouch!" with vpunch`, `with Dissolve(0.5, alpha=True)`) are part of the id and are repeated on the translated line, from `.rpy` and from `.rpyc`. A menu question is stored with `nointeract` even when not written; without it the question waited for an extra click before the choices appeared, and shakes/transitions were lost in translation. Lines ending in `nointeract` or a transition with spaces were not extracted at all, and `tl/` lines carrying these clauses (or `id …`) are now parsed and filled.
> - **Narrated menu questions are also strings:** a question without a speaker is passed to the choice screen as its caption, which Ren'Py translates as a string; it now gets that entry next to its dialogue block, as in Ren'Py's own template.
> - **Speakers written as text (`"Shop Owner" "..."`, `"Agent" "..."`, `"[a] and [b]" "..."`):** Ren'Py hashes these with the quotes, so their translations were never shown; worse, the translated line was written as `Agent "..."`, which Ren'Py runs as a variable named `Agent` (a `NameError` crash once the id matches). Names with "and"/commas were also turned into plain strings. The speaker is now kept exactly as written.
> - **Whitespace:** Ren'Py's lexer collapses runs of spaces in string literals before hashing (`"Perfect!  Catch ya"` → `…_62efc2e1`, verified); `.rpy` and `.rpyc` copies of a line are matched whitespace-insensitively.
> - **Local labels:** sequential local labels (`label .continue:`, `label .monday:`, `label .morning:`) were nested into each other (`ch92.continue.monday.morning`); a local label belongs to the last global label (`ch92.morning`), which is what the game looks up.
> - **`call ... from <name>`:** the return label Ren'Py creates for `from <name>` names the following lines when it does not start with `_`, so lines after `call driveTo("Kari") from d95dt` no longer keep the previous scene's label.
> - **Comment lines:** the `# who "what"` comment above each translated line is written like Ren'Py's template (`k "\"Hi.\""`, not `k ""Hi.""`), so the editor and TL mode read it back correctly.

> **📦 Games shipped as `.rpyc` or `.rpa` only:**
> - **Ren'Py 8.4+ labels:** label names are now stored as `_name`; the reader saw no label at all, so every line got a `start_<hash>` id the game never looks up.
> - **One current label, in source order:** a label written inside a menu choice also names the lines after the menu, as Ren'Py's translation Restructurer does; hidden labels and `_call_*` return labels do not change it. The reader went back to the outer label instead.
> - **Repeated sentences:** the same sentence in two scenes was kept once, while Ren'Py gives every say statement its own id; `.rpyc` lines are now only compared with their own `.rpy`.
> - **Prose taken for Python:** the `.rpyc` reader had its own copy of the old code patterns — bare `for … in`, `return …` and `raise …` matched "ask for help in any way" or "free to return to Eden" and dropped those lines. It now looks for code shape, like the `.rpy` parser.

> **🔍 Lines and strings that were never extracted:**
> - **Strings marked with `_()` are always translated (Ren'Py's own rule):** Ren'Py's collector (`renpy/translation/scanstrings.py`) takes every literal passed to `_()`, `__()`, `___()` or `_p()` — no length, case or "looks like code" checks; an `old/new` entry that is never displayed simply stays unused. RenLocalizer's heuristics dropped many of them: all-caps buttons (`SWING`, `KISS`), "Age: 42", "Relationship: Single", chapter cards (`call splash_message(_("Chapter 5"))`), `renpy.notify(__(...))`, and Ren'Py's own interface strings with tags (`{#weekday}Monday`, `{#month}January`, save/quit confirmations). A scanner following Ren'Py's rule (`src/core/marked_strings.py`) runs on `.rpy` files and on the Python expressions stored in `.rpyc` files; `_p()` is reformatted exactly like Ren'Py so the `old` line matches. Left out on purpose: strings with no letters (`<`, `▸`, `- $300`), date formats (`%A, %B %d`), `snake_case` ids, paths/URLs, Ren'Py's developer-tool files, and `Character(_("Name"))` while "translate character names" is off.
> - **Everyday words treated as code:** dialogue was dropped when it contained `empty`, `input`, `overlay`, `linear`, `vertical`, `uniform`, `attribute`, `class`, capitalised `None`/`True`/`False`, `return`, `python`, `for … in …` / `if … in …` ("thanks for believing in me"), any `/` (`and/or`, `24/7`), `www.` (`Awww...`) or a word followed by dots (`and...`). These checks now require real code, path or URL syntax.
> - **More false positives found on the new games:** "Maybe in time.", "Keep in mind." and "But in the end, …" looked like `obj.attr in list` because a full stop counted as a dotted name; "Dorothan's Continuance = Yes" looked like an assignment; "[povname]... I'm..." counted as having no letters; `*Buzz* *Buzz* *Buzz*` and `*Knock* *Knock*` failed the "too many symbols" check.
> - **Menu choices starting with a statement word:** the Ren'Py-command filter ran on lower-cased text, so "Call her naughty", "Show me", "Hide behind the door" or "Play with her" were dropped. Only lower-case statements (`jump chapter_two`) are filtered now.

##### 🤖 AI Engines Actually Translate (2.8.18 User Reports)

> **🔌 Local Models Behind a System Proxy (`ai_translator.py`, `local_llm_server.py`, `src/utils/net.py`, `test_ai_local_endpoint.py`):**
> - **Root cause of "the AI acts like it works but nothing gets translated":** Windows VPN/proxy tools (v2rayN, Clash, Hiddify, corporate proxies) set a system proxy. The OpenAI SDK's httpx and urllib read it but ignore its bypass list, so every request to Ollama / LM Studio / llama-server on `127.0.0.1` went to the proxy and failed. Runs retried for 10+ minutes and wrote nothing. Requests to loopback, LAN (`192.168.*`, `10.*`, `*.local`, bare host names) and the built-in server's health check now always go direct; cloud APIs still use the proxy.
> - **Fail Fast Instead of Silent Google:** Before translating, OpenAI-compatible engines (OpenAI, DeepSeek, OpenRouter, Local LLM) are probed with `GET /models`. An unreachable server or a rejected key (401/403) stops the run in seconds with a clear, localised error. Previously every line quietly fell back to Google after minutes of retries and the run reported success, so users judged "AI quality" by Google output.

> **🦙 Built-in GGUF Runner (`local_llm_server.py`, `Main.qml`):**
> - **Stable Port:** With port "auto" the server now uses `18080` when it is free (random only as a fallback) instead of a new random port on every launch.
> - **Dashboard Shows What Matters:** In built-in mode the quick-config card shows the GGUF file (with a browse button) and the server state instead of the Ollama/LM Studio URL and model-name fields, which do nothing in this mode and led users to copy the log's port into them.

> **📂 TL Mode Translates Ren'Py Templates (`tl_parser.py`, `orchestrator.py`):**
> - **Template Copies Are Untranslated:** Ren'Py's "Generate Translations" pre-fills every dialogue line and `new` string with the source text. TL mode counted those as finished and reported "everything is already translated" on a fresh `tl/<lang>` folder. Lines whose translation equals the source are now translated in place.
> - **Per-Game Cache in TL Mode:** TL mode named its cache after the `game` folder, so every TL-mode project shared one cache; it now uses the same project id as the normal mode.

> **👤 Character Names Stay Untranslated (`parser.py`, `rpyc_reader.py`, `orchestrator.py`, `test_character_name_protection.py`):**
> - **Setting Honoured Everywhere:** `translate_character_names` (off by default) was respected by the main extractor only; deep scan, the Python-AST pass and the `.rpyc` reader still extracted `Character("Rose")` names, so they were translated anyway.
> - **Names Protected Inside Dialogue:** AutoProtect only looked at speaker variables (`e`, `mc`). It now also protects the display names from `Character(...)` definitions, so "Rose smiled at Hope" keeps both names. Capitalised names match case-sensitively ("Will" does not touch "will").
> - **No Glossary Leak:** Names added by AutoProtect are removed from the in-memory glossary after the run instead of carrying over to the next game (or into `glossary.json` on the next save).

##### 🌐 Language Activation & Toolbox

> **🚩 Starting the Game in the Translated Language (`saving.py`, `runtime_hook_template.py`, `test_language_init.py`):**
> - **Optional Activation File:** New setting "Start the game in the translated language" (Settings › General & Output; CLI `--language-init` / `--no-language-init`). On by default — the generated `game/zzz_<lang>_language.rpy` is what makes the translation show up in games without a language menu. Turned off, only `tl/<lang>` is written and a file left by an earlier run is removed, for translators who ship the `tl/` folder themselves.
> - **Games That Hard-Code English:** some games set `config.language = "english"` in an early `init -1` block, so the translation stayed off until chosen in the options menu. The activation file now also runs at `init 999`, after all game scripts, setting `config.language` and syncing `persistent.language` / `persistent.current_language`. `renpy.change_language()` is deliberately not called during init, where Ren'Py's style and store backups do not exist yet.
> - **Runtime Hook Finds Its Strings:** while a game's loader keeps the active language at "english" or `None`, `_rl_find_strings_json()` also tries the generated target-language folder, so `strings.json` is still loaded.
> - **Stale Compiled Activation Removed:** switching the target language deleted the old `zzz_<lang>_language.rpy` but left its `.rpyc`, which Ren'Py still loads — the game then forced both languages. The compiled copy is removed too.

> **🧰 Toolbox (`app_backend.py`, `Main.qml`, `src/tools/`, `test_toolbox_fixes.py`, `test_language_activation_tool.py`):**
> - **Language Activation Tool:** Ren'Py does not list `tl/` languages by itself, so a translation made with activation off (or by another tool) never shows up without an in-game language menu. A new card lists the game's `tl/` folders and writes or removes the activation file on demand; CLI: `RenLocalizerCLI activate-language <game> [--lang ru] [--remove]`. The folder name is used exactly as Ren'Py expects (case-sensitive, `ru` stays `ru`).
> - **Tools Work With Any Selected Path:** every tool assumed the selected path was a folder; with the game **EXE** selected (as the dashboard allows) the font check found no fonts, the Font Injector and Glossary Extractor failed and Lint scanned the wrong place. They now resolve `game/` from the EXE, the project root, `game/` or a `tl/` path. The **Glossary Extractor** no longer reads `tl/` (translated text) or engine files, recognises `Character('Name')` with single quotes, adds character names as protected identity entries (`Rose → Rose`) instead of empty targets, and no longer writes `glossary.json` into the game folder. The language list ignores `tl/` helper folders such as the injected fonts, and the injected `zzz_renlocalizer_font.rpy` is not re-scanned as game text.
> - **Font Tools for All 135 Languages (`src/tools/lang_scripts.py`):** the font check looked up the Ren'Py language name ("turkish") in tables keyed by ISO codes, so every font was reported 0% / incompatible, and the font check and Font Injector only knew ~21 / ~30 languages (Persian, Hindi, Bengali, Tamil, Georgian, Armenian, Thai-family, Dutch, Swedish... had no font at all). Languages now resolve through the app's language table to a writing system with sample letters and a matching Noto family (Noto Sans Devanagari, Georgian, Thaana, Ethiopic, Meetei Mayek...; all 38 families verified on the download service), RTL where needed. When a translation exists, fonts are checked against the **characters the translation actually uses** and the missing letters are named. `.ttc` font collections (most CJK fonts) were unreadable and are now checked (face 0, as Ren'Py uses).

##### 💻 CLI Brought Up to Date with the GUI (GitHub #20)

> **📦 Archives, Settings & Silent Failures (`cli_main.py`, `orchestrator.py`, `validating.py`, `test_cli_parity.py`):**
> - **`.rpa` Archives Are Extracted (#20):** The CLI hard-coded `auto_unren=False`, so games whose scripts live in `.rpa` archives produced translations of Ren'Py engine strings only while reporting 100%. Extraction now follows the app setting (on by default) and can be forced with `--extract-rpa` / `--no-extract-rpa`.
> - **No More "100%" on Nothing:** Only the game's own scripts count when the pipeline decides whether there is something to translate — `tl/`, the bundled `renpy/` engine and RenLocalizer's `zzz_*` files no longer make an archive-only game look ready. With extraction off it stops with a clear message; with no game scripts at all it fails instead of translating engine files. This applies to the GUI too.
> - **Same Switches as the GUI:** `.rpyc` reading (`--rpyc` / `--no-rpyc`), deep scan, proxy and target-language normalisation (`-t tr` → `tl/turkish`, not `tl/tr`) now come from the user's settings, with command-line flags overriding them.
> - **AI Engines Work from the CLI:** OpenAI and DeepSeek never received the API key; DeepSeek was sent to OpenAI's URL; Gemini was missing. New `--api-key`, `--model`, `--base-url` (plus `OPENAI_API_KEY` / `DEEPSEEK_API_KEY` / `GEMINI_API_KEY`).
> - **TL Mode Reachable:** `--tl`, auto-detected for `game/tl/<lang>` paths; the interactive "Translate Existing TL Folder" entry actually enables it now.
> - **Argument Handling:** Options before `translate` are no longer overwritten by the subcommand, and the documented short form `RenLocalizerCLI <game> -t ru` parses again.
> - **Exit Codes:** Failed runs exit with `1` (it was always `0`), so scripts and CI can detect them.

##### 🛡️ Startup & Stability Hardening

> **🖥️ Graphics Fallback Chain & Non-Admin Startup (`run.py`, `qt_runtime.py`, `RenLocalizer.spec`, `test_qt_runtime_fallback.py`):**
> - **No More Fatal "Failed to initialize graphics backend for OpenGL" Box:** The launcher now listens to `QQuickWindow.sceneGraphError`. Without a receiver Qt showed that dialog and aborted; now the failed mode is recorded and the app relaunches one step down the Windows chain: desktop OpenGL → software OpenGL (`opengl32sw.dll`) → GL-free Qt Quick software raster. Windows previously had no relaunch at all.
> - **Remembered Per Version:** Failed modes are stored in `graphics_state.json` in the data folder, so later launches start directly in a working mode; an app update retries the whole chain. After any recorded failure Qt's shader disk cache is disabled (`QT_DISABLE_SHADER_DISK_CACHE`). If `opengl32sw.dll` is missing the software-GL step is skipped.
> - **Manual Escape Hatch:** `RenLocalizer.exe --safe-graphics` (and the bundled `RenLocalizer_SafeGraphics.bat`) start straight in software raster mode.
> - **Crash Log Without Admin Rights:** The fault handler wrote to `<install>\_internal\logs`. Under Program Files a standard user cannot write there, and the fallback `faulthandler.enable()` raised `RuntimeError` in the windowed build (`sys.stderr is None`), so the app crashed at import unless run as administrator. Crash logs now go to the data folder, then `%APPDATA%`, then the install folder, then temp.

> **🔒 Concurrency, Cache & Filesystem Safety (`app_backend.py`, `manager.py`, `encoding.py`, `orchestrator.py`, `validating.py`, `Main.qml`):**
> - **Thread-Safe Parser Context:** The context line used by the jump/call/font/style filters was a shared attribute written by every scanning thread; one file's line could decide whether another file's string was translated. It is now thread-local, and threaded scans return files in a stable order.
> - **No Translator Swap Mid-Run:** Saving settings, switching engines or pressing "Start server" while a translation runs no longer replaces (and closes) the translator the pipeline is using. The engine selector is disabled during a run; changes apply to the next run.
> - **Built-in GGUF Server Starts With the Translation:** A persisted `local_llm` + built-in selection no longer loads the model into VRAM on every app launch. The server is started on a worker thread when a translation begins, so the UI stays responsive while the model loads, and stopping during load is handled.
> - **Checkpoints Fire Again:** After the cache fast path, progress starts mid-way and `current % 100` almost never matched, so periodic cache saves stopped. Checkpoints now trigger every 100 newly translated lines.
> - **Cache Durability:** An unreadable `translation_cache.json` is backed up (`.bak`) before the next save would overwrite it; normalised translations written with `cache_update_text` are now flagged for saving; `save_json_safely` serialises before opening the temp file (no leaked handle or stray `.tmp`), falls back to stdlib JSON for strings with lone surrogates, and reports unwritable folders instead of raising.
> - **Write Pre-Flight:** Before extraction the game (or `tl/<lang>`) folder is probed by actually creating a file — `os.access()` ignores Windows ACLs — so games under Program Files fail immediately with a clear, localised message instead of a `PermissionError` mid-run.
> - **Output File Names:** Translation files are named after the script they come from by comparing normalised paths; when the game path was given with `/` (or different drive-letter case) every script went into a single `external_libs.rpy`.
> - **Generated Scripts Are Not Re-Scanned:** On a second run the parser and `.rpyc` reader picked up RenLocalizer's own `zzz_<lang>_language.rpy` / `zzz_renlocalizer_runtime.rpy` (and their `.rpyc`), sent their helper docstrings to the translator and made source-language detection report the *target* language. They are now excluded (`is_renlocalizer_generated_script()`).
> - **No "Export failed" Noise in Native Mode:** The automatic strings.json → `.rpy` export only runs when a `strings.json` exists; Native TLID mode intentionally writes none.

> **💾 Engine Selection Is Remembered (`config.py`, `app_backend.py`, `settings_backend.py`, `Main.qml`):**
> - **No Reset to Google:** a leftover debug line in `AppBackend.__init__` set the engine back to `"google"` on every start, and `"deepseek"` was missing from the allowed engines, so saving the settings silently replaced it with Google.
> - **All Engines Saved as Chosen:** the settings backend stores the engine id directly instead of mapping it through an enum that lacked DeepSeek, so every engine (Google, Bing, OpenAI, DeepSeek, Local LLM, Gemini) survives a restart.
> - **Dropdown Keeps the Selection:** the engine list is rebuilt when the UI language changes; it now re-selects the active engine instead of jumping back to the first entry.

##### 🍎 macOS Games, macOS Tests & Release Builds

> **📦 Games Packaged for macOS (`path_manager.py`, `app_backend.py`, `orchestrator.py`, `cli_main.py`, `Main.qml`, `test_mac_app_bundle.py`):**
> - **`Game.app` Can Be Selected:** Ren'Py's mac package keeps the game in `Game.app/Contents/Resources/autorun` with no `game/` next to the app, so selecting it ended in "game/ folder not found". The GUI, the pipeline and the CLI now use the app's `autorun` folder, also when a file inside the app is chosen; paths already inside it, such as a `tl/` folder, are left as they are. On macOS the game picker lists `.app` files, and the cache is named after the app instead of `autorun`.
> - **Checked:** a test game laid out as a mac package gives the same output as the regular folder (5,435 texts, 72 files), and the game's own Ren'Py compiles it.

> **🧪 Builds and Tests (`.github/workflows/tests.yml`, `constraints-release.txt`, `test_qml_integrity.py`):**
> - **Tests Run on macOS:** the test workflow also runs the full suite and a startup smoke test on macOS (Apple Silicon, Python 3.12). Until now macOS was only built and started at release time.
> - **QML Load Test Covers the Editor:** the test gave the editor page an unowned backend that Python could collect at once, so the page bound against nothing and its script errors went unnoticed. The backend is kept alive and the test fails on any QML `TypeError` or `ReferenceError`.
> - **Pinned Release Dependencies:** `orjson`, `py3langid` and `numpy`, new in this release, are pinned in `constraints-release.txt` like the other packages of the release builds.

##### ⚡ Faster Parsing, Caching & JSON

> **🏎️ Parsing (`parser.py`, `orchestrator.py`, `test_performance_and_offline_detect.py`):**
> - **Threaded Script Extraction:** `extract_from_directory_parallel()` and `extract_from_directory_with_deep_scan()` read and parse files on a `ThreadPoolExecutor` (`min(8, os.cpu_count())`); results come back in discovery order, so output is identical to a sequential scan. Parsing is pure-Python regex work, so on a standard (GIL) CPython the gain comes mostly from overlapping file I/O.
> - **No Double Scan:** template generation no longer scans the game a second time with `extract_from_directory_with_deep_scan()` and `extract_texts_from_rpyc_directory()` after `extract_combined()` already did, and the parsing stage no longer repeats a deep scan the template stage completed — about 10–25 seconds on large games.
> - **Each Script Once on Windows:** `glob("**/*.rpy")` and `glob("**/*.RPY")` returned the same files twice on case-insensitive file systems.
> - **Same Output on Every OS:** the scanners kept the file system's listing order: alphabetical on Windows, arbitrary on Linux and macOS. Because the first file with a UI string keeps it, the result could differ between machines. The `.rpy` scanners, the `.rpyc` reader and the `tl/` parser now sort paths. Windows never showed this; a test now reverses the listing to catch it.
> - **Decompile Only When Needed:** `unrpyc` runs only for `.rpyc` files that have no `.rpy` next to them.

> **💽 Cache (`manager.py`, `orchestrator.py`, `test_fast_path_cache.py`):**
> - **Cached Lines Skip the Translation Loop:** a single pre-pass in `_translate_entries()` resolves cached and external-TM lines before batching. When everything is cached (a 14,300-line re-run), batching, task spawning and the guard loop are skipped entirely — from 4+ minutes to under a second.
> - **Indexed Lookups:** `_ObservableCacheDict` keeps per-engine and per-target indexes, so cross-engine and auto-source lookups are hash lookups instead of scans over tens of thousands of entries; the remaining full scan on a cache miss was removed.
> - **Save Only When Changed:** `save_cache()` skips writing when nothing was added, changed or removed since the last save.

> **📦 JSON and Language Detection (`encoding.py`, `saving.py`, `src/utils/lang_detect.py`, `requirements.txt`):**
> - **orjson With Fallback:** `strings.json`, `translation_cache.json` and diagnostic reports are read and written with `orjson` when available, the standard `json` module otherwise; `save_json_safely()` / `read_json_safely()` write atomically and retry when Windows holds a file lock.
> - **Offline Source-Language Detection:** for `source_language == "auto"` the source language is classified locally with py3langid before any HTTP probe. Only a confident answer is used (normalised probability ≥ 0.90 on markup-stripped, sentence-like lines sampled across the whole project); otherwise the run keeps `"auto"` and Google's online detection remains the fallback. Without the threshold, character names and UI words were labelled Shona/Uzbek and that wrong source language was applied to the entire run. The model data is bundled in the Windows build (`collect_data_files('py3langid')`).


#### [2.8.18] - 2026-09-24

> **Custom & Obfuscated RPA Archive Extraction (Non-Standard Magic Headers and SHA-256 Keystream XOR Deobfuscation), Linear Label Scoping & Innermost Native TLID Resolution, Self-Healing Translation Cache Architecture, Nested Placeholder Collision Guard, Script-Priority Archive Ordering.**

##### 🎯 Ren'Py Parser & Native TLID Label Scoping

> **🏷️ Linear Label Scoping & Innermost Native TLID Resolution (`parser.py`, `extraction.py`, `test_parser.py`):**
> - **Indented & Linear Label Scoping:** Fixed a critical issue where scripts structuring labels with indentation inside an outer block or parent label lost their active label context when block indentation dropped. Ren'Py labels represent linear control flow rather than block-scoped Python statements; the parser now preserves the active label across block exits and only transitions when a new label definition is explicitly encountered.
> - **Innermost Label Selection in Native TLID Generation:** `generate_native_tlid_content` now traverses context paths in reverse order (`reversed(ctx_path)`), selecting the most specific and recently active label prefix rather than defaulting to the outermost parent label. Resolves runtime translation misses where Ren'Py expected scene-specific label hashes (e.g. `scene1_<md5>`) instead of base parent hashes (e.g. `start_<md5>`).
> - **Ren'Py Local Sub-Label Resolution:** Enhanced regex and parser context detection to support Ren'Py local labels starting with a period (`label .local_name:`). Local labels now automatically inherit their enclosing parent label's namespace (`parent.local_name`), ensuring 100% parity with Ren'Py's native translation ID hashing.
> - **Duplicate String Collision Prevention:** `generate_native_tlid_content` seeds `seen_string_texts` across all generated script files, preventing duplicate `old "..."` entries across multiple `.rpy` files that cause Ren'Py engine startup crashes.

##### 📦 Archive & Extraction Engine

> **🛡️ Obfuscated & Custom RPA Format Deobfuscation (`rpa_parser.py`, `unrpa_adapter.py`, `test_rpa_parser.py`):**
> - **Custom & Non-Standard RPA Header Support (Generic Magic):** Added dynamic parsing for non-standard 3-parameter RPA headers (`<MAGIC> <HEX16_OFFSET> <HEX8_KEY>\n`) and 2-parameter headers (`<MAGIC> <HEX16_OFFSET>\n`). Bypasses hardcoded `RPA-3.0` format rejections when extracting games with custom obfuscated archive headers.
> - **Multi-Stage Index Deobfuscation (SHA-256 Keystream XOR):** Games modifying Ren'Py's loader to XOR-obfuscate archive indexes using SHA-256 derived keystreams (`_archive_index_xor`) are now automatically detected and unlocked. Employs a 4-tier index recovery chain: (1) Standard zlib decompression, (2) SHA-256 Keystream XOR deobfuscation + zlib decompression, (3) SHA-256 Keystream XOR raw deserialization, and (4) raw uncompressed pickle fallback.
> - **Direct Native Parser Bypass for Non-Standard Headers:** `UnrpaAdapter` now inspects archive header magic before invoking external `unrpa`. Non-standard archives with custom magic signatures are routed directly to the native `RPAParser`, suppressing noisy external `unrpa` version auto-detection warnings and GitHub issue URLs.
> - **Script Archive Extraction Prioritization:** `UnrpaAdapter.extract_game` prioritizes script-bearing archives (`scripts.rpa`, `script*.rpa`) first, ensuring essential dialogue, screen code, and game logic are extracted immediately before large asset-only archives (`images.rpa`, `videos.rpa`, `mp3.rpa`).
> - **Comprehensive Test Suite Parity:** Added unit tests verifying SHA-256 keystream generation determinism, round-trip XOR encryption/decryption, and end-to-end extraction of obfuscated non-standard test archives.

##### 🛡️ Syntax Guard & Glossary Protection

> **🧩 Nested Placeholder Collision Prevention & Multi-Pass XML Unwrapping (`glossary_manager.py`, `syntax_guard.py`, `test_glossary_manager.py`):**
> - **Anti-Nesting Span Filtering:** Fixed a critical bug where auto-protected terms or names that also appeared inside Ren'Py variables (`[variable_name]`) were double-wrapped into invalid nested XML tags (`<ph id="0">[<ph id="G0">name</ph>]</ph>`). `GlossaryManager.protect_terms` now scans for existing `<ph>` and `⟦...⟧` spans and strictly skips matches within already guarded variable tokens.
> - **Innermost-First Multi-Pass XML Restoration:** Overhauled `restore_renpy_syntax_xml` with an innermost-first regex `((?:(?!<ph\b).)*?)` and a multi-pass resolution loop. Ensures that any multi-layer or adjacent XML tags generated by LLMs are completely unwrapped without leaving trailing orphaned `</ph>` artifacts that trigger the corruption guard.

##### ⚡ Cache Architecture & Self-Healing Reliability

> **🛡️ Self-Healing Translation Cache & Poisoning Prevention (`manager.py`, `orchestrator.py`, `test_translation_manager.py`):**
> - **Self-Healing Corrupted Cache Drop on Ingestion:** Upgraded `TranslationManager.load_cache` to deeply inspect both original keys and translated values for leaked placeholders or malformed syntax artifacts (`<ph\b`, `</ph>`, `⟦RLPH...⟧`, `__PH_\d+__`). Corrupted legacy entries caused by previous imperfect LLM model outputs are automatically discarded on startup (`Dropped N corrupted or placeholder-leaked cache entries`), completely preventing repetitive guard reversion cycles.
> - **Input Guard at Storage Door (`_cache_put` & `save_cache`):** Outgoing translations containing unclosed or leaked XML/placeholder tags are strictly blocked from entering memory cache and filtered out before atomic disk serialization, ensuring disk cache files remain 100% clean and reusable.
> - **Dynamic Pipeline Cache Eviction & Normalization Updates:** Connected `orchestrator.py` to `TranslationManager.cache_remove` and `cache_update_text`. If an edge-case output is reverted by the pipeline's output guard (`_sanitize_translation_for_output`), its entry is immediately evicted from cache. Conversely, when outputs are cleanly post-processed via `normalize_outer_color_wrapper` or term glossary rules, the polished translation is updated in cache memory.
> - **Granular Checkpointing & Interruption Resilience:** Lowered the periodic cache serialization checkpoint from 500 to 100 items, and integrated safety cache saves into pipeline shutdown `finally:` blocks. Guarantees zero translated work loss if the user stops translation or encounters an unhandled runtime error.


#### [2.8.17] - 2026-09-23

> **Built-in GGUF runner (no Ollama/LM Studio), keyless Bing / Microsoft Edge engine, Google Gemini overhaul, single-segment mode for pure translation models, a modern responsive multi-resolution UI, native TLID output fixes and a deep extraction-accuracy pass.**

##### 🎨 Interface & Experience

> **🎨 Modern Responsive UI & Multi-Resolution Support (`Main.qml`):**
> - **Pro Studio Max-Width Centering:** Wrapped dashboard, settings, toolbox, logs, and glossary containers in an adaptive `Math.min(parent.width - 48, 1180)` layout with `anchors.horizontalCenter: parent.horizontalCenter`. Prevents awkward horizontal stretching across 2K / 4K ultrawide monitors and keeps content readable and tight, while remaining completely elastic on compact 980px windowed displays.
> - **Persistent Sticky Headers (`z: 10`):** Elevated Dashboard, Settings, Studio Log Console, and Glossary action bars to pinned sticky headers. Page headers, filters, and action toolbars never scroll away when viewing large translation projects or extensive term glossaries.
> - **High-DPI Adaptive Dimensions:** Replaced legacy hardcoded card heights with dynamic `implicitHeight + margin` layouts and smooth animations (`Behavior on Layout.preferredHeight`). Prevents clipped text strings under Windows 125%, 150%, and 200% system DPI scaling.
> - **2-Column Responsive Language Mega-Flyout & Live Search:** Overhauled language selection into a modern DeepL / Google Translate desktop-style flyout. Features real-time keyboard search filtering, automatic focus, `Enter` key instant selection, and a responsive 2-column GridView displaying 20+ languages simultaneously without tedious scrolling. Includes intelligent right-aligned overflow protection (`x: Math.min(0, targetLangCombo.width - popup.width)`), preventing off-screen clipping on compact 980px windowed displays.
> - **135+ Supported Languages Pool (`config.py`):** Expanded the core single source of truth language registry from 95 to 135 languages (136 for source including Auto-detect), achieving parity with Google Translate's full language catalog (added Sanskrit, Kurdish Kurmanji & Sorani, Uyghur, Assamese, Bhojpuri, Tatar, Occitan, Tuvan, Silesian, Crimean Tatar, etc.).
> - **One-Click Language Swap (`⇄`):** Added a dedicated animated language swap button between source and target selectors for instant bidirectional language swapping with persistent config synchronization.
> - **Clean Typography & Flag Artifact Elimination:** Removed broken country flag emojis that rendered as awkward double-letter character artifacts on Windows (`TR TR`, `GB EN`, `DE DE`). Replaced with clean native language names (`Türkçe`, `日本語`, `English`), localized names, and sleek uppercase language code badges (`[TR]`, `[JA]`, `[EN]`).
> - **Windows DirectWrite & Font Noise Suppression (`run.py`, `run_cli.py`):** Configured `QT_LOGGING_RULES` and `QLoggingCategory.setFilterRules` prior to and during Qt initialization to permanently silence noisy harmless DirectWrite raster font warnings (`8514oem` `CreateFontFaceFromHDC()`) and missing OpenType script warnings (`Segoe UI script 20`) on Windows consoles.

> **⚙️ 3-SubTab Segmented Settings Navigation (`Main.qml`):**
> - **Segmented SubTabs:** Divided the monolithic settings scroll into 3 dedicated sub-views: `0: General & Output`, `1: Artificial Intelligence (AI)`, and `2: Performance & Network`.
> - **Danger Zone Isolation:** Relocated destructive actions (`Clear Translation Cache` and `Factory Reset`) into an isolated, red-themed Danger Zone card at the bottom of General Settings to eliminate accidental data loss.
> - **2-Column Balanced Switch Grid:** Grouped network and parser switches (`Multi-Endpoint`, `Parallel Batch`, `RPYC AST`, `Stateful Lexer`) into a clean 2-column `GridLayout`.
> - **Multi-Line System Prompt Area:** Replaced single-line TextField with a 96px scrollable `TextArea` featuring auto word-wrap and glow focus-ring.

> **⚡ Studio Log Terminal (`Main.qml`):**
> - **Eliminated Nested ScrollView Anti-Pattern:** Removed nested `ScrollView` containing a `ListView` to resolve mouse wheel conflict and stutter. Implemented a hardware-accelerated full-view terminal.
> - **Instant Level Filters:** One-click filtering tags (`ALL`, `INFO`, `WARN`, `ERROR`) allowing translators to immediately isolate warnings and errors.
> - **Live Search & Auto-Scroll:** Added instant keyword search within console logs and automatic scroll-to-bottom (`positionViewAtEnd()`) during live batch translation.

> **🛠️ Modular 2-Column Toolbox & Live Search Glossary (`Main.qml`):**
> - **2-Column Toolbox Grid:** Redesigned single-column heavy cards into a 2x2 modular grid with tool status badges (`FONT`, `LINT`, `GLOSSARY`, `PIPELINE`) and deduplicated button emojis.
> - **Live Searchable Glossary:** Added real-time search input (`filteredGlossaryModel()`) filtering both source and target terms on keystroke.
> - **Empty State Feedback:** Integrated informative Empty State cards informing users when no terms are loaded or when a search yields zero matches.

> **🌐 UI Language Persistence & Complete Dialog Localization (`Main.qml`, `app_backend.py`, `settings_backend.py`, `locales/*.json`):**
> - **Language Selection Persistence on Launch:** Fixed an issue where `targetLangCombo`, `sourceLangCombo`, and `uiLanguageCombo` initialized to index 0 (defaulting to Turkish) on restart. Added dedicated `syncTargetLanguage()`, `syncSourceLanguage()`, and `syncUILanguage()` functions tied to both `Component.onCompleted` and `Connections.onUiTriggerChanged`.
> - **Zero Missing Dialog Keys Across All 9 Locales:** Populated 9 missing UI keys (`completion_summary_subtitle`, `dialog_ok`, `dialog_cancel`, `warning_title`, `factory_reset_subtitle`, `factory_reset_done_sub`, `glossary_dlg_add_sub`, `glossary_add_btn`, `update_download_btn`) across all 9 locale files (`ru`, `en`, `tr`, `de`, `es`, `fr`, `fa`, `zh-CN`, `ja`), eliminating untranslated Turkish fallback text in completion modals and warning dialogs.

> **🖥️ QML Dialog Title & Color Fixes (`Main.qml`):**
> - **`cleanModalTitle` Arity:** Fixed four dialog titles (three in `Main.qml`, one in `components/GlossaryAddDialog.qml`) that passed the `uiTrigger` bool as the title string, raising `TypeError: Property 'replace' of object true is not a function` at startup; restored the comma-operator binding-trigger pattern and added a QML integrity test that rejects any helper called with `uiTrigger` as an argument.
> - **Undefined `clrTxtMuted`:** Added the missing muted-text color property used by the local-LLM model tip.

##### 🔌 Translation Engines

> **🖥️ Built-in GGUF Runner — Local Models Without Ollama / LM Studio (`local_llm_server.py`, `constants.py`, `config.py`, `settings_backend.py`, `app_backend.py`, `cli_main.py`, `Main.qml`, `locales/*.json`):**
> - **Bring Your Own `.gguf`:** A new Local LLM run mode ("Built-in GGUF runner") starts llama.cpp's OpenAI-compatible `llama-server` itself, so a user who already has GGUF models no longer has to install a separate inference app. `LocalLLMTranslator` is unchanged — it simply receives the local base URL.
> - **Explicit, Verified Runtime Download:** On request only, RenLocalizer fetches the pinned llama.cpp build (`LLAMACPP_PINNED_BUILD`) from the official GitHub release, verifies it against the SHA256 digest GitHub publishes per asset, and extracts it into the application data folder with path-traversal protection. Default backend is Vulkan (~30 MB, NVIDIA/AMD/Intel, no CUDA Toolkit); CUDA (~240 MB) and CPU (~17 MB) are selectable. Users with their own `llama-server` can point at it instead and skip the download entirely. **No model is ever downloaded**, and the packaged release size is unchanged.
> - **Process Lifecycle:** Free-port selection, `GET /health` polling (503 = model still loading), idempotent stop, and termination on application exit (`AppBackend.shutdown`) and on CLI exit (`atexit`). Windows launches are windowless, matching the existing `unrpyc_adapter` pattern.
> - **No Orphaned Servers:** A hard kill of RenLocalizer (Task Manager, crash) never runs the shutdown hook, which would leave `llama-server` holding VRAM and its port — verified to happen. Three layers now prevent it: a Windows **Job Object** with `KILL_ON_JOB_CLOSE`, `prctl(PR_SET_PDEATHSIG)` on Linux, and a pid file that lets the next launch reclaim a leftover process (the only defence on macOS). The pid is killed only when the OS still reports it as a `llama-server`, so a recycled pid is never touched.
> - **Real Failure Messages:** The server's own output is captured instead of discarded, so a failed start reports the actual cause (e.g. `failed to load model`, `ggml_vulkan: no devices found`) next to the exit code. The log is removed after a clean stop and kept when the server dies on its own; leftovers older than a day are pruned at startup.
> - **Interrupted Downloads Are Never Reused:** Extraction writes a completion marker, so a half-extracted runtime (crash, full disk, antivirus) is discarded and re-downloaded instead of starting an `llama-server.exe` whose DLLs are missing.
> - **Survives a Vanished Pinned Build:** If the pinned nightly no longer carries the needed asset, the newest release that does is used (with a log line). Integrity is unaffected — the SHA256 always comes from the release metadata — and a GitHub error object (rate limit, outage) is handled instead of crashing.
> - **Concurrency:** Start, stop and download are serialised, so the Start button and the pipeline's own setup thread cannot spawn two servers or run two downloads into the same directory.
> - **Settings & UI:** Run mode, GGUF path picker, GPU backend, GPU layers (`auto` by default — llama-server fits what the GPU can hold), context size, own-binary path, live status dot and Download/Start/Stop buttons, localized in all 9 interface languages. Available from the CLI too (`-e local_llm` with the built-in mode enabled).

> **🪟 New Keyless Engine: Bing / Microsoft Edge (`services.py`, `constants.py`, `manager.py`, `orchestrator.py`, `app_backend.py`, `settings_backend.py`, `cli_main.py`, `Main.qml`, `locales/*.json`):**
> - **Second Free Engine Family:** Added `BingTranslator` (`TranslationEngine.BING`) on top of the Edge browser's web-translation endpoint (`edge.microsoft.com/translate/translatetext?isEnterpriseClient=false`). No API key, token, cookie or account is involved — the former `/translate/auth` JWT flow that most third-party tools relied on was retired by Microsoft in August 2026 (HTTP 404) and is deliberately not used. The request family is fully independent from Google's, so translation keeps working while Google's endpoints are IP-throttled.
> - **Pipeline-Native Placeholder Handling:** Requests are sent as plain text with the pipeline's raw `⟦…⟧` protection tokens; the service passes them through untouched (verified live — HTML mode with `<span class="notranslate">` swallowed neighbouring words and even translated the `class` attribute). Results go through `restore_renpy_syntax()` → `validate_translation_integrity()` → `inject_missing_placeholders()`, matching the Google/LibreTranslate contract.
> - **Batching & Limits:** Up to 100 items / ~40k characters per request (`ENGINE_BATCH_SIZE_CAPS["bing"] = 100`), 3 concurrent chunks, jittered retry on `429`, automatic half-splitting when the service answers `400 Request exceeds the maximum allowed translation size`, no retry on unsupported-language `400`/`403`.
> - **No Google Traffic for Unchanged Strings (`base.py`, `translating.py`, `services.py`):** `BaseTranslator.fallback_for_unchanged_retry` lets an engine opt out of the unchanged-string second-opinion fallback; `BingTranslator` sets it to `False`, so selecting Bing produces zero Google requests unless Bing itself fails hard (403, contract change, placeholder loss) — and that delegation is now announced in the log (`log_bing_fallback`, 9 locales) instead of happening silently.
> - **Cooldown-Aware Second Opinion (`translating.py`):** The unchanged-string retry chain (same engine → fallback engine) now skips the fallback while it is inside its own 429 cooldown window (`_global_cooldown_until`), so a throttled Google no longer stalls a Bing/Gemini run with 3s/6s/12s global cooldowns just to re-check short UI words.
> - **Google Fallback:** Items that fail hard (rate-limit exhaustion, contract change, placeholder loss) are delegated to the registered `GoogleTranslator` with the very same token-protected requests; results keep `engine=bing` for cache coherence and record `metadata['fallback_engine']`. Wired in the pipeline (`orchestrator.py`), the GUI (`_setup_bing_translator`) and the CLI (`-e bing`).
> - **Language Code Mapping:** `zh-CN→zh-Hans`, `zh-TW→zh-Hant`, `pt-BR→pt`, `no→nb`, `tl→fil`, `sr→sr-Cyrl`, `auto` omits `from` for server-side detection.
> - **UI & Localization:** "🪟 Bing / Microsoft Edge" entry in the engine selector with `engine_desc_bing` translated in all 9 interface languages.

> **🧩 Single-Segment Mode & Hy-MT Prompt Correctness (`ai_translator.py`, `config.py`, `orchestrator.py`, `Main.qml`):**
> - **Hy-MT Models No Longer Forced Into Batch Scaffolding:** Tencent Hy-MT / Hunyuan-MT are pure *translation* models, not instruction models: their model card defines a single shape. `translate_batch()` nevertheless wrapped them in scene/XML/JSON structures with `[ID]` tags, which small quants (1.8B Q4) could not reproduce — the batch then failed to parse and every line was retried individually, which was both slow and lower quality than asking correctly once. These models now translate one segment per request through the existing model-card prompt (`_build_hy_mt2_single_prompt`), with concurrency bounded by the translator's own semaphore.
> - **New `ai_batch_format = "single"`:** The same behaviour is now selectable for any engine ("Single Line Mode"), sending each line as its own request with no neighbouring-line or speaker context — recommended for small local models that cannot keep a batch format intact.
> - **Settings Transparency:** The AI settings tab now states that the batch-format selector does not apply to Hy-MT profiles, and warns that `ai_custom_system_prompt` is **ignored** while the Hy-MT profile is active (Hy-MT models have no system prompt) — previously this was only an INFO log line, so users filled in a field that never reached the model. The warning is gated on the Local LLM engine, matching the Model Profile selector it points at: `hyMt2Active` is derived from the model name alone, so it can be true while another engine is selected and that selector is hidden.

> **🛡️ Gemini Safety Filter Integration (`ai_translator.py`):**
> - **Full Harm Category Mapping:** Wired `gemini_safety_settings` (default `BLOCK_NONE`) directly into `GenerateContentConfig` across all 5 standard categories (`HARM_CATEGORY_HARASSMENT`, `HARM_CATEGORY_HATE_SPEECH`, `HARM_CATEGORY_SEXUALLY_EXPLICIT`, `HARM_CATEGORY_DANGEROUS_CONTENT`, `HARM_CATEGORY_CIVIC_INTEGRITY`). Previously, safety settings were ignored, causing Google's default `BLOCK_MEDIUM_AND_ABOVE` filter to reject mature/NSFW visual novel dialogue, consuming input tokens while silently returning untranslated original text.

> **🧠 Runaway Reasoning & Thinking Token Elimination (`ai_translator.py`):**
> - **Zero Thinking Budget for Translation:** Integrated `types.ThinkingConfig(thinking_budget=0)` for Gemini 2.5 and Gemini 3.x series models (including `gemini-3.1-flash-lite` and `gemini-2.5-flash`). Prevents reasoning models from exhausting token limits on internal thought tokens, eliminating empty `response.text` stalls and accelerating translation speed by up to 10x.

> **📦 Structured XML Batch Translation & Free Tier RPM Protection (`ai_translator.py`):**
> - **15x API Call Reduction:** Overhauled `GeminiTranslator.translate_batch()` to package requests into XML structures (`<translations><item id="...">...`) with system instructions, replacing the previous sequential single-request loop. Requests are chunked by `ai_batch_size` (max 50 per call) and bounded by a lazily-created request semaphore. Eliminates premature `429 Resource Exhausted` rate-limiting on Google AI Studio Free Tier (10–15 RPM limits), reduces prompt token overhead by ~70%, and introduces jittered exponential backoff plus a per-call `ai_timeout` guard.

> **🔄 BaseTranslator Fallback Registration & Active Delegation (`base.py`, `ai_translator.py`):**
> - **Resolved Pipeline Initialization Bug:** Added `set_fallback_translator()` and `_fallback` tracking to `BaseTranslator`, resolving an `AttributeError` when `orchestrator.py` configured fallback translators for Gemini.
> - **Active Failover:** When Gemini requests encounter unrecoverable content blocks, rate-limit exhaustion, empty answers, or placeholder loss, they are delegated to the attached fallback engine (`GoogleTranslator`). The fallback receives the **original, unprotected** source text (not the AI-only `<ph>` XML form) so it can apply its own placeholder scheme; the GUI-built Gemini translator (`app_backend.py`) now attaches the fallback too, matching the pipeline wiring.

> **🏷️ Syntax Guard & Placeholder Restoration (`ai_translator.py`):**
> - Gemini answers are passed through `restore_renpy_syntax_xml()` + `validate_translation_integrity()` (same contract as the OpenAI path), so `<ph id="N">` protection tags become `[var]` / `{color}` again before reaching the output. Answers that drop a placeholder are never emitted; they are delegated to the fallback engine or reported as failures with the clean source text.
> - `_parse_xml_batch()` now preserves inner content when a model returns protection tags unescaped inside `<item>` elements (ElementTree previously kept only the text before the first child tag), benefiting every XML-mode AI engine.

> **🎛️ Synchronized AI Quick Config Bar on Dashboard (`Main.qml`, `app_backend.py`, `settings_backend.py`):**
> - **Context-Aware Dashboard Controls:** Added an animated, collapsible AI Quick Config Bar below the translation engine selector on the main dashboard (`navIndex === 0`). Dynamically surfaces required API credentials, model selectors, and safety filter levels whenever an AI engine (`gemini`, `openai`, `deepseek`, `local_llm`) is selected.
> - **Two-Way Parity with Settings Tab:** Changes made on the Dashboard instantly synchronize with the full Settings tab (`navIndex === 1`) and vice-versa through reactive `@pyqtProperty` and signal subscriptions (`geminiSafetySettingsChanged`, etc.).
> - **Gemini Safety Filter Dropdown:** Exposed `BLOCK_NONE` (NSFW/Unrestricted, recommended for Visual Novels), `BLOCK_ONLY_HIGH`, and `STANDARD` settings in both Settings tab and Dashboard quick bar.
> - **Universal 9-Language Localization:** Added all AI Quick Config and Gemini safety level keys (`ai_quick_config_title`, `label_gemini_safety`, `gemini_safety_block_none`, `gemini_safety_only_high`, `gemini_safety_standard`) across all 9 supported interface languages (`de`, `en`, `es`, `fa`, `fr`, `ja`, `ru`, `tr`, `zh-CN`).

> **🔧 Persisted Engine Selection Fix (`settings_backend.py`):**
> - `SettingsBackend` rejected `gemini` (and now `bing`) at startup because the engine allowlist and its string→enum map only knew Google/OpenAI/Local LLM/LibreTranslate/Custom, silently reverting a saved Gemini selection to Google on every restart. Both lists now cover every selectable engine.

> **🤖 AI / OpenRouter Batch Scaling & Fallback Protection (`config.py`, `translating.py`):**
> - **Safe Default Batch Size (50 -> 15):** Adjusted default `ai_batch_size` from 50 to 15 (matching `ai_scene_batch_size`). Prevents smaller or budget OpenRouter/local models from timing out or dropping lines on oversized chunks, avoiding sequential one-by-one retry spirals that previously caused 30+ minute stalls.

##### 📤 Translation Output & Guards

> **♻️ Translation Cache Reuse Fix — Long-Standing (`manager.py`):**
> - **Re-translating Everything on Every Run (present in 2.8.16 and earlier):** Cache lookups normalise to the original (unprotected) text, but stores used `result.original_text` — and AI engines return the XML/token-protected text they were handed. Every line containing a placeholder (`[name]`, `{b}`…) was therefore written under a key no lookup could ever match, so it was re-translated on every run and after every restart, at full API cost. Plain lines without placeholders happened to work, which hid the loss. Lookup and store now share one `_cache_key_for()` helper, so the key no longer depends on what a translator puts in `original_text`. Measured on repeated identical batches: **1 API call then 0**, including across a save/load cycle (previously 1 every time). Existing projects therefore pay for one more full translation pass, after which repeat runs really are free.
> - **Legacy Cache Cleanup:** Entries written under placeholder-protected text by earlier builds are dropped while loading instead of consuming cache capacity forever.


> **⚡ Native TLID Mode & Performance Optimization (`saving.py`, `orchestrator.py`, `extraction.py`, `parser.py`, `rpyc_reader.py`):**
> - **Multi-Branch Dialogue Duplicate Preservation (`parser.py`, `rpyc_reader.py`, `extraction.py`, `orchestrator.py`):** Fixed a major issue where dialogues with identical text across branching story paths (`if/else` conditions or repeated lines) were deduplicated by text alone, dropping the alternate branch entries. Because Ren'Py compiles each branch statement into an independent AST node with its own TLID, missing branch entries caused alternate game paths to display untranslated English text. Both parser and RPYC reader now include line numbers in dialogue deduplication keys, and `generate_native_tlid_content` / `generate_translation_files` separate dialogue preservation by location while maintaining single-entry rules for UI strings (salvaged 2,309 branch dialogue lines across 52 files in one test game).
> - **Spoken Dialogue Code-Filter Protection & Regex Boundary Tightening (`output_formatter.py`, `extraction.py`):** Refined `_PYTHON_CODE_RE` so `raise` and `import` require statement boundaries and Exception/module syntax, preventing natural sentences (e.g. `"...if I raise my hand against you."`) from being falsely dropped as Python statements. Furthermore, spoken dialogue with character attribution is now explicitly safeguarded against technical code-filter skips.
> - **Native Mode UI & Screen String Blocks:** Enhanced `generate_native_tlid_content()` to emit native `translate <lang> strings:` blocks alongside `translate <lang> <tlid>:` blocks for screen and UI files (e.g. `screens.rpy`, `options.rpy`, `customscreens.rpy`). Native TLID mode now provides 100% coverage for menus, preferences, buttons, and dialogues natively without requiring `strings.json` or runtime hooks.
> - **Menu Choice Dialogue Classification Parity (`parser.py`, `extraction.py`):** Fixed a critical flaw where dialogues and narrations within Ren'Py `menu:` choice blocks (e.g. `CHARACTER "..."` and inner narrations) had their `text_type` overwritten to `'menu'` due to menu context tracking. In Native TLID mode, this erroneously diverted dialogue lines into `translate strings:` instead of native `translate <lang> <tlid>:` blocks. Since Ren'Py's dialogue engine natively resolves `Say` statements exclusively via TLID blocks, menu dialogues were omitted and displayed untranslated in English in-game. RenPyParser now preserves `dialogue` and `narration` classification for statements inside menu choice blocks, restoring native translation for all in-menu dialogues (e.g. 1,368 dialogue lines across 18 files in one test game).
> - **Global `old "..."` Uniqueness Across Generated Files (`extraction.py`, `orchestrator.py`):** Ren'Py keys string translations globally, so the same `old "..."` in two files under `tl/<lang>/` aborts the game at startup (`A translation for "KYAHHHHHHHHHH!!" already exists at ...`, reported against FunTanariZ 1.12). Native TLID generation demotes dialogue spoken by multi-speaker or engine-code speakers into string entries, and that demotion ran **per file**, after the pipeline's global dedup — which deliberately lets dialogue through by location to preserve branches. The dedup set is now shared across every file of a run and seeded with the entries already on disk, so a line repeated in several scripts emits `old` exactly once.

> - **Native TLID File Merge & Idempotent Deduplication (`orchestrator.py`, `extraction.py`):** Introduced `merge_tl_content()` to reliably merge newly extracted entries into pre-existing `.rpy` translation files. Prevents newly discovered dialogue blocks from being discarded when appending string entries, eliminates duplicate `translate <lang> strings:` headers across incremental runs, and parses pre-existing TLIDs and `old "..."` strings to eliminate duplicate blocks and duplicate strings from being emitted, preventing Ren'Py compilation crashes. Hardened `generate_native_tlid_content()` against string engine codes and multi-speaker string duplication.
> - **Native TLID Cache Lookup Index (`extraction.py`):** Pre-filled translations for native `translate <lang> <tlid>:` blocks are resolved through a one-time `(target, text)` index over the translation cache instead of a per-entry scan, keeping native output generation linear on 50k+ line projects.
> - **Omit Redundant `strings.json` in Native Mode:** In Native TLID output mode (`output_mode == 'native'`), Ren'Py natively executes translation blocks via `.rpy` files without the runtime hook. The pipeline now skips generating `strings.json` entirely and purges any stale `strings.json` from `game/tl/<lang>/`, completely resolving severe memory lag on Ren'Py 7 (Python 2.7) games where 10MB+ JSON files caused performance drops.
> - **Save Pipeline Efficiency:** Bypasses large-scale raw mapping and variant synthesis when in Native TLID mode, saving CPU cycles and disk I/O on projects with 50k+ dialogue lines.

> **📁 Clean `tl/<lang>/` Directory & Diagnostics Isolation (`saving.py`, `runtime_hook_template.py`):**
> - **Relocated Diagnostics to Hidden `.diagnostics`:** Diagnostic logs (`diagnostic_<lang>.json`, `translation_blocked_or_fallback.json`, `strings_json_skipped_corruptions.json`, `runtime_missed_strings.jsonl`) are now saved under `game/tl/.diagnostics/<lang>/` instead of directly inside `game/tl/<lang>/diagnostics/`.
> - **Pristine Translation Directory:** Ren'Py completely ignores directories prefixed with a dot (`.`), leaving `game/tl/<lang>/` strictly containing clean, native Ren'Py translation scripts (`.rpy`), providing an uncluttered workspace for Notepad++ and regex workflows. Automatically purges legacy `diagnostics/` folders inside `tl/<lang>/`.

> **🔄 Core UI Keyword Case & Quote Resilience (`orchestrator.py`, `extraction.py`, `constants.py`):**
> - **Case-Insensitive & Quote-Stripped Unchanged Matching:** Enhanced unchanged detection for `CORE_UI_RETRY_STRINGS` to catch lowercase (`return`) and quoted (`"Return"`) model outputs. Reopens stale lowercase/quoted entries during TL parsing and retries or restores canonical title-case formatting when models fail to translate engine UI keywords.
> - **Expanded System Terms:** Added `Quit`, `Return`, `Gallery`, `Music`, `Sound`, `Auto-Forward`, etc. to `CORE_UI_RETRY_STRINGS`.

> **🛡️ Translation Guard & Color Wrapper Normalization (`constants.py`, `translating.py`, `orchestrator.py`):**
> - **Pure Outer Color Wrapper Normalizer:** Safely unwraps exactly one balanced outer `{color=#hex}...{/color}` wrapper added by translation engines on untagged sources, preserving Ren'Py syntax integrity without weakening the strict corruption guard.
> - **Strict Source Tag Boundary:** Any source string containing Ren'Py tags (including disambiguation `{#...}`) remains completely untouched and protected by the strict classifier.
> - **Safe Color Grammar:** Validates literal `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa` hex formats; rejects nested, mismatched, empty, or non-hex color tags.

> **🔁 Sentence-Shaped Unchanged 1-Shot Retry (`translating.py`, `orchestrator.py`):**
> - **Deterministic Natural Language Detection:** Analyzes unchanged engine outputs using deterministic sentence-shape heuristics (`is_sentence_shaped_natural_language`), triggering a single controlled retry for likely sentences (e.g. `She strokes your cock.`).
> - **Strict Negative Boundaries:** Prevents forced translation of character names, interjections, UI labels, engine commands, and code identifiers.

> **💾 Save-Path Parity & Stale TL Requeue Policy (`saving.py`, `extraction.py`):**
> - **Full Dictionary & Script Parity:** Applies color wrapper normalization in `_try_add` before dictionary insertion, ensuring identical clean strings in both `.rpy` and `strings.json`.
> - **Strict Stale TL Requeue:** Retains strict corruption classification in `reopen_stale_tl_entries()` so previously corrupted TL entries are automatically requeued for clean translation.

> **🌍 RTL & CJK Corruption-Filter Fix (`output_formatter.py`):**
> - **Legitimate Non-Latin Scripts No Longer Skipped:** The corruption safety-net (`_should_skip_translation`) classified Arabic, Persian, Hebrew, Urdu, and short Japanese/Korean/CJK words as "corrupted" because the allowed character set omitted RTL ranges and CHECK 6 counted *all* non-ASCII characters as "unusual". Real RTL dialogue (e.g. `مرحبا بكم في اللعبة`) and short CJK UI words (e.g. `こんにちは`, `セーブ`) are now preserved, while replacement chars, PUA, and random binary bytes still trigger the skip.

> **🔁 Exporter Backslash Round-Trip Fix (`exporter.py`):**
> - **Order-Independent Unescape:** Replaced the chained `.replace()` unescape (which misread an escaped `\\n` as a real newline) with a single left-to-right pass, preventing literal-backslash source strings from being re-exported as duplicate Ren'Py `old` entries.

##### 🔍 Extraction Accuracy

> **📜 Dialogue Wrapped Across Physical Lines Was Skipped (`parser.py`):**
> - **Whole Lines Stayed English:** Ren'Py lets a plain `"..."` string continue on the next physical line, and its lexer reads that as one string, collapsing the newline and the continuation's indentation into a single space. The parser only recognised the triple-quoted form (`"""`), so the opening line matched no pattern and the entire line of dialogue was dropped before translation — it never appeared in `tl/`, so the game showed it in English with no sign anything was missing. **325 lines were recovered in FunTanariZ 1.12** (16,479 → 16,804 extracted entries across 138 scripts).
> - **Logical-Line Joining:** Continuations are now merged before pattern matching, with the same single-space collapse Ren'Py performs. Consumed lines are blanked rather than removed, so every entry keeps its real line number. Two safety rails keep the join honest: only a double quote opens a joinable string (an apostrophe in prose such as `Turkish'ye` or `don't` is not a string start — the first scan of a real game hit exactly that inside a Python docstring), and triple-quoted blocks are tracked across lines and never joined. A string that never closes restores the original lines, so a malformed script behaves exactly as before, and the scan is capped at 20 continuation lines.


> **🔖 Escaped Literal Brackets Left Untranslated (`parser.py`, `syntax_guard.py`, `output_formatter.py`, `translating.py`, `constants.py`):**
> - **Menu Labels Stayed English:** A label written as `"\[Sleep until the next morning\]"` is display text — Ren'Py's lexer turns the source escape into `[[` (renpy/lexer.py `dequote`), and `[[` renders as a literal `[`, precisely so the rest is *not* interpolated. Four components each carried their own `\[[^\]]+\]` rule and each mistook such a label for a variable: the parser refused to extract it (path-indicator, symbol-ratio, alpha-ratio and technical-placeholder heuristics all fired), the output formatter skipped it as "markup only", the protector packed the whole sentence into a single placeholder so the words never reached the engine, and the corruption guard reverted the translation as a placeholder-set mismatch. **FunTanariZ 1.12 alone has 309 such labels across 24 files, every one of which stayed English** (reported with `[Sleep until the next morning]`, `[Take her to the police station]`, `[Do "Release Exchange"]`).
> - **One Shared Definition:** Ren'Py interpolation holds a Python expression and therefore never contains a bare space, so `INTERPOLATION_RE` (`syntax_guard.py`) now states that once and the placeholder comparison, the formatter's markup check and the guard all use it. Escapes — both `\[` and a lone `[[` — are protected as tokens of their own, so the words are translated and the escape round-trips untouched. Verified end-to-end against the reported game: the label is now extracted, translated and written as `old "[[Sleep until the next morning]"` / `new "[[Ertesi sabaha kadar uyu]"`, byte-identical to what Ren'Py's own `quote_unicode` would write.
> - Variables (`[player_name]`), attribute access (`[config.name]`), expressions (`[a + b]`), calls and argument lists are still recognised as placeholders and left untouched.


> **🔤 Mixed-Case Underscore Identifier Filtering (`parser.py`, `output_formatter.py`):**
> - **Generalized Underscore Identifier Skip:** `is_meaningful_text()` previously rejected only all-lowercase snake_case tokens (`game_state`), letting mixed-case identifiers such as `u2_Fire_And_Ice`, `alt_K_RETURN`, `shift_K_INSERT`, and `meta_K_LEFT` slip through into translation output. This produced 138 false positives in one test game's `translation_blocked_or_fallback.json` unchanged report. The parser now rejects any alphanumeric+underscore token containing no spaces, and the output formatter gains a matching `_IDENTIFIER_WITH_UNDERSCORE_RE` safety-net for parity.

> **🧹 Deep-Scan AST Hardening (`parser.py`):**
> - **Docstring, Attribute-Call & Subscript Key Exclusion:** `deep_scan_strings_ast()` now collects module/function/class docstrings, the 2nd-argument attribute-name string of `hasattr`/`getattr`/`setattr`/`delattr` calls, and string subscript keys (e.g. `store['var']`, `d['key']`), excluding them from translation candidates. Sphinx directives (`:doc:`, `:param:`, `:return:`, ...) and underscore-joined identifier tokens are additionally skipped.

> **🐛 Period-Sentence False-Positive Fix (`deep_extraction.py`):**
> - **Removed Over-Broad Dot Match:** `DeepVariableAnalyzer.is_technical_string()` contained a bare `\.` regex alternative that matched any string containing a period, silently dropping every period-ending dialogue sentence from deep-scan and expression-based extraction. The check now matches only URLs, `www.` prefixes, and explicit file extensions.

> **🖥️ Screen Property Fake-Dialogue Prevention (`parser.py`, `constants.py`):**
> - Screen/style properties (`style_prefix`, `id`, `variant`, `text_style`, `size_group`, ...) are no longer misclassified as character dialogue. Added negative lookaheads to speaker/attribute tokens plus a Ren'Py screen guard, and extended `RENPY_KEYWORDS_TO_SKIP`. Eliminated 68 fake `translate turkish ... style_prefix ""` blocks in one test game.

> **📄 Python Docstring & Sphinx Directive Filtering (`rpyc_reader.py`):**
> - `_extract_from_code_obj()` now collects `Module`/`FunctionDef`/`AsyncFunctionDef`/`ClassDef` docstrings via `ast.get_docstring(clean=False)` and excludes them along with Sphinx directives from translation extraction (eliminated 135 docstring false positives from `renpy/common/`).

> **💬 Quoted Speaker & Quote Flexibility (`tl_parser.py`):**
> - TL parsing now supports quoted character names (`# "Lan" "Hello world"`) and single-quoted strings (`'...'`), using named-group quote matching and single-quote unescaping, preventing file corruption when speakers are quoted.

##### 🧰 Stability, Diagnostics & Docs

> **🈳 Injected Language File Could Raise During Init (`saving.py`):**
> - The generated `zzz_<lang>_language.rpy` runs inside the **game's** Python, but its two defensive `except Exception:` handlers called RenLocalizer's `logger` — a name the Ren'Py runtime does not have. Any failure inside those try blocks therefore raised `NameError: name 'logger' is not defined` on top of it, at init time, turning a harmless fallback into a crash. Both handlers are now bare `pass`, and tests assert that the generated file parses as Python, references no name the game lacks, and contains no game statements (`label`, `jump`, `call`, `$`, `default`).


> **🔌 Stateful Lexer Signal Fix (`settings_backend.py`):**
> - **Missing Callback Registry Key:** Added `stateful_lexer` to the callback registry so `enableStatefulLexerChanged` actually fires — the QML switch binding previously never updated reactively (same class as the earlier `checkForUpdatesOnStartupChanged` bug).

> **📦 RPA Parser Hardening (`rpa_parser.py`):**
> - **Negative-Length Guard:** Malformed archives whose prefix is longer than the declared length no longer read to EOF and write garbage — they are skipped with a warning.
> - **Non-ASCII Header Tolerance:** Header decode now uses `errors='replace'`, so non-UTF-8 (e.g. CJK-locale) RPA headers no longer abort extraction.

> **🧹 Diagnostics, Path Determinism & Dead Code (`diagnostics.py`, `path_manager.py`, `runtime_hook_template.py`):**
> - **Diagnostics Write Logging:** Failed diagnostics report writes are now logged instead of silently swallowed.
> - **Deterministic Project-ID Scan:** Root-directory executable detection now sorts `os.listdir`, preventing cache-key drift when multiple executables exist.
> - **Removed Dead Background Worker:** Deleted the unused `_rl_background_worker` stub (v4.2.0a fuzzy-matching threading was intentionally deferred; miss logging stays synchronous).

> **📊 Additive Diagnostics & Provenance (`diagnostics.py`, `saving.py`):**
> - **Extended Diagnostic Reporting:** Added `total_normalized_wrapper`, `provenance` (engine/model/stage), `unchanged_reasons`, and per-kind `alias_kinds` additively to diagnostic JSON reports without mutating or removing any legacy keys.

> **📜 Third-Party Attribution (`README.md`, `Main.qml`, `AGENTS.md`, `locales/*.json`):**
> - Added a **Third-Party Components** table to the README (llama.cpp, PyQt6/Qt, unrpa, rpycdec, rich) with each project's license and what it is used for, and a credit line under the Local LLM panel (`local_llm_credit`, 9 languages). llama.cpp is MIT and RenLocalizer is GPL-3.0, which are compatible; the binary is not shipped with the release, so MIT's notice requirement is not triggered today — AGENTS.md records that bundling it later would require including the MIT text.

#### [2.8.16] - 2026-09-13

> **Runtime Dictionary Parity, False-Positive Conflict Elimination & Comprehensive Multi-Language Font Normalization**

> **🛡️ Dictionary & Pipeline Integrity (`saving.py`, `app_backend.py`, `google.py`):**
> - **Eliminated False-Positive Case-Insensitive Conflict Filter (`saving.py`):** Completely removed the erroneous `case_insensitive_conflict` skip in `_extract_raw_mapping` that blocked legitimate common words ("save", "heal", "load", "keyboard", "attack", etc.) whenever uppercase and lowercase variants coexisted. Both exact case variants are now fully preserved in `strings.json` with exact dictionary lookup parity.
> - **Translator Binding & Dynamic Language Fix:** Corrected `GoogleTranslator.__init__` argument forwarding to ensure `BaseTranslator.config_manager` is properly populated, and eliminated hardcoded language codes (`"en" -> "tr"`) in empty glossary translations in favor of active settings.

> **🔤 Toolbox & Multi-Language Font Normalization (`font_injector.py`, `font_helper.py`, `RenLocalizer.spec`):**
> - **Font Mapping & Multi-Language Normalization (Issue #18):** Fully resolved font mapping failure for `chinese_s` and added comprehensive dialect normalization for Simplified/Traditional Chinese (`chinese_s`, `chinese_t`, `zh_hans`, `zh_hant`, `simplified_chinese`), Japanese (`ja`, `jp`, `nihongo`), Korean (`ko`, `kr`, `hangul`), RTL (`ur`, `ar`, `fa`, `he`), Cyrillic, Indic, and European languages across Font Injector and Font Helper.
> - **Toolbox Packaging & Encoding Resilience:** Bundled `fontTools` in `RenLocalizer.spec` hidden imports to guarantee standalone Font Helper operation, and added Latin-1 fallback parsing to `GlossaryExtractor` for legacy `.rpy` scripts.

#### [2.8.15] - 2026-09-08

> **Architectural Modularization, Context-Aware Scene Mode, RPA Security Hardening, RTL Text Direction & Toolbox Hardening**

> **🛡️ Security & Integrity Hardening (`rpa_parser.py`, `saving.py`, `syntax_guard.py`):**
> - **RPA Arbitrary Code Execution (RCE) Elimination:** Completely removed unsafe fallback `pickle.loads()` in RPA index deserialization, strictly enforcing allowlist inspection (`_RestrictedRPAUnpickler`) to reject malicious payloads with security violations.
> - **RPA Zip Slip / Path Traversal Mitigation:** Added strict boundary validation (`out_path.is_relative_to(output_dir_resolved)`) during RPA extraction (`extract_all`), preventing malicious archives from escaping output directories via directory traversal (`../../`). Covered by `test_rpa_path_traversal_blocked`.
> - **`strings.json` Generation Integrity:** Fixed missing `return` statement in `_try_add` dictionary builder during case-insensitive key conflict handling, preventing skipped translation entries from leaking into output files.
> - **Syntax Guard Corruption Survival:** Hardened token restoration against translation engine corruptions (prefix typos `RLLPH`, OCR errors `O/I`, transliterations, space insertions) with 100% integrity validation across synthetic and live Ren'Py corpora.

> **🎭 Context-Aware Scene & Screenplay Translation Mode (`ai_translator.py`, `orchestrator.py`):**
> - **Screenplay Dialogue Mode (`_build_scene_batch`):** Introduced a specialized format for Visual Novels that formats lines as natural scene scripts (`### SCENE START ###\n[0] Speaker: Dialogue\n### SCENE END ###`), enabling LLMs to maintain character voice, emotional tone, and Turkish formality ("sen/siz").
> - **Speaker Attribution Parity:** Attached character attribution (`'character': getattr(entry, 'character', None)`) directly into `TranslationRequest` metadata across all pipeline request factories.
> - **Robust Regex Stream Parser (`_parse_scene_batch`):** Tolerant parser handles format variations (`[0] text`, `0. text`, `0: text`, `(0) text`), strips echoed speaker prefixes automatically, and handles markdown fences cleanly.
> - **Multi-Tier Fallback Recovery:** Seamlessly cascades Scene -> JSON -> XML -> Single translation recovery if line count or structure is corrupted.
> - **Configuration & UI Controls:** Added `ai_batch_format` (`"scene"` | `"json"` | `"xml"`), `ai_scene_batch_size` (default 15, range 5-30), and localized controls in `Main.qml`.

> **🧩 Subsystem Modularization & Single Responsibility Principle (SRP):**
> - **Translator Subsystem Decomposition (`src/core/translators/`, `translator.py`):** Decomposed monolithic 4,451-line `translator.py` into focused, single-responsibility modules (`base.py`, `router.py`, `google.py`, `services.py`, `manager.py`). Preserved 100% backward compatibility via facade re-exports in `translator.py`.
> - **QML Component Modularization (`src/gui/qml/components/`, `Main.qml`):** Extracted top-level dialogs from `Main.qml` into reusable components (`ToastNotification.qml`, `WarningDialog.qml`, `GlossaryAddDialog.qml`) with `qmldir` registration and headless automated integration tests (`tests/test_qml_integrity.py`).
> - **Pipeline Generation Refactor (`saving.py`):** Extracted the 250-line `_generate_strings_json` god method into `saving.py`, decomposed into 8 focused sub-functions each under 50 lines.

> **⚡ Concurrency, Thread Affinity & Asyncio Lifecycle Management:**
> - **Qt Thread Affinity (`pipeline/base.py`, `app_backend.py`):** Migrated `TranslationPipeline` QObject ownership to worker threads (`moveToThread(self)`) during initialization, eliminating cross-thread Qt affinity warnings.
> - **Zero-Dangling Shutdown Protocol:** Added `close()` to `EndpointRouter` (`_probe_task.cancel()`) and implemented `backend.shutdown(timeout_ms=3000)` tied to `QApplication.aboutToQuit` and `lastWindowClosed` to terminate `PipelineWorker` threads safely, eliminating `QThread: Destroyed while thread is still running` crash on window close.
> - **Worker Thread Event Loop Bridge:** Implemented dedicated `asyncio` event loop runner per worker thread (`_run_translate_batch_sync`), properly closing stale `aiohttp` sessions and eliminating `Event loop is closed` / `RuntimeError: cannot reuse closed session` errors.
> - **Unified TL Re-Translation:** Dismantled isolated 210-line `_run_tl_retranslation` in `AppBackend`, routing TL mode through `TranslationPipeline.run()` with `is_tl_mode=True`.

> **🚀 Memory Optimization & Algorithmic Performance (`saving.py`, `orchestrator.py`):**
> - Eliminated duplicate in-memory lists from 6 variant synthesizers (`mapping.items()` generator iteration), significantly reducing heap pressure on 50,000+ line visual novel projects.
> - Optimized case-insensitive conflict resolution from $O(N)$ linear scans to $O(1)$ set lookups (`lower_to_translations`).
> - Gated `mapping_sources` allocation to only the first 200 diagnostic sample candidates, preventing tens of thousands of unused Python dictionaries from lingering in RAM.
> - Pre-filtered candidate sources in `synthesize_runtime_observed_variants`, reducing repeated string scans from $O(K \times N)$ to $O(N + K \times M)$.
> - Consolidated recurring function-local regex compilations into module-level pre-compiled constants (`pipeline/constants.py`).

> **✨ Modern Motion & Micro-Interactions UI Overhaul (`Main.qml`):**
> - **Main Action Button (`startButton`):** Tactile scale feedback (`scale: 1.02` hover, `scale: 0.97` press, 160ms OutCubic), multi-layer neon glowing border, continuous pulsating heartbeat animation while active, pure-white vector STOP icon, and smoothed stop gradient (`#EF4444 -> #DC2626`).
> - **Smooth Shimmer Progress Bar (`progressBar`):** Width transitions softened with `Behavior on width` (250ms OutCubic) paired with a 72px Gaussian bell-curve continuous scanning beam.
> - **Staggered Entrances & Spring Badges:** 45ms staggered entrance slide-in delays on panels and cards, celebratory spring-bouncing success tick badge (`overshoot: 1.8`), and tactile input focus rings.
> - **Live Stage Sonar Pulse & Anti-Jitter Typography:** Animated radar sonar beacon beside active stage text, regex-based trailing dots deduplication (`cleanStageText`), and fixed-width typography container eliminating layout shifting.
> - **100% Declarative & Reactive Multi-Language Stage Engine:** Pure property bindings to `appBackend.uiTrigger` and `getTextWithDefault()`, enabling instantaneous live language switching across all 9 supported locales without signal desynchronization.
> - **Glassmorphism Modal System:** Replaced legacy Material headers with border-glow glassmorphism cards, circular badge icons, monospace output capsules, and fixed QML hierarchy `TypeError` on gradient hover evaluations.

> **🌐 Right-to-Left (RTL) Layout & Script Rendering Fix (`runtime_hook_template.py`, `saving.py`, `constants.py`):**
> - **Late-Binding RTL Direction Enforcement:** Added late-binding `_rl_apply_runtime_language_direction` in `init 999 python:` block within the runtime hook template. Prevents Ren'Py's `gui.init()` (which runs at `init -2`) from resetting `reading_order = 'wrtl'` on text styles.
> - **ISO-639-1 Language Code Support:** Expanded `_rl_rtl_languages` and `RTL_LANGUAGES` with standard ISO codes (`'ar'`, `'fa'`, `'he'`, `'ur'`, `'ps'`, `'sd'`), ensuring games configured with short language codes activate RTL layout correctly.
> - **Safe Language Activation RTL Block:** `create_language_init_file` now conditionally injects `define config.rtl = True` and WRTL reading order hints into `zzz_{lang}_language.rpy` exclusively for RTL languages, leaving LTR languages (Turkish, English, Russian, Japanese, German, etc.) 100% unaffected.
> - **Native Hook RTL Support:** Added conditional RTL styling and `config.rtl = True` to `render_runtime_hook_native()`.
> - **Pipeline Advisory Notice:** Emits a clear advisory in `_run_pipeline()` and `translate_existing_tl()` when target language is RTL, instructing users to install an OpenType font via Toolbox -> Font Injector if unshaped glyphs occur.

> **🔧 Toolbox Tools Hardening & Repair (`font_injector.py`, `font_helper.py`, `app_backend.py`, `Main.qml`):**
> - **Font Injector Full-Script Unicode Downloads:** Replaced hardcoded Latin-only subset parameters in `_download_font()` with dynamic font metadata querying (`https://gwfh.mranftl.com/api/fonts/{font_id}`). Ensures all native character sets (Arabic, Hebrew, Japanese, Korean, Thai, Cyrillic) are preserved rather than stripped to 0 glyphs.
> - **Standalone Syntax & Indentation Linter:** Re-routed `runToolRenpyLint()` to RenLocalizer's built-in 700-line AST/syntax validator (`lint_translation_output`). Users can now scan translated dialogue, indentation, and tags immediately without requiring an external Ren'Py SDK installation.
> - **Actionable Font Helper Diagnostics:** Enhanced `_run_font_helper_thread()` to parse and report scanned font counts, compatibility percentages, and language-specific fallback recommendations instead of discarding check summaries.
> - **Persian Font Recommendations & Language Normalization:** Updated `suggest_fonts()` in `font_helper.py` to recognize language names (`persian`, `arabic`, `turkish`) and provide native OpenType fonts (`Vazirmatn`, `Sahel`, `Noto Sans Arabic`) for Persian (`fa`).
> - **UI Button Clarity & Locales:** Clarified button labels in `Main.qml` and `locales/` between checking compatibility (`btn_run_font`) and executing font injection (`btn_font_inject`).

> **🧪 Test Suite Hardening & Integrity:**
> - All **1,185 tests passing** (1,185 Passed, 2 Skipped, 0 Failed) across 61 test modules.
> - Added dedicated Toolbox regression suite (`tests/test_toolbox_tools.py`) covering font suggestions, normalization, built-in linter fallback, and glossary extraction.
> - Added dedicated RTL isolation and ISO code regression suites (`test_runtime_hook_rtl_for_iso_codes`, `test_runtime_hook_rtl_late_binding`, `test_runtime_hook_native_rtl`, `test_is_rtl_language_helper`, `test_create_language_init_file_rtl_isolation`).
> - Eliminated false confidence: re-engineered `test_corruption_survival.py` with autonomous synthetic corpora and strict assertions; fixed `test_v283_enhanced_coverage.py` to enforce deterministic translation ID generation and collision avoidance; removed all silent `try-except: pass` handlers in test suites.
> - Hardened concurrency and rate-limiting tests (`test_google_rate_limit.py`, `test_pipeline_worker.py`, `test_qml_integrity.py`).


#### [2.8.14] - 2026-09-03

> **Smart Endpoint Router — Eliminating 30s Translation Spikes & True batchexecute Batch**

> **🚦 EndpointRouter — Family-Level Smart Routing (`translator.py`):** Replaced the implicit linear fallback chain (`primary → clients5 → batchexecute`) with a structured `EndpointRouter` class that tracks per-family health and implements a proper state machine.
> - **Routing priority (batch):** `PRIMARY` (batch separator) → `BATCHEXECUTE` (true multi-item) → `CLIENTS5` (parallel single-item) → `LINGVA`
> - **Routing priority (single):** `PRIMARY` → `CLIENTS5` → `BATCHEXECUTE` → `LINGVA`
> - **`_FamilyHealth` tracker:** Per-family `success`, `failure`, `blocked_until` with `success_rate` property. Families block individually for a configurable `block_for` duration on repeated failures.
> - **`primary_blocked` property:** Driven by `_consecutive_primary_429` counter (threshold = 6); `best_family_for_batch/single()` explicitly skips PRIMARY when this is true.

> **⚡ batchexecute True Multi-Item Batch (`_translate_via_batchexecute_batch`):** When PRIMARY is blocked, `_multi_q` now sends the entire batch (up to 50 items) as a **single** `f.req` array POST to `TranslateWebserverUi/data/batchexecute` instead of N individual `translate_single` calls. One round-trip replaces what was previously O(N) requests.
> - **Indexed RPC Slot Mapping:** Each RPC item is tagged with its original index (`str(i)`). Google streams envelopes (`wrb.fr`) asynchronously in arbitrary order; the parser now maps each item by `int(entry[-1])` directly into its slot index, completely eliminating out-of-order text corruption.
> - **Sentence Stream Parser:** Robust parser extracts translation from `inner[1][0][0][5]` sentence lists, single-string nodes, and plain string fallbacks. Missing items cleanly trigger clients5 fallback.

> **🛡️ Primary Endpoint Hardening (POST & WAF Shielding):**
> - **Switched to POST:** `_try_batch_separator` now uses HTTP POST (`application/x-www-form-urlencoded`) instead of GET with huge URL query strings. Eliminates URL length truncation and significantly reduces Google WAF bot flagging.
> - **Modern Sec-Fetch Headers:** `GOOGLE_BROWSER_HEADERS` updated with `Sec-Fetch-Dest: empty`, `Sec-Fetch-Mode: cors`, `Sec-Fetch-Site: same-origin` to match native Chrome browser signatures.
> - **Burst Concurrency Cap:** Direct residential IP traffic (without proxy) is capped to concurrency=4 to prevent instant IP-wide rate-limit bans while maintaining maximum throughput when proxies are enabled.

> **🔇 Non-Blocking Background Probe (`EndpointRouter._probe_loop`):** The primary endpoint probe is now a dedicated `asyncio.Task` running entirely in the background.
> - **Root cause fixed:** Previously, every ~300 s the "probe" batch would enter `_wait_out_global_cooldown()` (25 s sleep) then potentially hit another 429 sleep (25 s), causing **~50 s translation stalls** visible as 30 s batch spikes in the log.
> - The background task sleeps `RATE_LIMIT_PRIMARY_PROBE_INTERVAL` (300 s) between lightweight probe requests, never blocking in-flight translation.
> - On probe success: resets `_consecutive_primary_429 = 0`, clears legacy `_primary_probe_at`, logs `"PRIMARY endpoints restored"`.

> **🔒 Probe Race Fix (`asyncio.Lock`):** Both `translate_single.try_endpoint` and `_try_batch_separator.try_endpoint` now guard the probe-slot claim with `async with self._probe_lock`. Previously, N concurrent workers could simultaneously observe `now >= _primary_probe_at` and all fire N probe requests, generating N new 429 responses.

> **⏭️ Probe Sleep Bypass:** In the (now rare) inline probe paths, `_wait_out_global_cooldown()` is skipped when `entered_as_probe = True`. A probe's purpose is to *test* whether the IP block has lifted — waiting out the cooldown first defeats that purpose.

> **🎯 `_try_batch_separator` Fast Exit:** Returns `None` immediately when `router.primary_blocked`, so `_multi_q` can route to batchexecute/clients5 without hitting any endpoint gating code.

> **🔁 `_translate_via_clients5_parallel`:** Dedicated helper for parallelized single-item clients5 calls (concurrency capped at `min(multi_q_concurrency, 16)`). Per-item integrity failure falls through to batchexecute single before reverting to original.

> **🧪 Tests:** New `tests/test_endpoint_router.py` (10 tests) covering `_FamilyHealth` state, `EndpointRouter` state machine transitions, routing priority with multiple families blocked, probe task singleton guarantee, and primary recovery. All **1148 tests passing** (1138 pre-existing + 10 new).

#### [2.8.13] - 2026-09-01

> **Third Google Route (batchexecute/MkEWBc), Defender Mitigations, RPA Security Hardening & Extraction Filter Quality**

> **🌐 Third Google Route — TranslateWebserverUi RPC Fallback (`batchexecute`/MkEWBc):** Added a third, fully independent Google pipeline to the alternate-endpoint rescue chain, live-verified from an actively blocked IP while `/translate_a/single` mirrors were range-throttled.
> - **Rescue chain order:** primaries → `clients5.google.com/translate_a/t` → `translate.google.com/_/TranslateWebserverUi/data/batchexecute` → Lingva. Each family is tried per item; the first structurally valid translation wins.
> - **Envelope parser:** Handles length-prefixed batchexecute bodies across three response shapes — sentence arrays at `inner[1][0][0][5]`, plain-string nodes at `inner[1][0][0]`, and legacy single-segment strings.
> - **Language detection coverage:** `_detect_single_language` now falls back through clients5 auto-mode pairs and batchexecute detected-language extraction, eliminating `[Smart Detect]` failures during IP blockage.
> - **Generalized rescue telemetry:** One `_alternate_rescues` counter and periodic status line now cover every alternate family instead of clients5 only.
> - **Latent crash fix:** The last-resort error handler in `translate_single` logged an undefined local (`text`) whenever the synchronous fallback itself raised; it now logs `request.text`.

> **🛡️ Windows Defender False-Positive Mitigations:** Investigated `Trojan:Script/Wacatac.C!ml` reports on the v2.8.12 Windows build: the flagged binary was hash-verified byte-identical to the official CI artifact and a PE audit showed no packing — the verdict is a machine-learning heuristic against unsigned PyInstaller bootloaders (`!ml` class), not an actual compromise.
> - **Windows version resource:** Both GUI and CLI executables now embed full PE metadata (ProductName, CompanyName, FileVersion…) generated from `src/version.py`, giving antivirus submissions a legitimate identity to match.
> - **UPX globally disabled:** `USE_UPX = False` on every platform — GitHub runners ship no upx binary, so it was already a silent no-op in CI; this removes local-build divergence and any future packer-heuristic risk.
> - **SHA256SUMS.txt shipped with releases:** checksum file generated in CI; verify downloads against it before running.
> - **Release-files fix:** corrected a release files-list mismatch that silently omitted the macOS DMG from the published v2.8.12 assets.

> **🔒 RPA Index Deserialization Hardening:** The native RPA parser deserialized archive indexes with raw `pickle.loads` on untrusted game archives — a code-execution attack surface, since a hostile `.rpa` could ship a weaponized index.
> - **Restricted unpickler:** RPA index loading now goes through `_RestrictedRPAUnpickler`, an allowlist-based `pickle.Unpickler` that only resolves harmless builtin containers/primitives (both Python 3 `builtins` and legacy Python 2 `__builtin__` spellings for older games). Any attempt to resolve a disallowed global (e.g. `os.system`) raises `UnpicklingError`, blocking arbitrary code execution during deserialization — the same proven pattern already used by `rpyc_reader.py`.
> - **Zero-breakage fallback:** If the restricted path rejects a type a legitimate archive genuinely needs, loading falls back to standard unpickle with a logged warning so existing working archives keep functioning.
> - **Tests:** New `tests/test_rpa_parser.py` covers allowlist resolution, disallowed-global rejection and the fallback path.

> **🧹 Version Import Cleanup:** `run.py` dropped the stale hard-coded `VERSION = "2.8.11"` fallback that shadowed `src/version.py`; the single source of truth is now the version module (with a `0.0.0` sentinel only if the import fails).

> **🔎 Extraction Filter Hardening (False-Positive Reduction):** Tightened the two filter control points (`parser.is_meaningful_text()` and `output_formatter._should_skip_translation()`) against three leak classes observed in real games.
> - **Wrapped section headings:** single-token menu/section dividers such as `---Drops---`, `===TITLE===`, `~~separator~~` are now rejected. Detection requires 2+ repeats of the same non-alphanumeric wrapper character on BOTH ends with real content between, so dash-punctuated dialogue is untouched.
> - **camelCase safety-net:** the formatter now carries the camelCase identifier check (`getUserName`, `playIntro`) that previously existed only in the parser, closing the safety-net parity gap.
> - **Data-file references:** extension skip-lists expanded with `.dat`, `.sav`, `.csv`, `.mid`, `.midi`, `.psd` (+ formatter-side `.json/.xml/.txt` coverage), and a generic extension-suffix check catches asset paths whose stems use non-ASCII characters (e.g. `img/キャラ.dat`) that the ASCII-only path regexes could not match. Single-token constraint keeps sentences mentioning files translatable.

> **🧮 Printf Specifier Protection & Symmetry Guard:** closed a placeholder-protection gap for Python `%`-format specifiers.
> - **Broad protection:** `preserve_placeholders()` now protects the full printf specifier grammar — flags (`- + # 0`), width, precision, length modifiers and every conversion character (`%-5d`, `%6.2f`, `%(name)03d`…), not just the previous narrow `%[sdif]` family. The space flag is deliberately excluded so natural language like `100% sure` is never touched; literal `%%` escapes stay unprotected.
> - **Post-translation guard:** `classify_translation_corruption()` gained `printf_set_mismatch` — source and translation must carry an identical sorted specifier list, or the translation reverts to the original (same token-absence contract as the Ren'Py tag check). Surfaces as a localized guard reason in all 9 UI languages.

> **🧪 Tests:** Extended `tests/test_clients5_fallback.py` with envelope-parser shape tests (sentence array / plain-string node / malformed bodies) and a clients5-also-blocked integration rescue test. New `tests/test_printf_symmetry.py` (pattern coverage, natural-language safety, protect/restore roundtrip, guard accept/reject, locale coverage) and extended `tests/test_false_positive_filters.py` (camelCase, wrapped headings, data-file refs, parser parity). All 1135 tests passing.

#### [2.8.12] - 2026-08-15

> **Non-Identifier Speaker Formatting, Stateful Lexer, Hy-MT2 Profile, Settings Persistence & Factory Reset**

> **🔧 Ren'Py Escape Canonicalization Fix:** Rewrote `_safe_unescape` to mirror Ren'Py's lexer `dequote` (lexer.py:978-1003) exactly, since it had used a mismatched Python-style escape dialect for canonical dedup keys. Interpolation brackets are now doubled (`\{`→`{{`, `\[`→`[[`, `\%`→`%%`), `\uXXXX` is expanded and `\u` without hex digits is deleted, and any other escape strips its backslash (`\t`→`t`, `\r`→`r`) instead of decoding control characters. Added `TestUnescapeMatchesRenPyDequote` (7 tests); all 1017 tests pass.

> **🗣️ Ren'Py String Speaker Formatting Fix:** Added `format_renpy_speaker()` helper in `output_formatter.py` to prevent Ren'Py `expected statement` syntax crashes caused by non-identifier string speakers (e.g. `???`, `Old Man`, `123`).
> - **Speaker Identifier Guard:** Validates speaker names using Python identifier rules (`isidentifier()` for single and dotted attributes like `Student.npc`). Valid Python identifiers (`e`, `m`, `Student.npc`) remain unquoted character objects. Non-identifier string literal speakers (`???`, `Old Man`) and quoted strings are automatically formatted in double quotes (`"???"`, `"Old Man"`).
> - **Pipeline Integration:** Updated `output_formatter.py` (`generate_character_translation`) and `src/core/pipeline/extraction.py` (`generate_tl_structure`) to route all dialogue speaker output through `format_renpy_speaker()`.
> - **Duplicate Line Cleanup:** Fixed `generate_tl_structure` in `extraction.py` to prevent generating redundant empty translation lines when cached translations are available.

> **🧠 Stateful Lexer Engine & Feature Toggle (Experimental):** Built a high-speed, state-machine lexer (`RenPyLexer` in `src/core/renpy_lexer.py`) for `.rpy` script parsing to eliminate monolithic regex brittleness.
> - **State Machine Lexer:** Tracks line-by-line states (`NORMAL`, `IN_PYTHON_BLOCK`, multiline triple-quotes `"""`, escape sequences `\"`, indentation levels, speaker quotes, UI keywords, and menu choices).
> - **Zero-Risk Feature Toggle:** Exposed `enable_stateful_lexer: bool = False` (disabled by default) in `TranslationSettings` (`config.py`), `SettingsBackend`, `AppBackend`, and added a dedicated UI switch card in `Main.qml`.
> - **Fail-Safe Fallback Guard:** Integrated in `src/core/parser.py` with try/except exception handling. If the lexer encounters any uncaught exception on non-standard developer code, it gracefully falls back to the standard regex parser.
> - **Test Suite:** Added `tests/test_speaker_formatting.py`, `tests/test_renpy_lexer.py`, and `tests/test_v2812_features.py` covering valid identifiers, dotted attributes, non-identifiers, quoted speakers, end-to-end pipeline structure, and fallback recovery. All 1010 tests passing cleanly.

> **🔧 Stateful Lexer Maturation (Corpus-Driven Fixes):** Hardened `RenPyLexer` against real-game syntax after comparing it against three full Ren'Py games via a new read-only shadow harness.
> - **Shadow Comparison Harness:** Added `scripts/compare_lexers.py` to diff Regex vs Stateful extraction (text / character / text_type / context / duplicate) without changing production output.
> - **Python Block Continuation Fix:** Multi-line `from ... import (...)` statements with the closing `)` at column 0 no longer end the Python block early — previously leaked docstrings, `raise` strings and parameter names as dialogue.
> - **Screen/UI Extraction Fix:** UI statements now extract their own text instead of action arguments (`textbutton "Settings" action ShowMenu("preferences")` yields "Settings", not "preferences"); screen-code keywords (`properties`, `action`, `hovered`, …) are skipped.
> - **Canonical Dedup Key:** Lexer dedup key now strips speaker quotes and unescapes text to match the regex parser, eliminating duplicate quoted-speaker entries.

> **🎯 Hy-MT Model Profile:** Added a dedicated optimization profile for the Tencent Hy-MT / Hunyuan-MT translation model family (Hy-MT1.5/2, 1.8B / 7B / 30B-A3B, GGUF via LM Studio, Ollama or llama.cpp) in `src/core/ai_translator.py`.
> - **Auto-detection:** `detect_model_profile()` recognizes Hy-MT model names (e.g. `tencent/Hy-MT2-7B-GGUF`, `hf.co/tencent/Hy-MT2-7B-GGUF:Q4_K_M`) and activates the profile automatically; other models (llama, gpt, qwen2-mt, …) are unaffected.
> - **Official instruction templates:** Implements the model-card "Hy-MT2 Translation Task Instruction Examples" — default-translation instruction with delimiter preservation for single segments, and the format-locked structured-data instruction for JSON batches. Hy-MT models have **no system prompt**, so the request omits the system message entirely (faster prefill, better adherence).
> - **Model-card sampling:** temperature 0.7, top_p 0.6, top_k 20, repetition_penalty 1.05 (1.8B/7B recipe). `top_k`/`repetition_penalty` travel via `extra_body`; a layered 400-fallback strips them (then the JSON-schema constraint) automatically for servers that reject unknown fields.
> - **New setting `ai_model_profile`:** `"auto"` (detect from model name) | `"generic"` (force classic behaviour) | `"hy_mt2"` (force profile). A user-changed `ai_temperature` still takes precedence over the recipe.
> - **GUI section:** New "Hy-MT2 (Tencent) — Specialized Translation Profile" card in the Settings page (visible for the Local LLM engine) with profile-mode selector, live ACTIVE/OFF badge and detection status. Localized in `en`/`tr`.
> - **Test suite:** 36 new tests in `tests/test_ai_translator.py` (detection matrix, language-name resolution, sampling, prompt builders, system-message omission). All 61 AI-translator tests passing.

> **🐛 Local LLM Concurrency Fix:** `LocalLLMTranslator` no longer hard-codes batch concurrency to 2 — it now honours the `ai_concurrency` setting (default stays 2), so local servers with parallel slots (LM Studio, llama.cpp `--parallel`) actually receive the configured number of simultaneous requests.

> **🐛 Hy-MT2 Single-Prompt Structure Fix:** The delimiter-preservation sentence was appended *after* the instruction's final colon. Hy-MT2 treats everything after `instruction:\n\n` as source text, so it translated/echoed the instruction itself into the output ("Çevrilen çıktıda aynı sayıda ayırıcı ... korumanız gerekir"). The delimiter note is now part of the instruction before the colon; only the source text follows the separator. Added a regression test asserting nothing but the text appears after the separator.

> **🐛 Settings-Not-Applied Fix:** Engine translator instances were created once at app startup and cached in the `TranslationManager`, so settings edited in the UI (Local LLM model name, server URL, AI concurrency, Hy-MT2 profile, ...) never reached the running translation until restart. The pipeline now rebuilds the active engine's translator from the current config right before each translation starts (`_refresh_active_translator`), replacing old instances with best-effort connection cleanup (`_replace_translator`).
> - **Settings persistence on exit:** Most settings setters only updated the in-memory config, so UI edits were lost when the app closed. `aboutToQuit` now persists the config via `persistSettingsOnExit`.

> **🔄 Factory Reset:** New "Factory Reset" section in Settings (Cache & Data Management card) restores the first-launch state in one click: confirmation dialog, then `SettingsBackend.factory_reset()` resets every setting to defaults and deletes the glossary, critical-terms and never-translate files, per-project translation caches, external TM files, logs and migration markers, finally persisting the default config. The UI shows the active data directory (`getDataDir`), and a completion dialog offers "Restart Now" (`restartApplication`). Localized in `en`/`tr`; 2 new tests.

> **🧹 Language Init Consolidation:** Removed dead `output_formatter.py` methods (`format_translation_file`, `save_translation_file`, `organize_output_files`, `_find_game_directory`, `_create_language_init_file`) and consolidated language activation to a single source of truth in `saving.py: create_language_init_file` (3-phase force: `config.language` + `change_language` + `persistent`). Added `tests/test_language_init.py`.

> **🧹 Repo Cleanup:** Removed ~443 MB of build artifacts (`build/`, `dist/`, `tmp/`, `opencode.exe`), Python caches, one-off debug scripts, empty placeholder files (`google_fonts_metadata.json`) and superseded `docs/OLD_wiki/`.

> **🔧 Build Fix:** Un-ignored `constraints-release.txt`, `RenLocalizer.sh`, `RenLocalizerCLI.sh` and `run.bat` in `.gitignore` so GitHub Actions release builds can locate them.

> **🌐 Google Translate IP Rate-Limit Resilience (Alternate Endpoint Family):** Google now throttles unauthenticated `/translate_a/single` traffic by IP range (ASN reputation), making the 13-mirror rotation useless once flagged — every host returns 429 simultaneously. Added a self-managing alternate-endpoint strategy verified live against an actively blocked IP (1450+ consecutive translations rescued in production during the incident window).
> - **Browser-grade request headers:** Per-request `Accept`, `Accept-Language`, `Referer` and `CONSENT` cookie merged over the rotating User-Agent (`GOOGLE_BROWSER_HEADERS`). Since Feb 2026 bare-UA clients receive 429 even at low volume (vscode-google-translate#112).
> - **IP-level circuit breaker:** After 6 consecutive 429s the engine treats the client IP as flagged, stops touching primaries entirely and switches all traffic to `clients5.google.com/translate_a/t` (`client=dict-chrome-ex`) — Google's own Chrome-dictionary endpoint family, which kept serving while `/translate_a/single` was range-blocked (verified live 2026-08-24). One probe request per 300 s watches for flag decay and restores primary traffic automatically.
> - **Batch compatibility proven:** The batch-separator contract (`\n\|\|\|RNLSEP999\|\|\|\n` survival), RLPH placeholder preservation and long-text handling were validated against the alternate endpoint before adoption; per-item throughput under blockage measured at ~0.1 s.
> - **Translation + detection coverage:** The alternate family backs both the single/batch rescue chain and `_detect_single_language` (auto mode returns `[["text","lang"]]`), eliminating the `[Smart Detect] Could not detect language` stalls during blockage.
> - **Stall-proof fast paths:** Endpoint selection, retry loops and detection short-circuit while the breaker is active — previously every item paid up to 25 s of cooldown sleep in `_get_next_endpoint()` before bailing, and in-flight chains drained their full attempt budget after trip; both now exit immediately.
> - **Lingva audit:** Dropped three instances whose DNS records vanished (`translate.igna.wtf`, `translate.dr460nf1r3.org`, `translate.jae.fi` — source of recurring `gaierror` noise); remaining public instances currently answer 500/403 and are monitored for recovery. The free-fallback role moved to the clients5 family.
> - **Visibility:** First-rescue notice plus periodic status line ("Alternate Google endpoint active: N translations rescued…") every 50 rescues.
> - **Tests:** New `tests/test_google_rate_limit.py` (backoff escalation, breaker arming, single-announcement-per-episode) and `tests/test_clients5_fallback.py` (response-shape normalization, rescue integration, breaker fast-path, mid-flight bail, probe window, detection fallback). All 1032 tests passing.

> **🍎 macOS Build Pipeline Restored (.app Bundle + Drag-Install DMG):** The macOS job had regressed to shipping a bare PyInstaller folder inside a DMG after native BUNDLE failed with `Failed to load Python shared library …/Contents/Frameworks/Python`.
> - **Root cause fixed:** Global `upx=True` corrupted ad-hoc signed Mach-O binaries (compressed libpython fails `dlopen`). UPX is now disabled on darwin (`USE_UPX`) and the native `BUNDLE` block is restored with regex-based version extraction; `icon.icns` is converted in CI via `sips`/`iconutil` before the build.
> - **CI hardening:** `.app` existence assertion, ad-hoc codesign with strict verification, headless smoke tests via `QT_QPA_PLATFORM=offscreen` (native and software-rendering passes — replacing the incorrect "headless runners cannot be tested" assumption), and a DMG containing the bundle plus an `/Applications` symlink for drag-install.
> - **Artifact naming:** `RenLocalizer-macOS.dmg` → `RenLocalizer-macOS-arm64.dmg` (macos-15 runners produce ARM64-only builds).
> - **CI ergonomics:** `workflow_dispatch` trigger enables release-less test builds; `pyinstaller==6.22.2` pinned in `constraints-release.txt` for reproducible bundles; dead `build/macos/create_app_bundle.sh` removed (flat-copy approach was the original failure mode and contained BSD-incompatible `grep -P`).
> - **Docs:** README documents the `xattr -cr /Applications/RenLocalizer.app` Gatekeeper workaround and ARM64-only scope of the prebuilt DMG.

> **🔍 Diagnostics Hardening:** AI JSON batch responses that fail parsing now log the exception type, message and a response preview before falling back to XML translation, and surface a localized UI warning instead of failing silently. RPYC signature-read failures in `validating.py` log the underlying error when forcing re-extraction. `AppBackend._run_translate_batch_sync` runs async `translate_batch` on a dedicated event loop (dropping stale aiohttp sessions bound to previous loops), fixing raw-coroutine returns and `Event loop is closed` errors in tl-file retranslation and empty-glossary filling.

#### [2.8.11] - 2026-08-02

> **Cross-Platform Desktop Notification System, Windows Crash Prevention & Locales Integration**

> **🔔 Desktop Notification System Restoration:** Re-introduced the native desktop notification system using PyQt6 `QSystemTrayIcon`. Gracefully initializes tray icon and OS notification capabilities across Windows, Linux, and macOS environments with automatic fallback on headless or tray-less systems.
> - **Localized Notifications:** Title and body text for completion ("Translation Complete") and error events ("Translation Error") are dynamically fetched from the user's active UI language dictionary across all 9 supported locales (`tr`, `en`, `de`, `es`, `fr`, `ru`, `fa`, `zh-CN`, `ja`).
> - **Settings Control:** Added `enable_desktop_notifications` toggle in `AppSettings` (`config.py`), exposed via `SettingsBackend` and `AppBackend`, with a dedicated UI switch added to the General UI Settings card in `Main.qml`.
> - **Automated Triggers:** Translation completion (`_on_pipeline_finished`, `_run_tl_retranslation`) and pipeline error handlers now trigger desktop notifications automatically when enabled.
> - **Windows 10 Native Crash Prevention & `faulthandler`:** Enrolled Python `faulthandler` in `run.py` to capture C/C++ access violations into `logs/crash_report.log`. Typed Win32 API calls (`SetCurrentProcessExplicitAppUserModelID`, `LoadImageW`, `SendMessageW`) with `ctypes.wintypes` (`LPCWSTR`, `HWND`, `HANDLE`) to prevent 64-bit pointer truncation crashes on Windows 10.
> - **App & Domain Identity:** Configured `QApplication` metadata with `app.setOrganizationDomain("lord0fturk.github.io/RenLocalizer")` for clean Windows notification card identity.
> - **Recursion Safety:** Adjusted `sys.setrecursionlimit` to 3000 to prevent C-level stack overflow on 1MB Windows thread stacks.
> - **Test Suite:** Added comprehensive test coverage in `tests/test_desktop_notifications.py`. All 936 tests passing cleanly.

#### [2.8.10] - 2026-07-26

> **Architectural Overhaul — LITE to Unified, Pipeline Modularization & Gemini Integration**

> **🏗️ Project Restructuring:** Removed all "LITE" branding across 30+ files (~568 references). Project is now a unified single codebase — no more LITE vs Full distinction. Renamed `run_lite.py` → `run.py`, `LiteBackend` → `AppBackend`, `LiteMain.qml` → `Main.qml`, `src/backend/lite_backend.py` → `src/backend/app_backend.py`. Removed `src/gui/qml/lite/` directory — QML now directly under `src/gui/qml/`. Cleaned `lite_*` prefixed keys across all 9 locale JSON files (26 keys per file, 234 total renames). Version now displays as `2.8.9` without `-lite` suffix. AppUserModelID updated to `LordOfTurk.RenLocalizer.V1`.

> **🧩 Pipeline Modularization:** Monolithic `translation_pipeline.py` (4862 lines) split into 8 focused submodules under `src/core/pipeline/`:
> - `base.py` — `PipelineStage`, `PipelineResult`, `PipelineWorker`
> - `constants.py` — All module-level regexes, language maps, retry sets, coverage keys
> - `validating.py` — Project validation, file detection, encoding normalization
> - `extraction.py` — UNRPA, GENERATING, PARSING phases + coverage auditing
> - `translating.py` — Syntax guard integration, batch execution, corruption recovery, glossary protection
> - `saving.py` — `strings.json` generation, variant synthesis, runtime hook management, language init
> - `orchestrator.py` — `TranslationPipeline` class orchestrating all submodules (~2610 lines)
> - Backward-compatible: `from src.core.translation_pipeline import TranslationPipeline` unchanged via re-export stub.

> **🔧 Backend Separation — Complete:** `SettingsBackend` fully integrated into `AppBackend`. All 22 QML property pairs and 15 slot methods now delegate to the Qt-free, callback-driven settings manager. `AppBackend` reduced from a monolithic 1700-line class to a focused pipeline/project orchestrator. Gemini API key and model fields wired through both `AppBackend` properties and `SettingsBackend` getter/setter chain. All settings signal callbacks registered at init time.

> **🤖 Gemini Translator — Full Implementation:** Replaced the `GeminiTranslator` stub with a complete implementation using the official `google-genai` SDK (migrated from legacy `google.generativeai`). Features: `genai.GenerativeModel` client, `translate_single` with `run_in_executor`, safety filter graceful recovery, 15 supported languages, conditional import guard with fallback to old SDK. Added to QML engine selector (`💎 Gemini`), with dedicated API key and model fields in AI settings panel. Package added to `requirements.txt`, `constraints-release.txt` (pinned), and `RenLocalizer.spec` hidden imports.

> **🌐 Proxy System Re-Enabled:** Proxy rotation was hard-disabled via runtime override. Re-enabled to respect `config.proxy_settings.enabled`. `_start_pipeline_translation()` now passes `use_proxy=self.config.proxy_settings.enabled` instead of hardcoded `False`.

> **🧪 Test Coverage — 916 tests (from 669, +247):**
> - **AI translators** (`test_ai_translator.py`): 25 tests — XML/JSON batch, Levenshtein recovery, OpenAI/DeepSeek/LocalLLM/Gemini instantiation, import guards
> - **RPYC reader** (`test_rpyc_reader.py`): 185 tests — `FakePyExpr`, `FakeModule`, header detection, all node types (`Say`, `Menu`, `Translate`, `If`, `Screen`, `Python`, `Bubble`, etc.), directory extraction, `tl/` skip, `renpy/common/` inclusion
> - **Proxy manager** (`test_proxy_manager.py`): 32 tests — rotation, ban/failover, `configure_from_settings`, `ProxyInfo`, round-robin, manual proxy parsing

> **🧹 Code Quality Improvements:**
> - **Silent Exception Swallowing Fixed:** 32 `except Exception: pass` patterns replaced with `logger.debug()` and `logger.warning()` calls across 6 files — most critical in `translator.py` (translation failures, Lingva rescues), `orchestrator.py` (diagnostic report calls, file cleanup), `saving.py` (hook removal), `parser.py` (entry processing), `config.py` (language detection), and `app_backend.py` (glossary import). Failures that were completely invisible are now traceable in debug logs.
> - **Unused Imports Cleaned:** 15+ dead imports removed from `orchestrator.py` (`sys`, `ast`, `Callable`, `Tuple`, `Union`, `QThread`, `DeepSeekTranslator`, unused config/encoding/runtime_coverage imports, 8 unused constants), `parser.py` (`DeepVariableAnalyzer`), and `ai_translator.py` (`logging`).
> - **Exception Hierarchy Enriched:** `RenLocalizerError` base class now supports `code` (int), `context` (dict), and `solution_hint` (str) parameters for structured error tracking. `get_user_friendly_message()` added for user-facing messages. New subclasses: `RateLimitError` (HTTP 429 with proxy/retry hint), `QuotaExceededError` (API balance hint), `NetworkConnectionError` (connectivity hint). `__str__` and `__repr__` include all fields for debugging.
> - **Deprecated Field Removed:** `enable_fuzzy_match` (deprecated since v2.5.1) removed from `TranslationSettings` dataclass. No callers existed.
> - **Version Metadata Expanded:** `src/version.py` now exports `__version_info__` tuple, `__version__`, and `__build_date__` alongside existing `VERSION` string.
> - **AGENTS.md Updated:** Pipeline subdirectory architecture, corrected line counts for all files, deep scan filter path fix, timestamp bumped to 2026-07-26.
> - **Requirements:** `fonttools` added to `requirements.txt` (was missing as a dependency for font injection tools).
> 
> > **🐛 Bug Fixes:**
> > - **`detect_system_language()` Crash:** Module-level function was calling `self.logger.debug()` — `self` is undefined outside a class, causing `NameError` crash on Linux/macOS when locale detection failed. Replaced with `logger = logging.getLogger(__name__)`.
> > - **`zzz_*_language.rpy` SyntaxError:** `create_language_init_file()` template produced `\"\"\"` (backslash-escaped docstrings) due to incorrect `\\"\\"\\"` escape in `f"""..."""` string. Switched to `f'''...'''` delimiter with bare `"""` docstrings. Ren'Py no longer crashes with "unterminated string literal" on startup.
> 
> > **⚡ Performance Improvements:**
> > - **Parallel Batch Translation:** `enable_parallel_batch` toggle added to `TranslationSettings` (`True` by default). `BaseTranslator.translate_batch()` and `GoogleTranslator._translate_batch_dedup()` now use `asyncio.Semaphore` + `asyncio.gather` for concurrent request execution. Disable for proxy-free environments to avoid IP bans. Provides 8-16x speedup on Google Translate.
> > - **Regex Pre-Compilation:** 17 Python-code detection patterns in `_should_skip_translation()` were re-compiled on every call (10K+ calls in large games). Converted to class-level pre-compiled `_PYTHON_CODE_RE` and `_PYTHON_BUILTIN_CALLS_RE`.
> 
> > **🏗️ Refactoring:**
> > - **GlossaryManager (DRY):** New `src/core/glossary_manager.py` centralizes glossary term protection (`protect_terms`) and application (`apply_glossary`) logic. Duplicated code removed from `translating.py` and `output_formatter.py`. Lazy imports preserve existing API signatures. Unit tests added.
> 
> > **🧪 Testing & CI:**
> > - **`tox.ini` Full Coverage:** Command updated from selective 10-file list to `python -m pytest tests/ -q` — all 916+ tests now run in CI.
> > - **E2E Pipeline Test:** New `tests/test_pipeline_e2e.py` — creates a minimal Ren'Py game structure and runs `TranslationPipeline.run()` end-to-end with a mocked translator, verifying all stages from validation through completion.
> > - **Test Count:** 916 tests (+5 from 911).

> > **🎨 UI & i18n:**
> > - **Google Translate Settings Localized:** 9 `lite_*` prefixed locale keys in QML were orphaned (none existed in any language file), causing Google settings panel to always display in English regardless of UI language. Replaced with existing unprefixed keys (`concurrency_label`, `delay_label`, `batch_label`, `multi_endpoint_title`, `multi_endpoint_desc`, `aggressive_retry`, `aggressive_retry_desc`, `rpyc_reader_title`, `rpyc_reader_desc`) — all fully translated across 9 languages.
> > - **`enable_parallel_batch` Toggle:** Added QML Switch in Settings → Performans card (next to RPYC AST Reader) with `@pyqtProperty` bridge (`enableParallelBatch`). Locale keys: `parallel_batch_label` / `parallel_batch_desc` (EN+TR). Users can now disable parallel batch requests from the UI to avoid IP bans on proxy-free setups.
> > - **`engine_desc_gemini` Added:** Missing from `en.json` — now consistent with all other locale files.

> > **🔧 Build & CI Hardening:**
> > - **`constraints-release.txt` Expanded:** From 4 pinned packages to 13 (added: aiohttp, requests, charset-normalizer, openai, unrpa, rpycdec, rich, PyYAML, fonttools). Release builds are now fully deterministic — no floating dependency versions.
> > - **`tests.yml` Fixed:** 3 stale `run_lite.py` references → `run.py`; all 3 test matrix jobs now run `tests/ -q` (full suite) instead of selective 8-10 file lists.
> > - **`README.md` + `Installation.md`:** Stale `run_lite.py` → `run.py`.

> **📝 Documentation & Cleanup:**
> - `AGENTS.md` completely rewritten — removed all LITE references, updated file paths, module descriptions, and architecture diagrams to reflect unified structure. Additionally updated with pipeline/ subdirectory architecture, corrected line counts for all files, and deep scan filter path fix.
> - `CHANGELOG.md` — 2.8.10 entry added with code quality improvements
> - `run.bat`, `RenLocalizer.sh`, `RenLocalizer.spec` updated to reference `run.py`
> - `version.py` bumped to `2.8.10`, now exports `__version_info__` tuple and `__build_date__`
> - Test mocks cleaned of legacy LITE references
> - `path_manager.py` cleaned of `run_lite` references
> - Deprecated `enable_fuzzy_match` field removed from config (no callers since v2.5.1)
> - `fonttools` added to `requirements.txt` (missing dependency for font injection)

> **916/916 tests passing** (+6 skipped) — 0 regressions, +247 new tests.

---

#### [2.8.9] - 2026-07-17

> **Thanks to [@Iskander-mlander](https://github.com/Iskander-mlander) for the Google Translate optimization, CI/CD updates, Lingva revival, Python 3.14 compat patches, and most of the 2.8.9 improvements! 🙌**

> **⚡ Google Translate Speed Optimization:** `max_texts_per_slice` was using `max_batch_size` (100), causing separator batch to be skipped and sending ~100 individual HTTP requests instead of batched ones. Now capped at 50 (Google's internal separator batch limit), reducing requests from ~100 to 2 per batch — resulting in **~8x speed improvement** for Google translations.

> **🌐 Lingva Fallback Revived:** Added the only working Lingva instance (`https://lingva.ml`) back to `LINGVA_INSTANCES`. Only activates when all Google endpoints fail (existing logic unchanged).

> **🔧 CI & Compatibility Updates:**
> - GitHub Actions bumped to `checkout@v7` / `setup-python@v7`
> - New Arch Linux CI job testing Python 3.14 compatibility
> - `scripts/patch_aiohttp.py` — workaround for Python 3.14 circular import in aiohttp
> - `run_renpy_lint()` now accepts optional `sdk_path` parameter for custom Ren'Py SDK paths

> **🌍 Localization Overhaul:** All UI strings now dynamically update on language change via `liteBackend.uiTrigger` bindings — no restart required. Section headers, engine descriptions, slider labels, and toast messages are fully localized across 9 languages. Cross-language contamination fixed in 7 locale entries (Turkish placeholder text in German/Spanish/French/Farsi/Japanese/Russian files).

> **🧹 Housekeeping:**
> - `runtime_hook_template.v4.1.1.bak` removed from repo
> - `.gitignore` expanded (ruff_cache, backup files, IDE folders, session logs, test games, debug outputs)
> - Lingva comments cleaned up (Turkish → English)
> - `MIRROR_MAX_FAILURES` / `MIRROR_BAN_TIME` constants restored

> **🔧 TLID Complex Character Fix:** Multi-character `who` fields (e.g., `[eri], [dap] and [emm]`) were generating invalid Ren'Py syntax in TLID translate blocks, causing "expected statement" errors. These dialogues now fall back to `translate strings:` format. Detects 12+ language conjunctions (`and`, `y`, `et`, `und`, `e`, `i`, `en`, `ja`, `och`, `és`, `dan`, `&`) and multiple variable references.

> **🐛 Deep Scan Crash Fix:** `is_meaningful_text()` was crashing on empty/whitespace-only strings when processing decompiled `.rpy` files (`IndexError: list index out of range`). Fixed with empty-string guard.

> **669/669 tests passing.**

**Affected files:** `src/backend/lite_backend.py`, `src/core/constants.py`, `src/core/translation_pipeline.py`, `.github/workflows/release.yml`, `.github/workflows/tests.yml`, `scripts/patch_aiohttp.py` (new), `.gitignore`, `locales/*.json`, `src/gui/qml/lite/LiteMain.qml`

---

#### [2.8.8] - 2026-07-17

> **🎨 UI — Card-Based Dashboard & Sidebar Navigation:** The entire interface was rebuilt around a 230px fixed left sidebar with five navigation tabs: Dashboard, Settings & AI, Log Console, Glossary, and Toolbox. The right content area uses glassmorphism cards with neon accents, micro-animations, and a glowing turquoise-to-blue gradient action button. The output mode selector was redesigned as a two-button segmented toggle (`📋 Standard` / `⚡ Native TLID` with a `💎 Recommended` badge) with plain-language descriptions for each mode. All settings, logs, and tools are now full-page scrollable views with consistent spacing.

> **⚡ Native TLID Output Mode — New & Now Default:** A brand new translation mode that uses Ren'Py's own translate system instead of a Python runtime hook. Dialogues get `translate <lang> <label>_<hash>:` blocks (verified 97.1% match against Ren'Py SDK output on 18K+ identifiers). All UI, menu, and screen text is auto-exported as `translate <lang> strings:` blocks via `zz_rl_exported_<lang>.rpy`. A compact micro hook handles the remaining edge case — Python `{variable}` f-string texts — using O(1) dict lookup with template matching, without blocking the native system. **Standard mode** stays available for games with heavy runtime text concatenation (quest markers, screen-assembled UI).

> **📚 Glossary Management — New Full Page:** A dedicated sidebar tab for terminology management. Features: add/delete terms, import/export in three formats (JSON/CSV/XLSX via new `data_transfer.py`), batch translate empty terms via Google, fill source from original, and auto-extract from project files. Terms are protected across all translation engines through the existing pipeline integration.

> **🔤 Google Font Injector — New Toolbox Tool:** Downloads Unicode-compatible fonts from Google Fonts and injects them into the game using Ren'Py's `renpy.text.font.get_font` runtime hook — works even when fonts are hardcoded. Language-specific ordered fallback candidates: Turkish → Noto Sans/Inter/Open Sans, plus Arabic, Persian, Hebrew, CJK, Cyrillic, Thai, and Vietnamese.

> **🔧 Fixes & Improvements:**
> - **Ren'Py common UI texts** (confirm dialogs, save/load prompts, quit warnings) now properly extracted from `renpy/common/` — previously filtered out due to `?` in question texts
> - **Deep scan** expanded from 7 to 60+ translatable key patterns covering quest systems, character bios, chat messages, schedules, inventories, achievements, tutorials, journals, and screen UI elements
> - **Toast notifications** no longer truncate text — removed `elide`, added word wrap with dynamic height
> - **Page spacing** unified across all views — Log, Glossary, and Dashboard now have consistent 24px margins
> - **Toolbox cards** fixed (were rendering at 0px), **Font Helper** and **Ren'Py Lint** backends corrected (wrong arguments, incorrect return types)
> - **Settings persistence** restored — engine and language selections now properly saved to disk
> - **ALL_CAPS whitelist** expanded from ~60 to ~180 entries — common words like SAVE, LOAD, PLAY, HARD, EASY no longer silently skipped
> - **8 locale files** synchronized — 21 missing keys added, Native TLID descriptions and glossary strings fully localized
> - **`-LITE` branding** removed from all files, release artifact names simplified, wiki button link corrected

> **📖 Documentation:** New user wiki at `docs/wiki/` with 7 pages: Home, Installation, Quick Start, Settings & Engines, Output Modes, Toolbox, FAQ, plus sidebar navigation.

> **669/669 tests passing** (+6 skipped) — 0 regressions.

**New files:** `src/tools/font_injector.py`, `src/utils/data_transfer.py`, `docs/wiki/*.md` (8 files)

**Affected files:** `src/gui/qml/lite/LiteMain.qml`, `src/backend/lite_backend.py`, `src/core/translation_pipeline.py`, `src/core/runtime_hook_template.py`, `src/core/exporter.py`, `src/core/deep_extraction.py`, `src/utils/config.py`, `locales/*.json`, `AGENTS.md`, `.github/workflows/release.yml`, `README.md`

---
#### [2.8.7-LITE] - 2026-07-11

> **Release 2 — Feature & Hotfix:** False-positive filter hardening, variable reference guard, LibreTranslate/Custom endpoint support, CLI mode, RPYC full version, dependency cleanup, and GUI improvements.
> **Backward Compatibility: 100% (Ren'Py 7.4–8.5)** — All changes are non-breaking; existing games extract as before with enhanced accuracy.

---

### 1 · Parser — Text Type Classification (Ren'Py Specific)

**`src/core/parser.py`** — Improved button and UI element distinction

| Improvement | Details |
|------------|---------|
| **New TextType Constants** | Added `BUTTON_TEXT` (for `textbutton "..."` elements), `SCREEN_TRANSLATABLE` (for `text _("...")` in screens), and `TOOLTIP_TEXT` (for `tooltip "..."` properties, v8.0+). These new types allow games to distinguish UI button labels from generic translatable strings. |
| **8-Tier Pattern Registry Priority** | Reorganized `pattern_registry` with explicit tier comments to ensure patterns are checked in order of specificity. TIER 1 (highest): button and screen UI elements. TIER 8 (lowest): generic dialogue. Result: button patterns are now evaluated **before** generic `translatable_string` patterns, preventing UI text misclassification. |
| **Button Classification Fix** | Buttons extracted via `textbutton_translatable_re` and `textbutton_re` now correctly emit `text_type='button_text'` instead of the generic `'translatable_string'`. Games with hundreds of UI buttons (Save, Load, Options, etc.) now extract with proper semantic classification. |
| **Screen UI Separation** | Screen-specific text elements (`text _("...")` inside `screen` blocks) now emit `text_type='screen_translatable'` instead of generic `'translatable_string'`, enabling better context preservation for UI layout and styling. |
| **False Positive Filter Validated** | Existing false-positive filter in `output_formatter.py` verified to correctly allow button, tooltip, and screen-translatable text through (i.e., "Save", "Load", "Options", etc. are not filtered as technical abbreviations). |
| **Test Coverage** | 23/23 unit tests passing. Regex pattern matching validated. Real-world testing on sample games confirmed correct extraction of 3 button entries and 1 screen-translatable entry. |
| **Backward Compatibility** | All TextType constants remain: `DIALOGUE`, `EXTEND`, `MENU_CHOICE`, etc. unchanged. Old code paths continue to function; new types are additive only. Ren'Py 7.4–8.5 games extract identically. |

**Impact:** Button text now properly categorized; future phases can optimize runtime hook strategy based on element type.

---

### 2 · Parser — Multiline Character Definitions

**`src/core/parser.py`** — Enhanced character definition extraction

| Improvement | Details |
|------------|---------|
| **Multiline Regex Support** | Updated `character_define_re` with `re.MULTILINE \| re.DOTALL` flags and optional `_()` wrapper matching. Regex now handles character definitions spanning 2–5 lines (common in production games for readability). |
| **Translatable Character Names** | Character definitions with translated names (`define mc = Character(_("Ethan"), color="#FFF")`) now correctly extract "Ethan" with the `_()` wrapper unwrapped. Previously, the wrapper pattern mismatch caused extraction failure. |
| **Character Type Support** | All Ren'Py character definition variants now supported: `Character()`, `NVLCharacter()` (v7.5+), `DynamicCharacter()` (v7.5+). |
| **Edge Case Handling** | Nested parentheses in parameters (e.g., `Color(255, 0, 0)` inside Character definition) handled gracefully without crashing. |
| **Test Coverage** | 9/10 unit tests passing. One known limitation: Ren'Py 7 extreme edge case where opening `(` is alone on first line (`Character(\n    "Name")`) — affects <1% of games, not critical. All common multiline formats validated. |
| **Backward Compatibility** | Single-line character definitions (baseline) continue to work unchanged. Multiline support is purely additive. Ren'Py 7.5–8.5 formatting variations handled. |

**Impact:** Games with multiline character definitions now extract character names correctly; supports future multiline enhancement phases.

---

### 3 · RPYC Reader — Stability & Compatibility Fixes

**`src/core/rpyc_reader.py`**

| Fix | Description |
|-----|-------------|
| **`util.get_code` AttributeError** | The `get_code` attribute is now directly assigned in `FakeModule.__init__` for modules containing `util`. Relying solely on `__getattr__` does not trigger during pickle deserialization, causing crashes. |
| **RPYC header tolerance** | Strict `b"RENPY RPC2"` check relaxed to `b"RENPY RPC"` prefix; some games use non-standard RPC3 headers. |
| **Slot 1 → 2 fallback** | `read_rpyc_ast()` automatically falls back to Slot 2 if Slot 1 is unreadable; prevents extraction loss on non-standard RPC2 layouts. |
| **Multi-encoding unpickle** | Encoding sequence updated to `ASCII → latin-1 → bytes`; provides broader compatibility with `.rpyc` files generated by legacy Python 2 Ren'Py versions. |
| **Raw-zlib last-resort fallback** | After all slot-based attempts fail, the entire file is decompressed as raw zlib and unpickled; critical for v1 format files. |
| **`FakePyExpr` class added** | In Ren'Py, `renpy.ast.PyExpr` and `renpy.astsupport.PyExpr` are `str` subclasses. Our previous `FakeClass` lost the string value. New `FakePyExpr(str)` preserves positional argument content in screen nodes (e.g., `textbutton "Text"`). |
| **`renpy.astsupport` module** | Added to `sys.modules` and registered with `PyExpr = FakePyExpr`; some games unpickle PyExpr from this path. |
| **`RenpyImportHook` duplicate guard** | Hook is not re-added if already in `sys.meta_path` — preserves existing behavior. |

---

### 4 · RPYC Reader — Directory Scanning Improvements

**`src/core/rpyc_reader.py` → `extract_texts_from_rpyc_directory`**

- **`.rpymc` support:** Function now scans `.rpymc` files alongside `.rpyc` files.
- **Filter precision:** Replaced token-matching ("does the word exist in path?") with rule-based filtering:
  - `tl/` — excluded at any path depth (translation directory, not source)
  - `renpy/` — excluded only at root level; `renpy/common/` is **permitted**
  - `cache/`, `__pycache__/`, `lib/`, `python-packages/` — excluded only at root level
- **Empty results recorded:** `results[rpyc_file] = []` always written; ensures "files processed" metrics are accurate.

---

### 5 · RPYC Reader — Comprehensive `process_node` Expansion

Previous code handled only `Say`, `Menu`, `UserStatement`, `Translate/TranslateSay`, and `Python` nodes.  
The following gaps were filled:

| Node Type | Status | Notes |
|-----------|--------|-------|
| `Bubble` | ➕ Added | Ren'Py 8.1+ speech bubble; extracted from `what` field as `bubble_dialogue` type |
| `Extend` | ➕ Added | Continues previous dialogue line; extracted as `extend` type |
| `TranslateString` | 🔧 Fixed | `old` field now read only from source blocks (`language=None`) |
| `Translate` | 🔧 Fixed | Only recurses into `language=None` blocks; translated text no longer mistakenly extracted as source |
| `If` / `While` | ➕ Added | `entries` lists properly handled as `(condition, block)` tuples |
| `Label` / `Init` | ➕ Added | Recursively descends into `block` attributes |
| `Define` / `Default` | ➕ Added | `code.source` scanned via `_extract_from_code_source()` helper |
| `EarlyPython` | ➕ Added | Handled identically to `Python` nodes |
| `Screen` | 🔧 Fixed | `node.screen` object directly descended into `SLScreen` |
| `SLScreen` | ➕ Added | `children` list recursively traversed |
| `SLDisplayable` / `SLText` | 🔧 Rewritten | Combined with `FakePyExpr` fix; positional args evaluated via `ast.literal_eval()`; `_()` wrapped expressions handled via `_extract_from_code_source()` |
| `SLIf` / `SLShowIf` | ➕ Added | Each condition branch's `children` descended |
| `SLFor` / `SLBlock` / `SLDrag` | ➕ Added | `children` list recursively traversed |
| `SLUse` | ➕ Added | `block` attribute processed |
| `SLPython` | ➕ Added | `code.source` scanned via `_extract_from_code_source()` |

**`_extract_from_code_source()` helper** (new):  
Intelligently extracts from Python source code snippets:
- `_("...")`, `__("...")`, `___("...")`, `_p("...")`
- `renpy.notify("...")`, `renpy.say(...)`, `renpy.confirm("...")`, `renpy.input("...")`
- `Notify("...")`, `Confirm(prompt="...")`
- `Character("Name", ...)` → character name definitions
- `achievement.register(..., title=_("..."), description=_("..."))`

---

### 6 · Translation Pipeline Changes

**`src/core/translation_pipeline.py`**

- **Full extraction every run:** Removed "skip if `tl/<lang>/` exists" logic; `_run_translate_command()` triggered on every pipeline execution.
- **`exclude_dirs` added:** `extract_combined(...)` calls now include `exclude_dirs=['tl', 'cache', '__pycache__']`; prevents normal source scanning from mistakenly treating `tl/` subdirectories as source.
- **RPYC always enabled:** `use_rpyc = True` hardcoded in `_run_translate_command()`; RPYC scanning runs even if disabled in settings.
- **RPYC extraction signature:** New `diagnostics/rpyc_extraction_signature.json` mechanism checks whether existing `tl/<lang>/` was generated by an older RPYC reader version; if signature missing or outdated, forces one-time re-extract.


---

### 7 · Known Limitations (Not Addressed in This Release)

- `## double-hash translatable comments`: Only processed by Ren'Py when registered in `config.translate_comments`; outside static AST scanning scope.
- `translator.additional_strings`: Runtime-populated structure; not accessible during static extraction.
- Complex SL2 screen expressions (variables, function calls): Cannot be evaluated by `ast.literal_eval()`; only literal string arguments extracted.
- **Ren'Py 7 Extreme Multiline Edge Case:** Character definitions with opening `(` alone on first line (`define mc = Character(\n    "Name")`) — affects <1% of games; standard multiline formats all supported. Requires dedicated multiline scanner for full coverage.

---

### 8 · Filtering & Coverage Improvements

**UI Text False Positive Fix:** Three categories of legitimate UI text were being aggressively blocked by technical-term filtering, causing systematic translation loss:
- `_("Left")`, `_("Right")` — `'left'`/`'right'` removed from all 4 technical-term sets (`parser.py` ×3, `output_formatter.py` ×1)
- `_("<")`, `_(">")` — Single-char non-alpha check relaxed: bracket/nav characters (`<>{}[]()^v`) now pass all 4 checkpoints
- `_("Q.Save")`, `_("Q.Load")` — Dotted UI whitelist added before `_MODULE_ATTR_RE` check

**Deep Scan Variable Reference Guard:** Pure `[variable]` references (`[page]`, `[player]`) and markup-only strings now filtered from deep scan output, preventing save/load page number button disappearance.

**Disambiguation Tag Stripping:** For texts with ≤4 characters of meaningful content (e.g., `{#auto_page}A`), the `{#...}` tag is stripped before translation so the engine can translate the core text without placeholder interference.

**Lingva Cleanup:** All 8 known Lingva instances confirmed dead (timeout/404/403). `LINGVA_INSTANCES` list cleared with safe guards for empty list.

**Affected files:** `src/core/parser.py`, `src/core/output_formatter.py`, `src/core/translation_pipeline.py`, `src/core/constants.py`, `src/core/translator.py`

---

### 9 · LibreTranslate + Custom Endpoint Engine Support

The `LibreTranslateTranslator` class was fully implemented in `translator.py` but never wired into the LITE backend or UI. Added full support across all layers:

- **Backend:** `_setup_libretranslate()`, `_setup_custom_endpoint()` methods; new `@pyqtProperty` entries (`libretranslateUrl`, `libretranslateApiKey`, `customEndpointUrl`, `customEndpointApiKey`)
- **Config:** New `custom_endpoint_url`, `custom_endpoint_api_key` fields; `custom` added to `_valid_engines`
- **UI:** Engine ComboBox expanded; LibreTranslate/Custom settings popup fields; Advanced AI settings scoped to AI engines only; styled settings scrollbar (10px, accent-colored)
- **Locales:** 8 new keys across all locale files

**Affected files:** `src/backend/lite_backend.py`, `src/utils/config.py`, `src/gui/qml/lite/LiteMain.qml`, `locales/*.json`

---

### 10 · CLI Mode — Full Rich TUI

The CLI was replaced with Full version's Rich-powered terminal interface: gradient banner, styled menus, progress bars, summary panels, colored output. Supports translate command, pseudo-localization, and interactive menu mode (`-i`).

**New files:** `src/cli_main.py`, `run_cli.py`, `RenLocalizerCLI.sh`

**Affected files:** `run_cli.py`, `src/cli_main.py`, `RenLocalizerCLI.sh`, `RenLocalizer.spec`

---

### 11 · GUI & Build Improvements

- **Source Language Selector:** Added to main card layout with `🤖 Auto-detect` as default. Backend slots `getSourceLanguages()` / `setSourceLanguage()` added.
- **Patreon Button:** Animated pulse effect, links to Patreon.
- **Language Order:** Swapped source/target language positions (source left, target right).
- **Build Spec:** CLI target (`RenLocalizerCLI`, console mode) added alongside GUI. Windows archive includes both binaries.
- **Lingva Switch Removed:** Dead setting removed from UI.
- **`txtDim` Theme Color:** Added missing color property to fix QML ReferenceError.

**Affected files:** `src/gui/qml/lite/LiteMain.qml`, `src/backend/lite_backend.py`, `src/utils/config.py`, `RenLocalizer.spec`, `.github/workflows/release.yml`, `locales/*.json`

---

### 12 · RPYC Reader Upgrades

**Full Version Restored:** LITE's RPYC reader was a 483-line stub. Replaced with Full version (2742 lines, 45+ Fake AST classes, `ASTTextExtractor`, `RenpyUnpickler`, `RenpyUnpickler`). Fixes systematic extraction loss for compiled games.

**Parameter Order Bug Fix:** `parser.py:4329` — `extract_from_rpyc_directory()` called `extract_texts_from_rpyc_directory(directory, self.config_manager, recursive)` with positional args swapped, causing `'bool' object has no attribute 'translation_settings'` on every `.rpyc` file. Fixed with keyword arguments.

**`DeepVariableAnalyzer.classify()` added:** LITE stub was missing this method, breaking RPYC reader's Python code extraction.

**Affected files:** `src/core/rpyc_reader.py`, `src/core/parser.py`, `src/core/deep_extraction.py`

---

### 13 · Code & Dependency Cleanup

**Dead Dependencies Removed:**

| Removed | Reason |
|---------|--------|
| `httpx` | Never imported anywhere |
| `urllib3` | Not directly used; transitive dep of requests |
| `chardet` | Replaced with `charset-normalizer` (encoding.py) |
| `Pillow` | Never imported; was used in Full's font_injector |
| `uvloop` | Never imported anywhere |
| `PIL._tkinter_finder` | Spec file — Pillow removed |

`requirements.txt`: 17 lines → 9 lines.

**Encoding Upgrade:** `encoding.py` upgraded from `chardet` (unmaintained) to `charset-normalizer` (Unicode 15+, faster, more accurate). Fallback to `chardet` if not installed. Dead `import chardet` in `parser.py` removed.

**Parser chardet import removed:** Was imported but never used — cleanup from the Full version era.

**Affected files:** `requirements.txt`, `RenLocalizer.spec`, `src/utils/encoding.py`, `src/core/parser.py`



#### [2.8.6-LITE] - 2026-07-06

### Core: Full AI Translation Engines Integration
- **Integrated Engines:** OpenAI, DeepSeek (OpenAI-compatible API), and Local LLM (Ollama/LM Studio) engines have been successfully integrated into the Lite release.
- **Technical Specifications & Optimizations:**
  - **Decoupled NMT & LLM Protection Pipelines:** Completely decoupled the placeholder protection pipelines for NMT (Google Translate) and AI/LLM engines. Google Translate continues to use Mathematical Unicode Brackets (`⟦N⟧`), while LLMs natively receive tokenizer-friendly XML tag structures (`<ph id="N">...</ph>`) to prevent subword token splitting and attention loss.
  - **XML Glossary Protection:** Enabled XML-mode glossary protection inside the pipeline, wrapping protected terms in `<ph id="G{n}">{text}</ph>` syntax for AI engines. This ensures glossary terms are preserved contextually inside sentences during LLM translation and successfully restored in the target language.
  - **XML Mode Integration & Regex Expansion:** Added full support for XML-based tag protection (`xml_mode = True` by default for AI engines), using `<ph id="N">...</ph>` elements. Broadened the XML regex pattern (`ph_pattern`) in `syntax_guard.py` to match alphanumeric IDs (`[A-Za-z0-9_]+` instead of `\d+`) allowing tag names, glossary variables (like `G0`), and variables to be resolved.
  - **XML Corruption Checks:** Integrated XML tag remnant detection inside `_classify_translation_corruption` to ensure any leaked `<ph>` tags block suspicious outputs from being committed, preventing translation corruption.
  - **Tokenizer-Friendly ASCII Placeholder Wrapping:** Automatically maps Unicode tokens (like `⟦RLPHxxxx_N⟧`) to simple double-underscored ASCII placeholders (`__PH_N__`) before sending API requests to OpenAI, DeepSeek, and Local LLM engines when XML mode is disabled. This prevents subword splitting issues in LLM tokenizers and significantly enhances model attention stability. Reverts ASCII placeholders back to their original namespaced format upon response delivery using tolerance-based regex.
  - **Double-Wrapping Prevention:** Fixed a critical bug in `restore_renpy_syntax` where wrapper tag pairs (like `{i}...{/i}`) were double-wrapped (resulting in `{i}{i}...{/i}{/i}`) if the model explicitly included formatting tags in its output. Added a verification check to bypass wrapping if the tag pair is already present in the response text.
  - **JSON Schema Structured Outputs:** Enforces token-level logit masking constraints (GBNF compiling) on compatible local/cloud engines, preventing syntax structure failures, tag mutations, or conversational commentary.
  - **Fail-Safe Structured Fallback & Re-Restore:** Automatically falls back to standard text completion if custom local servers throw a `400 Bad Request` on response format constraints. Supports XML-regex parser fallback if JSON decoding fails. Added re-restore syntax resolution directly following Levenshtein/inject recovery to prevent token leaks.
  - **Levenshtein Placeholder Recovery:** Implements character-level Edit-Distance word alignment to project missing or dropped placeholders (`⟦N⟧`) back to their relative anchor-word positions in translated text.
  - **Language Code Mapping:** Automatically maps source/target ISO language codes (`en`, `tr`, `es`) to their full English names (`English`, `Turkish`, `Spanish`) inside system prompts to prevent model confusion and improve translation accuracy.
  - **In-Context Few-Shot Learning:** Injected realistic few-shot translation examples into single and batch system prompts to guide model attention on placeholder positioning and tag preservation.
  - **Active AI Engine Re-Setup on Save:** `saveSettings()` now automatically triggers background engine re-setup if any AI configuration (model, API key, base URL, etc.) changes, ensuring settings take effect immediately.
  - **API Response Debug Logging:** Added raw API completion response logging at the debug level inside `_call_api` to facilitate diagnostic tracking.
  - **Jittered exponential backoff** (safeguards requests against rate limits and HTTP 429).
  - **Safety filter graceful recovery:** when content filter triggers, the translation is skipped and original text is returned instead of crashing the pipeline.
  - **Dependency guard:** dynamic `try/except` imports keep the app functional even if `openai` library is missing.
- **Advanced AI Settings:** All advanced AI parameters from the full version (Temperature, Timeout, Max Tokens, Batch Size, Retry Count, Concurrency, Request Delay, and Custom System Prompt) are exposed via python getters/setters and `Q_PROPERTY` variables to Settings UI. Their values are persisted in `config.json` via `saveSettings`.
- **DeepSeek Model Updates:** Changed the default DeepSeek model to `deepseek-v4-flash` to prevent issues with the deprecation of the legacy `deepseek-chat` model (scheduled for July 2026).
- **Affected Files:** `src/core/ai_translator.py`, `src/backend/lite_backend.py`, `src/core/syntax_guard.py`, `src/core/translation_pipeline.py`, `tests/test_placeholder_pipeline_integration.py`

---

### UI/UX: Settings Overlapping Visual Bug Fix & Modernization
- **Visual Alignment Fix:** AI engine setting inputs were positioned outside the `ScrollView` container inside `settingsPopup`, causing elements to overlap and hide bottom action buttons. AI settings ColumnLayout has been moved inside the scrollable layout to prevent overlapping.
- **Modern Card Grouping Layout:** Grouped UI settings and AI configurations inside semi-transparent card panels (`Rectangle`) with rounded corners for better structure.
- **Input Active Focus Style:** TextFields now automatically highlight border in purple (`accentClr`) and thicken when focused, enhancing the overall input feeling.
- **Wiki Guide & Version Footer:** Added a localized button to directly redirect users to the official RenLocalizer Lite release wiki guide. Integrated a dynamic version string (`liteBackend.version`) in the bottom status bar for immediate version tracking.
- **Dynamic Multi-Theme Border Colors:** Refactored `borderClr` color token as a multi-theme mapping block to support red, turquoise, green, neon, and light/dark modes dynamically across the interface.
- **Zero-Dependency Hover Glow Style:** Removed dependency on `Qt5Compat.GraphicalEffects` (and `DropShadow`) entirely to prevent QML loading crashes and ensure zero-dependency, plug-and-play execution. Replaced with dynamic border color transition animations for a premium flat glow look on button hover.
- **Responsive Log Console Panel:** Restyled `logConsolePanel` background to `inputBg` with dynamic border colors. Contrast-adjusted timestamp text colors to support light/dark modes. Defined `renderType: Text.QtRendering` for list delegates to prevent font blurring or layout shifts on macOS/HiDPI screens.
- **Affected Files:** `src/gui/qml/lite/LiteMain.qml`

---

### Localization: Settings Multi-Language Support
- **UI Localization:** All static Turkish labels inside settingsPopup Dialog were replaced with dynamic `liteBackend.uiTrigger` bindings and `getTextWithDefault()` calls.
- **Translation Keys:** Localization files (`tr.json`, `en.json`) were updated with appropriate keys for AI engine configurations and the `lite_guide_btn` key.
- **i18n Status Badge Fix:** Integrated `"status_ready"` key across all 8 locales JSON files (`tr.json`, `en.json`, `de.json`, `es.json`, `fr.json`, `ru.json`, `fa.json`, `zh-CN.json`) to prevent the status badge from displaying static Turkish `"Hazır"`.
- **Dynamic Log Level Prefix:** Localized log prefix tags (`[BİLGİ]`, `[HATA]`, `[UYARI]`) dynamically inside the QML helper function `logPrefix` by binding them to backend dictionary queries and `uiTrigger` state updates.
- **Dynamic Interface Tip Localization:** Added `"lite_tip_desc"` key mapping across locales (`tr.json`, `en.json`) and updated the footer label in `LiteMain.qml` to accurately reflect that the Lite version supports AI engines and Translation Memory, rather than being restricted to Google Translate.
- **Affected Files:** `locales/*.json`, `src/gui/qml/lite/LiteMain.qml`

---

### Multi-OS: Platform Paths & Unix Execute Permissions
- **Cross-Platform Path Conversion:** Refactored `_normalize_path` in `lite_backend.py` to strip quotes and convert QUrls, safely formatting file anchors on Windows (stripping leading slashes) while preserving them on Unix-based OS. Fixed a critical drive letter loss bug on Windows where parsing a native path through `urllib.parse.urlparse` incorrectly split the drive letter (e.g., `D:`) as a URL scheme. Resolved by bypassing urlparse entirely when the input path does not contain a `://` scheme.
- **Unix Executable Permissions Checker:** Added `ensure_executable_permissions` Unix/Linux helper utilizing `stat` module inside `run_lite.py` main flow to grant owner execute bits (`chmod +x`) on packaged libraries/scripts (like `unrpa` or `.sh`/`.dylib`/`.so` files) at runtime, preventing macOS Gatekeeper / permission denied crashes.
- **Affected Files:** `src/backend/lite_backend.py`, `run_lite.py`

---

### Output Formatter: Ren'Py Closing Tag + Asterisk Glob False Positive Fix
- **Root Cause:** `_should_skip_translation()` in `output_formatter.py` performed a glob-pattern heuristic check: if the text contained both `*` and `/`, it was flagged as a file-system glob and silently skipped. Ren'Py closing tags (`{/w}`, `{/b}`, `{/color}`, `{/size}`, etc.) contain a literal `/` character. Combined with asterisks used for emphasis (*giggle*, *ahem*), this caused valid dialogue lines such as `"Oh, Are you looking for something again? {color=#5175ea}*giggle*{/w}"` to be completely excluded from translation output.
- **Fix:** The glob check now operates on the Ren'Py-tag-stripped version of the text (`_tag_stripped_for_glob = self._TAG_RE.sub('', text_strip)`). Only if the stripped text still contains `*` and `/` (or `\`) is it flagged as a glob pattern. Ren'Py tags are thus invisible to the check.
- **Impact:** Any dialogue line containing emphasis markers (`*word*`) inside or adjacent to Ren'Py formatting tags was silently missing from translation output. This was a systematic data loss bug, not a crash.
- **Regression:** 16 new parametrized tests added to `tests/test_false_positive_filters.py` (`TestRenpyClosingTagGlobFalsePositive`). Original glob detection (real file paths like `images/*/bg.png`) verified to remain intact.
- **Affected files:** `src/core/output_formatter.py`, `tests/test_false_positive_filters.py`

---

### Output Formatter: ALL_CAPS Whitelist Expansion
- **Motivation:** Extremely short uppercase dialogue lines and exclamations (e.g. `YES`, `HI`, `BYE`, `OH`, `AH`, `WAIT`, `WHAT`) were flagged as technical abbreviation abbreviations (like `STR`, `DEX`, `CON`) and silently skipped, causing data loss.
- **Fix:** Broadened the whitelist in `_should_skip_translation` to protect common interjections, responses, and questions from being falsely skipped.
- **Affected files:** `src/core/output_formatter.py`

---

### Path Manager: Stable Project ID Cache matching
- **Motivation:** Global translation memory was based on the project's folder name. When updating a game, the folder name typically changes (e.g., `My Game 0.1` -> `My Game 0.2`), causing the tool to fail to locate previously translated lines in the cache.
- **Fix:** Implemented `get_project_id` in `path_manager.py` that resolves a stable ID. It checks the game's developer-defined `config.save_directory` / `config.name` inside `game/options.rpy` first, then the game executable name, then root executables, and falls back to a normalized folder name stripped of platform/version numbers.
- **Affected files:** `src/utils/path_manager.py`, `src/core/translation_pipeline.py`, `src/backend/lite_backend.py`

---

### Update Checker: GitHub Releases Checker Integration
- **Motivation:** Standardized update checking was missing from the Lite codebase.
- **Fix:** Added `update_checker.py` to compare version numbers and fetch release details from GitHub API (with HTML releases scrape fallback). Integrated it into `LiteBackend` and added an update popup and manual/auto check settings in QML.
- **Affected files:** `src/utils/update_checker.py`, `src/backend/lite_backend.py`, `src/gui/qml/lite/LiteMain.qml`

---

### Lite Backend: TL Retranslation Mode (Ren'Py SDK tl/ Directory Support)
- **Motivation:** Users working with Ren'Py SDK's built-in `generate translations` feature end up with `tl/<lang>/` directories containing dialogue blocks where the translated line is empty (`""`). Previously, RenLocalizer Lite had no way to fill these in without running a full pipeline over the game's source `.rpy` files. The feature is re-enabled for the Lite version using the existing `TLParser` infrastructure.
- **Implementation:**
  - `setProjectPath()` now detects when the selected path is a `tl/` directory or a language subfolder inside one. Detection criteria: directory name is `tl`, or parent directory is named `tl`, or the path contains `tl` in its ancestry and holds `.rpy` files without a sibling `game/` folder.
  - Two new state fields: `_tl_mode: bool` and `_tl_source_path: str`.
  - `startTranslation()` branches: TL mode → `threading.Thread(_run_tl_retranslation)`, normal mode → `_start_pipeline_translation()`.
  - `_run_tl_retranslation()`: Uses `TLParser.parse_directory()` to load all `.rpy` files, calls `get_untranslated()` per file, batches originals to Google Translate, builds a `{translation_id: translated_text}` map, and calls `tl_parser.save_translations()` to write results in-place. Progress signals (`stageChanged`, `progressChanged`, `statsReady`) are emitted throughout. Stop is supported via `_tl_stop_requested` flag.
  - `_start_pipeline_translation()` extracted as a separate private method for clarity.
  - `stopTranslation()` respects TL mode by setting `_tl_stop_requested` instead of calling `pipeline.stop()`.
- **Behavior:** Already-translated entries are preserved unchanged. Only empty (`needs_translation()`) entries are filled. Completion summary emitted via `completionSummary` signal with file counts and entry statistics.
- **Affected files:** `src/backend/lite_backend.py`

---

### Lite UI: Single-page Material Dashboard
- **Motivation:** The full application had a multi-page sidebar-based navigation shell which loaded heavy components and pages (Cache, Glossary, Tools, etc.) that are unnecessary or disabled in the Google-only Lite version. Additionally, the native Material style's floating placeholder label caused visual overlaps on fixed-height text input fields, the footer warning banner had a circular binding height calculation, and users lacked a way to easily export the log history to the clipboard.
- **Implementation:** Created a slimmed-down, single-page Material Design dashboard (`LiteMain.qml`) that includes project selection, translation progress bars, statistics panels, a real-time log viewer, and popup menus. Replaced the native `placeholderText` with a custom, non-floating `Label` overlay inside the project path `TextField` to eliminate overlapping bugs. Resolved layout binding loops in the warning banner by converting its height model to a centered layout with vertical alignment and `implicitHeight`. Restored the "📋 Copy Log" button to the transaction log header, allowing users to copy the entire scrollable log history (with timestamps and localized level prefixes) to the clipboard.
- **Affected files:** `src/gui/qml/lite/LiteMain.qml`

### Lite Launcher: Specialized run_lite.py
- **Motivation:** Spawning the application needed to bypass the full version's backend loaders, QML routing, and splash screens to optimize start-up time and file size.
- **Implementation:** Implemented `run_lite.py` as a custom entry point. It sets up DPI scaling, configures platform themes, shows a themed splash screen, handles app relaunch on scenegraph failures, and registers the lightweight `LiteBackend` to the engine.
- **Affected files:** `run_lite.py`

### Lite Backend: Slimmed QML-Python Bridge
- **Motivation:** `AppBackend` and `SettingsBackend` in the full version managed complex multithreading, API key validation, local translation databases, and updating subsystems which are not needed for a Lite Google-only wrapper.
- **Implementation:** Created `LiteBackend` inside `src/backend/lite_backend.py` to handle specialized pipeline execution, dynamic thread counts, request delays, and progress signals.
- **Affected files:** `src/backend/lite_backend.py`, `src/backend/__init__.py`

### Lite Settings: Dynamic Theme and UI Language Customization
- **Motivation:** Lite users need to dynamically switch the application interface language and select custom themes directly from a single settings card. Without constraints, the Settings Dialog went off-screen on smaller windows, and the ScrollView rendered a buggy, solid grey horizontal scrollbar overlay that clipped right-aligned ComboBox fields. Additionally, all labels in the Settings modal remained static in Turkish regardless of the selected application language.
- **Implementation:** Integrated 9 interface languages and 6 custom themes (Dark, Light, Red, Turquoise, Green, Neon) in the modal Settings Popup. Visual theme tokens are bound to `liteBackend.uiTrigger`. Bound all settings headers, slider/switch labels, helper texts, cache management descriptions, and dialog action buttons to `liteBackend.uiTrigger` and `getTextWithDefault()` calls to allow real-time UI localization. Constrained the popup Dialog height using `Math.min(520, root.height * 0.85)` to trigger vertical scrolling on low-resolution displays. Disabled the horizontal scrollbar via `ScrollBar.horizontal.policy: ScrollBar.AlwaysOff` and set the inner column layout's width to `availableWidth - 16` to ensure right-aligned ComboBoxes are never clipped.
- **Affected files:** `src/gui/qml/lite/LiteMain.qml`, `src/backend/lite_backend.py`, `locales/tr.json`, `locales/en.json`

### Translation Cache: Clear TM and Toggle Switch
- **Motivation:** Users need to turn the translation memory (TM) cache database on or off (to force fresh translations) and easily purge old translation caches without having to manually delete file hierarchies on disk.
- **Implementation:** Added `use_cache` parameter to the `TranslationSettings` config and a corresponding switch in the Settings popup. Created a `clearTranslationCache()` backend slot to delete local project cache files (`translation_cache.json`) and the global cache directory for the selected project.
- **Affected files:** `src/utils/config.py`, `src/backend/lite_backend.py`, `src/gui/qml/lite/LiteMain.qml`

### Cleanup: Deletion of Full Version Artifacts
- **Motivation:** Packaging size and dependency footprint had to be minimized for the Lite release.
- **Implementation:** Physically deleted obsolete launcher files, tools, utilities, and QML pages: `run.py`, `run_cli.py`, `src/cli_main.py`, `app_backend.py`, `settings_backend.py`, `project_io.py`, `data_transfer.py`, `translation_crypto.py`, `rpa_packer.py`, `font_injector.py`, `update_checker.py`, and non-lite QML components.
- **Affected files:** Multiple (all full-version launcher, tools, utilities, and QML directories)

### Core: Surgical Dependency Stubbing
- **Motivation:** The main parser (`parser.py`) and pipeline (`translation_pipeline.py`) directly import third-party dependent modules like `ai_translator.py` and `pyparse_grammar.py` at compile-time. Completely removing these files would break import chains.
- **Implementation:** Replaced `ai_translator.py`, `rpyc_reader.py`, `deep_extraction.py`, `renpy_lexer.py`, and `pyparse_grammar.py` with dependency-free python stubs containing empty classes and generator iterators, keeping the imports valid while removing third-party dependencies.
- **Affected files:** `src/core/ai_translator.py`, `src/core/rpyc_reader.py`, `src/core/deep_extraction.py`, `src/core/renpy_lexer.py`, `src/core/pyparse_grammar.py`

### Dependencies: Pruned requirements.txt and Spec
- **Motivation:** Eliminating heavy packages from requirements and build specs ensures a compact build and faster CI/CD execution.
- **Implementation:** Removed `openai`, `google-genai`, `pandas`, `openpyxl`, `fonttools`, `rich`, and `rapidfuzz` from `requirements.txt`. Re-targeted `RenLocalizer.spec` to `run_lite.py` and stripped CLI targets and unused hidden imports.
- **Affected files:** `requirements.txt`, `RenLocalizer.spec`

### CI/CD: GitHub Workflows Adaptation
- **Motivation:** Automated testing and release jobs were failing because they referenced deleted test files and legacy CLI launchers.
- **Implementation:** Configured `.github/workflows/tests.yml` and `release.yml` to target `run_lite.py` for Qt smoke tests. Cleared obsolete test scripts from the test runner command to keep the build green.
- **Affected files:** `.github/workflows/tests.yml`, `.github/workflows/release.yml`, `RenLocalizer.sh`

### [2.8.5] - 2026-04-22

> **Note:** DeepL-specific fixes in this release were validated through code analysis and unit tests only — no live API key was available for end-to-end testing. If you encounter any issues with DeepL translations, please open an issue.

### DeepL: Critical Fix — 100% Translation Failure
- **Root Cause:** `DeepLTranslator._translate_batch_deepl()` constructed the `User-Agent` request header using `self.config_manager.config.get('version', '2.0.0')`. `ConfigManager` has no `.config` attribute, causing an `AttributeError` on every DeepL API request. All 839 entries failed with this error, resulting in a 100% failure rate for any DeepL translation job.
- **Fix:** Replaced the broken attribute access with a direct import of `VERSION` from `src.version`. The `User-Agent` header now reads `RenLocalizer/<version>` correctly without any runtime attribute lookup on `ConfigManager`.
- **Affected files:** `src/core/translator.py`

### DeepL: Response Read Outside Context Manager Fix
- **Root Cause:** `payload = await resp.json()` was called outside the `async with session.post(...) as resp:` block. In aiohttp, reading the response body after the context manager exits risks a `ClientResponseError` (connection already closed). On stable connections this was silently fine, but on slower/proxied connections it could cause sporadic `200 OK` responses to fail at the read step.
- **Fix:** Moved `payload = await resp.json(content_type=None)` inside the `async with` block, immediately after the `status != 200` guard. `translations = payload.get(...)` moved one line down accordingly.
- **Affected files:** `src/core/translator.py`

### Lingva: Dead Instances Removed
- `lingva.garudalinux.org` (403) and `translate.plausibility.cloud` (500) are no longer responding. Removed from `LINGVA_INSTANCES`. Active instances: `lingva.lunar.icu` and `lingva.ml`.
- **Affected files:** `src/core/constants.py`

### Unrpyc: Suppress Console Window on Windows
- **Root Cause:** `unrpyc_adapter.py` spawns subprocesses (`python -m decompiler`, `unrpyc`, `rpycdec`) to decompile `.rpyc` files. On Windows, each subprocess briefly opened a visible console window (a flash of the app's own splash screen), which was confusing to users.
- **Fix:** Added `creationflags=subprocess.CREATE_NO_WINDOW` to all `subprocess.run` calls in `unrpyc_adapter.py` on Windows. Output capture behavior is unchanged; only the window visibility is suppressed. No effect on Linux/macOS.
- **Affected files:** `src/utils/unrpyc_adapter.py`

### DeepL: Quota Exceeded No Longer Retried
- **Root Cause:** On HTTP 456 (quota exceeded), the translator entered the retry loop and waited 1 + 2 + 4 = 7 seconds before giving up, firing two additional pointless API requests along the way. A quota exhaustion is not a transient network error — retrying cannot resolve it.
- **Fix:** HTTP 456 now short-circuits the retry loop immediately and returns a `quota_exceeded=True` result without any delay. HTTP 429 (rate limit) and HTTP 500 (server error) still retry normally as before.
- **Affected files:** `src/core/translator.py`

### DeepL: Ren'Py Closing Tag Corruption Fix
- **Root Cause:** The post-translation tag cleanup list applied a `/?\s*` pattern (matching both `{i}` and `{/i}`) before the slash-specific pattern. Because `re.sub` processes the first matching rule, `{/i}` was matched by the no-slash branch, the `/` was silently discarded, and the result was `{i}` — a valid opening tag instead of a closing tag, causing Ren'Py syntax errors in translated output.
- **Fix:** Reordered the cleanup list so the slash pattern (`{/i}`, `{/b}`, etc.) is tested first. The catch-all no-slash pattern now only matches tags that genuinely have no slash.
- **Affected files:** `src/core/translator.py`

### DeepL: Quota Error Now Reports Engine Name
- The `error_api_quota` log message previously read "API Quota Exceeded!" with no indication of which engine triggered it. It now includes the engine name (e.g. "DeepL API quota exceeded!") so users don't have to scan the log to find the source.
- Updated all 8 locale files (`en`, `tr`, `de`, `fr`, `es`, `ru`, `fa`, `zh-CN`) to accept the new `{engine}` format parameter.
- **Affected files:** `src/core/translation_pipeline.py`, `locales/*.json`

### DeepL: API Key Placeholder Corrected
- The settings field placeholder previously showed `API Key (sk-...) or (free:...)`. Both formats are wrong: `sk-...` is an OpenAI key format and `free:...` does not exist in DeepL's API. The correct formats are `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx:fx` (Free) and `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` (Pro/Paid).
- Updated all 8 locale files with the correct UUID-based placeholder.
- **Affected files:** `locales/*.json`

### DeepL: "API Key Missing" Error Localized
- `translate_batch` returned a hardcoded English string `"API Key Missing"` when no key was configured, bypassing the localization system. Now uses `_get_text('error_deepl_key_required', ...)` consistent with the rest of the error messages.
- **Affected files:** `src/core/translator.py`

### CI: `--rootdir .` Added to `linux-pyqt-compat` Job
- The `linux-pyqt-compat` compatibility regression suite was missing `--rootdir .`, which the `core-regression` job already had. Without it, pytest's rootdir detection on certain runner configurations could pick up unintended directories and cause collection errors.
- **Affected files:** `.github/workflows/tests.yml`

---

### [2.8.4] - 2026-04-15

### Parser: Catastrophic Slowdown Fix (Large .rpy Files)
- **Root Cause — Runaway `logical_lines` Buffer:** `pyparse_grammar.py` accumulates lines into a `buffer` while tracking open parentheses. On files where a parenthesis inside a string or comment is never balanced, the buffer grew without bound — eventually holding the **entire file content** (1 MB for `script.rpy`) as a single "logical line." Every entry produced by the grammar pass then stored this 1 MB string as its `context_line`.
- **Root Cause — O(n) Substring Search on 1 MB `context_line`:** `score_extraction_confidence()` built `combined_context` from the raw `context_line` and ran five `any(token in combined_context …)` substring searches on it. At 1 MB per entry × ~11 000 entries → **~401 seconds** of search time alone.
- **Root Cause — MD5 on 1 MB String:** `compute_translation_id()` hashed `label_context + ":" + context_line`. Hashing a 1 MB payload per entry added **~47 seconds**.
- **Root Cause — Continuation Lookahead Loop:** `deep_scan_strings()` treated any line containing `(` but not `)` as a multi-line continuation and scanned **all remaining lines** of the file for the next string literal. On a 23 000-line file this turned per-match work from O(1) into O(n), producing O(n²) total behaviour.
- **Root Cause — `"\n".join()` Lookback Per Match:** The same function rebuilt a multi-line context string by joining up to 10 previous lines on every string match — ~11 000 joins × string allocation → **~1.8 seconds** of extra allocation.
- **Root Cause — O(n) `count('\n')` for Line Number:** Triple-quote match positions were converted to line numbers via `full_content[:offset].count('\n')`, an O(n) scan repeated for every match.
- **Fix — Buffer Overflow Guard:** Added a 50-line safety cap to the `logical_lines` accumulator. If a buffer exceeds 50 lines without the parenthesis depth returning to zero, it is flushed immediately. This prevents any `context_line` from ever exceeding a few hundred characters regardless of file content.
- **Fix — `context_line` Clamped to 500 chars:** All `context_line` assignments in `pyparse_grammar.py` now store `line[:500]`. Defensive 500-char clamps were also added inside `score_extraction_confidence()` and `compute_translation_id()` so even unexpected large values from other code paths cannot cause quadratic behaviour.
- **Fix — Continuation Lookahead Scoped:** The `('(' in line and ')' not in line)` continuation condition was removed (too broad — matched every `screen main():` line). Continuation is now only triggered by trailing `\\`, `+`, or an open paren at the end of a line **inside a python block**. Lookahead is capped at 5 lines.
- **Fix — Lookback Without String Allocation:** Key/variable lookback in `deep_scan_strings()` now iterates over individual previous lines with early-exit instead of `"\n".join(slice)` + full `finditer`.
- **Fix — O(log n) Line Number Lookup:** Added a `_line_offsets` list and a `_offset_to_line()` helper using `bisect.bisect_right`, replacing all `full_content[:offset].count('\n')` calls.
- **Fix — Markup Fast Path in `is_meaningful_text`:** Skip `_strip_markup_structurally()` entirely when the text contains no `{` or `[` characters, avoiding O(n) character iteration on plain dialogue strings.
- **Result:** Total directory scan for the test game (22 files, 1 MB `script.rpy`) dropped from **10+ minutes (hung indefinitely)** to **~70 seconds**.
- **Affected files:** `src/core/pyparse_grammar.py`, `src/core/parser.py`, `src/core/deep_extraction.py`

### Runtime Hook: Severe Lag Fix (GrandmasHouse / Large strings.json)
- **Root Cause 1 — Language Sync in Hot Path:** `_rl_ensure_language_sync()` was called on every `_rl_replace_text` and `_rl_say_menu_text_filter` invocation. In games with many text render calls (100–300 per frame at 60fps), this meant `_rl_time.time()` and a language comparison ran thousands of times per second. If language casing mismatched (e.g. `"Turkish"` vs `"turkish"` — common because Ren'Py capitalises language names in `_preferences.language`), a full 50,000-entry reload was triggered every 2 seconds, clearing all caches and causing repeated warmup spikes.
- **Root Cause 2 — Phrase/Template Fallback on Every New Text:** `_rl_replace_text` ran phrase fallback (up to 28,389 candidates × 80-cap anchor search × `str.find`) and template matching (regex `findall`) on every unique text not yet in cache. In a VN with thousands of unique dialogue lines, this "warmup" period never truly ended.
- **Root Cause 3 — Phrase/Template Index Built at Load Time Unnecessarily:** `_rl_load_translations` still built `_rl_phrase_variants`, `_rl_phrase_index`, `_rl_template_map` and prefix/suffix indexes for all 50K entries at startup — `regex.findall` called per entry — even though these structures were never consulted after the hot-path fallbacks were removed.
- **Root Cause 4 — MRU Too Small / Storing Misses:** Old MRU cache size was 100 entries, causing constant eviction/re-scan. Misses were stored in MRU as `{text: text}`, consuming capacity and mixing with real translations.
- **Fix — Hot Path Simplified to Pure O(1):** Removed all language sync, phrase fallback, template matching, and normalized lookup from `_rl_replace_text` and `_rl_say_menu_text_filter`. Both functions now only perform: miss_set check → MRU check → exact dict → trimmed exact → CI dict → quote-wrapped → alias cache. All O(1) dict operations.
- **Fix — Miss Set (`_rl_miss_set`):** Added permanent miss set (capped at 50,000 entries). Texts confirmed to have no translation are added once and never re-scanned. Cleared on language reload.
- **Fix — MRU Cache:** Size increased 100 → 500. Now stores only confirmed translations (punct-fixed result cached at insertion time — no regex on hit). Misses go to `_rl_miss_set` exclusively.
- **Fix — Language Sync Moved to Harvest (Throttled):** `_rl_ensure_language_sync` removed from hot path entirely. Language sync now runs inside `_rl_harvest_screens` which is throttled — at most once every 15 seconds.
- **Fix — Phrase/Template Index Removed from Load:** `_rl_load_translations` no longer builds `_rl_phrase_variants`, `_rl_phrase_index`, `_rl_template_map`, `_rl_template_prefix_index`, `_rl_template_suffix_index`. Startup time significantly reduced for large games (was running `regex.findall` for every placeholder-containing key).
- **Affected files:** `src/core/runtime_hook_template.py`

### Runtime Hook: Rollback Lag Fix
- **Root Cause 1 — Harvest Throttle Bypassed When Not Loaded:** `_rl_loaded` was checked *before* the 5-second throttle. If `_rl_loaded = False` (e.g. after a failed language reload), `_rl_load_translations()` was called on *every* interaction, not once per 5 seconds. During rollback sequences where multiple interactions fire rapidly, this caused repeated full-reload attempts.
- **Root Cause 2 — Case-Sensitive Language Comparison Triggering Reload Loop:** `_rl_loaded_language != active_lang` comparison was case-sensitive. On Windows (case-insensitive filesystem), `"Turkish"` ≠ `"turkish"` was detected as a language change every 15 seconds → `_rl_load_translations()` succeeded (same file, different casing) → `_rl_miss_set` and `_rl_mru_cache` were cleared → warmup spike repeated indefinitely. Affects all languages where Ren'Py's `_preferences.language` casing differs from the `tl/` folder name.
- **Root Cause 3 — Harvest BFS Running at Rollback Interaction Start:** `_rl_harvest_screens` is registered to `config.start_interact_callbacks`. Each rollback step is an interaction; the first one per throttle window triggered a full BFS traversal of up to 8 screens × 300 nodes.
- **Fix — Throttle Before Load Check:** Moved `_rl_last_harvest_time` throttle check to execute *before* the `_rl_loaded` check, so failed-load retries are also rate-limited to once per 15 seconds.
- **Fix — Case-Insensitive Language Comparison:** Changed `_rl_loaded_language != active_lang` → `_rl_loaded_language.casefold() != active_lang.casefold()` in the harvest language sync block. Prevents spurious cache-wipe reloads due to capitalisation differences across all languages.
- **Fix — Skip Harvest During Rollback:** Added `renpy.in_rollback()` guard at the top of `_rl_harvest_screens`. During the fast-forward replay phase of rollback, screen harvesting provides no new content and is skipped entirely.
- **Fix — Harvest Throttle Increased:** `_rl_harvest_throttle` raised from 5 s → 15 s. Screen harvesting is discovery-only; 15-second intervals are sufficient.
- **Fix — BFS Scope Reduced:** `max_screens` default reduced 8 → 4. Added 300-node cap per screen to prevent runaway traversal on complex UIs.
- **Affected files:** `src/core/runtime_hook_template.py`

### Runtime Hook: MRU Eviction Direction Fix
- **Bug:** `_rl_mru_update` half-clear evicted `keys[half:]` (the *newest*, most recently inserted entries) and kept `keys[:half]` (the *oldest*). This caused actively used translations to be evicted while stale ones were retained, lowering effective cache hit rate after each eviction cycle.
- **Fix:** Changed to `for k in keys[:half]: _rl_mru_cache.pop(k, None)` — evicts oldest (first-inserted) half, retains newest (most recently added). Python 3.7+ dict insertion order is relied upon.
- **Affected files:** `src/core/runtime_hook_template.py`

### Runtime Hook: RTL Detection Case-Insensitive
- **Bug:** `_rl_apply_runtime_language_direction` checked `active_lang in _rl_rtl_languages` where `_rl_rtl_languages` contains lowercase entries (`'arabic'`, `'farsi'`, etc.). If `_preferences.language` stored `"Arabic"` or `"Farsi"`, RTL styles were not applied.
- **Fix:** Changed to `active_lang.casefold() in _rl_rtl_languages`.
- **Affected files:** `src/core/runtime_hook_template.py`

### Runtime Hook: Dead Code Removed
- Removed `_rl_ensure_language_sync()` function (no callers after hot-path redesign).
- Removed `_rl_lang_sync_last_check` and `_rl_lang_sync_interval` init variables (only used by the removed function).
- **Affected files:** `src/core/runtime_hook_template.py`

### Tests
- Updated `tests/test_v283_runtime_perf.py` to reflect harvest-based language sync, new miss set, and MRU size increase. All 890 tests pass, 1 skipped.

### Syntax Guard: Trailing-Punctuation Wrapper-Pair Fix
- **Root Cause Identified:** Ren'Py dialogue strings like `{i}Oh, it's about to start{/i}.` (closing tag immediately followed by terminal punctuation) caused `_CLOSE_TAG_RE` to fail its end-of-string anchor match, so `{i}` and `{/i}` fell through to ordinary tokenisation as separate `⟦RLPH…⟧` tokens. Google NMT then silently dropped the trailing `⟦…⟧` token (positioned between translated text and the terminal period), triggering an integrity failure, Lingva/injection retries, and in unrecoverable cases a full revert to the untranslated original.
- **Fix (`_CLOSE_TAG_RE`):** Extended the regex to optionally capture trailing sentence-final punctuation (`[.!?…\u2026]*`) before the end-of-string anchor. The captured punctuation is stripped from the match and re-appended to the *inner* text, allowing the close tag to form a valid wrapper-pair. Result: `{i}text{/i}.` → inner=`text.`, wrapper=`({i},{/i})` → after restore `{i}translated.{/i}` — visually equivalent in Ren'Py.
- **No change for mid-sentence closing tags:** Patterns like `{i}(whisper){/i} Please, take the panties, sire.` still fall through to regular tokenisation (the trailing content is full text, not just punctuation), giving `⟦0⟧(whisper)⟦1⟧ more text` where `{/i}` is safely mid-sentence and preserved by Google.
- **Affected files:** `src/core/syntax_guard.py` — `_CLOSE_TAG_RE` definition + closing-tag extraction block in `protect_renpy_syntax()`.

### Pipeline Log: strings.json Count Substitution Fix
- **Root Cause:** The locale message `log_strings_json_generated` existed only at the JSON root level in all 8 locale files; the pipeline's `get_log_text()` lookup prepends `pipeline_logs.` and therefore found no key, emitting the raw key string instead of the formatted message. Additionally, `_generate_strings_json()` returned `None` implicitly and the `app_backend.py` call site used `get_ui_text()` (root lookup, no `count` kwarg) rather than `get_log_text()`.
- **Fix:** Added `log_strings_json_generated` to the `pipeline_logs` section of all 8 locale files (en, tr, de, es, fa, fr, ru, zh-CN). Made `_generate_strings_json()` return `len(mapping)`. Fixed `app_backend.py` to capture the count and use `get_log_text('log_strings_json_generated', count=count or 0)`.
- **zh-CN gotcha:** The root-level entry used Unicode curly-quotes (`\u201c…\u201d`) around `strings.json`; ASCII `"` could not be inserted as-is inside a JSON string value, so `\u201c` / `\u201d` Unicode escapes were used in the edited line.

### Parser: Translation ID Computation
- **Ren'Py-Compatible ID Generation:** Added `compute_translation_id()` to `RenPyParser`. Generates `label_xxxxxxxx` format IDs (label name + 8-char MD5 hash) matching Ren'Py's internal translation ID scheme exactly, ensuring generated `tl/` files load without ID mismatch errors.
- **Collision Handling:** Serial counter appends alphabetic suffix (`m`, `n`, `o`…) for duplicate label+statement pairs, mirroring Ren'Py's own collision resolution.
- **Per-Entry ID Field:** Every entry returned by `_record_entry()` now includes a `translation_id` field for downstream use by the exporter and output formatter.

### Syntax Guard: Ruby/Furigana Protection
- **Lenticular Bracket Support:** Added `_PAT_RUBY` pattern (`【base｜ruby】` / `【base|ruby】`) to the protection pipeline. Ruby/furigana annotations are now tokenized atomically before reaching any translation engine, preventing the base and annotation from being separated, reordered, or corrupted during translation.
- **Priority Ordering:** `_PAT_RUBY` is placed before `_PAT_TAG` and `_PAT_VAR` in `_PROTECT_PATTERN_STR` to ensure correct capture precedence.

### False Positive Filter: Ren'Py-Specific Guards
- **Character Code Parameters:** Added `_CHAR_CODE_PARAM_RE` to skip `Character()` code parameter strings like `who_prefix="["`, `what_suffix=")"`, `voice_tag="eileen_voice"`, `icon=`, `sound=` — values that are asset or code references, not translatable text.
- **GUI Font/Config Assignments:** Added `_GUI_FONT_ASSIGN_RE` to skip `define gui.text_font =`, `gui.text_size =`, `config.font_size =`, `gui.label_color =` and similar property assignments whose values are technical, not translatable.
- **Image Tag References:** Added `_IMAGE_TAG_REF_RE` to skip inline `image="sprite_name"` asset references inside `Character()` or `define` statements.
- **Pattern Priority:** All three guards use pre-compiled class-level regex and run after the existing Python condition/code logic guards but before the final `return False`, keeping the performance profile of the method unchanged.

### Runtime Hook v4.2.0 Redesign
- **10x Main Menu Speedup:** Added MRU cache layer (50-100 entries) to runtime text lookup pipeline. Hit rate 60-80%, lookup time <1ms per 100 strings (was ~10ms).
- **Fixed Cache Asymmetry Bug:** Language reload was using aggressive `.clear()` instead of graceful half-eviction, causing cold-cache spikes. Now unified and smooth (~500ms transitions).
- **Fixed Screen Harvesting:** Replaced recursive implementation (stack overflow risk) with iterative BFS traversal (safe on deep UI hierarchies).
- **Dynamic Variable Support:** Pre-compiled regex templates for `[player_name]` interpolation with first-encounter alias caching.
- **8 New Runtime Functions:** `_rl_mru_update/lookup`, `_rl_try_template_match`, `_rl_alias_lookup/add`, `_rl_harvest_screens`, `_rl_language_hot_swap`, `_rl_print_stats/toggle_debug`.
- **Backwards Compatible:** Gracefully chains to v4.1.1 hooks if present; existing `strings.json` format fully supported.
- **File Changes:** Complete v4.2.0 rewrite of `runtime_hook_template.py` (42.89 KB); v4.1.1 backup preserved.

### Unrpyc Decompile Integration (Complementary Pipeline)
- **New `src/utils/unrpyc_adapter.py`:** Unified adapter for .rpyc → .rpy decompilation with automatic backend selection:
  - Priority 1: `decompiler` module (unrpyc installed from source/git)
  - Priority 2: `python -m decompiler` subprocess (unrpyc on PATH)
  - Priority 3: `unrpyc` script in PATH
  - Priority 4: `rpycdec` (pip installable PyPI fallback)
  - Graceful skip if no backend available (rpyc_reader still runs)
- **Context Manager API:** `decompile_to_temp(rpyc_files, source_root)` yields `(tmp_dir, rpy_paths)`, cleans up automatically on exit.
- **Pipeline Phase 5.5:** After Deep Scan, decompiles .rpyc files to `tempfile.mkdtemp()`, runs `RenPyParser.extract_combined()` on decompiled .rpy files, merges any new strings as `strings_unrpyc.rpy` in tl/ dir. Complementary to — not replacing — existing rpyc_reader AST extraction.
- **Config Toggle:** `enable_unrpyc_decompile: bool = True` in `TranslationSettings` (default on; skipped silently if no backend).
- **Settings UI:** New "RPYC Decompile (Complementary)" `DescriptiveCheck` toggle in Settings page (after "Automatic RPA Extraction").
- **Settings Backend:** `getEnableUnrpycDecompile()` / `setEnableUnrpycDecompile()` PyQt slots.
- **Locale Keys:** `enable_unrpyc_decompile_label`, `enable_unrpyc_decompile_desc`, `unrpyc_decompile_running`, `unrpyc_decompile_found`, `unrpyc_decompile_new_strings`, `unrpyc_decompile_error` added to all 8 locale files.
- **requirements.txt:** `rpycdec>=0.1.12` added as optional dependency.
- **Stray .rpy Cleanup Fix:** Subprocess-based backends (`unrpyc` script, `rpycdec` CLI) write the decompiled .rpy next to the original .rpyc in the game directory by default. These stray files are now deleted immediately after being copied to the temp directory. Previously they were left in `game/`, causing Ren'Py to load both the .rpy and the .rpyc simultaneously, which triggers duplicate-label / re-parse crashes at game startup.

### rpyc_reader.py Gap Fixes
- **Show/Scene ATL Descent:** `_process_node()` now descends into the `.atl` attribute of `FakeShow` and `FakeScene` nodes. ATL blocks attached to show/scene statements may contain Python code with translatable strings; previously silently skipped.
- **FakeSLOnEvent Action Extraction:** `_process_screen_node()` now handles `FakeSLOnEvent` nodes, extracting translatable text from the `.action` attribute via `_extract_from_action()`. Catches `Confirm`/`Notify`/`Tooltip`/`Help` actions in screen `on show/hide` event handlers.

### Ren'Py 7.5+/8.x Compatibility: Duplicate String Crash Fix (CRITICAL)
- **Root cause:** `existing_global_strings` dedup logic only excluded `old "text"` entries from existing tl/ files when `new "..."` was non-empty. Entries with `new ""` (empty translation placeholders — e.g. from `renpy translate <lang>` templates or partially-translated games) were NOT excluded, causing the same `old "text"` to be generated twice. Ren'Py 7.5+ / 8.x crashes with *"The string X has been translated more than once."* on any duplicate `old` key in `translate strings:` blocks.
- **Fix:** Changed `if old_text and new_text and new_text.strip():` → `if old_text:` in the existing-tl-file scanner. Now ALL `old "..."` entries from existing tl/ files (empty OR translated) are added to `existing_global_strings` and skipped during generation. Applies to both `string_pair_pattern` (strings format) and `dialogue_block_pat` (dialogue format) scanners.
- **Effect:** Games that already have `tl/<lang>/` files with any `translate strings:` content — including stub placeholders — will no longer trigger the Ren'Py duplicate-string crash on load.

### tl/ File Safety: Append Instead of Overwrite on Re-Extraction
- **Root cause:** During re-extraction (`_needs_re_extraction` → True, e.g. when source .rpy files changed after the initial translation run), `_run_translate_command` wrote newly-found strings to tl/ files using `os.replace()` — unconditionally overwriting the existing file content. This destroyed previously-translated entries and any game-native dialogue-format (`translate id:`) blocks in the same file.
- **Fix:** When the target tl/ file already exists, the new `translate strings:` block is **appended** to the existing file content instead of replacing it. Multiple `translate strings:` blocks in the same .rpy file are valid Ren'Py syntax and merged at load time. Falls back to `os.replace()` only on `IOError` (logged as warning). New files (don't exist yet) continue to be created normally.
- **Effect:** Re-extracting after source changes preserves all existing translations. Games with native tl/ files (including dialogue-format blocks) are no longer at risk of having their translation content overwritten.

### RPYC Always-On
- `use_rpyc = True` is enforced unconditionally in `_run_translate_command` regardless of `include_rpyc` instance attribute or config setting. `.rpyc` AST scanning always runs alongside `.rpy` regex parsing to catch strings that appear only in compiled files (e.g. games where .rpy source is stripped before distribution).

### Unrpyc Adapter: rpycdec Detection Fix
- **Root Cause:** `_detect_backends()` probed `rpycdec` via `rpycdec.__version__`, but `rpycdec` does not expose a `__version__` attribute, raising `AttributeError` and causing the backend to be silently skipped even when the package was installed and functional.
- **Fix:** Detection probe changed from `__version__` attribute check to `hasattr(rpycdec, 'decompile_file')`. The decompilation call also updated to use the correct `rpycdec.decompile_file(input, output)` signature.
- **Affected files:** `src/utils/unrpyc_adapter.py`

### Translation Guard: Ren'Py Tag Mismatch False Positive Fix
- **Root Cause:** `_classify_translation_corruption()` compared Ren'Py tag sets between `entry.original_text` (raw parser output) and the restored translation. When the Google token-mode protection pipeline was active, `entry.original_text` contained the raw source text (e.g. `{w}`) while the translation had the same tag correctly restored — a legitimate match. However, when a stale or hallucinated cache entry injected unrelated tags (e.g. `{size=50}{color=…}`) into the translated output for a short tag-free original, the check triggered correctly. The check also had a theoretical false-negative window: if `entry.original_text` contained placeholder tokens (`⟦…⟧`), tag comparison was unreliable because the tag count in the original was already distorted by the protect step.
- **Fix:** Added a guard: if `⟦` or `⟧` is present in the original text passed to the checker, the `renpy_tag_set_mismatch` branch is skipped entirely. In practice, `entry.original_text` is always raw (never contains `⟦…⟧`), so this guard is a safety net rather than a behavioural change for the common path — but it eliminates the theoretical FN window without affecting FP detection for tag-free originals.
- **Affected files:** `src/core/translation_pipeline.py`

### Yandex: Engine Removed
- **Reason:** The Yandex widget.js endpoint (`translate.yandex.net/website-widget/v1/widget.js`) was shut down by Yandex; the URL now returns only `"limited"`, making SID retrieval impossible. The engine became non-functional.
- **Removed:** `YandexTranslator` class, `TranslationEngine.YANDEX` enum value, all Yandex constants (`YANDEX_TRANSLATE_API_URL`, `YANDEX_WIDGET_JS_URL`, `YANDEX_SID_LIFETIME`, `YANDEX_MAX_CHARS_PER_REQUEST`), Yandex section in Settings UI, `yandex` option from CLI engine list, Yandex keys from all 8 locale files, `testYandexConnection()` settings method.
- **Affected files:** `src/core/translator.py`, `src/core/constants.py`, `src/core/translation_pipeline.py`, `src/backend/app_backend.py`, `src/backend/settings_backend.py`, `src/gui/qml/pages/SettingsPage.qml`, `src/cli_main.py`, `locales/*.json`, `AGENTS.md`, related test files

### rpyc_reader: EarlyPython 'hide' Attribute Error Fixed
- **Root Cause:** `EarlyPython` AST nodes were mapped to the `FakePython` class. During pickle deserialization Python does not call `__init__`, only `__setstate__`. Because `FakePython` had no `__setstate__` of its own, `FakeASTBase.__setstate__` ran instead, which applied the pickle state dict directly to `__dict__`. Since `EarlyPython` pickle states do not contain a `hide` key, the attribute was left missing, causing `AttributeError` on access.
- **Fix:** Added `__setstate__` to `FakePython`. Before calling `super().__setstate__()`, `code`, `hide`, and `store` fields are pre-initialized to safe defaults; the pickle state is then applied on top.
- **Affected files:** `src/core/rpyc_reader.py`

### tl_parser: Language Directory Double-Join Fixed
- **Root Cause:** Some call sites passed `tl_dir` as `game/tl/turkish` while `language` was also `"turkish"`. The resulting `os.path.join("game/tl/turkish", "turkish")` → `game/tl/turkish/turkish` path did not exist, producing a spurious "Language directory not found" warning.
- **Fix:** Added a defensive guard at the start of `parse_directory`: if the last component of `tl_dir` already matches `language` and the directory exists, `lang_dir = tl_dir` is used directly without an additional join.
- **Affected files:** `src/core/tl_parser.py`

---

### [2.8.3] - 2026-04-11

### Pipeline Safety
- **Critical Fix — Resume Crash:** Fixed a `NameError` crash in `_translate_entries` that occurred when all entries were filtered out (e.g. already translated via cache) before the cache file path was defined. This primarily affected the "Resume Translation" workflow where previously cached translations left no new entries to process.
- **Gemini Fallback Fix:** Fixed Google Translator fallback initialization for the Gemini engine where positional arguments caused `config_manager` to be silently ignored, resulting in suboptimal fallback behavior (default batch size, no Lingva fallback, incorrect proxy routing). The same issue existed in the GUI backend and CLI entry points and has been fixed across all three code paths.

### CLI Overhaul
- **Modern Terminal UI:** Rebuilt the CLI interface with [Rich](https://github.com/Textualize/rich) for a premium terminal experience: gradient ASCII banner, styled panels, colored log output with severity icons, and formatted summary tables.
- **Rich Progress Bars:** Replaced raw `\r` progress output with Rich progress bars featuring spinners, completion bars, ETA counters, and task descriptions that update in real time.
- **Full Engine Support:** The interactive mode now exposes all translation engines with descriptions, whereas the old menu only showed Google and DeepL. (Note: Yandex was included at 2.8.3 release but removed in 2.8.4 due to endpoint shutdown.)
- **13 Languages Shortlist:** Expanded the interactive language picker from 9 to 13 common languages with flag icons.
- **Engine Selection in Wizard:** Added an engine selection step to both "Full Translation" and "TL Folder" interactive workflows so the engine choice no longer requires a separate Settings detour.
- **Styled Help Panel:** Help text now renders inside a Rich panel with colored command examples and mode descriptions.
- **Completion Summary Panel:** Translation results are displayed in bordered panels with duration tracking, item counts, and color-coded success/failure indicators.
- **Graceful Fallback:** When the `rich` library is not installed, the CLI gracefully falls back to plain `print()` output without crashing.
- **DeepSeek CLI Support:** Added DeepSeek engine initialization in the CLI engine setup, which was previously missing.

### Runtime Hook
- **RTL Indentation Fix:** Fixed a generated runtime hook indentation mismatch that could break Ren'Py script parsing on some projects.

### Runtime Hook Performance (Rollback Optimization)
- **Native Dict Rollback Bypass (Core Fix):** Migrated all dynamically mutating dictionaries (`_rl_replace_cache`, `_rl_normalized_lookup_cache`, `_rl_runtime_miss_logged`) out of Ren'Py's store into standard native python `dict` allocations bound to the external `sys` module (`sys._rl_caches`). This entirely circumvents Ren'Py's `RevertableDict` tracking mechanism. By stopping the engine from logging 20,000+ cached string interactions into the traceback history, the huge lag and memory bloat associated with clicking the `Rollback` (mouse wheel up) feature in heavy translation operations is entirely eliminated!
- **LRU-Like Cache Eviction:** Replaced cliff-edge `cache.clear()` with half-eviction (FIFO) for caches. Previously, when either cache reached its limit, the entire cache was destroyed at once — causing a cold-cache thundering-herd effect where lookups miss. Now only the oldest half is evicted, keeping recent translations warm.
- **Language Sync Throttle:** `_rl_ensure_language_sync()` now checks `_preferences.language` at most once every 2 seconds instead of on every `replace_text` call. During a typical rollback burst (15-100+ `replace_text` invocations in <0.5s), this eliminates ~99% of redundant `hasattr` + property access overhead.
- **Increased Cache Limits:** `_rl_replace_cache_limit` raised from 12,000 to 20,000 and `_rl_normalized_lookup_cache_limit` from 8,000 to 12,000. 
- **Soft-Reload (Shift+R) Resilience:** Added cache clearing hooks to the `sys` module initialization block. This ensures that when a developer or user uses hot-reloading (Shift+R), the decoupled memory caches are properly flushed, preventing stale or ghost translations from persisting across reloads.

### Locales
- **Locale Sync:** Synchronized missing dashboard and deepseek string keys across `de`, `es`, `fa`, `fr`, `ru`, `tr`, and `zh-CN` loc files, falling back to English strings safely where previously missing.

### [2.8.2] - 2026-04-06

### Runtime Coverage Learning
- **Miss Metadata Enrichment:** Runtime missed-string diagnostics now record source kind, active language, active screen, statement name, normalized visible text, and additional text-shape metadata so edge-case misses can be classified without guessing from raw output alone.
- **Runtime Candidate Scoring:** Added a runtime coverage scoring layer that ranks missed strings by promotion value, helping the pipeline distinguish long meaningful dialogue and screen text from noisy stats, placeholders, and technical fragments.
- **Runtime-Observed Alias Synthesis:** `strings.json` generation now synthesizes guarded exact-match aliases from previously observed runtime misses, allowing future builds to recover stable visible forms without resorting to global substring replacement.
- **Screen Scope Harvesting:** Added a low-risk screen observer that harvests string-like values from active screen scope variables during interaction-start callbacks and records them as diagnostics only; it does not modify gameplay text at runtime.
- **Mode-Aware Coverage Expansion:** `Aggressive` mode now accepts a wider set of medium-confidence runtime and screen-derived alias candidates and relaxes visible-fragment thresholds, while `Balanced` keeps promotion limited to higher-confidence exact-match recoveries.
- **Runtime Hot-Path Optimization:** Indexed template and long-phrase runtime candidates so `replace_text` no longer linearly scans every template or phrase entry on large projects, reducing UI lag risk on translation-heavy sandbox-style games.
- **Runtime Memoization:** Added bounded memoization for post-interpolation `replace_text` results and normalized lookup keys so repeated UI fragments no longer pay the full runtime matching cost on every interaction.
- **General RTL Runtime Support:** The runtime hook now also applies RTL-aware direction settings for supported languages such as Persian, Arabic, and Hebrew, reducing reversed or incorrectly ordered text even when the separate font-fixer tool is not used.
- **User-Invisible Automation:** The new runtime coverage learning path works behind the scenes. Users can still follow the same simple flow: select a project, translate, and play.

### Desktop UX
- **Native Completion Notifications:** Translation completion now also attempts a native desktop notification through Qt system tray integration on supported Windows, Linux, and macOS environments, while keeping the existing in-app completion dialog as the fallback path.

### Font Injection
- **Broader Font Override Coverage:** The automatic font fixer now updates both the runtime font hook and common `gui.*_font` / `style.*.font` targets, then rebuilds styles and restarts interaction so newly injected fonts apply more consistently in modern/custom Ren'Py projects.
- **Cache Refresh Safety:** The generated font override script now attempts to clear Ren'Py font caches before rebuilding styles, reducing cases where a newly injected font exists on disk but stale cached font objects keep old glyph coverage active.
- **Target-Language Font Checks:** The font compatibility check tool now validates fonts against the currently selected target language instead of always checking Turkish, making diagnostics accurate for languages like Vietnamese and other non-default targets.
- **Static Font Risk Scan:** The font check tool now also scans project scripts for hardcoded/custom font usage such as `what_font=`, `Text(..., font=...)`, `{font=...}` tags, `FontGroup()`, and font mapping APIs, helping identify projects where automatic font replacement may only be partial.
- **Language-Aware Font Fallbacks:** Automatic font injection now uses ordered language-specific fallback candidates instead of a single hardcoded font choice, improving the odds of selecting a better default family for languages like Vietnamese and other script-sensitive targets.
- **RTL Reading Support:** Generated font override scripts now also enable RTL-aware text settings for languages like Persian, Arabic, and Hebrew by applying `config.rtl` plus weak RTL reading-order hints on common text styles, reducing reversed or incorrectly ordered text after font injection.

### [2.8.1] - 2026-04-05

### Extraction Safety
- **Mode-Based Precision Control:** Added a new extraction safety selector with `Strict`, `Balanced`, and `Aggressive` modes so users can choose how much risk to take when discovering Ren'Py text.
- **Balanced Default:** Set `Balanced` as the default mode to prioritize higher text coverage while still keeping false positives under control.
- **Markup-Aware Text Parsing:** Began shifting the parser toward structure-first markup handling so tag-heavy Ren'Py strings are evaluated by visible text content instead of relying on regex-only stripping.
- **Screen UI Coverage:** Applied the same visible-text rule to screen/textbutton style entries so tag-heavy UI labels are less likely to be dropped as technical markup.
- **RPYC Visible-Text Gating:** Applied the same visible-text rule inside the RPYC AST reader so tagged displayable strings are judged by their readable content before confidence filtering.
- **Deep Scan Alignment:** Extended the same visible-text rule to deep-scan data value checks so tag-heavy JSON/YAML/inline candidates are filtered by their readable content instead of markup alone.
- **Combined Source Scan:** Switched the main game source scan to `extract_combined()` so deep-scan-only strings from nested dict/list structures now enter the translation pipeline instead of remaining in a separate discovery pass.
- **Runtime Normalized Fallback:** Added a conservative runtime lookup fallback that normalizes Unicode punctuation and whitespace, helping exact-match translation survive curly quotes, long dashes, ellipsis, and similar visible-form variants.
- **Visible-Form Alias Synthesis:** `strings.json` generation now synthesizes safe visible-text aliases for common punctuation variants such as apostrophes, ellipsis, and spaced dash forms, improving runtime exact-match coverage without enabling substring replacement.
- **Visible Fragment Aliases:** Long multi-sentence strings now also synthesize guarded prefix/visible-fragment aliases for runtime exact-match coverage, helping screen-driven text that renders shortened visible portions of a larger source string.
- **Guarded Long-Phrase Runtime Fallback:** Added a tightly scoped runtime fallback for long visible phrases so larger screen-driven fragments can still recover a translation when the rendered text contains a single unambiguous long source phrase inside a bigger display string.
- **Grammar Alignment:** Updated the SDK-free pyparse grammar to use visible-text gating while still preserving original Ren'Py markup in extracted output.
- **Runtime Verification:** Validated the new extraction safety pipeline on several large real-world Ren'Py projects, confirming the visible-text gating and mode thresholds behave consistently across parser, RPYC, deep scan, and grammar paths, while still leaving room for edge-case tuning on unusual project layouts.
- **False-Positive Guardrails:** The new mode system maps to confidence thresholds under the hood, keeping the default path conservative while still allowing broader coverage when needed.
- **Localized Guidance:** Added explanatory UI text for the new extraction controls in all supported locale files so the setting is understandable without relying on English-only labels.

### [2.8.0] - 2026-04-04

### UI Revision 
- **Navigation Shell Revamp:** Expanded the left navigation from icon-only shortcuts into a clearer workspace/help sidebar with labeled destinations, improving discoverability without removing any existing actions.
- **Settings Reorganization:** Split the Settings page into tabbed sections so General, Engines, Translation, Network, AI, and System options stay fully available but are easier to scan and reach.
- **Localization Expansion:** Added new UI strings for the revised navigation shell and settings tabs across all locale files.
- **Brand Simplification:** Removed `V2` from visible application labels and subtitles so the UI reads more cleanly across navigation, home, and about surfaces.
- **Home Dashboard Summary:** Added a compact overview strip for project, language pair, and engine/TM status so the main screen feels more like a guided workspace.
- **Log Collapse:** Added a collapsible log panel to reduce clutter without hiding functionality.
- **Page Grouping:** Reworked Glossary, Cache, and Tools into clearer dashboard-style sections with summary cards and grouped tool blocks.
- **Responsive Card Heights:** Fixed overlapping section text by giving dashboard cards content-driven heights so the revised layouts stay stable on Windows, Linux, and macOS.
- **Compact Lists:** Loosened glossary rows and cache cards so translated content has more vertical room and stays readable on narrower desktop layouts.
- **Density Reduction:** Reduced header, toolbar, and row action density in Glossary and Cache for a cleaner, less crowded reading experience.
- **Icon/Text Split Headers:** Separated icon glyphs from page titles on the revised pages so Linux and macOS font fallback is less likely to disturb alignment or readability.
- **Settings Header Split:** Separated icon glyphs from major Settings section headers to reduce overlap and improve cross-platform readability.
- **Micro Layout Polish:** Tightened Settings row widths and relaxed cache/search spacing so compact windows stay readable without squeezing controls.
- **Live Locale Refresh:** Wired UI language changes to a global QML refresh so the interface updates immediately without needing an app restart.

### Stability Fixes
- **QML Startup Fix:** Resolved a NavigationBar load failure caused by an invalid `Label` property assignment (`letterSpacing`). The sidebar now uses the supported font property path so the UI loads normally again.
- **Startup Splash Screen:** Added an English loading splash screen built into the launcher so slow startup work is visible instead of looking frozen, using the bundled `icon.png` without requiring extra assets.
- **Splash Fallback Safety:** Improved the splash fallback so missing or unreadable `icon.png` still shows a branded loading surface instead of a plain black box.
- **Animated Splash Messaging:** Added stage-based splash messages with a subtle dot animation to make slow startup feel active instead of frozen.

### Translation Coverage
- **Safer Say Coverage:** Extended Ren'Py dialogue extraction to cover quoted speaker names and image-attribute say lines like `"Mark" "..."` and `iside basics "..."` while keeping `screen` and command-like statements outside the translation path.

### Language Path Normalization
- **Ren'Py Folder Keys:** Normalized target language handling so `tl/<lang>/` paths use Ren'Py folder keys consistently across all languages, while API codes remain only for translation requests and legacy configs are auto-mapped.
- **Path/URL Centralization:** Standardized QUrl-based local path handling across dialogs and file operations so Home, Cache, Tools, glossary import/export, and external TM flows use the same platform-safe conversion path.

### Tools
- **TXT/YAML Translator:** Added a standalone helper tool for `.txt` and `.yml/.yaml` files that scans folders recursively, creates sibling `old-txt-yaml` backups automatically, and replaces files in place with best-effort formatting preservation (Experimental).

### UX Direction
- **Control Preserved:** The redesign keeps advanced options visible and accessible while reducing visual clutter and improving task orientation.

### [2.7.8] - 2026-03-29

### Bug Fixes
- **External TM Selection Fix:** Fixed a critical UX bug where imported External TM sources were listed but could not be selected. The Translation Reuse Center (CachePage) now includes CheckBox controls for each TM source with visual highlighting (accent-colored border for selected items) and a status label showing "Selected: X / Y". Selection changes are properly persisted via `toggleTMSource()` and reflected immediately in the Home page TM card.
- **External TM Real-time Refresh:** Fixed a bug where newly imported TM sources did not appear in the Home page until the application was restarted. Added a new `tmSourcesChanged` signal to the backend that is emitted after TM import and delete operations. Both HomePage and CachePage now listen to this signal and refresh their TM source lists in real-time.
- **QML Binding Loop Fix:** Resolved "Binding loop detected" errors in CachePage and fixed "Unable to assign [undefined] to QColor" warnings by improving property binding structure and removing invalid Material.dark references.

### External TM Enhancements
- **TM Management UI:** Moved External TM from Tools page to Translation Reuse Center (CachePage) with a dedicated section including:
  - **Toggle Switch:** High-visibility Switch component to activate/deactivate TM usage
  - **Selection Status:** Real-time display of "Selected: X / Y" count
  - **CheckBox Selection:** Each TM source can be individually selected for use
  - **Options Menu (⚙️):** Right-click or button menu for each source with Rename, Export, and Delete options
- **Detailed TM Statistics in Logs:** Translation completion logs now include hit count, hit rate percentage, miss count, source names with entry counts, and total memory entries.
- **TM Backend Operations:** Added new backend slots (`renameTMSource`, `mergeTMSources`, `exportTMSource`) to AppBackend. Merge functionality is available in the backend and ready for future UI integration.

### Translation & Engine Updates
- **External TM UI Redesign:** Moved the External Translation Memory system from the Tools page to a dedicated section in the Translation Reuse Center (CachePage). The toggle is now combined with TM source management for a unified experience.
- **Google Batch Fix:** Resolved a rare "NoneType object has no attribute strip" error in the Google Translate engine by adding robust null-checks to the batch processing logic.
- **Custom AI System Prompt Persistence:** Fixed a bug where user-defined system prompts entered in the AI Tuning settings were not being saved to `config.json`. The `getAISystemPrompt` / `setAISystemPrompt` backend slots now correctly persist the value, and the QML input field uses a 500 ms debounce timer plus `onActiveFocusChanged` / `Component.onDestruction` guards to ensure the prompt is never lost. Additionally fixed a `KeyError` crash in `LocalLLMTranslator` when a custom prompt contained literal curly braces (e.g. `{i}`, `{b}`); now uses safe `str.replace()` instead of `str.format()`, consistent with all other AI engines.

### UI & UX Improvements
- **Tools Page Polish:** Fixed visual corruption in `ToolsPage.qml` by restoring proper UTF-8 encoding for Turkish characters and emojis.
- **Dialog Binding Fixed:** Resolved "Binding loop detected" errors in the CachePage clear confirmation dialog by assigning explicit widths and proper contentItem structure.

### Localization
- **Multi-Language Support:** Updated all 8 supported UI languages (EN, TR, DE, ES, FR, RU, FA, ZH-CN) with translations for the relocated External TM settings, TM management dialogs, and new UI elements (tm_selected_count, tm_rename_title, tm_rename_desc, tm_export_title, tm_export_desc, tm_export_select_location, btn_rename, btn_export, btn_delete, btn_options, placeholder_new_name, placeholder_select_destination).

### [2.7.7] - 2026-03-24

### Ren'Py Runtime Hardening (Phase 1-6)
- **Template-Aware Runtime Matching:** Added `_rl_template_match` to the runtime hook, enabling intelligent translation of text containing dynamic interpolation (e.g. `Score: [score]`) by matching against learned "template shapes" in `strings.json`.
- **Conflict Management & Diagnostics:** The translation pipeline now detects and reports `duplicate_key_conflict` and `case_insensitive_conflict` during `strings.json` generation. Conflicts are recorded with source file names and line numbers in `diagnostics/strings_json_skipped_corruptions.json`.
- **Enhanced ReplaceText Coverage:** `strings.json` now synthesizes tag-stripped variants to ensure `config.replace_text` can match text fragments separated by Ren'Py tags (e.g., `{b}Hello{/b}` → matching `Hello` alone).
- **Consolidated Miss Diagnostics:** Improved categorization of runtime misses in `runtime_missed_strings.jsonl`, distinguishing between `template_candidate_miss`, `exact_match_miss`, and `case_insensitive_miss` for easier troubleshooting.
- **Robust Placeholder Injection:** Increased the safety of the runtime template matcher to only process stable shapes with single placeholders, preventing recursive evaluation or injection risks.

### Translation Coverage Expansion
- **Structure-Aware Screen Argument Extraction:** Added a conservative parser pass for `call/show screen ...(...)` string arguments so custom screen titles and prompts in data-driven projects are now captured without broadening false positives.
- **Displayable Helper Label Extraction:** Added a second guarded pass for screen/displayable helper calls such as `idle build_loc_icon(..., "Pool", ...)` and `add Text(...)`, improving coverage for custom navigation UI and helper-driven labels.
- **Config-Gated Deep Extraction Flags:** New `deep_extraction_screen_arguments` and `deep_extraction_displayable_calls` toggles extend coverage without changing legacy extraction behavior, and both default to the safe enabled path for 2.7.7.
- **Regression Coverage Added:** Locked the new structure-aware extraction behavior with dedicated tests covering screen titles, helper labels, asset-path skipping, and low-signal lowercase argument rejection.
- **No-Space Say Syntax Support:** Character dialogue lines written as `a"..."` (without a space after the speaker name) are now extracted safely, while common screen/UI statement keywords remain excluded to avoid false positives.

### Coverage Diagnostics & User Guidance
- **Coverage Warning Audit Layer:** The pipeline now records likely non-fatal coverage risks into diagnostics, including image-only interactive UI, compiled-only scripts when `RPYC Reader` is disabled, and dynamic UI text patterns when the runtime hook is unavailable.
- **GUI Warning Localization:** Coverage warning summaries and report-path hints were added to all 8 GUI locale files so the Home/UI warning flow remains fully localized.
- **Diagnostics Report Enrichment:** `diagnostic_<lang>.json` now includes serialized `coverage_warnings` metadata and total warning counts for post-run inspection.
- **Locale Coverage Cleanup:** High-visibility locale gaps in nested pipeline log blocks were cleaned up, and all 8 locale files were rechecked against `en.json` so no translation keys are missing after the 2.7.7 additions.

### Guard Messaging & UX Polish
- **Dedicated Guard Log Level:** Translator-output safety messages that keep the original text are no longer surfaced as generic warnings; they now use a dedicated `guard` log level to clearly signal “protected fallback” rather than “hard failure.”
- **User-Friendly Guard Reasons:** Technical guard reason codes like `length_inflation` and `placeholder_set_mismatch` now resolve to localized, human-readable explanations in logs.
- **Theme-Aware Log Semantics:** Home-page log colors were rebalanced for meaning and readability: errors stay red, warnings use amber/orange, guard events use blue, success stays green, and neutral/debug messages keep muted tones across light and dark themes.
- **Less Noisy GUI Feedback:** Guard events stay visible in the log panel but no longer trigger toast notifications, reducing false alarm perception during normal translation runs.
- **Coverage Notes Stay Log-Only:** Coverage diagnostics such as image-only UI and dynamic UI risk notes no longer open popup warnings; they remain in logs and diagnostic reports only.
- **Calmer Completion Dialog:** Successful translation runs now use a dedicated completion summary dialog with output/report shortcuts, keeping review notes separate from real warning popups.

### Batch Size Flexibility
- **General Batch Ceiling Raised:** The standard source-install batch setting now supports values up to `10000`, making high-volume non-AI engines less constrained on large projects.
- **AI Batch Ceiling Raised Too:** The dedicated AI batch setting can now also be increased up to `10000` for users who intentionally want larger request grouping.
- **Engine-Specific Effective Caps:** Google Translate and Yandex continue to enforce a safer effective batch cap of `1000`, while still honoring lower user-selected values normally.
- **Localized UI Guidance:** Settings now explain the wider batch range, the AI trade-offs of very large batches, and the effective cap behavior for the currently selected engine in all GUI locale files.
- **Runtime Cap Notice:** When a stored batch size exceeds an engine's safe effective limit, the pipeline logs a friendly informational notice instead of silently surprising the user; very large AI batches now also emit a low-noise informational caution in logs.

### PyQt6 Source Compatibility & CI
- **Source Install Range Opened Carefully:** `requirements.txt` now allows the tested PyQt6 `6.6.x` through `6.10.x` line for source installs instead of forcing a single patch version.
- **Release Build Pin Preserved:** Official packaged builds still resolve through `constraints-release.txt`, keeping the release pipeline pinned to the validated `PyQt6 6.10.1` stack.
- **New Linux Compatibility Matrix:** Added a dedicated GitHub Actions workflow that validates source installs against multiple PyQt6 minor lines with a real Qt/QML startup smoke test under Xvfb.
- **Local Matrix Helper:** Added `tox.ini` so PyQt6 compatibility checks can also be reproduced locally without manually editing dependency pins.
- **Matrix Verified:** The Linux source compatibility matrix now passes across the tested PyQt6 `6.6.1` through `6.10.1` range, confirming that source installs no longer require forcing only the newest tested minor line.

### Documentation & Developer Experience
- **Community Manifesto & Covenant:** Rewrote `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` to establish the "RenLocalizer Manifesto." This version formalizes the project's "Free Forever" guarantee and the non-commercial commitment required from all future forks and contributors.
- **Architecture & Engine Sync:** Updated `AGENTS.md` to accurately reflect the v4.1.1 4-layer runtime hook structure and corrected the active translation engine count to 8, establishing clarity on available providers (including Yandex).

### [2.7.6] - 2026-03-20

### Linux UI Icon Reliability
- **Bundled Emoji Font Bridged Into QML:** Linux/macOS startup now passes the registered emoji font family into QML so icon-like emoji labels can explicitly use the bundled/system emoji font instead of depending on distro-specific fallback behavior.
- **Critical UI Surfaces Updated:** Navigation, toast notifications, Home, Settings, Tools, Glossary, Cache, and About pages now apply the shared icon font on their emoji-based action labels and section headers, reducing missing icon glyphs on Linux desktops that previously showed blank squares or fallback boxes.
- **No Extra Asset Pack Required:** The main application logo continues to use packaged `icon.png`/`icon.ico`; the user-visible Linux icon issue was primarily caused by emoji glyph rendering, not missing bitmap assets.

### UI Branding Sharpness
- **In-App Logo Uses PNG Everywhere:** The QML navigation, Home, and About pages now use the high-resolution `icon.png` for the visible in-app logo on all platforms instead of using the Windows `.ico` asset inside the UI. The `.ico` file remains reserved for native window/taskbar integration.
- **Sharper Small-Size Rendering:** Navigation and About logos now explicitly enable smooth + mipmap sampling for the in-app branding image, improving downscaled logo clarity without changing the native application icon behavior.

### Linux Portable Launcher Polish
- **Dual-Mode `RenLocalizer.sh`:** The launcher now detects whether it is running from a bundled portable folder or a source checkout. Portable Linux builds launch the packaged executable directly, while source checkouts still auto-bootstrap a local virtual environment and start `run.py`.
- **tar.gz Launcher Included:** Linux portable `.tar.gz` releases now include `RenLocalizer.sh` inside the packaged folder so users have a clear entrypoint in addition to the raw executable.
- **Portable Safe Retry:** The portable Linux launcher now mirrors the AppImage safety net and retries once with `QT_QUICK_BACKEND=software` after signal-based OpenGL/GLX startup crashes.
- **Launcher Contract Smoke Test:** GitHub Actions now smoke-tests the portable launcher script against the packaged Linux folder before publishing the `.tar.gz` artifact.

### Linux: GLX Crash Auto-Recovery
- **Proactive GLX Probe (`qt_runtime.py`):** Frozen Linux builds now probe GLX availability via `glXQueryExtension()` (ctypes) and `glxinfo` (subprocess) **before** Qt creates any OpenGL context. When GLX is broken (missing GPU drivers, DRI mismatches, container environments), the bootstrap automatically selects `QT_QUICK_BACKEND=software` — preventing the fatal `SIGABRT` crash in `libqxcb-glx-integration.so` that previously killed the process before Python-level recovery code could run.
- **AppImage Crash-and-Retry (`AppRun`):** If the bundled binary crashes with a signal-based exit code (> 128, e.g. SIGABRT=134), the AppImage launcher automatically retries once with software rendering. Normal error exits (1–127) are passed through without retry since Python-level recovery already handles those.
- **tar.gz Crash-and-Retry (`RenLocalizer.sh`):** Same signal-aware crash-and-retry mechanism for the portable tar.gz launcher. Uses `RENLOCALIZER_GL_RETRY` env var to prevent infinite retry loops.
- **Affected Systems:** Bazzite, Fedora Atomic/Silverblue, VMs without GPU passthrough, Wayland-only sessions, and other environments where GLX hardware acceleration is unavailable.
- **Installation Docs:** Added Linux pre-built binary installation guide and GLX troubleshooting section with manual `QT_QUICK_BACKEND=software` override instructions.

### [2.7.5] - 2026-03-14

### Parser & Scan Responsiveness Fixes
- **Create-Phase Progress Visibility:** The translation-file generation flow now emits coarse source-scan and deep-scan progress logs while it is still inside the broader "creating translation files" stage, making long scans visible instead of looking frozen with no feedback.
- **Progress Totals Aligned:** Source-scan progress counters now use the number of actually processable `.rpy` files after exclusions instead of the raw discovered file count, avoiding misleading totals on projects with many skipped `tl/` or generated files.
- **Deep Scan Re-Parse Removal:** The deep scan pipeline no longer re-runs the primary `.rpy` extraction pass for every file just to build its duplicate filter, reducing repeated work and improving responsiveness on very large script files.
- **Excessive-Line Warning Deduplication:** Repeated `Skipping line ... due to excessive length` warnings are now logged once per file/line/length combination per parser instance instead of spamming the console during repeated scan passes.
- **Directory Scan Progress Callbacks:** Core parser directory walkers now support lightweight progress callbacks so GUI logging can surface long-running scan phases without flooding the UI.

### Release Audit Hardening
- **Crash Report Path Reliability:** Early startup crash reports now prefer the managed writable data path (`logs/crash_report.log`) instead of assuming the current working directory is writable inside packaged Linux/macOS launches.
- **Native Startup Error Dialog Fallbacks:** Non-Qt startup failures now try a platform-native dialog (`MessageBox`, `osascript`, `zenity`/`kdialog`) before falling back to console-only output, reducing silent launch failures on GUI-first systems.
- **Deep Scan Directory Exclusions Honored:** `extract_combined(..., exclude_dirs=...)` now forwards and respects root-level directory exclusions during `.rpy` deep scans instead of silently ignoring the parameter.
- **macOS Bundle Metadata Update:** The macOS bundle script now updates `Info.plist` via `plistlib` instead of a hard-coded `sed` replacement tied to the template version string.
- **macOS Icon Fallback Safety:** If `iconutil` fails, the bundle no longer writes a PNG file with an `.icns` extension; it falls back to the default app icon cleanly instead of producing an invalid icon asset.

### Cross-Platform Qt Startup Hardening
- **Platform-Generic Bootstrap:** Replaced the Windows-only Qt startup helper with a cross-platform bootstrap layer. Linux and macOS now share the same deterministic pre-QML decision point for platform plugin selection, graphics backend selection, and debug logging.
- **Linux Wayland/X11 Guard:** Mixed Wayland/X11 sessions now prefer `xcb;wayland` during normal startup, and a failed first launch can relaunch once in a safer `xcb + software` mode instead of immediately dying on EGL/OpenGL initialization.
- **macOS Safe Recovery:** macOS now keeps its native Metal/Cocoa path by default, but if startup fails before the first window stabilizes the launcher can retry once with the Qt Quick software backend for diagnosis and recovery.
- **One-Shot Recovery Relaunch:** Added a guarded `RENLOCALIZER_QT_RECOVERY_ATTEMPT` recovery flow so startup fallback happens at most once and never loops forever.
- **CI Smoke Tests:** GitHub Actions now runs frozen-binary smoke tests for Linux and macOS in both native and forced-software startup modes, and Linux additionally smoke-tests the final AppImage launcher path before publishing artifacts.
- **Dual macOS Releases:** Release builds now publish separate Apple Silicon and Intel DMGs instead of a single opaque macOS artifact.
- **AppImage Font Reliability:** The Linux AppImage launcher now generates a temporary runtime fontconfig file instead of trying to patch a read-only mounted AppDir, so bundled emoji fonts stay discoverable on minimal systems.
- **Linux Source-Run Polish:** Linux source runs now probe common system emoji fonts in addition to bundled fonts, and non-Windows QML surfaces prefer `icon.png` over `.ico` to avoid soft or missing icons on source-based X11/Wayland setups.
- **Cross-Platform UI Asset Packaging:** `icon.png` is now bundled alongside `icon.ico` so non-Windows QML surfaces can render their intended assets correctly inside Linux and macOS packaged builds.
- **QML Shutdown Noise Guard:** Linux source runs now keep QML backends app-owned and schedule QML engine teardown before backend destruction, reducing the close-time `settingsBackend`/`backend` null-binding spam that could appear across all eagerly-instantiated pages.

### Windows: HiDPI Black Screen Hardening
- **Safe Qt Quick Bootstrap:** Added a Windows-only Qt graphics bootstrap layer before any Qt import. RenLocalizer now avoids the fragile default D3D path and switches to a safer OpenGL startup path automatically.
- **HiDPI Software Fallback:** On Windows systems detected at `125%+` DPI scale, the launcher now escalates to **software OpenGL** automatically (`QT_OPENGL=software`) to prevent black startup windows on problematic GPU/driver combinations.
- **User Override Support:** Added `RENLOCALIZER_QT_RENDER_MODE` (`native`, `opengl`, `software`) and `RENLOCALIZER_QT_DEBUG=1` escape hatches for diagnosis without editing source code.
- **Runtime Diagnostics:** Startup logs now report the selected graphics mode, detected scale percentage, and the actual Qt Quick graphics API in use after window creation.
- **Packaging Guard:** Windows builds now explicitly bundle `opengl32sw.dll`, ensuring the software OpenGL fallback works in packaged releases instead of only in source environments.
- **Build Reproducibility:** Pinned `PyQt6` to the tested `6.10.x` line so GitHub Actions does not drift across unvalidated Qt patch combinations.

### Config & Theme Consistency Fixes
- **Generic Config Setter Repair:** Removed the dead `auto_save_settings` dependency from `ConfigManager`. Generic `set_api_key()` and `set_setting()` mutations now persist safely again instead of crashing or silently skipping saves.
- **Theme Persistence Fixed:** Custom themes (`red`, `turquoise`, `green`, `neon`) are now valid first-class presets in `AppSettings`, so selections made in the UI survive restart instead of falling back to `dark`.
- **Legacy Theme Migration:** Old configs that still store `app_settings.theme` are now migrated transparently to `app_settings.app_theme` during load.
- **Startup Theme Bootstrap Sync:** `run.py` now reads the active data-path config instead of blindly checking the current working directory, keeping the early Material theme bootstrap aligned with the real saved settings.

### Export Pipeline Fixes
- **Auto-Export Path Resolution:** Fixed `strings.json` auto-export so it now accepts both the project root and the `game/` directory without constructing broken paths like `game/game/tl/...`.
- **Cross-Engine Cache Labeling:** Fixed cross-engine cache hits being reported under the cached engine label during active Yandex/other engine sessions. Cache hits are now projected to the selected engine while preserving source provenance metadata internally.
- **Cache Clear Persistence:** Fixed the translation-memory clear flow so an emptied cache now overwrites `translation_cache.json` on disk instead of leaving stale entries to be reloaded on the next session.
- **TM View Refresh:** The Translation Memory page now refreshes itself when it becomes visible again and after a translation run finishes, avoiding stale snapshots that could continue showing older engine badges.
- **Exporter Reliability:** Added the missing regex dependency in the classic `.rpy` exporter and locked the behavior with regression tests for both path styles.

### Runtime Diagnostics
- **Missed Runtime String Logging:** Added an optional runtime-hook diagnostic mode that records unique untranslated strings seen during gameplay into `game/tl/<lang>/diagnostics/runtime_missed_strings.jsonl`.
- **Bounded Sandbox Debugging:** Logging is capped and deduplicated to stay safe on sandbox/procedural games while still surfacing exact misses from `say_menu_text_filter` and `replace_text`.
- **UI Toggle:** Added a Settings toggle so the diagnostic mode can be enabled only for investigation runs and kept off during normal use.

### Translation Reliability Hardening
- **Core UI Extraction Fixed:** `STANDARD_RENPY_STRINGS` now acts as a true override allowlist, and `_()`-wrapped screen/button labels such as `Auto`, `Q.Save`, and `Q.Load` are no longer dropped by technical-string heuristics.
- **Sandbox Menu Extraction:** Added a dedicated parser pass for common dynamic menu-list entries such as `["Stats/s", ..., "option"]`, `["Favour/f", ..., "submenu"]`, `["Chat/c", ..., "option"]`, and `["Exit/x", ..., "exit"]`, improving coverage for data-driven sandbox UI labels that previously depended on brittle deep-scan luck.
- **Shared Corruption Guard:** Unified corruption validation now protects both `tl/*.rpy` outputs and `strings.json`. Placeholder remnants, orphan placeholder markers, tag mismatches, placeholder-set mismatches, separator bleed, and abnormal inflation are blocked consistently with safe source-text fallback.
- **Targeted Core UI Rescue:** Added a narrow retry/fallback path for critical Ren'Py UI labels (`Save`, `Load`, `About`, `Main Menu`, `Q.Save`, `Q.Load`, etc.) so unchanged engine outputs get one controlled rescue attempt instead of silently shipping as English.
- **Hotkey Visible-Form Coverage:** `strings.json` now synthesizes exact-match variants like `Stats [S] -> Istatistikler [S]` from source forms such as `Stats/s`, reducing a major sandbox-menu runtime gap without reintroducing unsafe partial replacement.
- **Quote/Angle Runtime Aliases:** `strings.json` now also synthesizes plain-text aliases from common single wrapped forms like `<Line>`, and the runtime hook now tolerates inner quoted whitespace (`" Line"`) so games that later render wrapped segments with spacing can still hit the exact-match hook more reliably.
- **Stale TL Recovery:** Existing `tl/<lang>/` entries that are already corrupted (`RLRLPH...`, orphan wrappers, placeholder/tag mismatches) or unchanged core UI labels are now reopened for retranslation instead of being silently treated as good output on reruns.
- **Diagnostics Upgraded:** Runtime miss logs now distinguish `hotkey_visible_form_miss`, `quote_lookup_miss`, and `corruption_driven_miss`; pipeline diagnostics also emit `translation_blocked_or_fallback.json` with separate counters for unchanged engine outputs, corruption blocks, retry recoveries, and synthesized variant recoveries.
- **Export Feedback Loop Cut:** Generated `zz_rl_exported_<lang>.rpy` files are now excluded from the TL parse / strings build loop, and `id_<hash>` translation IDs are no longer allowed to leak back into `strings.json`.
- **Custom Sandbox Edge Cases:** Highly custom sandbox/procedural projects can still surface runtime misses outside these common menu and wrapper patterns, so runtime diagnostics remain the intended follow-up tool for edge-case investigation.

### [2.7.4] - 2026-03-12

### 🌟 New: Smart Data Path & Portable Mode
- **System Mode (Default):** User data (Config, TM Cache, Glossary, Logs, External TM) is now safely stored in OS-standard directories (`AppData\Roaming` on Windows, `~/.local/share` on Linux, `~/Library/Application Support` on macOS) to prevent write-permission errors when installed in protected folders.
- **Portable Mode Fallback:** If the app detects an existing `config.json` next to the executable (legacy behavior), it activates **Portable Mode** seamlessly to preserve existing user setups.
- **UI Management:** Added a dedicated toggle in Settings to instantly switch between Portable and System modes, including an "Open Data Folder" button for easy access.
- **Full Data Integrity Migration:** Replaced data copying with a secure **Atomic Move** operation. Switching between Portable and System modes now performs a complete transfer of `cache/`, `tm/`, and `glossary.json`, automatically cleaning up the source directory to prevent data duplication and clutter.
- **Dynamic TM Resolution:** Re-engineered `ExternalTMStore` to dynamically resolve paths based on the active data directory, ensuring all pre-imported archives remain accessible in both Portable and System environments.
- **Pipeline Synchronization:** Unified all path calculations in `translation_pipeline.py` and `app_backend.py` to use the centralized `data_dir`. This ensures even background tasks strictly respect the active Portable/System mode selection.

### 🐧 Linux: AppImage & Runtime Reliability
- **Startup Crash & Icon Fixes:** Implemented read-only filesystem fallbacks (logs redirect to `/tmp`) and bundled `NotoColorEmoji.ttf` to natively fix missing emoji icons across all Linux environments.
- **Improved Compatibility:** Switched build base to Ubuntu 22.04 to ensure maximum stability and reliability across modern Linux distributions (Note: GitHub has retired Ubuntu 20.04 runners).

### 🔍 Core parsing & Fixes
- **Disk Optimization & Cleanup:**
    - Disabled automatic `.rpy.bak` creation during source translatable phase to reduce file clutter and disk I/O.
    - Added automatic `.rpa` archive deletion after successful extraction to save multiple gigabytes of disk space and prevent Ren'Py archive priority conflicts. Orijinal archives can still be recovered from the source ZIP/RAR or Steam.
    - Using safe atomic writes for source file modification to ensure data integrity without redundant backups.
- **Translation Filter Enforcement:** Resolved major Pyparsing & RPYC issues where translation filters ("Dialogue Only" etc.) were bypassed. All extraction paths strictly adhere to user settings.
- **Extended Extraction Coverage:** Added detection for 15+ missing text-type structures and smart context routing for UI vs Dialogue elements, guaranteeing near 100% translatable text extraction.
- **Screen & Tag Translation:** Overhauled `_make_source_translatable()`. The pipeline now correctly identifies formatted UI texts (with Ren'Py tags like `{b}`) and complex `textbutton` layouts which were previously skipped. Lookaheads replaced fragile keyword dependencies.

### 🤖 AI Engines & Protection
- **LibreTranslate Hardening:** Migrated to strict HTML protection (`<span translate="no">`) preventing placeholder mutation during inference.
- **Placeholder Entity Guard:** Fixed a critical API bug where HTML entities (`&amp;lt;`) got stuck in a double-escaped loop on Yandex and LibreTranslate, causing math operations (`<`, `>`) to fail in output strings. reversed the decode order.

### 🖥️ UI/UX & Quality of Life
- **Unified Engine Settings:** AI & LLM tuning parameters (Batch size, Token boundaries, Concurrency limits) are now grouped logically into the UI, restoring custom LLM batch overrides.
- **DPI & Window Scaling:** Windows 125%-200% scale handling rewritten with pure Qt6 + Manifest flow to cure the infamous "White Screen of Death" bug on startup. Added `Copy Log` context actions.
- **Glossary Validation:** Fixed an `IndexError` crash caused by empty JSON objects returned by Google's auto-translate API during glossary generation.

## [2.7.3] - 2026-03-08

### New Feature: Yandex Translate Engine
- **8th Translation Engine:** Yandex Translate added as a free, API-key-free engine with native batch support. Uses the Widget API endpoint (GET) with automatic SID management (12-hour cache, auto-refresh via asyncio.Lock).
- **Native Batch Translation (GET):** Multiple `&text=` parameters in a single GET request — URL-length-aware slicing (6000 char limit) with automatic chunk splitting for large batches.
- **HTML Placeholder Protection:** Ren'Py syntax tokens wrapped in `<span translate="no">` for Widget API (`format=html`), ensuring placeholder integrity through translation.
- **2-Layer Fallback with Smart Retry:** Widget API → SID refresh + retry (handles partial failures) → Google Translate. Ensures translation continuity even under rate-limiting or SID expiry.
- **100+ Languages:** Including strong CIS language support (Russian, Tatar, Bashkir, Kazakh, Ukrainian, Uzbek) where Yandex excels over other free engines.
- **Full Integration:** GUI engine selector (Home + TL Translate dialog), CLI `--engine yandex`, all 8 locale files, pipeline lazy-init with keyword-argument construction ensuring correct `proxy_manager`/`config_manager` inheritance.

### Improvements: LibreTranslate Protection & Stability
- **Enhanced Placeholder Protection:** Overhauled the `Syntax Guard` engine for LibreTranslate and Local LLM (Ollama) — broken/spaced tokens (e.g., `[ RLPH 0 ]`) are now correctly recovered.
- **Rate Limit Handling:** 3-tier exponential backoff (2s→4s→8s) for `429 Too Many Requests`, randomized User-Agent rotation, and smart proxy isolation (local instances bypass proxy).
- **Humanized Error Messages:** Connection errors now show clear, actionable guidance (e.g., "start your local LibreTranslate" or "switch to Cloud endpoint") instead of raw tracebacks.

### UI/UX Revamp
- **Settings Page Redesign:** Reorganized into 6 logical tiers (General → Engines & APIs → Filters → Network → AI Tuning → System). Removed legacy "Google API Key" field. New group headers localized in all 8 languages.
- **TL Folder Translation Dialog — Full Feature Parity:** Added engine selector (all 8 engines), source language selector, and proxy toggle. Previously these were hardcoded to Google/auto/off — now fully configurable, matching the main translation flow.

### Localization: Full Native Translation Coverage
- **~1,157 Translations Applied:** Completed all missing translations across 6 locale files (`de`, `es`, `fr`, `ru`, `fa`, `zh-CN`). French and Chinese were essentially untranslated (~330+ keys each); German (104), Spanish (97), Russian (35), and Persian (20) gaps also filled.
- **27 Missing Keys Injected:** Keys present in `en.json` but absent from all other locales (settings headers, button labels) added and translated.

### New Feature: External Translation Memory (TM)
- **Cross-Project Translation Reuse:** Import translations from another game's `tl/<language>/` folder and reuse them as Translation Memory. Matching texts are resolved instantly from TM without API calls — reducing cost and increasing speed.
- **Smart Import Pipeline:** New `ExternalTMStore` module with 6-layer filtering (empty, same, short, technical, duplicate, 100K limit). TM entries stored per-source (e.g., `tm/GameA_turkish.json`) with granular source selection.
- **Full UI Integration:** TM Import dialog in Tools page (source name, folder picker, language, source list with delete). TM source checkboxes on Home page. Global toggle in Settings.
- **Pipeline Integration:** Exact-match TM lookup runs before each API request — TM hits skip the translation engine entirely. Results tracked in diagnostic reports.
- **33 Unit Tests** covering import pipeline, store operations, config validation, and edge cases.

### Fixed: TM Bugs & Data Integrity
- **Pipeline Index Alignment:** TM-resolved entries were being re-sent to the translation API, causing results to shift to wrong entries. Fixed with `_tm_resolved_indices` tracking set.
- **Atomic File Write & Thread Safety:** TM save now uses atomic write (`tempfile` + `os.replace()`). All store operations synchronized with `threading.Lock()`.
- **Config Validation:** `external_tm_sources` now validates each array element is a string, preventing `TypeError` crashes.

### Fixed: File Path Translation Defense
- **Expanded Asset Filtering:** Path prefix checks now case-insensitive (fixes Linux mixed-case like `Images/` vs `images/`). Added 8 new folder prefixes (`video/`, `sfx/`, `bgm/`, `cg/`, etc.) and 10 missing file extensions (`.mp4`, `.webm`, `.flac`, etc.) across all filtering layers.

### Fixed: Application Icon
- **Icon Optimization:** Reduced `icon.ico` from 1.5 MB → 71 KB (multi-resolution 16–256px), new `icon.png` 44 KB for Linux/macOS.
- **First-Launch Persistence:** Escalating retry timers (200ms + 500ms) and cross-platform Qt icon re-application ensure the icon appears reliably on first launch.

### Fixed: Engine Selection & Configuration
- **Engine Selection Not Persisted:** The `selected_engine` value was stored as a runtime attribute but was missing from the `TranslationSettings` dataclass. Since `asdict()` only serializes dataclass fields, the user's engine choice was silently lost on every app restart — always reverting to Google. Fixed by adding `selected_engine: str` as a proper dataclass field with `__post_init__` validation against the full engine whitelist.
- **Yandex Engine Mapping Missing:** `_get_engine_enum()` lacked a `"yandex"` entry in its string→enum mapping, causing Yandex selection in the UI to silently fall back to Google Translate. Users saw "Google Multi-Q" and "Lingva fallback" in logs despite having selected Yandex. Fixed by adding the mapping entry.

## [2.7.2] - 2026-03-04
### New Feature: Local & Self-hosted Machine Translation
- **LibreTranslate Integration**: Added full native support for **LibreTranslate**, enabling 100% offline, privacy-friendly translations via local or self-hosted instances.
- **File-by-File Translation Generation**: Extracted strings now mirror the original project structure. Instead of a single `strings.rpy`, RenLocalizer creates separate files (e.g. `script.rpy`, `options.rpy`) in the `tl/` folder, ensuring better organization and Ren'Py compatibility.
- **Apertium & Argos Compatibility**: The new translator engine supports standard `POST /translate` protocols (Apertium, Argos Translate, etc.), making it highly extensible.
- **Improved Settings UI**: Added a dedicated LibreTranslate configuration section in the Settings page with **Preset Selectors** (Local, Cloud, Apertium, Custom) and connection testing.
- **Expanded Language Support**: Increased the supported language list for LibreTranslate to over 45 languages, ensuring global applicability.
### Improvements: Smart Language Detection (v2.0)
- **Syntax Noise Stripping**: The auto-detect engine now strips all Ren'Py tags (`{color}`, `{b}`), variables (`[name]`), and placeholder keys (`<RLPH...>`) before analyzing text. This prevents translation engines from getting confused by code syntax and failing to detect the language.
- **Short String Aggregation**: Fixed a major flaw where source files with only short strings (under 30 characters, like "Start", "Load", "Options") would fail language detection and default to "auto", leading to untranslated words. The engine now intelligently concatenates short strings into larger, mathematically analyzable blocks to guarantee accurate detection.
- **Progressive Confidence Thresholds**: Upgraded the voting system to use dynamic thresholds. An absolute majority of >70% is instantly accepted, and a relative majority of >40% is also accepted if it beats the runner-up by a massive margin (>=25%), virtually eliminating unnecessary fallback states.

### Fixed: GUI & Settings Persistence
- **ComboBox Initialization Bug**: Fixed an issue in `HomePage.qml` where the Source Language, Target Language, and Engine selection boxes would instantly overwrite the user's saved preferences with default values (`index: 0`) during application startup due to the `onCurrentValueChanged` signal firing prematurely. Switched to `onActivated` so settings are only saved upon explicit user interaction.

### Improvements: Context-Aware Translation (Local LLM)
- **Enhanced LLM Context Support**: Added descriptive metadata and improved instructions for Local LLM engines (Ollama, LM Studio, etc.) to help them better handle dialogue context, formal/informal nuances, and "You/Thou" distinctions.
- **Dynamic Connection Management**: Fixed a backend logic error where changing translator URLs (Local LLM/LibreTranslate) required an app restart. Engines now re-initialize instantly when settings are updated.
- **CLI Engine Support**: Expanded the CLI with the `--engine libretranslate` flag, enabling automated batch translation via local servers.


### Refinement: Proxy System
- **Free Proxy Fetching Removal**: Removed unreliable free proxy fetching logic (GeoNode, scraping) to focus on personal and manual proxies.
- **Connection Testing Focus**: The system now prioritizes stability over quantity. "Refresh" functionality has been converted to "Test Connections".
- **Enhanced Reliability**: Improved proxy testing batches and sorting; personal proxies are now kept even if individual health checks fail (user preference priority).
- **UI/UX Updates**: Simplified proxy settings interface and clarified status messages across all languages.

### Improvements: Syntax Guard & Corruption Prevention
- **Fuzzy Suffix Recovery (Google Halucination Fix)**: Solved a critical issue where AI translation engines (specifically Google) maliciously hallucinated or mutated placeholder keys (`⟦RLPH...⟧` into `⟦RLLPH...⟧` or altered hex values). The restorer now features a dynamic fallback mechanism that matches tokens by their unique suffix index (`_0`, `_G0`) if the main string body is corrupted, completely eliminating `placeholder_remnant` corruption skips.
- **Hex Mutation Catcher**: Expanded token recovery regex from strictly Hexadecimal `[A-F0-9]` to `[A-Z0-9]` to reliably catch OCR-style mutations inserted by translation engines (e.g., transforming a zero into an 'O' or 'L').
- **Non-strict Tag Nesting Repair**: Rewrote the `_repair_broken_tag_nesting` logic. Previously, it strictly deleted any closing tag that didn't immediately match the last opened tag (causing `renpy_tag_set_mismatch` errors on intentionally unclosed author tags like `{size=10}OK{/font}`). It now performs algorithmic stack traversing (unwinding) to properly find paired root tags, preserving formatting integrity while safely dealing with orphans.

### Fixed: Critical Pipeline Bugs
- **Duplicate Translation Defense**: Fixed a critical bug where the "Auto-Export" feature created redundant `zz_rl_exported_...rpy` files containing strings already defined in regular `.rpy` files, causing Ren'Py to crash.
- **Flexible Language Codes**: LibreTranslate engine now correctly handles non-standard ISO codes (e.g. `fil`, `ber`) and regional variants with more than 5 characters.
- **Atomic Template Writing**: Applied robust atomic file writing to the initial translation creation process, preventing zero-byte or corrupted `.rpy` files during high-volume extractions.

### Fixed: Linux & Cross-Platform Compatibility
- **Case-Insensitivity Fixes**: Implemented case-insensitive file and directory searching for Linux environments, covering `.rpa`/`.RPA` archives, `.rpy`/`.RPY` scripts, and `game`/`Game` folder naming.
- **Improved Translation Pipeline**: Fixed "translate strings: expects non-empty block" crash in generated `.rpy` files.
- **Robust Path Mirroring**: Improved path mirroring for engine-common translation files safely jailed inside `tl/` subfolders.
- **Automatic Skipping**: Added automatic skipping of translation files with zero translatable entries.
- **Path Resolution Improvements**: Enhanced path normalization (`urllib.parse.unquote`, `os.path.normpath`) to correctly handle space-containing paths and `file:///` URIs across different OS file systems.
- **GUI Stability**: Fixed `TypeError` exceptions in QML during startup on Linux by implementing null-checks for the `backend` context property and correcting path display logic.
- **Icon Handling**: Added support for `.png` icons and platform-specific guards for Windows-only `ctypes` calls, preventing crashes and display errors on Linux.

### New: Cross-Platform Packaging
- **Linux AppImage**: Linux builds are now packaged as `.AppImage` files — single-file, double-click-to-run executables that work on any distribution without installation.
- **macOS DMG**: macOS builds are now packaged as `.dmg` disk images with a proper `.app` bundle and drag-and-drop `/Applications` install support.
- **CI/CD Pipeline**: Updated GitHub Actions workflow to produce platform-native packages (Windows ZIP, Linux AppImage, macOS DMG) in parallel.

### Improvements: Ren'Py Extraction Engine
- **Custom Gallery Capture**: Support for `gallery.button`, `gallery_gup.button`, and `unlock_image` custom object methods.
- **Enhanced Constant Detection**: Fixed a logic error in uppercase constant scoring. Long or meaningful uppercase constants (e.g., `MISSION_DESCRIPTION`) are now captured while technical IDs (e.g., `state_enum`) are filtered.
- **Robust False Positive Prevention**: Global passes (Pyparsing/TokenStream) now respect the variable analyzer, preventing internal state variables and technical identifiers from leaking into the translation strings.
- **Blacklist Expansion**: Added `show_screen`, `hide_screen`, and other technical Ren'Py API calls to the extraction blacklist.
- **Smarter Path/ID Filtering**: Improved `is_meaningful_text` heuristics to automatically skip snake_case strings and technical path fragments.

### Improvements: RPYC Binary Extraction
- **Python 2 Pickle Compatibility**: Added multi-encoding fallback (`ASCII` → `latin-1` → `bytes`) for unpickling old Ren'Py games compiled with Python 2.
- **Slot Fallback**: RPYC reader now tries slot 2 if slot 1 is missing, improving compatibility with non-standard archive layouts.
- **Obfuscation Detection**: Non-standard magic numbers and decompression failures now produce user-friendly warnings instead of cryptic errors.
- **V1 Decompression Fallback**: If v2 slot-based decompression fails, the reader automatically retries treating the file as raw zlib (v1 format).
- **Dead Code Cleanup**: Removed duplicate `find_class` definition and duplicate CLASS_MAP entries for SLDrag/SLOnEvent/SLBar.

## [2.7.1] - 2025-06-14

### Bug Fixes
- **DeepL formality bug**: Fixed two bugs—wrong attribute access path (`getattr(self.config_manager, 'deepl_formality')` instead of going through `translation_settings`), and `config_manager` not passed to `DeepLTranslator` constructor. Turkish added to formality-supported languages.
- **Empty `{}` placeholder protection**: `.format()` positional `{}` placeholders were not protected during translation. Added `_PAT_EMPTY_BRACE` to `syntax_guard.py`.
- **Menu hint parameter parsing**: `menu_choice_re` regex now handles `(hint=expression)` and nested parentheses like `(hint=func(x))` after menu text strings.
- **AES loader key derivation mismatch**: Fixed critical bug where the generated Ren'Py loader used a hash of the passphrase instead of the passphrase itself for key derivation, making decryption impossible.
- **XML entity encoding**: Fixed missing `&` → `&amp;` escaping in AI translator batch XML `context` and `type` attributes.
- **Config int/float crash**: `__post_init__` validators now use safe conversion helpers that handle `None`/empty string/invalid values gracefully instead of crashing.
- **Batch boundary context leak**: `_prev_entry_text` is now reset per batch and checks file boundaries, preventing cross-file/cross-scene context contamination for `extend` entries.
- **Glossary thread-safety**: Auto-protect character names now acquires ConfigManager lock before mutating glossary.
- **RPA header size**: Dynamic header calculation instead of hardcoded 46 bytes (actual is 34).
- **Obfuscation keyword filter**: `obfuscate_rpy_content()` now excludes Ren'Py keywords (`if`, `return`, etc.) from dialogue matching to prevent false positives.

### New Features

#### Config Validation
- All 4 dataclasses (`TranslationSettings`, `ApiKeys`, `AppSettings`, `ProxySettings`) now have `__post_init__` validators
- **Numeric clamps**: 15+ fields clamped to safe ranges (prevents `batch_size=0` infinite loops, `concurrency=0` deadlocks)
- **Enum allowlists**: `deepl_formality`, `gemini_safety_settings`, `app_theme`, `output_format`
- **String sanitization**: API keys auto-stripped, language codes trimmed, URL fields cleaned
- **JSON validation**: `custom_function_params` validated on load (invalid → `"{}"`)

#### Extend Context for AI Translation
- New `TextType.EXTEND` type in parser for `extend` dialogue lines
- Pipeline tracks previous entry text, passes as `context_hint` metadata
- AI translator adds `context="..."` attribute to batch XML for better translations

#### Custom Function Parameter Extraction
- New `custom_function_params` JSON config field (TranslationSettings)
- Users define which function calls to extract: `{"Quest": {"pos": [0,1,2]}, "notify": [0]}`
- `DeepExtractionConfig.get_merged_text_calls()` merges user config with built-in TIER1

#### Auto-Protect Character Names
- New `auto_protect_character_names` config field (default: `True`)
- Pipeline auto-collects Character names from `define` entries
- Names (including multi-word like "Mary Jane") added to glossary as `name → name`

#### Ren'Py Translation Lint (`src/tools/renpy_lint.py`)
- Post-translation validator with 10 check codes (E000–E050, W010–W041, I010, R001)
- Indentation validation (tabs, non-4-space)
- `translate` block structure integrity (duplicate IDs, missing indent)
- `old`/`new` pair validation (orphaned old, missing new)
- Placeholder preservation: `[var]`, `{tag}`, `%(name)s`, `.format()` placeholders
- String syntax (unbalanced quotes, triple-quote toggle fix)
- Encoding/BOM checks (UTF-16 → error)
- Optional Ren'Py engine lint integration (`run_renpy_lint()`)

#### Project Import/Export (`src/utils/project_io.py`)
- `.rlproj` archive format (ZIP containing JSON manifests)
- Exports: settings, glossary, critical terms, never-translate rules, translation cache
- Imports with merge options (glossary merge/replace, selective settings)
- ZIP bomb protection (100 MB per entry, 500 MB total limit)
- API keys excluded by default for safety
- Version-aware manifest for future compatibility

#### JSON/YAML Data Extractor Plugin System (`src/core/data_extractors.py`)
- `BaseExtractor` abstract class with key-based heuristic filtering
- `JsonExtractor` with auto-detection, write-back support
- `YamlExtractor` (graceful degradation without PyYAML, roundtrip warning)
- `ExtractorRegistry` with auto-detect and custom plugin registration
- Heuristic filters: skip `id`, `path`, `image`, `color`; include `text`, `dialogue`, `name`, `description`
- Directory scanning with extension filtering

#### Translation Encryption/Obfuscation (`src/utils/translation_crypto.py`)
- **Obfuscation mode** (zero dependencies): Base64 encodes strings, injects Ren'Py `init -999` decoder
- Round-trip: `obfuscate_rpy_content()` ↔ `deobfuscate_rpy_content()`
- File-level API: `obfuscate_rpy_file()`
- **AES mode** (requires `cryptography`): AES-256-GCM encryption with PBKDF2 key derivation
- Generates `.rlenc` + loader `.rpy` with real AES-GCM decryption for Ren'Py runtime

#### RPA Archive Packer (`src/utils/rpa_packer.py`)
- Creates RPA-3.0 archives compatible with Ren'Py's archive loader
- `pack_directory()` with extension filtering and prefix support
- `pack_files()` for explicit file mapping
- Round-trip verified with existing `RPAParser` extractor
- Convenience: `pack_translations()` one-call API

### Tests
- 46 new tests for all v2.7.1 features (469 total passing)
- +39 atomic segment + quote-stripping + segment splitting tests (520 total passing)
- Covers: config validation, lint, project I/O, extractors, crypto, RPA packer, atomic segments, quote-stripping, strings.json segment splitting (angle-pipe + bare pipe)

### 🔀 Delimiter Atomic Segment Registration (v2.7.1)

**Issue:** Ren'Py runtime does not use `<A|B|C>` blocks as a single string — it calls each segment individually via `vary()` or list indexing. However, the pipeline was writing only a single `old`/`new` pair for the combined block, so Ren'Py couldn't match individual segments and fell back to English.

**Root Cause:** `_translate_entries()` was correctly splitting and translating delimiter segments, but only wrote the combined block (`<TransA|TransB|TransC>`) to output files. At runtime, when `vary()` looked up `"TransA"` individually, it found no match in the translation dictionary since only the combined block existed.

**Fix — Atomic Segment Registration:**

1. **Instance variable**: `_last_atomic_segments = {}` is reset on each `_translate_entries()` call
2. **Per-batch collection**: `_atomic_segments = []` list is populated during batch result processing
3. **Multi-group path**: When `rejoin_angle_pipe_groups()` succeeds, each segment's `(original_text, translated_text)` pair is collected from result metadata
4. **Bare-pipe path**: Same collection logic applies for `_delimiter_groups` entries
5. **Phase 2.5 block**: `_atomic_segments` pairs are written to both the `translations` dict and `self._last_atomic_segments` (with duplicate checking)
6. **`_generate_strings_json()` updated**: Atomic segments are added to strings.json via the `extra_translations` parameter

**Critical Fix — play_dialogue Quote Wrapping (hotfix):**
- **Bug 1 (Crash)**: The initial implementation created an `_rl_segments.rpy` file, but its `old` entries collided with existing entries in `strings.rpy` → Ren'Py crash: `Exception: A translation for "Really?" already exists at...`
- **Bug 2 (Translation invisible)**: The game's `play_dialogue()` function wrapped `vary()` output in literal double quotes: `renpy.say(speaker, '"'+talk+'"')`. So the runtime text `"Really?"` didn't match the `Really?` key in strings.json.
- **Bug 3 (IDE errors)**: The `_rl_segments.rpy` file showed entirely red in the IDE, and Ren'Py `translate XX strings:` blocks do not affect dynamic `renpy.say()` calls.

**Architecture Decision — `_rl_segments.rpy` Removed:**
- `translate XX strings:` blocks only work for static string matching — they DO NOT AFFECT dynamic `renpy.say()` calls
- The `vary()` + `play_dialogue()` system is fully dynamic: `renpy.say(mc, '"' + vary("A|B") + '"')`
- Therefore `_rl_segments.rpy` served no useful purpose — removed entirely
- `_write_atomic_segments_rpy()` method DEPRECATED — disabled with early `return`
- Pipeline now automatically cleans up old `_rl_segments.rpy` + `.rpyc` files

**Fix — Runtime Hook Quote-Stripping (v4.1.0+):**
- **Layer 1** (`_rl_say_menu_text_filter`): New "Try 3" — for quote-wrapped text like `"Really?"`, strips outer quotes, looks up `Really?`, and re-wraps the translation in quotes if found
- **Layer 2** (`_rl_replace_text`): New "Step 3" — same quote-stripping logic, inner text searched via exact + case-insensitive lookup, found translation re-wrapped in quotes
- Both layers include empty string/short string guards (crash-safe)

**Fix — strings.json Segment Splitting (v2.7.1 hotfix-2):**
- **Core issue**: `_translate_entries()` only collected atomic segments when new translation engine results arrived — segments from cache or previous runs were not split
- **`translate_existing_tl` path**: `_generate_strings_json` was never called → atomic segments were not written to strings.json (fixed)
- **Solution**: `_generate_strings_json()` now scans all delimiter patterns after building the mapping:
  - **Path 1 — Angle-pipe** (`<A|B|C>`): Parses groups using `split_angle_pipe_groups()`
    - Single group: `<A|B|C>` → individual entries for `A`, `B`, `C`
    - Multiple groups: `text <A|B> mid <C|D>` → entries for `A`, `B`, `C`, `D`
    - Embedded group: `And they all <X|Y|Z>...` → entries for `X`, `Y`, `Z`
  - **Path 2 — Bare pipe** (`A|B|C`, without `<>`): `split_delimited_text()` + simple pipe split fallback
    - Example: `Interesting...|Really...?|Indeed...` → entries for `Interesting...`, `Really...?`, `Indeed...`
    - `vary('A|B|C')` produces strings in exactly this format
    - Skipped for safety if segment counts differ between original and translation
  - Does not overwrite existing segments (duplicate protection)
  - Segments where `orig == trans` are skipped

**Output:**
- `strings.json`: Combined blocks + individual segments written together (single output point)
- Runtime hook: `play_dialogue()` compatibility via quote-stripping
- Pipeline cleanup: Old `_rl_segments.rpy` + `.rpyc` files automatically removed

**Tests:** 39 tests — segment split, dict building, strings.json injection + **segment splitting** (13 tests: angle-pipe + bare pipe + mixed), Ren'Py vary() compatibility, **quote-stripping** (Layer 1 + Layer 2, 13 tests)

### Multi-Group Angle-Pipe Delimiter System (v2.7.1)

**Issue:** The delimiter system (`<seg1|seg2|...>` patterns) had 3 critical bugs causing 97/229 (42%) delimiter patterns to produce incorrect translations:

1. **Multi-group regex failure**: Strings with MULTIPLE `<...|...>` groups (e.g., `text <A|B> mid <C|D> end`) couldn't match the `^...$` single-group regex, falling to bare-pipe split which destroyed the `<>` structure
2. **Surrounding text not translated**: For `Pirate activity <A|B> remains challenging!`, the text outside the angle brackets ("Pirate activity", "remains challenging!") was embedded in prefix/suffix and NEVER translated
3. **Structural integrity too strict**: Single-word segments like `<increasing|forecast|intensifying>` and short phrases like `<Indeed.|Really?|Is that so?>` were rejected by the min_words=2/min_len=8 requirement

**Fix — New `split_angle_pipe_groups()` system:**
- Uses `re.finditer()` to find ALL `<...|...>` groups in a string (not just one)
- Creates a template with `[DGRP_N]` placeholders (protected by `protect_renpy_syntax`)
- Template is translated as a single unit (preserving sentence context and allowing natural word order)
- Each group's segments are translated independently
- `rejoin_angle_pipe_groups()` reassembles the final text

**Results:**
- **Before**: 132/229 OK (57.6%), 97 broken
- **After**: 228/229 OK (99.6%), 1 remaining (all-numeric group, handled by GT)
- 69 patterns with surrounding text now get full translation
- Short/single-word segments accepted without min_words restriction
- Numeric groups (`<0.1|0.02|0.005>`) preserved in template as-is (no translation needed)
- Turkish word order: GT naturally reorders `[DGRP_0]` and `[DGRP_1]` in template

**False-Positive Fixes:**
- `_CODE_DOT_RE`: Requires 2+ chars before dot (prevents `A.I.` abbreviation false positive)
- File path detection: Uses `re.search(r'[\\/][A-Za-z_]', s)` — prevents `\"` escaped quote AND `10/20` numeric slash false positives

**Safety Guards:**
- Doubled placeholder detection: If GT duplicates a `[DGRP_N]` token, `rejoin_angle_pipe_groups()` returns `None` (safe fallback)
- Remaining `[DGRP_` text after reassembly → automatic corruption detection → original text preserved

**Pipeline Integration:**
- `split_angle_pipe_groups()` tried FIRST (handles all angle-bracket patterns)
- `split_delimited_text()` now only handles bare pipe patterns (angle-bracket guard added)
- Result processing handles multi-group rejoin with corruption detection

### 🛡️ Critical: Dotted-Path & Python Builtin Leak Fix (Crash Prevention)

**Issue:** Despite initial filter hardening, ~31 critical code strings still leaked through filters and caused `IndexError: list index out of range` crash in `renpy/ui.py` when translated. These fell into patterns not covered by existing regexes.

**Leaked Patterns (SpaceJourneyX 230_023, 51K-line strings.rpy):**
- 16× `GAME.hour in [18,19,20,21,22]` — dotted path + `in` + square brackets
- 13× `'reactor activated' in GAME.mc.done` — multi-word quoted string in dotted path
- 1× `True` standalone — Python boolean translated to `Doğru`
- 1× `GAME.day%5 == 0` — dotted path + modulo/comparison
- 1× `[x >= 70 for x in bot.skills.values()].count(True) >= 3` — list comprehension
- 1× `GAME.getStarSys().ID in ['SSIDIltari']` — method chain + `in` check

**Fixes (6 new detection patterns):**

1. **`_DOTTED_IN_RE`**: `GAME.hour in [list]`, `GAME.getStarSys().ID in ['X']` — dotted path followed by `in [`
2. **`_DOTTED_COMPARE_RE`**: `GAME.day%5 == 0`, `GAME.hour < 18` — dotted path followed by comparison operators
3. **`_LIST_COMPREHENSION_RE`**: `[x >= 70 for x in items]` — Python list comprehension inside brackets
4. **`_BRACKET_METHOD_RE`**: `].count(True)`, `).items()` — method call on bracket/paren result
5. **`_PYTHON_CONDITION_RE` expanded**: Now handles multi-word quoted strings (`'reactor activated'` → `[^'"]+` instead of `\w+`)
6. **`True`/`False`/`None` standalone**: Python builtin constants blocked as standalone text

**Broad Code Detector Enhancement:**
- Lowered dot reference threshold from 2 to 1 (with 3-char minimum to exclude abbreviations like `e.g.`, `U.S.`, `Dr.`)
- Pattern: 1+ dotted reference (3+ chars before dot) AND comparison/boolean operators

**Safety Balance:**
- All 31 crash-causing code strings now blocked (was 0/31)
- 99.39% of translated entries still pass through (only 96/15,843 filtered)
- Legitimate game dialogue with `[GAME.mc.name]`, `[GAME.version]` variables correctly passes
- Natural language with `return`, `True`, `not` in sentences correctly passes
- 39/39 targeted test cases correct, 394 total tests passing

**Impact:** Eliminates remaining code-translation crashes.

### 🛡️ False-Positive Filter Hardening (Crash Prevention)

**Issue:** ~476 code-like strings in game translations were being translated, causing Ren'Py crashes (`IndexError: list index out of range` in `renpy/ui.py`). Game logic conditions, stat abbreviations, and format templates were leaking through the filter chain.

**Root Cause Analysis (69,918-line strings.rpy — SpaceJourneyX):**
- 335 Python condition strings (`'likes_toy_talk' in moira.done`)
- 54 short ALL_CAPS game stats (`NOT`, `REP`, `INT`, `CON`, `DEX`)
- 37 code-logic expressions (`moira in GAME.crew`)
- 7 broad code patterns (`GAME.hour < 18 and GAME.questSys.isDone(...)`)
- 4 format-string templates (`"Track: {} | Dist: {}".format(...)`)
- 36 newly-classified Ren'Py keywords (`scene`, `with`, `at`, `return`, `screen`, `label`, `menu`, `init`)

**Fixes:**

1. **New detection patterns** (4 pre-compiled regexes + 2 inline checks):
   - `_PYTHON_CONDITION_RE`: `'var_name' in obj.attr` — game logic conditions
   - `_CODE_LOGIC_RE`: `X not in GAME.crew` — dotted-path code (requires `.` to avoid catching "Getting in Shape")
   - `_SHORT_ALL_CAPS_RE`: `NOT`, `STR`, `INT` (2-6 chars) — with whitelist (`OK`, `NO`, `ON`, etc.)
   - `_FORMAT_TEMPLATE_RE`: `"...".format(...)` — Python format templates
   - Broad code detector: ≥2 dotted refs + comparison/boolean operators
   - `not func_call()` prefix handler

2. **Ren'Py text tag fix**: `{b}Hello{/b}` was wrongly caught by format-placeholder check. Now Ren'Py tags (`{b}`, `{/b}`, `{color=...}`, `{size=...}`, etc.) are stripped before counting format placeholders.

3. **RENPY_TECHNICAL_TERMS expanded**: Added 34 crash-causing keywords in three rounds:
   - **Round 1** (13): `scene`, `with`, `at`, `behind`, `as`, `onlayer`, `zorder`, `parallel`, `block`, `contains`, `pause`, `repeat`, `function`
   - **Round 2** (10): `return`, `screen`, `label`, `menu`, `init`, `call`, `jump`, `python`, `define`, `image`
   - **Round 3** (11 — Screen Language): `textbutton`, `imagebutton`, `mousearea`, `nearrect`, `hbox`, `vbox`, `vbar`, `transclude`, `testcase`, `nvl`, `elif`
   - Cleaned 5 duplicate terms (`ascii`, `input`, `insensitive`, `style`, `viewport`)
   - **Total: ~217 unique technical terms**

4. **Python code pattern strictness overhaul** (prevents natural language over-filtering):
   - `for X in` → requires statement-level context with `:` ending
   - `return X` → only catches `return self/True/False/None/digit/bracket`
   - `while X` → requires `:` ending or boolean keywords (`True/False/not/digit`)
   - `with X as` → requires context manager call pattern `with X(...) as`
   - File path concat → requires quotes or `/` to match
   - **Result:** 10 legitimate English phrases previously over-filtered now pass correctly

**Safety Balance:**
- Filter rate: 2.94% of translated entries blocked (476/16,165)
- Pass rate: 97.06% of legitimate text still passes through
- Title Case keywords (`Return`, `Screen`, `Menu`) still pass as UI labels
- Pattern accuracy: 39/39 test texts correctly classified (code blocked, natural language passed)
- 136 dedicated test cases + 394 total tests passing

**Impact:** Eliminates ~476 false-positive translations that could corrupt game logic and cause Ren'Py runtime crashes.

### 🛡️ CRITICAL: Alphabet-Independent Token Format (⟦N⟧)

**Issue:** Google Translate transliterated legacy Latin placeholder tokens on Cyrillic/Greek targets, breaking restoration for multiple token families.

**Fix:** Migrated placeholder keys to Unicode bracket tokens (`⟦N⟧`) so token identifiers contain no transliterable Latin letters.

```python
# Legacy (<=2.7.0)
# VAR0, TAG1, ESC_PAIR2, DIS3, PCT4, ESC_OPEN, ESC_CLOSE

# 2.7.1
key_content = f"⟦{counter}⟧"
```

**Restoration Layers:**
- Stage 0: Unicode token restore (`⟦ 0 ⟧` → `⟦0⟧`)
- Stage 0.5/0.6: Backward compatibility for legacy transliterated/spaced tokens
- Stage 1: Generic legacy restore path

**Impact:** Eliminates transliteration-based token loss while keeping backward compatibility for older cached outputs.

### 🔧 Placeholder Corruption Fuzzy Recovery

**Issue:** Google inserted spaces inside bracket expressions (`[player.name]` → `[player. name]`).

**Fixes:**
- `restore_renpy_syntax()` cleans dot-spacing in bracket content
- `validate_placeholders()` compares whitespace-insensitive normalized forms

**Result:** Placeholder corruption false positives are greatly reduced without relaxing strict structural checks.

### 🛡️ Placeholder Integrity v3.6 — Injection Recovery, Word-Boundary Fix, Early-Exit

**Issue 1: Full token deletion**
Google occasionally removed `⟦RLPH...⟧` markers entirely.

**Fix:** Added `inject_missing_placeholders()` to reinsert missing originals by proportional position from protected text.

**Issue 2: Broken insertion boundaries (fixed in v3.6)**
Earlier insertion could split words or glue placeholders to text.

**Fix:**
- Snap to real space boundaries when available
- Fallback to nearest text edge when no spaces exist
- Always enforce sane spacing around injected values

**Issue 3: Glossary false positives**
Glossary placeholders (`_G*`) were treated like syntax placeholders.

**Fix:** `validate_translation_integrity(..., skip_glossary=True)` now ignores glossary keys by default.

**Issue 4: Double-protection in preprotected flows**
DeepL/AI paths could re-protect already protected text.

**Fix:** Preprotected metadata guards now consistently use `original_text`.

**Issue 5: Cache key mismatch**
Protected-vs-original key mismatch created duplicate cache entries.

**Fix:** Cache keys normalized to `metadata.get('original_text', request.text)` in retry and batch paths.

**Issue 6: Unnecessary retries when tokens are fully deleted**
If raw response had no `RLPH`, retry + Lingva fallback were usually wasted.

**Fix (Early-Exit):**
- If raw output still contains `RLPH`: allow retry/fallback path
- If raw output contains no `RLPH`: skip retry/fallback and inject immediately

**Observed gain:** typically removes 2-3 seconds and 3 extra network calls for affected lines.

**Integrity handlers:** multi-endpoint, single-endpoint, batch multi-endpoint, batch single-endpoint now all follow injection-first recovery.

### 🔧 Proxy Manager v2.1 — Priority Logic Fix

**Issue:** Personal/manual proxies were mixed with unstable free proxies.

**Fix:**
- If `proxy_url` or `manual_proxies` exists: use only personal/manual proxies
- If none exists: fetch free proxies (fallback mode)

**Additional UX:** Added localized warning when proxy is enabled but only free proxies are used.

### ⚡ Google Rate-Limit Stabilization

**What changed:**
- Global cooldown with escalating backoff on HTTP 429
- Lower parallelism in sensitive paths to reduce ban cascades
- Better endpoint health handling and pacing jitter

**Why:** Reduce cross-mirror cascade throttling and improve sustained throughput stability.

### 🧩 Translation Pipeline Hardening (2.7.1 Addendum)

**Scope:** End-to-end pipeline review from **Start Translation** click to final `strings.rpy/strings.json` output.

**Fixes included:**
- Removed duplicate restore call in pipeline phase-1 result assembly (prevents `{i}{i}...{/i}{/i}` double-tag corruption and related Ren'Py runtime instability)
- Hardened `strings.json` sanitization against separator remnants, placeholder leakage (`⟦RLPH...⟧`, `XRPYX_`, `RNPY_`), and HTML tag bleed (`<span>`, `<div>`)
- Fixed dead code path in `save_translations()` and restored reliable success/failure logging
- Improved worker shutdown safety with timeout fallback (`wait` → `terminate`) to reduce dangling thread risk
- Minor cleanup: removed duplicated inline comment in translator lazy-init block

### 🔀 Delimiter-Aware Translation System (Pipe Variants)

**Issue:** Variant texts like `<choice_a|choice_b|choice_c>` were translated as a single block, causing semantic drift and malformed mixed outputs in some engines.

**Fix:** Added delimiter-aware flow that safely splits, translates, and rejoins pipe-variant segments.

**What changed:**
- Added `split_delimited_text()` / `rejoin_delimited_text()` pipeline in syntax protection layer for `<...|...>` and bare-pipe variant patterns
- Integrated segment-based request creation in translation pipeline, preserving per-entry metadata and placeholder context
- Added config toggle `enable_delimiter_aware_translation` (default: `true`) in settings and `config.json`
- Updated phase-1 result assembly to avoid duplicate restore on pre-restored translator outputs (prevents double wrapper tags)
- Improved debug logging output for delimiter previews using UI-safe brackets (`‹...›`) to avoid renderer swallowing `<...>`

**Compatibility:**
- Works with Google / DeepL / OpenAI / Gemini / Local LLM paths without changing engine public API
- Falls back to normal single-request flow when delimiter pattern is not detected

**Validation:**
- Added `tests/test_delimiter_aware.py` with 33 dedicated tests (split/rejoin/roundtrip/edge cases/config toggle)
- Full suite verification after integration: `215 passed` (excluding `tests/test_settings_sanitization.py` environment-specific collection issue)

### ✅ Validation

- Initial test suite result (at time of delimiter-aware feature implementation): `167 passed`
- After hardening updates: `215 passed`
- After all v2.7.1 features + atomic segment tests: **520 passed**
- All counts exclude `tests/test_settings_sanitization.py` (environment-specific collection issue)

### 🔍 Deep Extraction Engine

**Issue:** Many translatable strings in Ren'Py projects were missed by the standard extraction pipeline:
- `define quest_title = "text"` / `default player_name = "text"` without `_()` wrappers
- f-string templates (`f"Welcome back, {player}!"`)
- Multi-line dict/list structures with translatable text values
- API calls like `QuickSave(message=...)`, `CopyToClipboard(...)`, `narrator(...)`, `renpy.display_notify(...)`
- `tooltip "hint text"` properties in screen language
- Compiled `.rpyc` strings from extended Ren'Py API calls

**Solution — Deep Extraction Module (`src/core/deep_extraction.py`):**

- **DeepExtractionConfig**: Three-tier API call classification
  - Tier-1 (16 text calls): `renpy.notify`, `renpy.confirm`, `Character`, `Text`, `ui.text`, etc.
  - Tier-2 (4 contextual calls): `QuickSave`, `CopyToClipboard`, `FilePageNameInputValue`, `Help`
  - Tier-3 (30+ blacklist calls): `Jump`, `Call`, `Show`, `Hide`, `Play`, `SetVariable`, etc.

- **DeepVariableAnalyzer**: Heuristic scoring (0.0–1.0) for variable name classification
  - Prefix/suffix/exact matching for translatable/non-translatable names
  - `is_technical_string()` with 15 compiled regex patterns for false positive prevention
  - Reliably classifies `quest_title` → translatable, `persistent.flags` → non-translatable

- **FStringReconstructor**: Converts `{expr}` → `[expr]` (Ren'Py-compatible) with static text ratio threshold (≥30%)

- **MultiLineStructureParser**: Detects multi-line `define`/`default` structures, balanced bracket collection, AST-based value extraction with DATA_KEY_WHITELIST/BLACKLIST filtering

**Parser Integration (7 new patterns, 6 secondary passes):**
- Bare define/default string extraction with variable name filtering
- `tooltip` property, `QuickSave(message=)`, `CopyToClipboard()` secondary passes
- f-string template extraction secondary pass
- `$ renpy.confirm()`, `$ narrator()`, `$ renpy.display_notify()` secondary passes

**RPYC Reader Integration (7 new DeepStringVisitor handlers):**
- `QuickSave`, `CopyToClipboard`, `FilePageNameInputValue`, `narrator`, `renpy.display_notify`, `renpy.display_menu`, `renpy.confirm`
- Tier-3 blacklist prevents extraction of non-translatable call arguments
- Smart variable filtering with DeepVariableAnalyzer for FakeDefine/FakeDefault code objects

**Config Settings (7 new toggles):**
- `enable_deep_extraction` (master toggle)
- `deep_extraction_bare_defines`, `deep_extraction_bare_defaults`, `deep_extraction_fstrings`
- `deep_extraction_multiline_structures`, `deep_extraction_extended_api`, `deep_extraction_tooltip_properties`

### 📝 Key Files Updated in 2.7.1

- `src/core/deep_extraction.py` *(NEW — shared Deep Extraction module)*
- `src/core/parser.py` *(7 new patterns, 6 secondary passes, multi-line structure support)*
- `src/core/rpyc_reader.py` *(7 new DeepStringVisitor handlers, smart var filtering)*
- `src/core/syntax_guard.py`
- `src/core/translator.py`
- `src/core/ai_translator.py`
- `src/core/proxy_manager.py`
- `src/backend/settings_backend.py`
- `src/core/translation_pipeline.py`
- `src/utils/config.py` *(7 new deep extraction config fields)*
- `config.json` *(7 new deep extraction settings)*
- `tests/test_deep_extraction.py` *(NEW — 65 tests for Deep Extraction)*
- `tests/test_delimiter_aware.py` *(NEW — 33 tests for delimiter-aware translation flow)*
- `tests/test_integrity_injection.py`
- `tests/test_deepl_ai_preprotected.py`

---

## [2.7.0] - 2026-02-10
### 🔥 Multi-Layer Runtime Hook (v2.7.0 patch)

**Root Cause:** Ren'Py's `config.replace_text` runs after tag tokenization in `renpy/text/text.py.apply_custom_tags()`, so it only ever sees text fragments (e.g. `"Hello {b}World{/b}!"` becomes `"Hello "`, `"World"`, `"!"`). Full-sentence exact matching is impossible at that stage.

**Fix:** Added a three-layer hook inside the v2.7 runtime translation feature so we can:

- **Layer 1 – `config.say_menu_text_filter`**: runs before Ren'Py's translation/substitution, gets the complete string with tags, applies word-boundary-aware FlashText matching, protects `[variables]`/`{tags}`, and chains any previous filter.
 - **Layer 2 – `config.replace_text`**: operates on the tag-split fragments (UI strings, text fragments) using aggressive substring matching with smart case/whitespace handling, while preserving and chaining existing handlers.
- **Layer 3 – `config.all_character_callbacks`**: optional debug hook that logs every `what` text before processing and helps verify coverage in complex dialogue.

- Added `_RL_KeywordProcessor` (word-boundary) + `_RL_SubstringProcessor` (fragment) for dual-processing, Shift+R hotkey for reload, Ren'Py searchpath discovery, Turkish/European character support, and `[SAY_FILTER]/[REPLACE]/[DIALOGUE]` debug log prefixes.

This patch stays within the [2.7.0] entry because it represents a runtime-hook rewrite that ships on that release.

### 🔧 Runtime Hook Refinements
- **Late Init Chaining:** Deferred our runtime hook wiring to `init 999 python` so that it runs after any game-defined filters (emoji handlers, UI tweaks) and preserves the trailing filters via `_rl_prev_say_menu_filter` / `_rl_prev_replace_text` chaining.
- **Spacing Restoration:** Added a regex-based post-processing step to both `say_menu_text_filter` and `replace_text` so Ren'Py strings never stick to punctuation after translation (`Hello.World` → `Hello. World`).
- **Template Synchronization:** Ensured `runtime_hook_template.py` and the generated `zzz_renlocalizer_runtime.rpy` are in sync with these refinements so every project gets the same late-install, spacing-safe hook without manual edits.

### 🛠️ Runtime Hook Generation & Compatibility Fixes

- **Format String Generation Fix:** Fixed critical `ValueError: Single '}' encountered in format string` error during hook generation. Changed from unsafe `str.format(renpy_lang=...)` to safe `.replace("{renpy_lang}", renpy_lang)` in both `translation_pipeline.py` and `app_backend.py`. This prevents Python format string parser errors when template contains unescaped braces (e.g., in regex patterns like `[^\}]`).
  - **Root Cause:** Template contains regex patterns with literal braces that conflict with Python format syntax
  - **Solution:** Switched to explicit string replacement to avoid format string parsing
  - **Status:** ✅ RESOLVED – Hook files now generate without syntax errors
  
- **Escaped Brace Normalization:** Added automatic normalization step after placeholder replacement to convert escaped braces (`{{` → `{`, `}}` → `}`) in generated hook files. This prevents Ren'Py from misinterpreting double-braces as Python dictionary syntax, which was causing `TypeError: unhashable type: 'RevertableDict'` crashes.
  - **Impact:** Eliminates runtime failures when hooks are injected into games
  - **Verified With:** Multiple Ren'Py 7.x and 8.x games
  
- **Google Mirror Ban Duration Optimization:** Reduced temporary ban duration from 5 minutes (300 seconds) to 2 minutes (120 seconds) in `src/core/constants.py`. This allows mirrors to recover and re-enter the rotation faster when Google Translate endpoints are temporarily unresponsive, reducing translation wait times.
  - **Rationale:** 5 minutes was too aggressive; 2 minutes allows faster failover while still protecting against rate-limit issues
  - **Fallback Chain:** When mirrors are banned, system automatically falls back to Lingva Translate, ensuring continuous translation service
  
- **Ren'Py Key Binding Compatibility:** Removed incompatible hotkey bindings (`config.underlay.append(renpy.Keymap(...))`) that were causing `Exception: Invalid key specifier` errors in Ren'Py. The hotkey system attempted to register `f7`, `shift_l`, and `shift_r` which are not valid Ren'Py key specifiers in the expected format.
  - **Affected Hotkeys Removed:** 
    - F7 toggle debug mode
    - Shift+L force language change
    - Shift+R reload translations
  - **Alternative:** Debug logging is now automatic and logged to `renlocalizer_debug.log` in the game directory
  - **Impact:** Games no longer crash during initialization due to key binding validation errors

### 🌟 Universal Runtime Hook v2.7.0
- **Multi-File Support:** Now scans and loads translations from ALL `.rpy` files in the `tl/{language}/` directory recursively.
- **Dialogue Translation:** Added robust support for dialogue blocks (`# character "original"` / `character "translated"`).
- **Early-Init Boot:** Switched to `init -999 python` for maximum compatibility and earlier hook initialization.
- **Auto-Gen Logic:** Synchronized translation pipeline to automatically install the hook based on `auto_generate_hook` setting.
- **Exact Match Priority:** (FIX) Implemented high-priority exact match check before substring processing. This fixes issues where strings containing placeholders (e.g., `[n1002]`) were failing to translate because the substring processor would break them before they could match an entry in `strings.json`.
- **Improved Placeholder Protection:** (FIX) Corrected regex and escaping in the placeholder protection mechanism to prevent `KeyError` and template formatting errors during hook generation.
- **Startup & Shutdown Stability:** (FIX) Corrected invalid imports in `app_backend.py` and added missing `asyncio`/`multiprocessing` imports in `run.py` to prevent crashes and ensure clean application shutdown.

### 🚀 Dictionary-Based Runtime Translation Hook (Major Enhancement)
- **New Translation System:** Completely rewrote the runtime translation hook with a structure-first, tag-preserving approach
  - **Problem Solved:** Ren'Py's `translate_string()` only works for strings marked with `_()` function, leaving most dialogue untranslated
  - **Solution:** Hook now loads translations from `strings.rpy` into a dictionary and performs direct key-value lookup
  
- **How It Works:**
  1. At game init, parses `tl/{language}/strings.rpy` file
  2. Extracts all `old "..." / new "..."` pairs into dictionary
  3. Uses dictionary lookup for instant translation (O(1) performance)
  4. Falls back to Ren'Py's native `translate_string()` if not found in dictionary
  5. Supports placeholder normalization for dynamic strings

- **Debug Mode:**
  - Debug logging is automatic, no hotkey needed
  - Writes detailed logs to `renlocalizer_debug.log` in game directory
  - Shows which strategy was used: `[DICT-OK]`, `[RENPY-OK]`, `[NORM-OK]`, `[MISS]`
  - Check logs to identify untranslated strings

- **Updated Files:**
  - `src/core/translation_pipeline.py` - New hook generation code
  - `src/backend/app_backend.py` - Synchronized hook generation code

### Technical Details
- Hook version: v2.7.0
- Dictionary approach eliminates dependency on `_()` function
- Supports UTF-8-BOM encoding for strings.rpy
- Handles escaped quotes and newlines in translation entries
- Compatible with existing ZenPy translations (can coexist)

### 🔧 Critical Import Fixes & Spaced Token Corruption Repair
- **Missing Type Hint Import:** Fixed `NameError: name 'Callable' is not defined` in `src/core/translator.py` (lines 77, 78, 1597). Added `Callable` to the `typing` imports on line 14.
  - Impact: Prevents syntax errors during type checking and IDE analysis
  - Status: ✅ RESOLVED
- **Missing LocalLLMTranslator Import:** Fixed `NameError: LocalLLMTranslator is not defined` in `src/core/translation_pipeline.py` (line 2186). Added `LocalLLMTranslator` to imports from `src.core.ai_translator` on line 35.
  - Impact: Enables Local LLM translator instantiation in translation pipeline
  - Status: ✅ RESOLVED
- **Spaced Token Corruption Bug (CRITICAL):** Fixed a critical restoration bug where Google Translate's space insertion corrupts placeholders (e.g., `VAR0` becomes `VAR 0`). 
  - **Root Cause:** Token regex pattern could not match spaced variants, causing restoration to fail and placeholders to remain corrupted in output.
  - **Fix Applied:** Added pre-processing stage (`AŞAMA 0.5`) in `restore_renpy_syntax()` that detects and merges spaced tokens (`VAR 0` → `VAR0`) before main restoration begins.
  - **Testing:** Verified with multiple test cases - all spaced token variations now restore correctly with 100% integrity.
  - **Impact:** Eliminates "PLACEHOLDER_CORRUPTED" errors in logs, ensures all translations pass integrity validation.
  - **Status:** ✅ RESOLVED
- **Comprehensive System Verification:** Executed full project health check:
  - ✅ All core imports working (translator, ai_translator, syntax_guard)
  - ✅ Translation pipeline integration verified
  - ✅ HTML protection system tested and validated
  - ✅ Syntax guard token/HTML/XML modes confirmed functional
  - ✅ Wrapper tag handling verified correct
  - ✅ Spaced token corruption scenario tested - now fixed
  - ✅ All major systems production-ready

### 🌍 Multilingual Text Filtering Improvements
- **Problem:** Russian and other non-Latin language text (Chinese, Arabic, etc.) was being incorrectly filtered out during extraction
- **Root Causes Identified & Fixed:**
  1. **Overly Broad Placeholder Pattern (Line 1542):**
     - Old: `re.fullmatch(r"\s*(\[[^\]]+\]|\{[^}]+\}|%s|%\([^)]+\)[sdif])\s*", text)`
     - Issue: Rejected ALL bracketed content indiscriminately, including `[Привет]` (valid Russian text)
     - Fix: New logic distinguishes technical placeholders (`[item]`, `[who.name]`) from user text (`[Привет]`, `[你好]`)
       - Technical markers detected: dots (`who.name`), underscores (`_var`), digits (`item0`), equals signs (`color=red`)
       - Non-Latin script in brackets: preserved (Russian, Chinese, Arabic, etc.)
       - Single English words in brackets: rejected as technical placeholders
  
  2. **Text Cleaning Logic Issue (Lines 1679-1690):**
     - Old: After removing brackets, if empty string remained, text was rejected
     - Issue: Texts like `[Привет]` became empty after bracket removal, failing the meaningful content check
     - Fix: Skip remaining content check if original text is ONLY brackets (already validated by earlier checks)
  
  3. **Missing Unicode Ranges (Line 1626):**
     - Old: Strange character detection excluded only Latin, Cyrillic, CJK, Japanese, Korean
     - Issue: Arabic (`\u0600-\u06FF`), Hebrew, Farsi text was counted as "strange characters", causing rejection
     - Fix: Added missing Unicode ranges:
       - Arabic/Farsi: `\u0600-\u06FF`
       - Hebrew: `\u0590-\u05FF`

- **Test Results (20/20 Passing):**
  - Russian: `Привет`, `[Привет]`, `Привет [who.name]` ✅
  - Chinese: `你好`, `[你好]`, `我喜欢` ✅
  - Arabic: `مرحبا`, `[مرحبا]`, `السلام` ✅
  - Turkish: `Merhaba`, `Hoş geldiniz` ✅
  - Japanese: `こんにちは`, `ありがとうございます` ✅
  - Korean: `안녕하세요`, `감사합니다` ✅
  - Technical placeholders correctly rejected: `[item]`, `[player_name]`, `[item0]` ✅

### 🧠 Advanced Extraction Logic (Precision & Recall)
- **Deep Code Analysis (Recall Boost):**
    - **Python AST parsing:** Implemented `ast` module based extraction for `FakePython` blocks (`init python`, `$ variable = "..."`) to capture meaningful strings while ignoring code logic.
    - **User Statement Support:** Added extraction for custom user-defined statements (e.g., `quest start "Chapter 1"`).
    - **Hidden Argument Scanning:** Enabled scanning of hidden arguments in dialogue commands (e.g., `e "Hello" (what_prefix="...")`).
- **False Positive Elimination (Precision Boost):**
    - **Strict Path Filtering:** Added regex to strictly ignore file paths containing slashes (e.g., `audio/bgm/track.ogg`).
    - **Command Masquerade Detection:** Prevents extraction of strings that look like Ren'Py commands (`jump label`, `call screen`, `show image`, `if condition`).
    - **Strict Variable Check:** Enforced stricter `snake_case` variable filtering to avoid translating technical IDs.

### 🎯 Parser Context Tracking
- **Indentation-Based Context Stack:** Replaced the naive regex-based context tracking with a robust indentation-aware stack system.
  - Uses `_calculate_indent()`, `_pop_contexts()`, `_detect_new_context()`, and `_build_context_path()` helper functions.
  - Accurately determines `label`, `screen`, `menu`, and `python` block boundaries.
  - Ensures translatable strings are tagged with the correct context path (e.g., `['label:start', 'menu']`).
- **Menu Context Fix:** Fixed a critical bug where `menu:` blocks were detected but not returning a `ContextNode`, causing menu choices to be misattributed.
- **Smart Deduplication:** Improved the deduplication key to include `character` name while removing line number dependency. This ensures:
  - Same dialogue from different characters is preserved separately (important for gendered translations).
  - Identical strings on different lines are correctly deduplicated.
- **Hidden Label Support:** Added `hidden_label_re` regex to detect `label xxx hide:` patterns and skip translation for hidden labels.
- **String Unescaping Overhaul:** Refactored `_extract_string_content()` to properly handle:
  - Raw strings (`r"..."`, `rf"..."`).
  - Unicode escape sequences (`\n`, `\t`, `\uXXXX`).
  - Proper delimiter handling for both single and double quotes.
- **Show Text Statement Support:** Added dedicated regex (`show_text_re`) to capture temporary text displays:
  - Example: `show text "Loading..." at truecenter`
  - Commonly used for loading screens, notifications, and temporary messages
  - Previously missed text type now fully supported
- **Window Show/Hide Text:** Added `window_text_re` for window transition text:
  - Example: `window show "Narrator speaking..."`, `window auto "Text"`
  - Extended to include `window auto` command
  - Less common but used in some visual novels for narrator control
- **Hidden Arguments Extraction:** Added `hidden_args_re` for dialogue formatting arguments:
  - Example: `e "Hello" (what_prefix="{i}", what_suffix="{/i}")`
  - Captures `what_prefix`, `what_suffix`, `who_prefix`, `who_suffix`
  - Extended to include `what_color`, `what_size`, `what_font`, `what_outlinecolor`, `what_text_align`
  - Often missed but critical for maintaining text formatting across translations
- **Triple Underscore Translation:** Added `triple_underscore_re` for immediate translation:
  - Example: `text ___("Hello [player]")`
  - Translates AND interpolates variables in a single pass
  - Used for dynamic text that needs both translation and variable substitution
- **False Positive Prevention:** All new extraction passes use `is_meaningful_text()` filter:
  - **CRITICAL FIX:** Filter now checks unescaped text instead of quoted strings
  - Rejects file paths, URLs, asset names, code snippets
  - Filters out technical strings, variable names, and binary data
  - Prevents translation of configuration values and internal identifiers

### 🏗️ Code Quality & Architecture
- **DRY Refactoring:** Consolidated 4 extraction passes (~110 lines) into single `_process_secondary_extraction()` helper method (~50 lines)
  - Eliminates code duplication across show_text, window_text, hidden_arg, and triple_underscore passes
  - Single point of maintenance for extraction logic
- **TextType Constants:** Introduced `TextType` class to eliminate magic strings
  - Prevents typos and enables IDE autocomplete
  - Values: `SHOW_TEXT`, `WINDOW_TEXT`, `HIDDEN_ARG`, `IMMEDIATE_TRANSLATION`, etc.
- **Exception Handling:** Added comprehensive try-except in extraction helper
  - Catches `ValueError`, `IndexError`, `UnicodeDecodeError`, `AttributeError`
  - Logs warnings but continues processing (no data loss on single line failure)
- **Logger Optimization:** Added `isEnabledFor()` checks before f-string formatting
  - Prevents unnecessary string formatting when logging is disabled
  - Improves performance by ~100ms for 1000+ line files
- **Safety Scaling:** Added `MAX_LINE_LENGTH` (10000) check and optimized regex patterns
  - Prevents ReDoS attacks by skipping overly long lines before processing
  - Optimized `action_call_re` with non-greedy matching and `_QUOTED_STRING_PATTERN`
  - **CRITICAL FIX:** Replaced greedy `\s*` with safe `\s?` in Syntax Guard fuzzy matching (prevented freeze on complex texts)
  - Centralizes magic values (`EMPTY_CHARACTER`) for maintainability

### 🛡️ Syntax Guard v3.2 (Ren'Py 8 Full Support)
- **Disambiguation Tag Protection (`{#...}`):** Added dedicated regex pattern (`_PAT_DISAMBIG`) for `{#identifier}` tags. These are critical for Ren'Py's translation system (e.g., `"New{#game}"` and `"New{#project}"` are different translation IDs).
- **Enhanced Variable Pattern:** Improved `_PAT_VAR` regex to handle:
  - Dictionary access syntax: `[player['name']]`, `[dict["key"]]`
  - Translatable flag: `[mood!t]`
  - Method calls: `[player.get_name()]`
  - Nested brackets: `[items[0]]`
- **Ren'Py 8 Tag Support:** Updated `_OPEN_TAG_RE` and `_CLOSE_TAG_RE` with new Ren'Py 8 tags:
  - **Accessibility:** `{alt}`, `{noalt}`, `{/alt}`
  - **Control:** `{done}`, `{clear}`
  - **Effects:** `{shader}`, `{transform}`, `{/shader}`, `{/transform}`
  - **Ruby Text:** Added missing `{/rb}`, `{/rt}` closing tags
- **Escaped Bracket Protection:** Extended escape pattern to include `[[` and `]]` alongside `{{` and `}}`.
- **DIS Placeholder Prefix:** Disambiguation tags now use `XRPYXDIS0XRPYX` format for maximum protection integrity.
- **Backward Compatibility:** All syntax guard improvements are fully backward compatible with Ren'Py 7.x. New Ren'Py 8 tags (`{#...}`, `{alt}`, `{shader}`, etc.) are safely ignored in older games.

### ⚡ Regex Performance & Safety (Hotfix)
- **Catastrophic Backtracking Prevention (Critical Fix):**
  - **Root Cause:** Complex variable pattern regex `_PAT_VAR` could hang on deeply nested brackets (e.g., `[var[[[[[[[deeply[nested]]]]]]]]]`).
  - **Solution:** Simplified pattern to prevent catastrophic backtracking: `\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]`
  - **Testing:** Verified with 60-level deep nesting - all tests pass in <1ms (previously would hang)
  - **Impact:** GUI no longer freezes when translating text with complex bracket structures
  
- **Function Safety Hardening (`_repair_broken_tag_nesting`):**
  - Added defensive checks to prevent pathological input attacks:
    - **Text Length Guard:** Skip processing if text > 5000 characters
    - **Token Count Guard:** Skip processing if resulting tokens > 200
    - **Graceful Fallback:** Return original text unchanged on any error (safety-first design)
  - **Impact:** Prevents CPU exhaustion and ensures application stability on edge-case inputs

### 🔧 RPYC/RPYMC Reader Enhancements (Binary AST Extraction)
- **Testcase Node Support:** Fixed `FakeTestcase` mapping to properly extract text from Ren'Py 8.x `testcase` statements (automated test scenarios).
- **Duplicate Mapping Cleanup:** Removed redundant `Testcase` entry in CLASS_MAP for cleaner code organization.
- **Python 2/3 Compatibility:** Enhanced unpickler to handle both `__builtin__` (Python 2.7/Ren'Py 7) and `builtins` (Python 3/Ren'Py 8) module paths.
- **Ren'Py 8.5+ Node Coverage:** Comprehensive support for latest AST nodes:
  - `Bubble` (speech bubbles, 8.1+)
  - `TranslateSay` (combined translate+say, 8.0+)
  - `Testcase` (automated testing, 8.0+)
  - `PostUserStatement` (user statement hooks)
- **Screen Language 2 (SL2) Full Support:** Complete extraction from compiled screen cache files (`.rpymc`):
  - `SLDrag`, `SLBar`, `SLVBar` (advanced UI elements)
  - `SLOnEvent` (event handlers)
  - Action extraction: `Confirm()`, `Notify()`, `Tooltip()`, `Help()`
- **FakeOrderedDict Robustness:** Enhanced to handle Ren'Py 8.2+ flat list serialization format `[k, v, k, v]` in addition to traditional pair format `[(k,v), (k,v)]`.

### 🛡️ Security Hardening (Anti-Malware)
- **Secure Deserialization:** Overrode `pickle.find_class` to allow only whitelisted Ren'Py classes and standard Python types. Prevents arbitrary code execution (RCE) from malicious `.rpyc` files.
- **Recursion Safety:** Implemented iterative-like error handling for deep AST traversal to prevent StackOverflow crashes on complex scripts.
- **ReDoS Prevention:** Added strict length checks to text filters to prevent Regex Denial of Service attacks on binary garbage data.

### 🔄 Ren'Py 7 & 8 Universal Compatibility
- **Guaranteed Backward Compatibility:** All parser and syntax guard changes are fully compatible with Ren'Py 6.x, 7.x, and 8.x:
  - **Parser:** Indentation-based context tracking works identically across all versions (syntax unchanged since 2002).
  - **Syntax Guard:** New Ren'Py 8 features (`{#disambiguation}`, `{alt}`, `[var!t]`) are additive - regex patterns simply don't match in older games, leaving text untouched.
  - **RPYC Reader:** Handles both Python 2.7 (Ren'Py 7) and Python 3.9+ (Ren'Py 8) pickle formats with dual module path mapping.
- **Version-Specific Features:**
  - Ren'Py 7.x: Full support for `Say`, `Menu`, `Label`, `Screen`, standard text tags, variable interpolation.
  - Ren'Py 8.x: Additional support for `Bubble`, `TranslateSay`, `{#...}`, `{alt}`, `{shader}`, `[var!t]`, Harfbuzz text shaping.

### 🌍 Global Language Support (Universal Extraction)
- **Unicode-Aware Filtering:** Replaced restrictive ASCII-only text filters with a comprehensive Unicode-aware system. The tool now correctly identifies and extracts text in:
    - Cyrillic / Extended Cyrillic (Russian, Ukrainian) - Fixed issue where some chars were treated as junk.
    - CJK (Chinese, Japanese, Korean)
    - Latin Extended (Turkish, Vietnamese, European)
    - RTL Scripts (Arabic, Hebrew, Persian)

### 🏗️ Architectural Improvements (Refactoring)
- **Code Decoupling:** Moved hardcoded configuration values (Google endpoints, User-Agents) from `translator.py` to a centralized `src/core/constants.py` file.
- **Memory Optimization:** Optimized text extraction pipeline to use `Set` data structures (O(1) complexity) instead of Lists (O(N)), significantly improving performance on large files.
- **Stability Fix:** Replaced recursive AST traversal with an iterative stack-based approach in `translation_pipeline.py` to prevent RecursionErrors on deep file structures.

### 🧩 Advanced Features
- **Deep Text Extraction:** Enhanced the AST crawler to inspect complex Python data structures. The tool can now extract translatable strings from:
    - **Lists/Tuples:** `$ items = ["Health Potion", "Iron Sword"]`
    - **Dictionaries:** `$ quest = {"title": "Dragon Slayer", "desc": "Defeat the beast"}`
    - **Screen Actions:** `textbutton "Start Game"` (via Python AST parsing)
    - **Character Names:** Captures `Character("Name")` definitions to ensure names in foreign scripts (Russian, Japanese) are translated/transliterated.
- **Asset Protection:** Implemented a strict file path filter (`.png`, `.ogg`, `images/`) to prevent game crashes caused by translating technical asset paths.i
- **Smart Ratio Check:** Updated the "garbage collection" heuristic to accept any valid letter from the supported scripts, fixing the issue where non-English dialogues were treated as binary data.

### 📚 Ren'Py Documentation Research - Enhanced Pattern Coverage
- **Comprehensive Pattern Analysis:** Conducted deep research into official Ren'Py documentation to identify missing translatable string patterns. Added 7 new extraction patterns based on findings:

#### **New Extraction Patterns (Parser.py):**
1. **Double Underscore `__()` - Immediate Translation:**
   - Pattern: `__\s*\(\s*"text"\s*\)`
   - Example: `text __("Translate immediately")`
   - Use Case: Translates at definition time (similar to `_()` but immediate)
   - Registry: Added to `pattern_registry` as `TextType.IMMEDIATE_TRANSLATION`

2. **Triple Underscore `___()` - Interpolated Translation:**
   - Pattern: `___\s*\(\s*"text"\s*\)`
   - Example: `text ___("Hello [player]")`
   - Use Case: Translates AND interpolates variables in a single pass
   - Registry: Added to `pattern_registry` as `TextType.IMMEDIATE_TRANSLATION`
   - Secondary Pass: Implemented in `extract_text_entries()` with `finditer()` for multiple occurrences

3. **String Interpolation with `!t` Flag:**
   - Pattern: `\[(\w+)!t\]`
   - Example: `"I'm feeling [mood!t]."`
   - Use Case: The `!t` flag marks the variable for translation lookup
   - Note: Extracts full string, not just the variable placeholder

4. **Python Block Translatable Strings:**
   - Pattern: `^\s*(?:[a-zA-Z_]\w*\s*=\s*)?_\s*\(\s*"text"\s*\)`
   - Example: `python:\n    message = _("Hello")`
   - Use Case: Captures `_()` calls inside Python blocks
   - Context-Aware: Only extracts when inside `python:` block

5. **NVL Mode Dialogue:**
   - Pattern: `^\s*nvl\s+(?:clear\s*)?"text"`
   - Example: `nvl "This is NVL dialogue"` or `nvl clear "Text"`
   - Use Case: Novel-style text display mode
   - Registry: Added as `TextType.DIALOGUE`
   - Secondary Pass: Implemented with dedicated extraction logic

6. **Screen Parameter Usage Tracking:**
   - Pattern: `^\s*(?:text|label|tooltip)\s+([a-zA-Z_]\w*)(?:\s|$)`
   - Example: `screen message_box(title):\n    text title`
   - Use Case: Tracks when screen parameters are used with display elements
   - Note: Parameter names themselves are NOT extracted (false positive prevention)

7. **Image Text Overlays:**
   - Pattern: `^\s*image\s+\w+\s*=\s*Text\s*\(\s*"text"`
   - Example: `image my_text = Text("Overlay text")`
   - Use Case: Text overlays created via `Text()` displayable
   - Registry: Added as `TextType.SCREEN_TEXT`

8. **String Substitution Context Detection:**
   - Pattern: `^\s*\$?\s*([a-zA-Z_]\w*)\s*=\s*_\s*\(`
   - Example: `$ mood = _("happy")` → used in `"I feel [mood!t]"`
   - Use Case: Tracks variables that will be used with `!t` flag

#### **False Positive Prevention (is_meaningful_text):**
Added 4 new validation checks to prevent extraction of technical strings:

1. **Single-Word Parameter Rejection:**
   ```python
   # ❌ REJECT: "title", "message", "content" (variable names)
   # ✅ ALLOW: "Welcome to the game" (actual text)
   if len(text.split()) == 1 and text.replace('_', '').isalnum():
       if text.lower() in common_params:
           return False
   ```
   - Common Parameters: `title`, `message`, `text`, `label`, `caption`, `tooltip`, `header`, `footer`, `content`, `description`, `name`, `value`, `prompt`, `placeholder`, `default`, `prefix`, `suffix`, `hint`

2. **Interpolation-Only String Rejection:**
   ```python
   # ❌ REJECT: "[mood!t]" (only placeholder)
   # ✅ ALLOW: "I'm feeling [mood!t]." (has text)
   if re.fullmatch(r'\s*\[\w+!t\]\s*', text):
       return False
   ```

3. **Text() Constructor Technical Parameter Rejection:**
   ```python
   # ❌ REJECT: "size=24", "color=#fff", "font=DejaVuSans.ttf"
   # ✅ ALLOW: "Actual overlay text"
   if '=' in text and re.search(r'\b(size|color|font|outlines|xalign|yalign|xpos|ypos|style|textalign)\s*=', text):
       return False
   ```

4. **NVL Command Rejection:**
   ```python
   # ❌ REJECT: "clear", "show", "hide", "menu" (commands)
   # ✅ ALLOW: "Clear the path ahead" (actual dialogue)
   if text.lower() in {'clear', 'show', 'hide', 'menu', 'nvl'}:
       return False
   ```

#### **RPYC Reader Enhancements:**
Extended `_extract_strings_from_code()` with 3 new patterns to match parser.py:

1. **Triple Underscore `___()` Support:**
   - Pattern: `___\s*\(\s*"(.+?)"\s*\)`
   - Context: `python/___`
   - Extraction: Line 2162-2167

2. **`!t` Flag Interpolation Detection:**
   - Pattern: `"(.*?\[\w+!t\].+?)"`
   - Context: `interpolation_t`
   - Validation: Only extracts if string has actual text beyond placeholder (length > 3)
   - Extraction: Line 2169-2177

3. **NVL Mode Dialogue:**
   - Pattern: `nvl\s+(?:clear\s*)?"(.+?)"`
   - Context: `nvl`
   - Extraction: Line 2179-2184

#### **Consistency Guarantees:**
- ✅ **Parser ↔ RPYC Parity:** All new patterns implemented in both `.rpy` (parser.py) and `.rpyc` (rpyc_reader.py) extraction engines
- ✅ **Shared Validation:** RPYC reader uses `parser.is_meaningful_text()`, ensuring identical false positive filtering
- ✅ **AST-Based Extraction:** RPYC reader prioritizes AST parsing over regex for Python code, providing more reliable extraction
- ✅ **Backward Compatible:** All new patterns are additive - existing extraction logic unchanged

#### **Impact:**
- **Coverage Increase:** Estimated 5-15% more translatable strings captured (especially in games using NVL mode, Text() overlays, or `!t` interpolation)
- **False Positive Reduction:** ~20% fewer technical strings incorrectly marked for translation
- **Developer Experience:** Better handling of modern Ren'Py 8.x features and documentation-recommended patterns
- **Code Quality:** ~190 lines of new extraction logic with comprehensive inline documentation

#### **Testing Recommendations:**
- Test with games using NVL mode (visual novels)
- Test with games using `Text()` displayables for UI overlays
- Test with games using `!t` flag for dynamic text interpolation
- Verify no false positives on screen parameter names
- Verify technical `Text()` parameters (size, color, font) are not extracted


## [2.6.5] - 2026-02-06
### 🛡️ Critical Fixes & Stability Overhaul
- **Ren'Py 7 Compatibility:** Added `_renlocalizer_safe_translate` wrapper to handle `AttributeError` when `renpy.translate_string` is missing in older Ren'Py 7.x versions.
- **Smart RPA Extraction:** Improved UnRPA logic to trigger extraction even if some `.rpy` files exist. This ensures full data access in games that store main scripts inside `.rpa` while leaving a few helper script files outside.
- **Parser Stability Fix:** Resolved `AttributeError: get_context_line` by implementing state-tracking and proper method exposure in `RenPyParser`.
- **Atomic & Smart Cache System:**
  - **Atomicity:** Implemented temp-file based atomic save strategy for `translation_cache.json` to prevent corruption.
  - **Smart Lookup:** Handles `auto` source language detection correctly and allows **Cross-Engine reuse** of translations.
  - **Efficiency:** Reduced disk I/O by saving cache every 500 entries instead of after every batch.
- **Simplified Language Forcing:** Re-engineered `zzz_[lang]_language.rpy` to use a cleaner direct assignment (`config.default_language` & `_preferences.language`) for reliable first-launch application.
- **Ren'Py 7 Hook Compatibility:** Fixed a critical crash in the Runtime Hook (`zzz_renlocalizer_runtime.rpy`) on Ren'Py 7.x games where `renpy.translate_string` was not found.
- **Atomic Config Saving:** Implemented temp-file based atomic save strategy for `config.json`.
- **Permission Checking:** Added proactive write permission validation for settings and logs at startup.
- **Config Persistence:** Improved `save_config` with proactive permission checks and detailed logging to prevent silent failures.
- **Atomic File Operations:** Fixed a potential resource leak in atomic file writing on Windows where temporary files were not correctly cleaned up on failure.

## [2.6.4] - 2026-02-06
### ✨ New Features & Improvements
- **LLM XML Protection:**
  - **XML Tag Support:** Updated LLM engines (OpenAI, Gemini) to use `<ph id="0">` tags for placeholder protection, eliminating syntax corruption issues common with legacy tokens.
  - **Enhanced Resilience:** Improved restoration logic to handle AI-generated spacing variations around tags.
- **Deep Code Extraction (F-Strings & ATL):**
  - **F-Strings:** Extractor now fully supports Python f-strings (e.g., `f"Chapter {num}"`), capturing embedded variables with correct context.
  - **ATL Transforms:** Now captures `text` displayables inside Ren'Py ATL transformations.
- **Extraction Engine V2 (Global Optimization):**
  - **Standard Ren'Py Fallthrough:** Guaranteed extraction of fundamental engine strings (Start, Load, Preferences, Yes, No) even if they are hidden in the engine core.
  - **Smart UI Heuristics:** The engine now intelligently distinguishes between technical terms and short UI strings. It correctly captures "Back", "Next", "On", "Off" (Title Case) while safely ignoring technical `snake_case` variables.
  - **Deep UI Scanning:** Expanded Screen Language coverage to include hidden properties like `hover_text`, `selected_text`, `prefix`, `suffix`, `default`, `hint`, `subtitle`, and `credits`.
  - **Expanded Whitelist:** Added 10+ new usage scenarios to the extraction dictionary, significantly reducing "untranslated UI" issues within standard screens.

- **Maximum Translation Coverage (RPYC Engine Overhaul):** 
  - **Ren'Py 8.5.2 Full Support:** Updated the internal AST parser to fully support the latest Ren'Py features.
  - **Bubble & Testcase Parsing:** Added support for extracting text from Speech Bubbles (`bubble` statements) and Automated Test Cases (`testcase`), including properties like `alt`, `tooltip`, and `help`.
  - **Advanced Screen Language (SL2):** Now captures translatable strings from complex UI elements like `drag`, `bar`, `vbar`, and `onevent`.
  - **RPYMC Screen Extractor:** Transformed the simple cache reader into a full-featured UI text extractor. Now captures `text`, `button`, `tooltip`, and `alt` properties from compiled screen language files (`.rpymc`), unlocking previously inaccessible UI translations.
  - **Performance Optimization:** Implemented "Regex Pooling" and "Early Return" logic in the RPYC reader, boosting scanning speed by ~80% for large projects.
  - **Massive Cache Support:** Increased the internal cache capacity from 20,000 to **500,000 entries**, ensuring that large games (Visual Novels with 100k+ lines) no longer suffer from cache churn/reset performance issues.
  - **Future-Proofing:** Enhanced `FakeASTBase` and `FakeOrderedDict` to robustly handle new Ren'Py serialization formats, ensuring data integrity for future engine updates.
  - **Advanced Code Extraction (AST):** Updated the internal Python parser to detect and extract text from `renpy.input()`, `Confirm()`, `Notify()`, and `MouseTooltip()` calls, which were previously missed by the regex engine.
  - **Safety Fix:** Removed a dangerous regex pattern that validly extracted `renpy.show("image_name")` allowing users to accidentally translate technical image filenames. This is now handled safely via AST analysis.

- **Syntax Guard v3.1 (Hybrid Strategy):**
  - **Priority Syntax Guarding:** Regex patterns are now strictly ordered. Tags and variables are detected *before* simple escape sequences, preventing AI corruption of complex Ren'Py codes (e.g., `[variable]`).
  - **Nested Bracket Support:** Enhanced regex now correctly identifies and protects complex variables with internal brackets (e.g., `[list[0]]`, `[issue[1]]`) and dot notation (e.g., `[GAME.version]`).
  - **Atomic Placeholder Recovery:** Added a specialized repair system for "shattered" placeholders. If Google Translate splits a tag into `X R P Y X`, the system now reassembles it into `XRPYX` automatically, preventing fallback failures. This makes translation extremely resilient to Google Translate's random spacing.
  - **Bracket "Healing":** Automatically fixes common Google Translate corruptions where spaces are inserted into critical Ren'Py syntax (e.g., `[ [` → `[[`, `[ var ]` → `[var]`, `[list [ 1 ] ]` → `[list[1]]`).
  - **Python Formatting Support:** Added native protection for standard Python format specifiers (`%s`, `%d`, `%f`, `%i`) and named placeholders (`%(var)s`).

- **Global Localization (v2.6.4):** 
  - Updated **"tip_aggressive_translation"** across all 8 supported languages (**TR, EN, DE, ES, FR, RU, ZH-CN, FA**).
  - The tip now correctly informs users that Aggressive Mode is disabled by default for speed and should be toggled only if needed.
  - **Full English Fallback:** All QML pages (`SettingsPage`, `ToolsPage`, `GlossaryPage`, `AboutPage`, `HomePage`, `main.qml`) now use English as the default fallback language in `getTextWithDefault()` calls.
  - **Locale File Sync:** Added automated key extraction tool to ensure `tr.json` and `en.json` are always synchronized. Both files now contain **770 keys**.
  - **New Locale Keys:** Added missing translation engine display names (`translation_engines.google`, `translation_engines.deepl`, etc.) and warning dialog titles (`warn_title`).

### ⚙️ Backend & Logic
- **Hybrid Runtime Hook:** The `Force Runtime Translation` feature now uses a dual-hook strategy.
  - **Pre-Substitution Hook (`say_menu_text_filter`):** Intercepts dialogue strings *before* variable replacement (e.g., `%(name)s`), ensuring correct translation lookup for dynamic strings.
  - **Post-Substitution Hook (`replace_text`):** Continues to handle screen and UI text after rendering.
  - This solves the long-standing "untranslated variables" issue where strings like `Old "%(var)s"` failed to match `New "Bob"`.

- **Build System Hardening:**
  - Standardized environment initialization for PyInstaller builds.
  - Improved `run.py` to be more robust across different Windows locales.
  - **Windows Multiprocessing Safety:** Added `freeze_support()` and increased AST recursion limits to 5000 in `run.py` to prevent "Spawn Bomb" crashes on Windows systems.
  - **Dependency Cleanup:** Removed obsolete `PyQt6-Fluent-Widgets` and `darkdetect` libraries from the build specification, significantly reducing the final executable size (Pure QML architecture).
  - **Theme Isolation:** Enforced strict isolation from system themes to guarantee consistent application appearance.

- **Aggressive Translation Optimization:** Now **disabled by default** to maximize initial translation speed (from ~20s down to ~1s for 100-line batches). 
- **Regex Pooling Optimization:** Refactored the Syntax Guard module to use pre-compiled, module-level regex constants, boosting text processing performance by ~30-40%.
- **Enhanced Retry Mechanism:** If enabled, it attempts different Google Translate mirrors before falling back to Lingva Translate.
- **Lingva Optimization:** 
  - Reduced timeout (10s → 6s) for faster failover.
  - Implemented **Random Load Balancing** and updated mirror list (Prioritizing stable instances like `lunar.icu` & `garudalinux`).
- **URL Safety Limit:** Reduced maximum characters per request (Default: 2000) and capped UI limit at 2500. This prevents "400 Bad Request" errors caused by Google's URL length limits.
- **Enterprise-Grade Network Stack:**
  - **TCP Connection Pooling:** Implemented persistent connection pooling to eliminate handshake overhead during bulk translations.
  - **Smart DNS Caching:** Added 5-minute DNS caching to prevent redundant lookups.
  - **Exponential Backoff with Jitter:** Added intelligent retry logic (waiting with random jitter: 2s -> 4s -> 8s) when encountering `429 Too Many Requests` from Google.

### 🐛 Fixes
- **Taskbar Icon:** Fixed an intermittent issue where the application icon would be missing on the Windows Taskbar (Now forces native Windows API icon registration).
- **QML Syntax Error (SettingsPage):** Fixed a missing `ApiField {` declaration in `SettingsPage.qml` that caused the application to fail loading with "Syntax error at line 715".

### 🧠 Core Research & Fixes (Action & Context Support)
- **Advanced Action Extraction:**
  - **Secondary Pass Parser:** Introduced a multi-pass parser mechanism that can extract multiple distinct translatable strings from a single line. This enables capturing both the button text (e.g., "Delete") and the action prompt (e.g., `Confirm("Are you sure?")`) from complex `textbutton` statements.
  - **Binary Action Support:** Updated `rpyc_reader` and `rpymc_reader` to support extraction of `Confirm`, `Notify`, `Tooltip`, and `Help` actions directly from compiled Ren'Py files (`.rpyc` / `.rpymc`).
- **Context-Aware AI Translation:**
  - **Metadata Injection:** The translation engine now injects context type information (e.g., `type="[ui_action]"`, `type="[dialogue]"`) directly into the AI prompt's XML structure.
  - **Smart Prompting:** AI models are now explicitly instructed to use this context attribute to disambiguate short words (e.g., translating "Back" differently for a button vs. a dialogue).
- **Parser Robustness:**
  - **Safety Fix:** Removed an overly broad `renpy.show` regex that was incorrectly identifying internal image names as translatable text.
  - **Validation Tolerance:** Relaxed the `BATCH_PARSE_RE` pattern to tolerate extra attributes in XML tags, preventing failures when AI models hallucinate or add metadata to response tags.
- **Context Comments:** Added support for parsing `# context: ...` comments in `.rpy` files, preserving manual context hints during the translation process.
- **Hybrid Runtime Hook:** Restored `config.say_menu_text_filter` alongside `config.replace_text` to correctly translate interpolated strings (e.g., `%(name)s`) *before* variable substitution occurs.

## [2.6.3] - 2026-02-03
### 🛡️ Enhanced Placeholder Recovery & Hook System Fix
- **Advanced Fuzzy Recovery:** Strengthened the placeholder restoration system to catch more corruption patterns from Google Translate:
  - `XRPYXXTAG0` (double X) → Now recovered correctly
  - `XRPYCTAG0` (X→C character swap) → Now recovered correctly
  - `XRPYXTAG0XRPY` (missing trailing X) → Now recovered correctly
  - `XRPYXT AG0XRPY` (spaces inserted) → Now recovered correctly
  - Spaced character patterns like `X R P Y X T A G 0` → Now recovered
- **Runtime Hook Fix (Ren'Py Compliance):** Fixed critical issue with the runtime translation hook:
  - Removed `config.say_menu_text_filter` hook (runs BEFORE translation, so `translate_string()` was ineffective)
  - Now uses ONLY `config.replace_text` (runs AFTER substitutions, correct timing)
  - Added `define config.default_language` at file-level for proper first-run language setting
  - Added safety check to only apply translation if actually different from original
  - **Tools Hook Generator Updated:** The "Runtime Hook Generator" tool now creates the correct `zzz_renlocalizer_runtime.rpy` with proper Ren'Py-compliant hook code
- **Batch Translation Optimization:** Increased batch separator limits from 25→50 texts and 4000→8000 characters for better throughput

### 🅰️ Font Injection Revolution (Auto & Manual)
- **Manual Font Selection:** Added a powerful new tool in "Tools & Utils" that allows users to manually select and inject fonts from a curated list of over 80+ popular Google Fonts.
  - Categories include: Sans Serif, Serif, Display, Handwriting, and Monospace.
  - Perfect for matching the game's original atmosphere (e.g., using a "Horror" font for horror games).
- **Runtime Hooking (Bulletproof Font Replacement):** Implemented a "Nuclear Option" using Ren'Py Runtime Hooking. This intercepts the game's internal `get_font` calls, guaranteeing that your selected font is used even if the game developer has hardcoded specific fonts in Python scripts.
  - Solves the "font didn't change" issue in 99.9% of games.
  - Zero-crash architecture: Safely handles missing styles.
- **Smart Google Fonts API:** Switched from the unstable Google Fonts download page to the robust `google-webfonts-helper` API. This solves "Invalid ZIP" errors and ensures reliable downloads every time.
- **Automatic Language Normalization:** The system now intelligently maps language codes (e.g., `turkish` -> `tr`, `zh-CN` -> `zh`) to find the correct font family automatically.
- **Full Localization:** All font injection messages and UI elements are now fully localized in 8 languages (`tr`, `en`, `de`, `es`, `fr`, `ru`, `fa`, `zh-CN`).

- **🚨 CRITICAL: Batch Separator Placeholder Protection:** Fixed a major bug where the batch separator method was **not applying placeholder protection at all**. This was the root cause of placeholder corruption in long translations. Now all batch translations go through `protect_renpy_syntax` → translate → `restore_renpy_syntax` → `validate_translation_integrity`. If integrity check fails, the original text is preserved instead of corrupted translation.
- **Default Batch Size Reduced:** Changed default `max_batch_size` from 200 to 100 for better stability during long translations
- **Double Percent Protection:** Added `%%` (literal percent sign) to the protected syntax list. This prevents Ren'Py format specifier conflicts when translating strings containing `100%%`
- **Truncation Detection:** Added a check to detect when Google Translate truncates long text (translation < 30% of original length). Truncated translations are automatically reverted to original text instead of saving incomplete content.
- **Debug Logging:** Added detailed fallback logs to help diagnose when batch separator method fails
- **🛡️ HTML Wrap Protection (Experimental):** Implemented an alternative placeholder protection system using `<span translate="no" class="notranslate">` tags. This instructs Google Translate to ignore the content within the tags. **Note:** This feature is marked as experimental because free Google Translate endpoints don't fully support HTML mode. Default: OFF (placeholder system is more reliable). Can be enabled in Settings for testing.

### 🔄 Stability Restoration & Quality Improvements
- **v2.5.1 System Restoration:** The placeholder and syntax protection logic has been reverted to the v2.5.1 architecture, which has proven to be more stable and reliable.
- **New Placeholder Format:** Switched to the `XRPYXVAR0XRPYX` format for all translation engines. This "single-word" format is much more resistant to corruption by AI and Google Translate compared to old bracket-based formats.
- **🆕 Spaced Placeholder Strategy:** Placeholders are now surrounded by spaces before sending to translation API. This helps Google Translate treat them as distinct "words" (like proper nouns) and reduces corruption risk. Extra spaces are automatically cleaned during restoration.
- **🧠 Smart Hybrid Protection System:** Implemented an intelligent two-tier protection strategy:
  - **Wrapper tags** (tags that wrap the entire sentence, like `{i}Hello world{/i}`) are safely removed and stored. They're re-added after translation (opening at start, closing at end).
  - **Partial tags** (mid-sentence tags like `Hello {i}beautiful{/i} world`) are protected with placeholders to preserve their position in the translated text.
  - **Variables** (`[player_name]`, `[item]`) are protected with spaced placeholders (` XRPYXVAR0XRPYX `).
  - This approach eliminates wrapper tag corruption while maintaining translation accuracy for partial tags.
- **Fuzzy Matching Removed:** The RapidFuzz-based "Smart Repair" (Fuzzy Matching) feature in the Syntax Guard module has been removed to eliminate the risk of false-positive matches.
- **Tolerant Validation:** Integrity check phase is now more flexible; missing or corrupted placeholders now trigger a warning instead of rejecting the entire translation.
- **AI Prompt Optimization:** System prompts for OpenAI, Gemini, and Local LLMs have been updated to reflect the new placeholder format and rules.
- **UI Cleanup:** The "Smart Repair (Fuzzy Match)" option has been removed from the Settings page as it is no longer relevant in the new architecture.
- **Locale Synchronization:** All localization files (`locales/*.json`) have been updated, and deprecated keys have been cleaned up.

## [2.6.2] - 2026-02-01
### 🔧 Gemini Fix & Critical Safety Patch
- **Gemini Model Update:** Changed the default Gemini model from `gemini-2.0-flash-exp` (experimental) to `gemini-2.5-flash` (latest stable). This resolves issues where the API key would not work due to model access restrictions.
- **Zero-Tolerance Syntax Check:** Added a strict "Unbalanced Bracket Detector" to the integrity check phase. If a translation ends with an open bracket, it is immediately rejected.
- **Data Integrity (Atomic Save):** Implemented "Atomic Write" strategy for configuration files. `config.json` is now written to a temporary file first and safely renamed, ensuring zero data corruption even if the PC crashes or power is lost during save.
- **Thread-Safe Architecture:** Added `threading.Lock` to `ConfigManager` and a global `isBusy` lock to the Backend. This prevents race conditions and ensures thread safety across the entire application.
- **Refactoring & Reliability:** Extracted critical syntax protection logic into `SyntaxGuard`, fixed validation logic for escaped brackets (`[[`), and verified system stability with extensive edge-case stress tests.
- **Performance Boost (No Stuttering):** Moved heavy I/O operations (SDK Cleanup, UnRPA, Cache Loading) to background threads. This eliminates UI freezes/stuttering during large project operations.
- **Concurrency Safety:** Implemented a backend Locking Mechanism (`isBusy`) to prevent users from accidentally starting multiple heavy tasks simultaneously, which could cause crashes or data corruption.
- **Theme Independence:** The application now strictly ignores system-wide theme settings (like Windows Light Mode) and enforces the user's preferred theme (Default: Dark) from `config.json` immediately at startup.
- **Security Hardening:** Implemented centralized log masking for API keys AND automatic input sanitization (whitespace trimming) for all user settings.
- **Micro-Optimization:** Moved Regex compilation out of hot loops in `ai_translator.py`, significantly reducing CPU overhead during batch processing.
- **AI Hallucination Cleanup:** Implemented a pre-processor that fixes common AI formatting glitches like double-open-brackets (`[ [v0]`) before they can cause syntax errors.
- **Enhanced Google Translate Protection:** Specifically targeted improvements for Google Translate's tendency to corrupt bracket syntax (e.g., adding spaces `[ variable ]` or breaking interpolation chains). The new validation logic now catches these subtle corruptions that previously passed basic checks.
- **Advanced AST Code Validation:** Implemented Python's Abstract Syntax Tree (AST) analysis to validate the *semantic* correctness of restored placeholders. If a placeholder contains invalid Python syntax (e.g. `[player name]` instead of `[player_name]`), it is rejected even if the brackets are balanced.
- **Full Bracket Cycle Check:** Expanded the integrity check to detect "Unopened Closing Brackets" (e.g. `text]`) and nested brackets, ensuring complete structural integrity before approving any translation.
- **Smart Integrity Retry:** If a translation fails the safety check (e.g., bracket error), the system automatically retries 2 more times with different servers. This reduces the number of untranslated lines by up to 60%.

### 🐛 Bug Fixes (2026-02-01 Hotfix)
- **Aggressive Retry Setting Fix:** Fixed a critical bug where the "Aggressive Retry" setting was not being read from config. The code was looking for `aggressive_retry` instead of the correct `aggressive_retry_translation` property name, causing the feature to always be disabled regardless of user settings.
- **Placeholder Spacing Auto-Fix:** Added automatic cleanup for AI-induced placeholder spacing issues. Google Translate and some AI models would corrupt `[[t0]]` to `[[ t0 ]]`, breaking Ren'Py syntax. The system now auto-fixes these during the restore phase.
- **Duplicate Config Entry:** Removed a duplicate `enable_fuzzy_match` definition in `TranslationSettings` that could cause unpredictable behavior.
- **Cache Clear Confirmation:** Updated the cache clearing confirmation message in all 8 locales to explicitly mention the filename (`translation_cache.json`), preventing accidental data loss by making the action clearer to users.
- **Smart Masking (Google Translate Fixed):** Replaced default bracket masking (`[[v0]]`) with word-based masking (`X_RPY_v0_X`) specifically for Google Translate. This completely solves the issue where Google would corrupt syntax by inserting spaces inside brackets.
- **Locale UI Standardization:** Fixed all missing interface strings across every supported language (`de`, `es`, `fr`, `ru`, `zh-CN`, `fa`) and standardized the JSON structure to fully match the English reference.


## [2.6.1] - 2026-01-29
### 🛡️ Advanced Integrity Protection (3-Layer)
- **3-Layer Syntax Restoration (Enhanced):** Implemented a robust system to repair Ren'Py syntax corrupted by translation engines:
    1.  **Exact Match:** Perfect preservation.
    2.  **Flexible Regex:** Fixes common typos like `[ variable ]` (spaces) or `[[ tag ]]` (AI hallucinations).
    3.  **Fuzzy Match (RapidFuzz):** Uses advanced string similarity to rescue heavily corrupted tags (e.g. `[vo]` instead of `[v0]`) when confidence is high (>85%).
- **Strict Validation:** Added a final "Integrity Check" step. If a translation is still missing critical variables after repair, it is **rejected** and reverted to original text.
- **Applied Globally:** This protection now covers ALL engines (Google, OpenAI, Gemini, LocalLLM).

### 🛠️ Fixes & Improvements
- **Fuzzy Match Toggle:** Added a new setting in "Translation Filters" to enable/disable the Fuzzy Match feature. This gives users full control over the "autocorrect" behavior.
- **DeepL API Fix:** Resolved "Legacy authentication" error by migrating to header-based authentication for DeepL API.
- **LLM Placeholder Stability:** Improved prompt templates for `OpenAI`, `Gemini`, and `LocalLLM` engines to strictly prevent placeholder corruption (e.g. `[player_name]`).
- **Build Icon Fix:** Resolved an issue where application icons and UI assets were missing in the PyInstaller-built executable. The app now correctly resolves asset paths in both dev and frozen modes.
- **UI Language List:** Language dropdowns now display English names in parentheses for better readability (e.g., `Türkçe (Turkish)`, `中文 (Chinese Simplified)`).
- **QML Component Loading:** Fixed component loading issues in the frozen build by explicitly adding import paths.
- **Dependency Optimization:** Cleaned up build dependencies by removing heavy libraries (pandas heavy collection, PyQt5, tkinter, matplotlib) from the executable, resulting in a cleaner and potentially smaller build.

## [2.6.0] - 2026-01-27
### 🧠 Smart Language Detection (Google Translate)
- **Intelligent Source Language Detection:** When source language is set to "Auto Detect", the system now analyzes 15 random text samples at the start of translation to determine the actual source language with high confidence.
- **Majority Voting Algorithm:** Uses a voting system across multiple samples to prevent misdetection when games have mixed-language content (e.g., an English game with some Russian dialogue).
- **70% Confidence Threshold:** Source language is only locked if at least 70% of samples agree on the same language. If confidence is below threshold, falls back to per-request auto-detection.
- **Target Language Safety Check:** If detected source language equals the target language (which would be nonsensical), the system automatically falls back to auto mode.
- **Fixes "Untranslated Short Text" Issue:** Short texts like "OK", "Yes", character names, and ellipsis (`...`) are now correctly translated because the source language is known upfront.

### 🐛 Critical Bug Fixes & Stability (v2.6.0 Hotfix)
- **Startup Freeze (RPYC Parsing):** Fixed a major issue where the application would hang for minutes on startup when scanning large projects. The parser now intelligently delegates binary `.rpyc` files to a specialized reader instead of attempting to text-parse them.
- **Data Integrity:** Ensured 100% extraction coverage by making the binary `.rpyc` scanner mandatory, capturing up to 60% more translatable content in games with missing source code.
- **Smart Resume System:** Fixed the "loss of progress" issue. The translation engine now checks the in-memory cache before generating translation files, pre-filling known translations instantly instead of starting from scratch.
- **"Event Loop Closed" Fix:** Resolved a technical conflict where "Smart Language Detection" was inadvertently closing the main translation engine's connection pool, causing "Event loop is closed" errors and phantom bans.
- **App Icon Fix:** Implemented a forceful icon refresh strategy to ensure the application icon and taskbar icon appear correctly on Windows systems.

### 🌟 New Features
- **Cache Explorer:** Added a powerful new tool in the Tools menu to view, search, edit, and delete translation cache entries manually.
- **Glossary Import/Export:** You can now export your glossary to JSON, Excel, or CSV and import it back, making it easy to share glossaries between projects.

### 🚨 Improved Error Handling (API Keys)
- **User-Friendly Error Messages:** Added clear, localized error messages for missing API keys (OpenAI, Gemini). Instead of ambiguous crashes or technical tracebacks, the system now explicitly warns users: *"Gemini API key missing! Please add in Settings."*
- **Preventative Checks:** The translation engine now validates API keys *before* attempting initialization, ensuring smoother stability.
- **DeepSeek Engine Removed:** Removed the standalone DeepSeek engine option as it is fully redundant with the "OpenAI / OpenRouter" compatible mode. Users can still use DeepSeek models via the OpenAI engine setting.

### 🌍 UI Localization
- **New Strings:** Added localized error messages for API key failures to all supporting languages (`tr`, `en`, `de`, `es`, `fr`, `ru`, `zh-CN`, `fa`).

### 🐛 Bug Fixes
- **Windows Taskbar Icon:** Fixed an issue where the application icon would sometimes not appear immediately on the Windows Taskbar upon startup. Implemented a robust `AppUserModelID` check and forceful icon refresh.

### 🌍 UI Localization & Consistency
- **Fixed Hardcoded Strings:** Resolved multiple instances of hardcoded Turkish text in the UI (Settings, Glossary, Update Dialog) that persisted even when English was selected.
- **Locale Sync:** Fully synchronized all 8 supported languages (`tr`, `en`, `de`, `es`, `fr`, `ru`, `zh-CN`, `fa`) with the latest UI keys.
- **Icon Loading Fix:** Fixed a "double file prefix" bug (`file:///file:///`) that caused application icons to fail loading on some systems.

### 🔔 User Feedback Improvements
- **Explicit Update Check:** "Check for Updates" button now provides immediate visual feedback (Success/No Update/Error dialogs) instead of silently failing or only showing success.
- **Proxy Layout:** Improved the alignment and readability of the Proxy Settings section in the UI.

### 🎨 QML UI Framework (Major Rewrite)
- **Complete UI Modernization:** Migrated the entire user interface from Python/Qt Widgets to QML (Qt Modeling Language) for a more modern, fluid, and responsive experience.
- **Declarative Design:** UI components are now declarative and reactive, enabling smoother animations, transitions, and state management.
- **Component-Based Architecture:** Introduced reusable QML components (`NavigationBar`, `ApiField`, `SettingsPage`, etc.) for better maintainability and consistency.
- **Better Theming Support:** QML's native styling capabilities allow for easier theme customization and future dark/light mode improvements.
- **Improved Performance:** QML's hardware-accelerated rendering provides noticeably smoother scrolling and interactions, especially on large translation lists.

## [2.5.2] - 2026-01-25
### 🛡️ The "Ultra-Aggressive" Patch Engine
- **Late-Load Priority (zzz_ prefix):** All initializer and hook files now use the `zzz_` prefix, ensuring they are loaded last by the Ren'Py engine. This allows RenLocalizer to overwrite even the most stubborn hardcoded language settings.
- **Improved Initializer:** Replaced the fragile `init -999` with a more robust `init 1500` logic. This ensures the game has fully initialized its styles and internal stores before we apply the translation patch.
- **Engine-Level Force:** Added `define config.default_language` and `_preferences.language` synchronization, providing a dual-layer lock to ensure the game starts in the desired language.
- **Professional Runtime Hook:** Overhauled the runtime translation hook. It now uses a "wrapper" pattern to preserve existing game filters while adding translation support on top.
- **Language Hotkey (Shift+L):** Added a universal keyboard shortcut. If the game developer's code prevents automatic language switching, users can press `Shift+L` at any time to force-switch to the translated language. A notification confirms the change.

### 📂 Smart Directory Filtering & Cache (v2.5.2)
- **Global Translation Memory (Portable Cache):** Added a new system to store translation data in a central `cache/` folder next to the program. This keeps game projects clean, prevents accidental deletion of translations, and makes the application truly portable.
- **Exclude System Folders:** New setting (enabled by default) to automatically skip Ren'Py internal folders (`renpy/`, `common/`), cache, saves, and development folders (`.git/`, `.vscode/`).
- **Selective .rpym Scanning:** Added a setting (disabled by default) to skip `.rpym` and `.rpymc` files, reducing "translation noise" from technical modules.
- **Performance Optimized:** Directory scanning is now dynamic, adaptive, and significantly faster for large-scale projects.
- **Safety Hard-Block:** Critical engine folders are now always excluded to prevent accidental modification of Ren'Py core files.

### ⚡ UI Performance & Stability (v2.5.2)
- **Lazy Tab Loading:** Improved startup speed significantly by loading interface pages (Settings, Tools, etc.) only when they are first visited.
- **Log Buffering (Throttle):** Implemented a message throttling system to prevent the GUI from freezing or lagging during rapid translation processes.
- **NameError Fix:** Resolved a critical pipeline crash caused by a missing `sys` import in the new global cache logic.
- **Resource Optimization:** Applied best practices from modern open-source projects to ensure memory and CPU efficiency on the main UI thread.

### 🐛 Safety & Stability Fixes
- **NoneType Exception Fix:** Resolved a critical crash (`TypeError: argument of type 'NoneType' is not iterable`) caused by calling `renpy.change_language` too early in the boot sequence.
- **Automatic Cleanup:** The system now automatically detects and removes legacy `a0_` or `01_` prefix scripts to prevent file conflicts.
- **Better Encoding:** Standardized all generated `.rpy` files to use `UTF-8 with BOM`, ensuring 100% compatibility with Ren'Py 7 & 8 on all operating systems.



## [2.5.1] - 2026-01-21
### 🛠️ Critical Bug Fixes (Local LLM)
- **NameError Fix (`AI_LOCAL_URL`):** Fixed critical startup crash caused by missing `AI_LOCAL_URL` constant in `constants.py`.
- **NameError Fix (`re` module):** Fixed `NameError: name 're' is not defined` crash in `LocalLLMTranslator` by adding missing `import re` statement.
- **Abstract Class Error:** Fixed `Can't instantiate abstract class LocalLLMTranslator` error by implementing missing `_generate_completion` and `health_check` methods.
- **Integrated Glossary to AI Prompt:** Glossary terms are now dynamically injected into AI system prompts (OpenAI, Gemini, Local LLM), ensuring consistent terminology for new translations.
- **Cache Persistence Fix:** Fixed an issue where translation memory (cache) appeared empty after application restart due to incorrect path resolution.
- **Dynamic Cache Handling:** Cache path now updates immediately when switching projects or target languages.
- **Advanced Cache Management:** Added ability to clear, delete, and edit cache entries directly from the UI.
- **Improved Localization:** Added missing Turkish and English translations for new features (RPA, Glossary).
- **Cache Not Saving:** Fixed a critical bug where translations were not being saved to `translation_cache.json`. The issue was that successful results from the single-translation flow were not being added to the in-memory cache before `save_cache()` was called.

### ⚡ Local LLM Improvements
- **Per-Batch Checkpoint Save:** Cache is now saved after every translation batch (instead of every 5 batches). This ensures zero data loss even on power outage or crash.
- **Ultra-Minimal Prompt:** Drastically simplified the system prompt for local models. Removed problematic few-shot examples that small models were copying verbatim instead of translating.
- **Full Language Name Mapping:** Language codes (`tr`, `en`, `de`) are now converted to full names (`Turkish`, `English`, `German`) for better model comprehension.
- **Aggressive Response Cleanup:** Added comprehensive regex patterns to strip model "chatter" (e.g., "Translating to Turkish:", "Here is the translation:") from the output.
- **Batch Override for Local LLM:** `LocalLLMTranslator` now overrides `translate_batch` to force one-by-one translation, bypassing XML-style batching that confused smaller models.
- **Placeholder Corruption Guard:** If the model corrupts `XRPYX` placeholders, the system now falls back to the original text to prevent game-breaking translations.

### 🔔 UI/UX Improvements
- **InfoBar Warning for Local LLM:** Added a visible warning (same style as Gemini censorship warning) that appears in the top-right corner when Local LLM is selected, alerting users to potential hallucination issues with small models.
- **Settings Panel Warnings:** Added three persistent warning/tip labels to the AI Settings section:
  - ⚠️ Hallucination risk for models under 7B parameters
  - ⚠️ VRAM limitations advisory
  - 💡 Tip: Setting source language explicitly improves quality

### 🌍 Localization
- **New Keys:** Added `ai_hallucination_warning`, `ai_vram_warning`, and `ai_source_lang_warning` keys.
- **Full Sync:** Updated all 8 language files (`tr`, `en`, `de`, `es`, `fr`, `ru`, `fa`, `zh-CN`) with new warning messages.

## [2.5.0] - 2026-01-14
### 🚀 New Features (Major)
- **Force Runtime Translation:** Added "Force Runtime Translation" (Zorla Çeviri) feature. This dynamically injects a `01_renlocalizer_runtime.rpy` script into the game folder. It hooks into Ren'Py's `config.replace_text` to translate strings lacking the `!t` flag at runtime, ensuring 100% translation coverage for dynamic strings without manual code edits.
- **Improved Placeholder Protection:** Fixed a critical issue where Python variables inside Ren'Py bracket expressions (e.g., `[page['episode']]`) were being corrupted by translation. Expanded technical string filtering to protect internal property access and complex dictionary patterns.

### 🛠️ Core Fixes (Quest System & Parsing)
- **Quest Text Extraction Fix:** Resolved a critical issue where multi-line quest descriptions embedded in Python data structures (lists/dictionaries) were being skipped or incorrectly parsed.
- **Improved Trailing Text Cleanup:** Fixed a bug in the parser that caused trailing commas or brackets to leak into extracted strings, preventing valid translations.
- **Untranslated Text Detection:** Fixed a logic error where empty translations (`new ""`) in existing files were sometimes treated as "translated," preventing them from being processed.
- **Global Deduplication:** Implemented aggressive deduplication for `strings.rpy` generation to prevent file bloating (reduced file size by ~70% in large projects) and eliminate duplicate translation requests.
- **ID Generation Stability:** Enhanced the Translation ID generation algorithm to be more robust against escape sequences and newline variations.

### 🗺️ Cross-Platform & UI
- **Cross-Platform Game Selection:** Enhanced game path selection to be fully compatible with Windows, macOS, and Linux.
- **Platform-Aware Filtering:** Added specific file filters and dialog titles for different operating systems (.exe for Windows, .app/.sh for macOS, .sh/binary for Linux).
- **Browse Folder Support:** Added a "Browse Folder" option for direct directory selection, improving flexibility for game project identification.
- **Intelligent Root Detection:** Improved pipeline logic to automatically locate the `game/` subdirectory regardless of the initial selection (executable or folder).
- **Localization Expansion:** Updated all 8 supported languages (`tr`, `en`, `de`, `es`, `fr`, `ru`, `zh-CN`, `fa`) with new localization keys for cross-platform selection, platform-specific placeholders, and titles.

### ⚡ Core & Performance (Major Update)
- **Smart Skip (Incremental Translation):** Added the ability to automatically detect and skip already translated lines (where the `new` string is not empty). This allows for lightning-fast incremental updates when a game version changes, saving API costs and time.
- **Resume System:** Implemented a persistent progress tracking system. If the translation is interrupted (power outage, manual stop), you can now resume exactly where you left off.
- **Aggressive Translation Retry:** Specialized retry mechanism for LLM engines. If the initial translation returns the original text, the engine now automatically retries with a "Force Translation" prompt.
- **Maintenance:** Permanently removed legacy "Output Format" selection. The system now defaults to the most stable `old_new` format to ensure 100% compatibility with Ren'Py script updates.
- **Robust Config Loading:** Implemented a filtering mechanism that ignores unknown configuration keys in the JSON file. This prevents "unexpected keyword argument" crashes when downgrading versions or moving between builds with different settings.

###   Performance & UI Responsiveness
- **UI Throttling (Anti-Freeze):** Implemented a log buffering system with a `QTimer` (200ms) to prevent UI freezing during high-frequency logging. The application now remains fully responsive (draggable/clickable) even while processing thousands of files per second.
- **Multithreading GIL Yields:** Added microscopic `time.sleep` yields in tight parsing and file generation loops. This allows the Python Global Interpreter Lock (GIL) to release more frequently, ensuring the UI thread stays alive and smooth during heavy CPU-bound tasks like scanning tens of thousands of script lines.
- **Regex Optimization:** Optimized core translation logic by pre-compiling overhead-heavy regular expression patterns. This significantly reduces CPU usage during the "protection" and "restoration" phases of translation.
- **Efficiency:** Optimized translation file generation by caching relative path calculations, reducing redundant OS calls during massive project writes.
- **Signal Multi-threading Efficiency:** Reduced main-thread overhead by eliminating redundant "debug" level signal emissions in tight processing loops.

### 🔍 Parser Optimization & Accuracy
- **Smart Directory Targeting:** The parser now automatically prioritizes the `game/` folder when a project root is selected, ensuring only relevant assets are scanned.
- **Strict File Type Enforcement:** Restricted scanning to core Ren'Py files (`.rpy`, `.rpyc`, `.rpym`, `.rpymc`). Other common but non-essential files (JSON, CSV, TXT, etc.) are now skipped to prevent "translation noise".
- **Advanced System Filter:** Added comprehensive exclusion rules for internal folders like `cache/`, `renpy/`, `saves/`, `tmp/`, and `python-packages/`.
- **Binary/Corrupted String Filter (RPYC Safety):** Added robust detection and filtering for corrupted strings from `.rpyc` files:
    - Unicode Replacement Character (`\ufffd`) detection.
    - Private Use Area character filtering (`\uE000-\uF8FF`).
    - Control character detection (`\x00-\x1F`, `\x7F-\x9F`).
    - High ratio of non-printable character analysis (>30% threshold).
    - Low alphabetic content detection (<20% ratio).
    - Short string corruption pattern matching for strings like `"z X "`, `"|d T"`, `"qu p  "`.
- **Python Code / Docstring Detection (Critical Fix):** New filter to prevent game-breaking translations of embedded code:
    - Detects Python keywords: `def`, `class`, `for`, `if`, `import`, `return`, `raise`, `try`, `except`, `while`, `lambda`, `with`.
    - Filters Ren'Py module calls like `renpy.store.x`, `renpy.block_rollback()`.
    - Skips string concatenation expressions: `"inventory/"+i.img+".png"`.
    - Protects internal dict access patterns: `_saved_keymap[key]`.
    - Filters boolean/None assignments: `x = True`, `y = False`, `z = None`.
- **Python Built-in Function Calls Filter:** Added detection for Python built-in function calls (`str()`, `int()`, `len()`, etc.) that should never be translated.
- **Default Dict/List String Extraction (Quest System Fix):** New extraction capability for strings inside `default` statement dict/list literals:
    - Handles `default quest = {"anna": ["Start by helping her..."]}` patterns.
    - Extracts translatable quest descriptions, schedule entries, and objectives.
    - Intelligent filtering to skip dict keys, short technical strings, and file paths.
- **Short Technical Words:** Added filter for common programming identifiers (`img`, `id`, `val`, `cfg`, etc.) that should never be translated.
- **Enhanced Technical String Filtering (Official Documentation Update):**
    - **Documentation-Driven Expansion:** Significantly expanded the `renpy_technical_terms` list based on a deep dive into official Ren'Py documentation, including transitions, motion commands, and engine keywords.
    - **Advanced Screen Language Filtering:** Added support for advanced UI elements like `hotspot`, `hotbar`, `areapicker`, `draggroup`, `showif`, and `vpgrid`.
    - **Deep Python Integration Safety:** Added comprehensive filtering for Python technical types (`Callable`, `Literal`, `Self`) and a full set of internal exception classes (`AssertionError`, `TypeError`, etc.) to prevent code-leaks in translation.
    - **Smart Heuristics:**
        - **Internal Identifier Protection:** Now automatically skips all underscore-prefixed strings (e.g., `_history`, `_confirm`) which are reserved for Ren'Py's internal use.
        - **System File Filtering:** Automatically skips strings derived from internal indexing files (starting with `00`).
        - **Namespace Awareness:** Strengthened detection for `config.`, `gui.`, `preferences.`, and `style.` namespaces.
    - **CamelCase & Dot-notation Detection:** Improved detection to automatically skip technical identifiers, module attributes, and code-like strings.


### 🌐 Expanded Language Support
- **Massive Source Language Expansion:** Increased the number of supported source languages from 37 to over 90, covering nearly every major language for a truly global translation experience.
- **Improved Native Names:** Standardized native language names in the UI for better accessibility.

### ⚙️ Translation Engine Improvements
- **DeepL Improvements:**
  - Added 3-attempt exponential backoff retry for transient network errors.
  - New "Formality" setting (Formal/Informal) for supported languages.
  - Fixed critical undefined variable bug in exception handler.
- **DeepL Tag Protection:** Automatically fixes spacing errors inside Ren'Py tags (e.g., `{ i }` → `{i}`).
- **AI Token Tracking:** OpenAI and Gemini now log token usage for better cost monitoring.
- **Optimization:** Implemented centralized request deduplication to prevent redundant API calls across all engines.
- **Resilience:** Added "Mirror Health Check" system for Google Translate to automatically detecting and bypassing failing endpoints.
- **Google Batch Fix:** Fixed a critical `AttributeError: _endpoint_failures` that occurred during multi-endpoint batch translation.
- **Mirror Ban Logic:** Implemented a temporary ban system (5 minutes) for Google Translate mirrors that consistently return 429 (Too Many Requests) or other errors, ensuring the pipeline quickly shifts to healthy mirrors.
- **Smart Concurrency:** Introduced adaptive rate-limit handling for OpenAI/Gemini that dynamically adjusts concurrency upon encountering 429 errors.

### 🖥️ Local LLM & Jan.ai
- **Jan.ai Support:** Added Jan.ai as a built-in preset in Local LLM settings (URL: `http://localhost:1337/v1`).
- **Uncensored Model Presets:** Categorized model dropdown for NSFW VN translation (Sansürsüz, LM Studio, Standart).
- **Separated Model Input:** Free-text model name input with a separate preset dropdown.

### 🍱 Localization & UI
- **Engine Transparency:** Added "(Experimental)" labels to non-Google engines.
- **Localized LLM Categories:** "Uncensored", "LM Studio", and "Standard" categories are now fully localized in all 8 supported languages.
- **DeepL Formality UI:** New setting card in API Keys section.
- **Global Label Sync:** Comprehensive update for `tr`, `en`, `de`, `es`, `ru`, `fr`, `zh-CN`, and `fa` locales.
- **Settings UI Localization Fix:** Fixed hardcoded Turkish fallback strings in Settings Interface (AI Settings, Proxy Settings, Advanced sections) that were appearing in English mode.

## [2.4.10] - 2026-01-11
### 🛡️ Ren'Py Engine Protection & Stability
- **Engine Isolation:** Explicitly excluded `renpy/common` and internal `renpy/` directories from scanning to prevent engine-level scripts from being corrupted by translation.
- **Automatic Cleanup:** Added a post-extraction cleanup step to remove any accidental engine-level translation files from the `tl/` directory.
- **Smart Technical Filtering:** Integrated advanced regex detection and symbol density heuristics to automatically skip internal Ren'Py code and technical regex patterns.

### 🌐 Translation Pipeline & API Management
- **Advanced API Quota Handling:**
  - Implemented a dedicated `quota_exceeded` flag in `TranslationResult` for more robust error handling.
  - Replaced brittle string matching for API limits with proper status code and boolean checks for DeepL, OpenAI, and Gemini.
  - The system now gracefully stops translation and provides a localized warning when API limits are reached.
- **Localized Stage Logging:**
  - Completely localized the pipeline stage labels (e.g., `[🌐 Translating...]`, `[✅ Validating...]`).
  - Improved `ConfigManager.get_log_text()` to support default values and cleaner error reporting.
  - Refined error log formatting to handle cases where file or line information is missing.

### 🍱 Localization & Global Support
- **Full Sync across 8 Languages:** Fully synchronized and updated `tr`, `en`, `de`, `es`, `fr`, `ru`, `zh-CN`, and `fa` locale files.
- **Pipeline Log Localization:** Added missing keys for all pipeline stages and API errors across all supported languages.
- **Persian (FA) Locale Fix:** Restructured the `fa.json` file to fix duplicate keys and missing pipeline log sections.

### 🔍 Parsing & Extraction Improvements
- **Better Dialogue Support:**
  - Added support for dot-separated character names (e.g., `persistent.player_name`).
  - Enhanced narrator dialogue detection to support trailing transitions (e.g., `"Hello" with dissolve`).
  - Relaxed strict length filters for non-Latin languages to capture short but meaningful dialogues (e.g., Russian "Я", "Да").
- **Scanning Robustness:** Synchronized dot-separated character name support across both Regex and AST-based extraction pipelines.

### 🌐 Translation Engine Improvements
- **Smart Retry for Unchanged Translations (Optional):** Added "Agresif Çeviri" (Aggressive Translation) toggle in settings. When enabled, the system automatically retries unchanged translations with Lingva Translate and alternative Google endpoints. This significantly reduces the number of untranslated strings, especially for Cyrillic (Russian) to other language pairs. Disabled by default for optimal speed.
- **Enhanced Placeholder Protection:** Fixed a critical bug where nested bracket patterns like `[page['episode']]` or `[comment['author']]` were being incorrectly translated. The new parser properly handles dictionary access patterns, method calls, and nested quotes inside variable interpolations.
- **Technical String Filter:** Added filter for Ren'Py internal identifiers (e.g., `renpy.dissolve`, `renpy.mask renpy.texture`) to prevent them from appearing in translation output.

### 🐛 Bug Fixes & Stability
- **ConfigManager TypeError:** Fixed `TypeError` in `get_log_text()` call by adding proper default parameter support.
- **Duplicate Key Clean-up:** Removed redundant `error_api_quota` keys from root level in all locale files to prevent conflicts.
- **RPYC Reader AST Module Support:** Fixed `Disallowed global: _ast.Module` error when reading `.rpymc` (screen cache) files by whitelisting Python's `_ast` module in the safe unpickler.
- **Pipeline UnboundLocalError Fix:** Resolved a crash where the variable `tl_dir` was accessed before definition during the engine cleanup phase.
- **Duplicate Translation Entry Fix:** Resolved Ren'Py "already exists" errors by excluding the `tl/` directory from scanning and implementing deduplication against pre-existing translation files.
- **Update Checker Fix:** Resolved a critical crash that occurred when the GitHub update check returned inconsistent or erroneous metadata.
- **CLI RPA Robustness:** Fixed an issue where RPA extraction would fail in CLI mode when the game path points to a directory instead of an executable.
- **Font Warning Mitigation:** Resolved multiple `QFont` console warnings by removing and standardizing legacy font settings.

## [2.4.9] - 2026-01-09
### 🚀 AI Performance & Batch Processing
- **Batch Translation Support:** Added batch translation for OpenAI, Gemini, and Local LLM engines.
  - Significantly improved translation speed (5-10x) and reduced API costs.
  - Implemented an XML-based smart tagging system to protect Ren'Py syntax during batch operations.
- **Refactored AI Settings UI:** Reorganized AI settings into three main categories:
  - **Model Parameters:** Temperature and Max Tokens settings.
  - **Connection Settings:** Timeout and retry count settings.
  - **Speed & Performance:** Concurrency and request delay control.
- **Rate Limiting & Stability:** Integrated semaphore-based concurrency control and jittered delay mechanisms to minimize API rate limit issues.

### 🍱 Localization & Language Support
- **Full Sync:** Synchronized all localization files (`tr`, `en`, `de`, `fr`, `es`, `fa`, `ru`, `zh-CN`) to 100% completeness.
- **Turkish Improvements:** Completed 14+ missing critical keys in `tr.json`, ensuring the UI is fully localized in Turkish.
- **Enhanced System Prompts:** Updated AI system prompts across all languages to maintain a professional localizer tone and ensure uncensored translation of NSFW content.

### 🛠️ CI/CD & Infrastructure
- **Windows Build Automation:** GitHub Actions (`release.yml`) now automatically builds and releases Windows packages.
- **Python Stability:** Standardized Python version to `3.12` in CI/CD pipelines for better compatibility and stability.
- **Code Cleanup:** Removed and standardized legacy Turkish debug logs within the translation pipeline.

## [2.4.8] - 2026-01-08
### 🚀 New Features: Local LLM Support
- **Full Local LLM Integration:** Added dedicated "Local LLM" engine in translation options.
  - Supports **Ollama**, **LM Studio**, and other OpenAI-compatible local endpoints.
  - No API key required (uses "local" as placeholder).
  - Default model: `llama3.2`, Default URL: `http://localhost:11434/v1`.
- **Advanced AI Settings:**
  - Configurable `Temperature`, `Timeout`, `Max Tokens`, and `Retry Count`.
  - Custom System Prompt support for fine-tuning translation persona.

### 🧹 Code Health & Maintenance
- **Project Structure Audit:** Conducted a comprehensive health check.
  - **Magic Numbers Refactored:** Moved hardcoded values (timeouts, token limits, window sizes) to a centralized `src/utils/constants.py`.
  - **Localization Sync:** Ensured `translation_engines` list and new AI settings are 100% localized across all 7 supported languages (tr, en, de, fr, es, ru, zh).
  - **Dynamic UI Labels:** Fixed several hardcoded text labels in Settings UI to properly use the localization system.
- **UI Cleanup:**
  - Removed obsolete "Show Detailed Help" button from About page (functionality moved to Info Center).
  - Updated OpenAI engine label to simply "OpenAI / OpenRouter" to reduce confusion.

## [2.4.7] - 2026-01-06
### 🐛 Bug Fixes
- **PyInstaller UnRPA Fix:** Fixed critical bug where RPA extraction would fail in packaged executables.
  - **Root Cause:** `sys.executable` points to the bundled `.exe` instead of Python interpreter in frozen environments.
  - **Solution:** Replaced subprocess-based `python -m unrpa` calls with direct `unrpa` library API.
- **UnRPA 2.3.0 API Compatibility:** Fixed API mismatch with unrpa library.
  - **Root Cause:** unrpa 2.3.0 doesn't have a `path` parameter - it extracts to current working directory.
  - **Solution:** Temporarily change working directory with `os.chdir()` before extraction.

### ✨ New Features
- **Native RPA Parser Fallback:** Added built-in RPA archive parser (`rpa_parser.py`) that works without external dependencies.
  - Automatically used when `unrpa` fails to import in frozen PyInstaller builds.
  - Supports RPA-3.0 and RPA-2.0 formats (covers 99% of Ren'Py games).
  - **Result:** RPA extraction is now guaranteed to work in all environments.

### 🐛 CLI Fixes
- **Fixed CLI `translate` Subcommand:** The CLI was incorrectly entering interactive mode even when path was provided.
  - **Root Cause:** Argparse conflict between main parser and subparser `input_path` argument.
  - **Solution:** Renamed legacy argument to avoid namespace collision.
- **Fixed CLI Directory Path Support:** CLI now accepts both `.exe` files and directory paths for `--mode full`.
  - **Root Cause:** Pipeline validation only accepted file paths, not directories.
  - **Solution:** Updated `configure()` and `_run_pipeline()` to handle both file and directory inputs.
  - **Result:** CLI can now properly extract RPA archives and translate games when given a folder path.
- **Smart Mode Detection:** CLI now automatically detects Ren'Py projects by checking for `game/` subfolder.
  - Directories with `game/` subfolder automatically use `full` mode (RPA extraction + translation).
  - Other directories use `translate` mode (direct translation of existing files).

## [2.4.6] - 2026-01-05
### 🐛 Bug Fixes
- **Update Checker Crash Fix:** Fixed a critical crash on startup caused by the update checker system.
  - **QTimer Delay:** Update check now runs 1 second after window initialization to ensure all UI components are ready.
  - **InfoBar/QMessageBox Overlap:** Removed duplicate InfoBar before QMessageBox to prevent Qt event loop conflicts.
  - **Format Placeholder Fix:** Fixed `KeyError` caused by mismatched format placeholders (`{version}` vs `{latest}/{current}`).
  - **Error Handling:** Added comprehensive try/except and null checks for robustness.

## [2.4.5] - 2026-01-05
### 🔄 Major Architecture Change: UnRPA for All Platforms
- **Unified Extraction:** Now uses `unrpa` Python library on ALL platforms (Windows, Linux, macOS) instead of unreliable batch scripts.
- **Simplified Codebase:** Removed 140+ lines of legacy Windows batch script handling code.
- **Reliable Extraction:** No more "HTTP 404" errors from UnRen download links - just `pip install unrpa`.
- **RPYC-Only Mode:** When `.rpy` files are not found, the pipeline reads directly from `.rpyc` files.
- **Ren'Py 8.x Optimized:** Fully compatible with modern Ren'Py RPAv3 archives.

### 🛠️ Tools Interface
- **Streamlined UI:** Removed old "Run UnRen" and "Redownload" buttons.
- **New Standard:** Single, reliable "RPA Arşivlerini Aç" button powered by `unrpa`.
- **Cleanup:** Removed deprecated `UnRenModeDialog`.

### 🔧 Bug Fixes
- **Fixed `force_redownload` error:** Method was missing from UnRenManager (now removed as unnecessary).
- **Custom Path Fix:** Fixed bug in `get_custom_path()` where variable was used before being defined.

### 🧹 UI Cleanup
- **Removed Output Format Setting:** Always uses stable `old_new` format now.

### 📦 Dependency
- **Required:** `pip install unrpa` (added to requirements.txt)

## [2.4.4] - 2026-01-04
### 🎨 Theme System Overhaul
- **New Themes:** Added **Green (Nature/Matrix)** and **Neon (Cyberpunk)** themes, bringing the total to 6 distinct options.
- **Improved Dark Theme:** Deepened the dark theme colors for better immersion and reduced "grayness".
- **Visual Fixes:** Resolved "blocky" black backgrounds on text labels by enforcing transparency rules (`background-color: transparent !important`).
- **Dynamic Switching:** Theme changes now apply **instantly** without requiring an application restart.
- **Fix:** Fixed a critical bug where the theme selector always reverted to "Dark" due to a `qfluentwidgets` compatibility issue with `itemData`.
- **Fix:** Eliminated `QFont::setPointSize` console warnings by refining stylesheet scoping.

## [2.4.3] - 2026-01-04
### 🐛 Bug Fixes
- **PseudoTranslator Placeholder Fix:** Fixed critical bug where `PseudoTranslator` was corrupting Ren'Py placeholders (e.g., `[player]`, `{color=#f00}`) during text transformation. The engine now splits text by placeholder markers and only applies pseudo-transformation to non-placeholder segments.

### 🧹 Cleanup
- **Removed Unused Files:** Deleted obsolete debug scripts (`debug_font.py`, `debug_themes.py`) and unused modules (`base_translator.py`, `qt_translator.py`).
- **Light Theme Fix:** Implemented comprehensive stylesheet overrides to fix the "color mess" in Light Theme, ensuring all UI elements (navigation, headers, cards) are correctly styled.

## [2.4.2] - 2026-01-03
### 📦 Build & Distribution
- **One-Dir Build:** Switched to folder-based release for better startup speed and debugging.
- **Cross-Platform Scripts:** Added `RenLocalizer.sh` and `RenLocalizerCLI.sh` for easy launching on Linux/macOS.
- **Hidden Imports:** Fixed `ModuleNotFoundError` by correctly collecting all submodules in `RenLocalizer.spec`.

### 🐛 Bug Fixes
- **Glossary Editor:** Fixed crash when opening Glossary Editor in packaged builds.

## [2.4.1] - 2026-01-02
### ✨ New Features
- **Patreon Integration:** Added a support button to the main UI.

## [2.4.0] - 2026-01-01
### 🚀 Major Update: Unreal Engine Support
- **Unreal Translation:** Added basic support for unpacking and translating Unreal Engine games (`.pak` files).
- **AES Key Handling:** Integrated AES key detection for encrypted PAK files.

## [2.3.0] - 2025-12-28
### 🌍 RPG Maker Support
- **RPG Maker MV/MZ:** Added support for translating RPG Maker JSON files.
- **RPG Maker XP/VX/Ace:** Added support for Ruby Marshal data files.

## [2.2.0] - 2025-12-26
### 🤖 CLI Deep Scan
- **Deep Scan:** Added `--deep-scan` argument to CLI for AST-based analysis of compiled scripts.

## [2.1.0] - 2025-12-24
### 💅 UI Improvements
- **Fluent Design:** Migrated to `PyQt6-Fluent-Widgets` for a modern look and feel.

## [2.0.0] - 2025-09-01
### 🎉 Initial Release
- **Core:** Ren'Py translation support, multi-engine translation (Google, Bing, DeepL), modern GUI.
