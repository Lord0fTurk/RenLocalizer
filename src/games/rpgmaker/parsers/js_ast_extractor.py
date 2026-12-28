"""
Audit-only JavaScript AST extractor for player-visible string candidates.
"""
from __future__ import annotations

import ast
import logging
import re
from dataclasses import dataclass
from collections import Counter
from typing import Any, Iterable

logger = logging.getLogger(__name__)

from .js_tokenizer import JSStringTokenizer, _TREE_SITTER_LOCK
from src.games.rpgmaker.file_ops import read_text_file

try:
    from tree_sitter import Language, Parser
    import tree_sitter_javascript
except ImportError:  # pragma: no cover - exercised through fallback behavior
    Language = None
    Parser = None
    tree_sitter_javascript = None


AuditEntry = tuple[str, str, str]


@dataclass(frozen=True, slots=True)
class JavaScriptAuditCandidate:
    """A scored JS audit candidate."""

    path: str
    text: str
    tag: str
    score: int
    bucket: str


class JavaScriptAstAuditExtractor:
    """Extract likely player-visible strings from raw JS using AST context."""

    MIN_TRANSLATABLE_SCORE = 3
    HIGH_CONFIDENCE_SCORE = 8
    MEDIUM_CONFIDENCE_SCORE = 5
    POSITIVE_CALLEE_HINTS = {
        "printloadingerror",
        "printerror",
        "addtext",
        "drawtext",
        "sethelptext",
        "sethelpwindowitem",
        # Additional known UI-text sinks
        "drawitemname",
        "drawactorname",
        "settext",
        "$gamemessage.add",  # Core MV/MZ message display
        "$gamemessage.setspeakername",
        "$gamemessage.setchoices",
    }
    NEGATIVE_CALLEE_HINTS = {
        "imagemanager.load",
        "audiomanager.play",
        "soundmanager.play",
        "pluginmanager.parameters",
        "storagemanager",
        "require",
        "console.log",
        "console.warn",
        "console.error",
        "eval",
        "json.parse",
        "json.stringify",
        "datamanager.loaddatafile",
    }
    POSITIVE_KEY_HINTS = {
        "title",
        "text",
        "message",
        "description",
        "desc",
        "help",
        "label",
        "caption",
        "header",
        "footer",
        "hint",
        "tooltip",
        "summary",
        "command",
    }
    NEGATIVE_KEY_HINTS = {
        "file",
        "filename",
        "filepath",
        "path",
        "dir",
        "directory",
        "symbol",
        "bgm",
        "bgs",
        "me",
        "se",
        "switch",
        "switchid",
        "variable",
        "variableid",
        "image",
        "img",
        "icon",
        "picture",
        "face",
        "character",
        "tileset",
        "animation",
        "motion",
        "pose",
        "sampleimg",
        "asset",
        "url",
        "id",
        "key",
        "code",
        "locale",
    }
    SAFE_SINK_CALL_HINTS = {
        "showtext",
        "showchoices",
        "addcommand",
        "addtext",
        "drawtext",
        "sethelptext",
        "sethelpwindowitem",
        "setcaption",
        "setlabel",
        "setdescription",
        "settitle",
        "alert",
        "confirm",
        "prompt",
        "$gamemessage.add",
        "$gamemessage.setspeakername",
        "$gamemessage.setchoices",
    }
    _NON_UI_LOWER_WORDS = frozenset({
        "top", "bottom", "left", "right", "center", "middle",
        "width", "height", "normal", "bold", "italic", "solid",
        "hidden", "visible", "block", "inline", "flex", "grid",
        "static", "fixed", "relative", "absolute",
    })
    SAFE_SINK_TEXT_HINTS = {
        "text",
        "message",
        "caption",
        "label",
        "title",
        "description",
        "help",
        "tooltip",
    }

    def __init__(self) -> None:
        self._tokenizer = JSStringTokenizer()
        with _TREE_SITTER_LOCK:
            self._language = self._build_language()
            self._parser = Parser(self._language) if self._language is not None and Parser is not None else None

    @property
    def engine_name(self) -> str:
        """Return the currently active extraction engine."""
        return "tree_sitter" if self._parser is not None else "tokenizer_fallback"

    def extract_text(self, file_path: str) -> tuple[list[AuditEntry], str]:
        """Extract audit-only string candidates from a JS file."""
        candidates, engine = self.extract_audit_candidates(file_path)
        return [(item.path, item.text, item.tag) for item in candidates], engine

    def extract_audit_candidates(self, file_path: str) -> tuple[list[JavaScriptAuditCandidate], str]:
        """Extract scored audit candidates from a JS file."""
        content, _ = read_text_file(file_path)
        return self.extract_audit_candidates_from_source(content)

    def extract_text_from_source(self, js_code: str) -> tuple[list[AuditEntry], str]:
        """Extract audit-only string candidates from JS source."""
        candidates, engine = self.extract_audit_candidates_from_source(js_code)
        return [(item.path, item.text, item.tag) for item in candidates], engine

    def extract_safe_sink_entries_from_source(self, js_code: str) -> tuple[list[AuditEntry], str]:
        """Extract strings only from semantically safe JS sinks."""
        with _TREE_SITTER_LOCK:
            return self._extract_safe_sink_entries_unlocked(js_code)

    def extract_safe_sink_spans_from_source(
        self, js_code: str
    ) -> tuple[list[tuple[int, int, str, str]], str]:
        """Extract (char_start, char_end, text, quote_char) spans from safe JS sinks."""
        with _TREE_SITTER_LOCK:
            return self._extract_safe_sink_spans_unlocked(js_code)

    def validate_syntax_from_source(self, js_code: str) -> tuple[bool, list[str]]:
        """Validate JS syntax using non-recursive TreeCursor under _TREE_SITTER_LOCK."""
        if not js_code or not js_code.strip():
            return True, []
        if self._parser is None:
            return True, []

        with _TREE_SITTER_LOCK:
            tree = self._parser.parse(js_code.encode("utf-8"))
            if not tree.root_node.has_error:
                return True, []

            error_locs: list[str] = []
            cursor = tree.root_node.walk()
            while len(error_locs) < 3:
                current = cursor.node
                if current.is_error or current.is_missing:
                    error_locs.append(f"line {current.start_point[0] + 1}, col {current.start_point[1]}")
                if current.has_error and cursor.goto_first_child():
                    continue
                while not cursor.goto_next_sibling():
                    if not cursor.goto_parent():
                        return False, error_locs
            return False, error_locs

    @staticmethod
    def _build_byte_to_char_map(js_code: str) -> list[int]:
        byte_to_char: list[int] = []
        for char_idx, ch in enumerate(js_code):
            byte_to_char.extend([char_idx] * len(ch.encode("utf-8")))
        byte_to_char.append(len(js_code))
        return byte_to_char

    def _is_safe_sink_with_context(
        self,
        node: Any,
        text_value: str,
        source_bytes: bytes,
        js_code: str,
        char_start: int,
    ) -> bool:
        if not self._is_safe_sink_string(node, text_value, source_bytes):
            return False
        if self._tokenizer._is_in_comparison(js_code, char_start):
            return False
        if self._tokenizer._is_in_regex_constructor(js_code, char_start):
            return False
        if self._tokenizer._is_in_string_raw_template(js_code, char_start):
            return False
        if self._tokenizer._is_in_path_constructor(js_code, char_start):
            return False
        if self._tokenizer._is_in_code_constructor(js_code, char_start):
            return False
        if self._tokenizer._is_in_data_wrapper(js_code, char_start):
            return False
        if self._tokenizer._is_in_separator_helper(js_code, char_start, text_value):
            return False
        return True

    def _extract_safe_sink_spans_unlocked(
        self, js_code: str
    ) -> tuple[list[tuple[int, int, str, str]], str]:
        if not js_code.strip():
            return [], self.engine_name

        if self._parser is None:
            return [], self.engine_name

        source_bytes = js_code.encode("utf-8")
        tree = self._parser.parse(source_bytes)
        byte_to_char = self._build_byte_to_char_map(js_code)

        spans: list[tuple[int, int, str, str]] = []
        seen_starts: set[int] = set()

        for node in self._iter_string_nodes(tree.root_node):
            raw_text = source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore")
            if not raw_text:
                continue
            text_value = self._decode_string_value(source_bytes, node)
            char_start = byte_to_char[node.start_byte] if node.start_byte < len(byte_to_char) else len(js_code)
            char_end = byte_to_char[node.end_byte] if node.end_byte < len(byte_to_char) else len(js_code)

            if not self._is_safe_sink_with_context(node, text_value, source_bytes, js_code, char_start):
                continue
            if char_start in seen_starts:
                continue
            seen_starts.add(char_start)

            if node.type == "template_string":
                quote = "`"
            else:
                quote = raw_text[0] if raw_text[0] in ('"', "'") else '"'
            spans.append((char_start, char_end, text_value, quote))

        return spans, self.engine_name

    def _extract_safe_sink_entries_unlocked(self, js_code: str) -> tuple[list[AuditEntry], str]:
        if not js_code.strip():
            return [], self.engine_name

        if self._parser is None:
            return self._extract_safe_strings_with_tokenizer(js_code), self.engine_name

        source_bytes = js_code.encode("utf-8")
        tree = self._parser.parse(source_bytes)
        byte_to_char = self._build_byte_to_char_map(js_code)

        entries: list[AuditEntry] = []
        seen_paths: set[str] = set()

        for node in self._iter_string_nodes(tree.root_node):
            text_value = self._decode_string_value(source_bytes, node)
            char_start = byte_to_char[node.start_byte] if node.start_byte < len(byte_to_char) else len(js_code)
            if not self._is_safe_sink_with_context(node, text_value, source_bytes, js_code, char_start):
                continue

            path = f"@SAFE{node.start_point.row}:{node.start_point.column}"
            if path in seen_paths:
                continue

            seen_paths.add(path)
            entries.append((path, text_value, "js_safe_sink"))

        return entries, self.engine_name

    def extract_audit_candidates_from_source(
        self,
        js_code: str,
    ) -> tuple[list[JavaScriptAuditCandidate], str]:
        """Extract scored audit-only string candidates from JS source."""
        with _TREE_SITTER_LOCK:
            return self._extract_audit_candidates_unlocked(js_code)

    def _extract_audit_candidates_unlocked(self, js_code: str) -> tuple[list[JavaScriptAuditCandidate], str]:
        if not js_code.strip():
            return [], self.engine_name

        if self._parser is None:
            return self._extract_with_tokenizer(js_code), self.engine_name

        source_bytes = js_code.encode("utf-8")
        tree = self._parser.parse(source_bytes)

        entries: list[JavaScriptAuditCandidate] = []
        seen_paths: set[str] = set()

        for node in self._iter_string_nodes(tree.root_node):
            text_value = self._decode_string_value(source_bytes, node)
            if not text_value or not text_value.strip():
                continue

            score = self._score_string_candidate(node, text_value, source_bytes)
            if score < self.MIN_TRANSLATABLE_SCORE:
                continue

            path = f"@AST{node.start_point.row}:{node.start_point.column}"
            if path in seen_paths:
                continue

            seen_paths.add(path)
            entries.append(
                JavaScriptAuditCandidate(
                    path=path,
                    text=text_value,
                    tag="js_ast_candidate",
                    score=score,
                    bucket=self._bucket_for_score(score),
                )
            )

        return entries, self.engine_name

    def summarize_candidates(
        self,
        candidates: Iterable[JavaScriptAuditCandidate],
        engine: str,
    ) -> dict[str, Any]:
        """Summarize audit candidates into confidence buckets and write readiness."""
        candidate_list = list(candidates)
        bucket_counts = Counter(candidate.bucket for candidate in candidate_list)
        high_count = bucket_counts.get("high", 0)
        medium_count = bucket_counts.get("medium", 0)
        low_count = bucket_counts.get("low", 0)
        total_count = sum(bucket_counts.values())

        if total_count == 0:
            write_readiness = "none"
        elif engine != "tree_sitter":
            write_readiness = "unsupported"
        elif high_count > 0 and low_count == 0:
            write_readiness = "promising"
        elif high_count > 0 or medium_count > 0:
            write_readiness = "review"
        else:
            write_readiness = "unsafe"

        return {
            "confidence_buckets": dict(bucket_counts),
            "write_readiness": write_readiness,
            "top_score": max((candidate.score for candidate in candidate_list), default=None),
        }

    def _extract_with_tokenizer(self, js_code: str) -> list[JavaScriptAuditCandidate]:
        strings = self._tokenizer.extract_translatable_strings(js_code)
        return [
            JavaScriptAuditCandidate(
                path=f"@TOK{index}",
                text=value,
                tag="js_tokenizer_candidate",
                score=self.MIN_TRANSLATABLE_SCORE,
                bucket="heuristic",
            )
            for index, (_start, _end, value, _quote) in enumerate(strings)
        ]

    def _extract_safe_strings_with_tokenizer(self, js_code: str) -> list[AuditEntry]:
        logger.warning(
            "tree_sitter unavailable — safe-sink check skipped, no JS strings extracted for safety"
        )
        return []

    def _build_language(self) -> Any | None:
        """Build tree-sitter language for JavaScript AST analysis."""
        if Language is None or tree_sitter_javascript is None:
            return None
        try:
            return Language(tree_sitter_javascript.language())
        except Exception as e:
            logger.debug(f"Tree-sitter language build failed: {e}")
            return None

    def _iter_string_nodes(self, node: Any) -> Iterable[Any]:
        # TreeCursor walks deep plugin trees without materializing children at
        # every level. Node.children can overflow a Windows worker's C stack.
        cursor = node.walk()
        while True:
            current = cursor.node
            if current.type == "string":
                yield current
            elif current.type == "template_string":
                if not any(child.type == "template_substitution" for child in current.named_children):
                    yield current
            if cursor.goto_first_child():
                continue
            while not cursor.goto_next_sibling():
                if not cursor.goto_parent():
                    return

    def _decode_string_value(self, source_bytes: bytes, node: Any) -> str:
        raw_text = source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")
        if node.type == "template_string":
            return raw_text[1:-1]

        try:
            import warnings

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                return ast.literal_eval(raw_text)
        except (SyntaxError, ValueError):
            return raw_text[1:-1] if len(raw_text) >= 2 else raw_text

    def _score_string_candidate(self, node: Any, text_value: str, source_bytes: bytes) -> int:
        stripped = text_value.strip()
        if not stripped:
            return -99

        score = 0

        if len(stripped) >= 8:
            score += 1
        if " " in stripped:
            score += 2
        if any(char in stripped for char in ".!?:;"):
            score += 1
        if any(ord(char) > 127 for char in stripped):
            score += 1

        if self._tokenizer._is_technical_string(stripped):
            score -= 4

        if self._is_pair_key(node) or self._is_subscript_key(node):
            return -99

        pair_key = self._get_pair_value_key(node, source_bytes)
        if pair_key:
            score += self._score_key_hint(pair_key)

        assignment_key = self._get_assignment_target_key(node, source_bytes)
        if assignment_key:
            score += self._score_key_hint(assignment_key)

        callee_name, arg_index = self._get_call_context(node, source_bytes)
        if callee_name:
            lower_callee = callee_name.lower()
            if any(hint in lower_callee for hint in self.NEGATIVE_CALLEE_HINTS):
                score -= 6
            if any(hint in lower_callee for hint in self.POSITIVE_CALLEE_HINTS):
                score += 5
            if lower_callee.endswith("addcommand"):
                if arg_index == 0:
                    score += 5   # label — player-visible menu text
                elif arg_index == 1:
                    score -= 8   # symbol — technical identifier
                elif arg_index == 3:
                    score += 2   # ext — sometimes player-visible (plugin-dependent)
                else:
                    score -= 4
            if lower_callee.endswith("printloadingerror"):
                if arg_index in (0, 1):
                    score += 6
            if lower_callee.endswith("$gamemessage.add"):
                score += 6

        if self._has_ancestor(node, "return_statement"):
            score += 2

        if self._has_ancestor(node, "import_statement") or self._has_ancestor(node, "export_statement"):
            score -= 8

        return score

    def _bucket_for_score(self, score: int) -> str:
        if score >= self.HIGH_CONFIDENCE_SCORE:
            return "high"
        if score >= self.MEDIUM_CONFIDENCE_SCORE:
            return "medium"
        return "low"

    def _is_comparison_binary(self, node: Any, source_bytes: bytes) -> bool:
        if node is None or node.type != "binary_expression":
            return False
        op_node = node.child_by_field_name("operator")
        if op_node is None:
            return False
        op = source_bytes[op_node.start_byte : op_node.end_byte].decode("utf-8", errors="ignore").strip()
        return op in {"==", "===", "!=", "!==", "<", "<=", ">", ">="}

    def _is_safe_sink_string(self, node: Any, text_value: str, source_bytes: bytes) -> bool:
        stripped = text_value.strip()
        if not stripped:
            return False

        if self._tokenizer._is_technical_string(stripped):
            return False

        if node.parent is not None and self._is_comparison_binary(node.parent, source_bytes):
            return False

        callee_name, arg_index = self._get_call_context(node, source_bytes)
        if callee_name is not None:
            normalized_callee = callee_name.lower()
            if any(hint in normalized_callee for hint in self.SAFE_SINK_CALL_HINTS):
                if arg_index == 0:
                    return self._looks_textual_candidate(stripped, allow_ui_label=True)
                if normalized_callee.endswith("addcommand") and arg_index == 1:
                    return False
            if normalized_callee.endswith("setvalue") and arg_index == 1:
                return self._looks_textual_candidate(stripped, allow_ui_label=False)
            return False

        pair_key = self._get_pair_value_key(node, source_bytes)
        if pair_key and self._is_positive_text_key(pair_key):
            return self._looks_textual_candidate(stripped)

        assignment_key = self._get_assignment_target_key(node, source_bytes)
        if assignment_key and self._is_positive_text_key(assignment_key):
            return self._looks_textual_candidate(stripped)

        variable_name = self._get_variable_declarator_name(node, source_bytes)
        if variable_name and self._is_positive_text_key(variable_name):
            return self._looks_textual_candidate(stripped)

        return False

    def _is_positive_text_key(self, key_name: str) -> bool:
        normalized = key_name.lower()
        if normalized in self.NEGATIVE_KEY_HINTS:
            return False
        return any(hint in normalized for hint in self.SAFE_SINK_TEXT_HINTS)

    def _looks_textual_candidate(self, text_value: str, *, allow_ui_label: bool = False) -> bool:
        stripped = text_value.strip()
        if not stripped:
            return False
        if any(ord(char) > 127 for char in stripped):
            return any(ch.isalnum() for ch in stripped)
        if len(stripped) >= 4 and " " in stripped:
            return True
        if any(mark in stripped for mark in ("!", "?", ".", ":", ";")) and len(stripped) >= 4:
            return True
        if allow_ui_label:
            if stripped in self._NON_UI_LOWER_WORDS:
                return False
            if re.fullmatch(r"[A-Za-z][A-Za-z'\-]{1,30}", stripped):
                return True
        return False

    def _score_key_hint(self, key_name: str) -> int:
        lower_key = key_name.lower()
        if lower_key in self.NEGATIVE_KEY_HINTS:
            return -6
        if lower_key in self.POSITIVE_KEY_HINTS:
            return 4
        return 0

    def _is_pair_key(self, node: Any) -> bool:
        parent = node.parent
        if parent is None or parent.type != "pair":
            return False
        return parent.child_by_field_name("key") == node

    def _is_subscript_key(self, node: Any) -> bool:
        parent = node.parent
        if parent is None or parent.type != "subscript_expression":
            return False
        return parent.child_by_field_name("index") == node

    def _get_pair_value_key(self, node: Any, source_bytes: bytes) -> str | None:
        parent = node.parent
        if parent is None or parent.type != "pair":
            return None
        if parent.child_by_field_name("value") != node:
            return None
        key_node = parent.child_by_field_name("key")
        return self._node_text(key_node, source_bytes) if key_node is not None else None

    def _get_assignment_target_key(self, node: Any, source_bytes: bytes) -> str | None:
        current = node
        while current.parent is not None and current.parent.type in {"binary_expression", "parenthesized_expression"}:
            current = current.parent

        parent = current.parent
        if parent is None or parent.type != "assignment_expression":
            return None
        if parent.child_by_field_name("right") != current:
            return None
        left_node = parent.child_by_field_name("left")
        return self._extract_target_key(left_node, source_bytes)

    def _extract_target_key(self, node: Any, source_bytes: bytes) -> str | None:
        if node is None:
            return None
        if node.type in {"identifier", "property_identifier"}:
            return self._node_text(node, source_bytes)
        if node.type == "member_expression":
            property_node = node.child_by_field_name("property")
            return self._extract_target_key(property_node, source_bytes)
        if node.type == "subscript_expression":
            index_node = node.child_by_field_name("index")
            if index_node is None:
                return None
            if index_node.type == "string":
                return self._decode_string_value(source_bytes, index_node)
            return self._node_text(index_node, source_bytes)
        return None

    def _get_variable_declarator_name(self, node: Any, source_bytes: bytes) -> str | None:
        parent = node.parent
        if parent is None or parent.type != "variable_declarator":
            return None
        if parent.child_by_field_name("value") != node:
            return None
        name_node = parent.child_by_field_name("name")
        return self._node_text(name_node, source_bytes) if name_node is not None else None

    def _get_call_context(self, node: Any, source_bytes: bytes) -> tuple[str | None, int | None]:
        current = node
        while current.parent is not None and current.parent.type in {"binary_expression", "parenthesized_expression", "array"}:
            if current.parent.type == "binary_expression" and self._is_comparison_binary(current.parent, source_bytes):
                return None, None
            current = current.parent

        parent = current.parent
        if parent is None or parent.type != "arguments":
            return None, None

        call_expression = parent.parent
        if call_expression is None or call_expression.type != "call_expression":
            return None, None

        arg_nodes = list(parent.named_children)
        try:
            arg_index = arg_nodes.index(current)
        except ValueError:
            arg_index = None

        function_node = call_expression.child_by_field_name("function")
        return self._member_expression_name(function_node, source_bytes), arg_index

    def _member_expression_name(self, node: Any, source_bytes: bytes) -> str | None:
        if node is None:
            return None
        if node.type in {"identifier", "property_identifier", "this"}:
            return self._node_text(node, source_bytes)
        if node.type == "member_expression":
            object_node = node.child_by_field_name("object")
            property_node = node.child_by_field_name("property")
            object_name = self._member_expression_name(object_node, source_bytes)
            property_name = self._member_expression_name(property_node, source_bytes)
            if object_name and property_name:
                return f"{object_name}.{property_name}"
            return property_name or object_name
        return self._node_text(node, source_bytes)

    def _has_ancestor(self, node: Any, ancestor_type: str) -> bool:
        current = node.parent
        while current is not None:
            if current.type == ancestor_type:
                return True
            current = current.parent
        return False

    def _node_text(self, node: Any, source_bytes: bytes) -> str:
        raw_text = source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")
        if node.type == "string":
            return self._decode_string_value(source_bytes, node)
        return raw_text
