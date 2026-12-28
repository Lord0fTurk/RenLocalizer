"""Isolated JS AST reader for native-parser crash containment on Windows."""
from __future__ import annotations

import json
import sys

from .js_ast_extractor import JavaScriptAstAuditExtractor


def _answer(extractor: JavaScriptAstAuditExtractor, mode: str, source: str) -> bytes:
    if mode == "spans":
        spans, _engine = extractor.extract_safe_sink_spans_from_source(source)
        payload: object = [list(item) for item in spans]
    elif mode == "validate":
        valid, errors = extractor.validate_syntax_from_source(source)
        payload = {"valid": valid, "errors": errors}
    else:
        entries, _engine = extractor.extract_safe_sink_entries_from_source(source)
        payload = entries
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _serve(extractor: JavaScriptAstAuditExtractor) -> int:
    """Requests "<mode> <length>\\n<source>" until the input closes; answers "<length>\\n<json>"."""
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    while header := stdin.readline():
        mode, length = header.split()
        source = stdin.read(int(length)).decode("utf-8", errors="replace")
        answer = _answer(extractor, mode.decode("ascii"), source)
        stdout.write(f"{len(answer)}\n".encode("ascii") + answer)
        stdout.flush()
    return 0


def main() -> int:
    args = sys.argv[1:]
    extractor = JavaScriptAstAuditExtractor()
    if "--serve" in args:
        return _serve(extractor)
    mode = "spans" if "--spans" in args else "validate" if "--validate" in args else "entries"
    source = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    sys.stdout.buffer.write(_answer(extractor, mode, source))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
