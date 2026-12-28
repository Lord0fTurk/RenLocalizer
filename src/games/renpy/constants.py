# -*- coding: utf-8 -*-
"""Ren'Py syntax and the names of the files RenLocalizer writes into a game."""

# ============================================================================
# REN'PY SYNTAX SHARED BY THE PARSER AND THE TL READER
# ============================================================================

_STR = r"""(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')"""
# Arguments in brackets, two levels deep; brackets inside strings do not count.
SAY_ARGUMENTS_PATTERN = (
    r"""\((?:[^()"']|""" + _STR + r"""|\((?:[^()"']|""" + _STR + r""")*\))*\)"""
)
# A speaker written as an expression: Character("???", kind=eve) "Hello." or chars[0] "Hello."
# _(), __(), ___() and _p() only mark a string, they never speak.
SPEAKER_CALL_PATTERN = (
    r"""(?!_{1,3}p?\s*\()[A-Za-z_][\w.]*(?:""" + SAY_ARGUMENTS_PATTERN + r"""|\[(?:[^\[\]"']|""" + _STR + r""")+\])"""
)
# What may follow the text of a say statement.
SAY_CLAUSES_PATTERN = (
    r"""(?:\s*(?:nointeract\b|(?:with|at)\s+[^\s(#]+(?:\((?:[^()]|\([^()]*\))*\))?|id\s+\w+|"""
    + SAY_ARGUMENTS_PATTERN + r"""))*"""
)

# ============================================================================
# FILES RENLOCALIZER WRITES INTO game/
# ============================================================================
# Re-scanning these on the next run sent their comments and docstrings
# (Turkish/English helper text) to the translator and skewed source-language
# detection, so source scanners must skip them (.rpy and compiled .rpyc).
import re as _re

_GENERATED_SCRIPT_RE = _re.compile(
    r"^(?:zzz_renlocalizer_runtime|zzz_renlocalizer_font|zzz_rl_numbered_choices|zzz_[a-z0-9_\-]+_language|zz_rl_exported_.+)\.rpym?c?$",
    _re.IGNORECASE,
)


def is_renlocalizer_generated_script(file_name: str) -> bool:
    """True for scripts RenLocalizer itself generates inside the game folder."""
    return bool(_GENERATED_SCRIPT_RE.match(file_name or ""))
