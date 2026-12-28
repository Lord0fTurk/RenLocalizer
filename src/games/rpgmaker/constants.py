# -*- coding: utf-8 -*-
"""Values the readers and writers share."""

# The lines of one message box travel as one text, so the engine sees the whole sentence.
SAFE_INTERNAL_MERGE = "\n|||RPGMSEP_I|||\n"
# ...and are told apart again here, also when an engine rewrote the separator a little.
REGEX_INTERNAL_MERGE = (r"\s*\n*\s*\|\|\|RPGMSEP_I\|\|\|\s*\n*\s*|"
                        r"\s*\n*\s*[?\[(\{【⟦]\s*_\s*[iI]\s*_\s*[?\])\}】⟧]\s*\n*\s*|"
                        r"\s*\uE003\s*")

TRANSLATOR_RECURSION_MAX_DEPTH = 50
