"""Where every module went in the 3.0.0 reorganisation: old module -> new module.

The single record of the move: tests/test_layout.py fails while a file is still
at an old path, which catches copies left behind after a manual upload.

    python scripts/move_map.py --list-deletions   # what to delete on GitHub
"""

from __future__ import annotations

import sys


def _group(old: str, new: str, names: str) -> dict[str, str]:
    return {f"{old}.{name}": f"{new}.{name}" for name in names.split()}


MOVES: dict[str, str] = {
    **_group("src.core", "src.games.renpy.extract",
             "parser parser_rules rpyc_reader deep_extraction literal_usage call_rules marked_strings "
             "formatter_rules output_formatter text_filter pyparse_grammar tl_parser"),
    **_group("src.core.pipeline", "src.games.renpy.extract", "extraction validating"),
    **_group("src.core.pipeline", "src.games.renpy.write", "saving backup"),
    **_group("src.core", "src.games.renpy.write",
             "runtime_hook_template runtime_coverage exporter numbered_choices"),
    **_group("src.utils", "src.games.renpy.archive", "rpa_parser unrpa_adapter extraction_ledger unrpyc_adapter"),
    **_group("src.tools", "src.games.renpy.tools",
             "renpy_lint font_helper font_injector external_tm glossary_extractor"),
    "src.tools.glossary_extractor.extractor": "src.games.renpy.tools.glossary_extractor.extractor",
    **_group("src.core", "src.games.renpy", "syntax_guard tag_structure project_info"),
    "src.core.editor.project": "src.games.renpy.editor_files",
    **_group("src.core.translators", "src.translation", "base factory google manager nvidia router services"),
    **_group("src.core", "src.translation", "ai_translator ai_prompts local_llm_server proxy_manager exceptions"),
    "src.core.glossary_manager": "src.glossary.glossary_manager",
    "src.utils.data_transfer": "src.glossary.data_transfer",
    **_group("src.core.editor", "src.editor", "store checks"),
    **_group("src.core.pipeline", "src.pipeline", "translating constants base signals"),
    # Split: the shared run is src.pipeline.runner, the Ren'Py part its session.
    "src.core.pipeline.orchestrator": "src.games.renpy.session",
    **_group("src.core", "src.pipeline", "diagnostics run_state estimate"),
    "src.tools.lang_scripts": "src.fonts.lang_scripts",
    # Split: the Ren'Py patterns went to src.games.renpy.constants.
    "src.core.constants": "src.translation.constants",
    # Removed facades; their names are imported from where they live.
    "src.core.translator": "src.translation",
    "src.core.translation_pipeline": "src.pipeline",
    # Packages.
    "src.core.translators": "src.translation",
    "src.core.pipeline": "src.pipeline",
    "src.core.editor": "src.editor",
    "src.core": "src",
    "src.tools": "src.games.renpy.tools",
}


# Old folders that no longer exist at all: delete them whole.
_GONE_FOLDERS = ("src.core", "src.tools")


def deletions() -> list[str]:
    """Paths of the old layout, as they appear in the repository."""
    folders = [old.replace(".", "/") + "/" for old in _GONE_FOLDERS]
    files = [old.replace(".", "/") + ".py" for old in MOVES
             if old not in _GONE_FOLDERS and not old.startswith(tuple(f + "." for f in _GONE_FOLDERS))]
    return sorted(folders + files)


if __name__ == "__main__":
    if sys.argv[1:] != ["--list-deletions"]:
        sys.exit("usage: python scripts/move_map.py --list-deletions")
    print("\n".join(deletions()))
