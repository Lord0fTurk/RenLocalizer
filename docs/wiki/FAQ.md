# Questions and fixes

## Does it change my game files?

It depends on the engine; see the engine's page. Saves are not touched. **Tools › Remove the translation** takes the translation out again. Keep a copy of the game before your first translation.

## The game still opens in its old language

Ren'Py: **Tools › Language the game starts in**. Games with their own language menu also list it in their preferences.

## Letters show as squares or empty boxes

The game's font does not have your language's letters. Use the font tool of your engine: **Fix the font** (Ren'Py), **Repair fonts** (Unity), **Font check** and **Font for missing letters** (Godot), **Font of the translation** (RPG Maker). The two settings are in **Settings › Games**.

## The game stops with an error

- Ren'Py: **Tools › Look for mistakes** shows the broken lines.
- Godot: [[The game does not start|Godot-Games]].
- Or remove the translation and [tell us](https://github.com/Lord0fTurk/RenLocalizer/issues).

## Some lines are still not translated

Names and sounds are often kept on purpose. Lines that would damage the game are kept in the original. After a run, **Correct these lines** opens the ones that were kept to protect the game. Everything can be edited on the [[Texts page|Texts-and-Glossary]].

## How do I get back from the finished page?

**Back to the Translate page** at the top, or **Translate** in the menu. **Another game** starts over with a new one.

## I stopped the run. Is it lost?

No. Finished lines are kept; press **Continue**.

## I want to translate everything again

On the game's page open **Service and options** and choose **Translate everything again**.

## The AI refuses to translate

Commercial services filter adult content. A local model without such filters can help.

## Linux: the window does not open (GLX error)

```bash
QT_QUICK_BACKEND=software ./RenLocalizer.sh
```

## How do I report a bug?

[Open an issue](https://github.com/Lord0fTurk/RenLocalizer/issues) with your system, the program's version and the text of the **Log** page (**Copy the log**).

## How can I support the project?

Star the repository, tell others, or [support on Patreon](https://www.patreon.com/cw/LordOfTurk).
