"""The crash logger must not be able to crash the app itself."""

import ast
from pathlib import Path

RUN_PY = Path(__file__).resolve().parent.parent / "run.py"


def test_faulthandler_never_dumps_other_threads():
    """On Windows faulthandler also fires for exceptions COM handles itself.

    With all_threads (the default) it then walks the frames of threads that are
    still running, without the GIL, and dies with an access violation.
    """
    calls = [
        node for node in ast.walk(ast.parse(RUN_PY.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "faulthandler.enable"
    ]
    assert calls
    for call in calls:
        options = {kw.arg: ast.unparse(kw.value) for kw in call.keywords}
        assert options.get("all_threads") == "False", ast.unparse(call)
