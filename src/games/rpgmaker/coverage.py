# -*- coding: utf-8 -*-
"""The report of which texts of a game are reached and which are not."""
from __future__ import annotations

import json
import os
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from src.games.rpgmaker.file_ops import safe_write
from src.games.rpgmaker.parser_factory import get_parser
from src.games.rpgmaker.parsers.plain_text_parser import SUPPORTED_TEXT_FILENAMES


class CoverageMixin:
    RAW_JS_AUDIT_EXCLUDED_DIRS = {"libs"}
    RAW_JS_AUDIT_EXCLUDED_FILES = {"plugins.js"}
    RAW_JS_AUDIT_TOP_SAMPLE_LIMIT = 8

    def analyze_project_coverage(self, project_path: str) -> Dict[str, Any]:
        """Analyze which safe and audit-only text surfaces exist in a project."""
        data_dir = self._find_data_dir(project_path)
        if not data_dir:
            raise FileNotFoundError(f"Data folder not found under project path: {project_path}")

        collected_files = self._collect_files(data_dir)
        coverage_report = self._build_coverage_report(project_path, data_dir, collected_files)
        self._emit_coverage_audit(coverage_report)

        coverage_report_path = self.settings.get("coverage_report_path")
        if coverage_report_path:
            self._write_coverage_report(coverage_report, coverage_report_path)

        return coverage_report

    def _build_coverage_report(self, project_path: str, data_dir: str, collected_files: List[str]) -> Dict[str, Any]:
        """Build a coverage report for known text surfaces and audit-only JS files."""
        normalized_project_path = os.path.normpath(project_path)
        collected_set = {os.path.normpath(path) for path in collected_files}

        collected_by_extension: Dict[str, int] = {}
        for file_path in collected_files:
            extension = os.path.splitext(file_path)[1].lower() or "<no_ext>"
            collected_by_extension[extension] = collected_by_extension.get(extension, 0) + 1

        safe_text_files = self._collect_safe_text_files(data_dir)
        raw_js_files = self._collect_raw_js_audit_files(data_dir)
        raw_js_candidates: List[Dict[str, Any]] = []
        total_raw_js_candidates = 0
        raw_js_engines: Dict[str, int] = {}
        raw_js_bucket_totals: Counter[str] = Counter()
        raw_js_readiness: Counter[str] = Counter()
        raw_js_promising_files: List[str] = []

        for js_path in raw_js_files:
            entries, engine, audit_meta = self._extract_entries_for_audit(js_path)
            raw_js_engines[engine] = raw_js_engines.get(engine, 0) + 1
            raw_js_bucket_totals.update(audit_meta.get("confidence_buckets", {}))
            write_readiness = audit_meta.get("write_readiness")
            if write_readiness:
                raw_js_readiness.update([write_readiness])
            if not entries:
                continue

            relative_path = self._to_relative_project_path(normalized_project_path, js_path)
            total_raw_js_candidates += len(entries)
            raw_js_candidates.append({
                "path": relative_path,
                "engine": engine,
                "candidate_entries": len(entries),
                "confidence_buckets": audit_meta.get("confidence_buckets", {}),
                "write_readiness": write_readiness,
                "top_score": audit_meta.get("top_score"),
                "samples": [text[:120] for _path, text, _tag in entries[:3]],
            })
            if write_readiness == "promising":
                raw_js_promising_files.append(relative_path)

        raw_js_candidates.sort(key=lambda item: (-item["candidate_entries"], item["path"]))

        return {
            "project_path": normalized_project_path,
            "data_dir": os.path.normpath(data_dir),
            "collected": {
                "total_files": len(collected_files),
                "by_extension": collected_by_extension,
                "files": [
                    self._to_relative_project_path(normalized_project_path, path)
                    for path in sorted(collected_set)
                ],
            },
            "safe_text_surfaces": {
                "supported_filenames": sorted(SUPPORTED_TEXT_FILENAMES),
                "collected": [
                    self._to_relative_project_path(normalized_project_path, path)
                    for path in sorted(safe_text_files)
                    if os.path.normpath(path) in collected_set
                ],
                "missed": [
                    self._to_relative_project_path(normalized_project_path, path)
                    for path in sorted(safe_text_files)
                    if os.path.normpath(path) not in collected_set
                ],
            },
            "custom_surfaces": {
                "detected": self._custom_surface_counts(collected_files),
            },
            "raw_js_audit": {
                "total_files": len(raw_js_files),
                "engines": raw_js_engines,
                "confidence_buckets": dict(raw_js_bucket_totals),
                "write_readiness": dict(raw_js_readiness),
                "promising_files": sorted(raw_js_promising_files),
                "files_with_candidates": len(raw_js_candidates),
                "candidate_entries": total_raw_js_candidates,
                "files": raw_js_candidates,
            },
        }

    def _collect_raw_js_audit_files(self, data_dir: str) -> List[str]:
        """Collect engine/plugin JS files for audit-only coverage checks."""
        js_dir = self._find_js_dir(data_dir)
        if not js_dir:
            return []

        audit_files: List[str] = []
        for root, dirs, files in os.walk(js_dir):
            dirs[:] = [name for name in dirs if name.lower() not in self.RAW_JS_AUDIT_EXCLUDED_DIRS]
            relative_root = os.path.relpath(root, js_dir).replace("\\", "/")

            for filename in files:
                if not filename.lower().endswith(".js"):
                    continue
                if filename.lower() in self.RAW_JS_AUDIT_EXCLUDED_FILES:
                    continue

                relative_path = filename if relative_root == "." else f"{relative_root}/{filename}"
                lower_relative_path = relative_path.lower()
                lower_filename = filename.lower()

                if lower_relative_path.startswith("plugins/") or lower_filename.startswith("rpg_") or lower_filename == "main.js":
                    audit_files.append(os.path.join(root, filename))

        audit_files.sort()
        return audit_files

    def _find_js_dir(self, data_dir: str) -> Optional[str]:
        """Find the JS directory associated with a data directory."""
        project_root = os.path.dirname(data_dir)
        js_dir = self._find_child_case_insensitive(project_root, "js", must_be_dir=True)
        if js_dir:
            return js_dir
        return self._find_child_case_insensitive(os.path.dirname(project_root), "js", must_be_dir=True)

    def _extract_entries_for_audit(
        self,
        file_path: str,
    ) -> Tuple[List[Tuple[str, str, str]], str, Dict[str, Any]]:
        """Extract entries for coverage auditing without affecting the main pipeline."""
        if file_path.lower().endswith(".js"):
            candidates, engine = self.js_ast_audit_extractor.extract_audit_candidates(file_path)
            filtered_candidates = [
                candidate
                for candidate in candidates
                if self._should_keep_extracted_text(candidate.text)
            ]
            summary = self.js_ast_audit_extractor.summarize_candidates(filtered_candidates, engine)
            return (
                [(item.path, item.text, item.tag) for item in filtered_candidates],
                engine,
                summary,
            )

        parser = get_parser(file_path, self.settings)
        if not parser:
            return [], "none", {"confidence_buckets": {}, "write_readiness": "none", "top_score": None}

        try:
            entries = parser.extract_text(file_path)
        except Exception as error:
            self.logger.warning(f"Coverage audit skipped {os.path.basename(file_path)}: {error}")
            return [], "parser", {"confidence_buckets": {}, "write_readiness": "none", "top_score": None}

        filtered_entries = [
            (path, text, tag)
            for path, text, tag in entries
            if self._should_keep_extracted_text(text)
        ]
        return (
            filtered_entries,
            "parser",
            {
                "confidence_buckets": {"parser": len(filtered_entries)} if filtered_entries else {},
                "write_readiness": "unsupported" if filtered_entries else "none",
                "top_score": None,
            },
        )

    def _emit_coverage_audit(self, coverage_report: Dict[str, Any]) -> None:
        """Log a compact coverage summary for visibility."""
        collected = coverage_report.get("collected", {})
        safe_text = coverage_report.get("safe_text_surfaces", {})
        custom_surfaces = coverage_report.get("custom_surfaces", {})
        raw_js = coverage_report.get("raw_js_audit", {})

        self.log_message.emit(
            "info",
            (
                "Coverage audit: "
                f"{collected.get('total_files', 0)} collected surfaces "
                f"{collected.get('by_extension', {})}"
            ),
        )

        if safe_text.get("collected"):
            self.log_message.emit(
                "info",
                f"Coverage audit: safe text files in pipeline -> {', '.join(safe_text['collected'])}"
            )

        if safe_text.get("missed"):
            self.log_message.emit(
                "warning",
                f"Coverage audit: safe text files still missed -> {', '.join(safe_text['missed'])}"
            )

        if custom_surfaces.get("detected"):
            formatted_custom = ", ".join(
                f"{self.CUSTOM_SURFACE_KEYS.get(key, key)}={value}"
                for key, value in custom_surfaces["detected"].items()
            )
            self.log_message.emit(
                "info",
                f"Coverage audit: custom surfaces -> {formatted_custom}"
            )

        candidate_files = raw_js.get("files", [])
        raw_js_engines = raw_js.get("engines", {})
        if raw_js_engines:
            self.log_message.emit(
                "info",
                f"Coverage audit: raw JS engines -> {raw_js_engines}",
            )
        raw_js_buckets = raw_js.get("confidence_buckets", {})
        if raw_js_buckets:
            self.log_message.emit(
                "info",
                f"Coverage audit: raw JS confidence buckets -> {raw_js_buckets}",
            )
        raw_js_readiness = raw_js.get("write_readiness", {})
        if raw_js_readiness:
            self.log_message.emit(
                "info",
                f"Coverage audit: raw JS write readiness -> {raw_js_readiness}",
            )
        if candidate_files:
            top_candidates = candidate_files[:self.RAW_JS_AUDIT_TOP_SAMPLE_LIMIT]
            formatted = ", ".join(
                (
                    f"{item['path']} [{item.get('engine', 'unknown')}/"
                    f"{item.get('write_readiness', 'unknown')}] ({item['candidate_entries']})"
                )
                for item in top_candidates
            )
            self.log_message.emit(
                "info",
                (
                    "Coverage audit: raw JS candidate surfaces -> "
                    f"{raw_js.get('candidate_entries', 0)} entries across "
                    f"{raw_js.get('files_with_candidates', 0)} files. Top: {formatted}"
                ),
            )
        promising_files = raw_js.get("promising_files", [])
        if promising_files:
            formatted_promising = ", ".join(promising_files[:self.RAW_JS_AUDIT_TOP_SAMPLE_LIMIT])
            self.log_message.emit(
                "info",
                f"Coverage audit: promising JS allowlist candidates -> {formatted_promising}",
            )

    def _write_coverage_report(self, coverage_report: Dict[str, Any], output_path: str) -> None:
        """Write a JSON coverage report to disk."""
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with safe_write(output_path, "w", encoding="utf-8") as handle:
            json.dump(coverage_report, handle, ensure_ascii=False, indent=2)

    def _to_relative_project_path(self, project_path: str, file_path: str) -> str:
        """Return a stable project-relative path for reports."""
        return os.path.relpath(file_path, project_path).replace("\\", "/")
