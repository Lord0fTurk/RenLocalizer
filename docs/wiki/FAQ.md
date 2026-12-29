![Questions and fixes][title-faq]

## ![][icon-shield-check] Does it change my game files?

It depends on the engine; see the engine's page. Saves are not touched. **Tools › Remove the translation** takes the translation out again. Keep a copy of the game before your first translation.

## ![][icon-languages] The game still opens in its old language

Ren'Py: **Tools › Language the game starts in**. Games with their own language menu also list it in their preferences.

## ![][icon-type] Letters show as squares or empty boxes

The game's font does not have your language's letters. Use the font tool of your engine: **Fix the font** (Ren'Py), **Repair fonts** (Unity), **Font check** and **Font for missing letters** (Godot), **Font of the translation** (RPG Maker). The two settings are in **Settings › Games**.

## ![][icon-triangle-alert] The game stops with an error

- Ren'Py: **Tools › Look for mistakes** shows the broken lines.
- Godot: [[The game does not start|Godot-Games]].
- Or remove the translation and [tell us](https://github.com/Lord0fTurk/RenLocalizer/issues).

## ![][icon-pencil-line] Some lines are still not translated

Names and sounds are often kept on purpose. Lines that would damage the game are kept in the original. After a run, **Correct these lines** opens the ones that were kept to protect the game. Everything can be edited on the [[Texts page|Texts-and-Glossary]].

## ![][icon-undo-2] How do I get back from the finished page?

**Back to the Translate page** at the top, or **Translate** in the menu. **Another game** starts over with a new one.

## ![][icon-hourglass] I stopped the run. Is it lost?

No. Finished lines are kept; press **Continue**.

## ![][icon-refresh-cw] I want to translate everything again

On the game's page open **Service and options** and choose **Translate everything again**.

## ![][icon-cpu] The AI refuses to translate

Commercial services filter adult content. A local model without such filters can help.

## ![][icon-monitor] Linux: the window does not open (GLX error)

```bash
QT_QUICK_BACKEND=software ./RenLocalizer.sh
```

## ![][icon-bug] How do I report a bug?

[Open an issue](https://github.com/Lord0fTurk/RenLocalizer/issues) with your system, the program's version and the text of the **Log** page (**Copy the log**).

## ![][icon-heart] How can I support the project?

Star the repository, tell others, or [support on Patreon](https://www.patreon.com/cw/LordOfTurk).

[title-faq]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/title-faq.svg
[icon-shield-check]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-shield-check.svg
[icon-languages]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-languages.svg
[icon-type]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-type.svg
[icon-triangle-alert]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-triangle-alert.svg
[icon-pencil-line]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-pencil-line.svg
[icon-undo-2]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-undo-2.svg
[icon-hourglass]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-hourglass.svg
[icon-refresh-cw]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-refresh-cw.svg
[icon-cpu]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-cpu.svg
[icon-monitor]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-monitor.svg
[icon-bug]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-bug.svg
[icon-heart]: https://raw.githubusercontent.com/wiki/Lord0fTurk/RenLocalizer/images/icon-heart.svg
