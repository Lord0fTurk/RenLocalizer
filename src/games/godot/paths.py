# -*- coding: utf-8 -*-
"""Godot's virtual res:// paths."""
from __future__ import annotations


def sanitize_godot_path(res_path: str) -> str:
    """*res_path* with forward slashes and the res:// prefix."""
    clean = res_path.replace("\\", "/").strip()
    return clean if clean.startswith("res://") else "res://" + clean.lstrip("/")


def res_to_relative_path(res_path: str) -> str:
    """``res://a/b.tscn`` -> ``a/b.tscn``"""
    return sanitize_godot_path(res_path)[len("res://"):]
