"""
Deterministic object-mapping extractor for safe RPG Maker JSON surfaces.
"""
from __future__ import annotations

import logging
import os
import re
from functools import lru_cache
from typing import Any, Callable, List, Sequence, Tuple

from .json_field_rules import (
    EventCommandRule,
    FieldRule,
    get_event_command_rule,
    get_field_rules_for_file,
    is_structured_json_file,
    get_context_selector_for_file,
)

logger = logging.getLogger(__name__)

ExtractionEntry = Tuple[str, str, str]
LegacyEventExtractor = Callable[[dict[str, Any], str, List[ExtractionEntry]], None]
LegacyScriptExtractor = Callable[[list[dict[str, Any]], str, int, List[ExtractionEntry]], None]
LegacyMZPluginExtractor = Callable[[list[dict[str, Any]], str, int, List[ExtractionEntry]], None]


_CALL_EVENT_ACTIVE = re.compile(r'"name"\s*:\s*"YEP_CallEvent"\s*,\s*"status"\s*:\s*true')


@lru_cache(maxsize=8)
def _plugins_js_enables_call_event(path: str, modified_ns: int) -> bool:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
        return bool(_CALL_EVENT_ACTIVE.search(handle.read()))


def _project_uses_call_event(data_file: str) -> bool:
    """True when the game next to *data_file* has the YEP_CallEvent plugin switched on."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(data_file))), "js", "plugins.js")
    try:
        return _plugins_js_enables_call_event(path, os.stat(path).st_mtime_ns)
    except OSError:
        return False


class StructuredJsonExtractor:
    """Extract only explicitly mapped player-visible JSON fields."""

    def __init__(
        self,
        escape_path_key: Callable[[str], str],
        is_safe_to_translate: Callable[[str, bool], bool],
        legacy_event_extractor: LegacyEventExtractor | None = None,
        legacy_script_extractor: LegacyScriptExtractor | None = None,
        legacy_mz_plugin_extractor: LegacyMZPluginExtractor | None = None,
        is_known_asset_identifier: Callable[[str], bool] | None = None,
        reset_event_context: Callable[[], None] | None = None,
    ) -> None:
        self._escape_path_key = escape_path_key
        self._is_safe_to_translate = is_safe_to_translate
        self._legacy_event_extractor = legacy_event_extractor
        self._legacy_script_extractor = legacy_script_extractor
        self._legacy_mz_plugin_extractor = legacy_mz_plugin_extractor
        self._is_known_asset_identifier = is_known_asset_identifier
        self._reset_event_context = reset_event_context

    def supports_file(self, file_path: str) -> bool:
        """Return True when structured object mapping is supported."""
        return is_structured_json_file(file_path)

    def extract(
        self,
        file_path: str,
        data: Any,
        entries: List[ExtractionEntry] | None = None,
    ) -> List[ExtractionEntry]:
        """Extract player-visible text with enriched context aliases."""
        if not self.supports_file(file_path):
            return []

        target_entries = entries if entries is not None else []
        self._current_context_map: dict[str, str] = {}
        self._calls_pages_by_number = _project_uses_call_event(file_path)
        
        # Pre-scan for identity fields if this is a top-level array file (e.g., Actors.json)
        selector = get_context_selector_for_file(file_path)
        if selector and isinstance(data, list):
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    name = item.get(selector)
                    if isinstance(name, str) and name.strip():
                        self._current_context_map[str(i)] = name

        # Map display name pre-scan
        if isinstance(data, dict) and "displayName" in data:
            self._current_context_map["ROOT"] = str(data["displayName"])

        for rule in get_field_rules_for_file(file_path):
            self._extract_rule_matches(data, (), rule, target_entries)

        basename = os.path.basename(file_path).lower()
        if basename == "commonevents.json":
            self._extract_common_events(data, target_entries)
        elif basename == "troops.json":
            self._extract_troop_pages(data, target_entries)
        elif basename.startswith("map") and basename.endswith(".json"):
            if isinstance(data, list):
                self._extract_event_list(data, "", target_entries)
            else:
                self._extract_map_events(data, target_entries)

        return target_entries

    def _get_context_for_path(self, path_parts: tuple[str, ...]) -> str:
        """Derive a human-readable context string from path parts and identity map."""
        if not path_parts:
            return self._current_context_map.get("ROOT", "")
            
        root_key = path_parts[0]
        if root_key in self._current_context_map:
            return self._current_context_map[root_key]
        return ""

    def _extract_rule_matches(
        self,
        node: Any,
        path_parts: tuple[str, ...],
        rule: FieldRule,
        entries: List[ExtractionEntry],
    ) -> None:
        self._walk_selector(node, path_parts, rule.selector, rule.tag, rule.is_dialogue, entries)

    def _walk_selector(
        self,
        node: Any,
        path_parts: tuple[str, ...],
        selector: Sequence[str | int],
        tag: str,
        is_dialogue: bool,
        entries: List[ExtractionEntry],
    ) -> None:
        if not selector:
            if isinstance(node, str) and node.strip() and self._is_safe_to_translate(node, is_dialogue):
                if self._is_known_asset_identifier and not is_dialogue and self._is_known_asset_identifier(node):
                    logger.debug(
                        "Structured extractor skipped asset-matching value %r at %s",
                        node, ".".join(path_parts),
                    )
                    return
                context = self._get_context_for_path(path_parts)
                final_tag = f"{tag} | {context}" if context else tag
                entries.append((".".join(path_parts), node, final_tag))
            return

        token = selector[0]
        rest = selector[1:]

        if token == "*":
            if isinstance(node, list):
                for index, child in enumerate(node):
                    self._walk_selector(child, path_parts + (str(index),), rest, tag, is_dialogue, entries)
            elif isinstance(node, dict):
                for key, child in node.items():
                    escaped_key = self._escape_path_key(str(key))
                    self._walk_selector(child, path_parts + (escaped_key,), rest, tag, is_dialogue, entries)
            return

        if isinstance(token, int):
            if isinstance(node, list) and 0 <= token < len(node):
                self._walk_selector(node[token], path_parts + (str(token),), rest, tag, is_dialogue, entries)
            return

        if isinstance(node, dict) and token in node:
            escaped_key = self._escape_path_key(token)
            self._walk_selector(node[token], path_parts + (escaped_key,), rest, tag, is_dialogue, entries)

    def _extract_map_events(self, data: Any, entries: List[ExtractionEntry]) -> None:
        if not isinstance(data, dict):
            return

        events = data.get("events")
        if not isinstance(events, list):
            return

        for event_index, event in enumerate(events):
            if not isinstance(event, dict):
                continue
            
            # Context: Event Name
            event_name = event.get("name")
            if event_name:
                self._current_context_map[f"events.{event_index}"] = str(event_name)

            pages = event.get("pages")
            if not isinstance(pages, list):
                continue
            self._extract_pages_with_priority(pages, event_index, entries)

    @staticmethod
    def _page_has_plugin_conditions(page: dict) -> bool:
        """Detect common comment-based plugin page conditions (<Page Condition>, if(...), etc.)."""
        commands = page.get("list")
        if not isinstance(commands, list):
            return False
        for cmd in commands:
            if not isinstance(cmd, dict) or cmd.get("code") not in (108, 408):
                continue
            params = cmd.get("parameters")
            if not isinstance(params, list) or not params or not isinstance(params[0], str):
                continue
            stripped = params[0].strip().lower()
            if stripped.startswith(("<", "@", "if(", "if (", "cond(", "condition:")):
                return True
        return False

    def _page_has_conditions(self, page: dict) -> bool:
        """Check if an event page has any engine or plugin condition that gates activation."""
        cond = page.get("conditions")
        if isinstance(cond, dict) and any(
            cond.get(key, False)
            for key in ("switch1Valid", "switch2Valid", "variableValid",
                         "selfSwitchValid", "actorValid", "itemValid")
        ):
            return True
        return self._page_has_plugin_conditions(page)

    def _extract_pages_with_priority(
        self, pages: list, parent_index: int, entries: List[ExtractionEntry],
        path_prefix: str = "",
    ) -> None:
        """Extract event pages respecting RPG Maker's page priority.

        RPG Maker evaluates pages from highest index downward.  The first
        page whose conditions are met wins.  A page with *no* conditions is
        always active and blocks all lower-index pages.

        Strategy: walk pages in reverse order.  Extract every conditional
        page, but stop after the first unconditional page (lower pages are
        unreachable at runtime and would waste API quota).

        Games with YEP_CallEvent run any page by number, so nothing is unreachable there.
        """
        for page_index in range(len(pages) - 1, -1, -1):
            page = pages[page_index]
            if not isinstance(page, dict):
                continue
            commands = page.get("list")
            if not isinstance(commands, list):
                continue
            if path_prefix:
                list_path = f"{path_prefix}.{page_index}.list"
            else:
                list_path = f"events.{parent_index}.pages.{page_index}.list"
            self._extract_event_list(commands, list_path, entries)
            if not self._calls_pages_by_number and not self._page_has_conditions(page):
                break  # unconditional page blocks all lower-index pages

    def _extract_common_events(self, data: Any, entries: List[ExtractionEntry]) -> None:
        if not isinstance(data, list):
            return

        for event_index, event in enumerate(data):
            if not isinstance(event, dict):
                continue
            
            # Context: Common Event Name
            ce_name = event.get("name")
            if ce_name:
                self._current_context_map[str(event_index)] = str(ce_name)

            commands = event.get("list")
            if not isinstance(commands, list):
                continue
            self._extract_event_list(commands, f"{event_index}.list", entries)

    def _extract_troop_pages(self, data: Any, entries: List[ExtractionEntry]) -> None:
        """Extract all troop battle event pages (troop pages trigger independently)."""
        if not isinstance(data, list):
            return

        for troop_index, troop in enumerate(data):
            if not isinstance(troop, dict):
                continue
            pages = troop.get("pages")
            if not isinstance(pages, list):
                continue
            for page_index, page in enumerate(pages):
                if not isinstance(page, dict):
                    continue
                commands = page.get("list")
                if not isinstance(commands, list):
                    continue
                self._extract_event_list(commands, f"{troop_index}.pages.{page_index}.list", entries)

    def _extract_event_list(self, commands: list[Any], list_path: str, entries: List[ExtractionEntry]) -> None:
        if self._reset_event_context is not None:
            self._reset_event_context()
        in_code_block = False
        has_face = False
        has_picture_bust = False
        index = 0
        while index < len(commands):
            command = commands[index]
            command_path = f"{list_path}.{index}" if list_path else str(index)
            if not isinstance(command, dict):
                index += 1
                continue

            code = command.get("code")
            if code == 101:
                params = command.get("parameters", [])
                has_face = bool(isinstance(params, list) and params and isinstance(params[0], str) and params[0].strip())
            elif code == 231:
                has_picture_bust = True
            elif code == 235:
                has_picture_bust = False

            if code in (108, 408):
                params = command.get("parameters", [])
                if isinstance(params, list) and params and isinstance(params[0], str):
                    text_lower = params[0].strip().lower()
                    if text_lower.startswith("<") and ">" in text_lower:
                        tag_content = text_lower.split(">", 1)[0]
                        if any(k in tag_content for k in ("eval", "code", "script", "setup", "action", "js ")):
                            in_code_block = not text_lower.startswith("</")
                    if in_code_block:
                        index += 1
                        continue
                if self._legacy_event_extractor is not None:
                    self._legacy_event_extractor(command, command_path, entries)
                index += 1
                continue

            if code == 355 and self._legacy_script_extractor is not None:
                merged_commands = [command]
                next_index = index + 1
                while next_index < len(commands):
                    candidate = commands[next_index]
                    if not isinstance(candidate, dict) or candidate.get("code") != 655:
                        break
                    merged_commands.append(candidate)
                    next_index += 1
                self._legacy_script_extractor(merged_commands, list_path, index, entries)
                index = next_index
                continue

            if code == 357 and self._legacy_mz_plugin_extractor is not None:
                merged_commands = [command]
                next_index = index + 1
                while next_index < len(commands):
                    candidate = commands[next_index]
                    if not isinstance(candidate, dict) or candidate.get("code") != 657:
                        break
                    merged_commands.append(candidate)
                    next_index += 1
                self._legacy_mz_plugin_extractor(merged_commands, list_path, index, entries)
                index = next_index
                continue

            if code in (111, 356) and self._legacy_event_extractor is not None:
                self._legacy_event_extractor(command, command_path, entries)
                index += 1
                continue

            if code in (655, 657):
                index += 1
                continue

            rule = get_event_command_rule(code) if isinstance(code, int) else None
            if rule is not None:
                self._extract_event_command_fields(
                    command,
                    command_path,
                    rule,
                    entries,
                    has_picture=(code == 401 and (has_face or has_picture_bust)),
                )

            index += 1

    def _extract_event_command_fields(
        self,
        command: dict[str, Any],
        command_path: str,
        rule: EventCommandRule,
        entries: List[ExtractionEntry],
        *,
        has_picture: bool = False,
    ) -> None:
        parameters = command.get("parameters")
        if not isinstance(parameters, list):
            return

        for target_path, value in self._resolve_parameter_targets(parameters, rule.parameter_path, ("parameters",)):
            if not isinstance(value, str) or not value.strip():
                continue
            if not self._is_safe_to_translate(value, rule.is_dialogue):
                continue

            # Derive context from parent path segments (e.g., events.1)
            path_parts = command_path.split('.')
            context = ""
            if len(path_parts) >= 2:
                # Try events.1 style
                context = self._current_context_map.get(f"{path_parts[0]}.{path_parts[1]}", "")
            if not context and path_parts:
                # Fallback to root index (CommonEvents style)
                context = self._current_context_map.get(path_parts[0], "")
            if not context:
                context = self._current_context_map.get("ROOT", "")

            base_tag = rule.tag
            if command.get("code") == 401:
                has_plugin_tag = any(
                    tok in value for tok in ("\\f[", "\\face[", "\\n<", "\\P[", "\\face_id", "\\face_name")
                )
                if has_picture or has_plugin_tag:
                    base_tag = f"{base_tag}/hasPicture"

            final_tag = f"{base_tag} | {context}" if context else base_tag
            entries.append((f"{command_path}.{'.'.join(target_path)}", value, final_tag))

    def is_allowed_structured_path(
        self,
        file_path: str,
        data: Any,
        path: str,
        *,
        translate_notes: bool = False,
    ) -> bool:
        """Return True when *path* points to an allowed structural slot in *data*."""
        if not path or not self.supports_file(file_path):
            return False

        # Note-tag paths
        for marker in (".@NOTETAG_", ".@NOTEBLOCK_", ".@NOTEINLINE_"):
            if marker in path:
                if not translate_notes:
                    return False
                base_path = path.split(marker, 1)[0]
                if base_path.rsplit(".", 1)[-1] != "note":
                    return False
                return isinstance(self._resolve_concrete_path(data, base_path), str)

        # FieldRule paths (DB & Map displayName)
        tokens = tuple(path.split("."))
        for rule in get_field_rules_for_file(file_path):
            if self._matches_selector(tokens, rule.selector):
                return isinstance(self._resolve_concrete_path(data, path), str)

        # Event command paths
        return self._matches_event_command_path(file_path, data, path)

    def _matches_selector(self, tokens: tuple[str, ...], selector: Sequence[str | int]) -> bool:
        if len(tokens) != len(selector):
            return False
        for tok, sel in zip(tokens, selector):
            if sel == "*":
                continue
            if isinstance(sel, int):
                if tok != str(sel):
                    return False
            elif tok != self._escape_path_key(str(sel)):
                return False
        return True

    def _resolve_concrete_path(self, node: Any, path: str) -> Any:
        current = node
        for part in path.split("."):
            if isinstance(current, list):
                if not part.isdigit():
                    return None
                idx = int(part)
                if idx < 0 or idx >= len(current):
                    return None
                current = current[idx]
            elif isinstance(current, dict):
                if part in current:
                    current = current[part]
                else:
                    return None
            else:
                return None
        return current

    def _matches_event_command_path(self, file_path: str, data: Any, path: str) -> bool:
        basename = os.path.basename(file_path).lower()
        parts = path.split(".")
        cmd_prefix: str | None = None
        rest_parts: list[str] = []

        if basename == "commonevents.json":
            # <idx>.list.<cmd_idx>.<rest>
            if len(parts) >= 4 and parts[0].isdigit() and parts[1] == "list" and parts[2].isdigit():
                cmd_prefix = ".".join(parts[:3])
                rest_parts = parts[3:]
        elif basename == "troops.json":
            # <troop_idx>.pages.<page_idx>.list.<cmd_idx>.<rest>
            if len(parts) >= 6 and parts[0].isdigit() and parts[1] == "pages" and parts[2].isdigit() and parts[3] == "list" and parts[4].isdigit():
                cmd_prefix = ".".join(parts[:5])
                rest_parts = parts[5:]
        elif basename.startswith("map") and basename.endswith(".json"):
            if isinstance(data, list):
                if len(parts) >= 2 and parts[0].isdigit():
                    cmd_prefix = parts[0]
                    rest_parts = parts[1:]
            elif len(parts) >= 6 and parts[0] == "events" and parts[1].isdigit() and parts[2] == "pages" and parts[3].isdigit() and parts[4] == "list" and parts[5].isdigit():
                cmd_prefix = ".".join(parts[:6])
                rest_parts = parts[6:]

        if not cmd_prefix or not rest_parts:
            return False

        cmd = self._resolve_concrete_path(data, cmd_prefix)
        if not isinstance(cmd, dict):
            return False
        code = cmd.get("code")
        if not isinstance(code, int):
            return False

        rest = ".".join(rest_parts)
        if code == 355 and (rest.startswith("parameters.0.@JS") or rest.startswith("@SCRIPTMERGE")):
            return True
        if code == 122 and rest.startswith("parameters.4.@JS"):
            return True
        if code == 356 and rest.startswith("parameters.0.@MVCMD"):
            return True
        if code in (357, 657) and len(rest_parts) >= 2 and rest_parts[0] == "parameters" and rest_parts[1].isdigit():
            return True
        if code in (108, 408) and rest == "parameters.0":
            return True
        if (code, rest) in ((402, "parameters.1"), (111, "parameters.3")):
            return isinstance(self._resolve_concrete_path(cmd, rest), str)

        rule = get_event_command_rule(code)
        if rule is None:
            return False
        expected_selector = ("parameters",) + rule.parameter_path
        if not self._matches_selector(tuple(rest_parts), expected_selector):
            return False
        return isinstance(self._resolve_concrete_path(cmd, rest), str)

    def _resolve_parameter_targets(
        self,
        node: Any,
        selector: Sequence[str | int],
        current_path: tuple[str, ...],
    ) -> List[Tuple[tuple[str, ...], Any]]:
        if not selector:
            return [(current_path, node)]

        token = selector[0]
        rest = selector[1:]

        if token == "*":
            if isinstance(node, list):
                results: List[Tuple[tuple[str, ...], Any]] = []
                for index, child in enumerate(node):
                    results.extend(self._resolve_parameter_targets(child, rest, current_path + (str(index),)))
                return results
            return []

        if isinstance(token, int):
            if isinstance(node, list) and 0 <= token < len(node):
                return self._resolve_parameter_targets(node[token], rest, current_path + (str(token),))
            return []

        if isinstance(node, dict) and token in node:
            escaped_key = self._escape_path_key(str(token))
            return self._resolve_parameter_targets(node[token], rest, current_path + (escaped_key,))

        return []
