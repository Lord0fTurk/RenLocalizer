# -*- coding: utf-8 -*-
"""Everything the app shows about a selected game, for the interface and the CLI. Never writes."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict

import src.games.registry as registry

logger = logging.getLogger(__name__)


def describe_game(path: str, config: Any, override: str = "") -> Dict[str, Any]:
    """Which engine the game at *path* fits, and what its module says about it.

    ``ok`` means exactly one engine fits and this build can translate it;
    ``problem`` then names what is still needed. Otherwise ``notices`` say why
    not, and ``matches`` lists the engines to choose from.
    """
    info: Dict[str, Any] = {
        "ok": False, "path": path or "", "run_path": path or "", "name": "", "game_type": "", "engine_label": "",
        "engine_version": "", "problem": "", "matches": [], "facts": [], "notices": [], "launcher": "",
        "game_version": "", "tl_mode": False, "tl_languages": [], "tl_author_languages": [], "output": "", "tip": [],
    }
    if not path:
        return info
    try:
        return _fill(info, path, config, override)
    except Exception:  # anything a damaged game can make an engine raise: the caller may be a Qt slot
        logger.warning("The game at %s could not be read", path, exc_info=True)
        info["notices"] = [_notice("game_unreadable",
                                   "This game's files could not be read. One of them may be damaged.")]
        return info


def _fill(info: Dict[str, Any], path: str, config: Any, override: str) -> Dict[str, Any]:
    found = registry.detect_game(path, override)
    if not found:
        engine = registry.known_unsupported(path)
        info["notices"].append(
            _notice("game_unsupported", "{engine} games are not supported.", engine) if engine else
            _notice("game_not_recognized", "No supported game was found in this folder."))
        return info
    info["matches"] = [{"type": match.game_type, "label": match.label} for match in found]
    if len(found) > 1:
        info["notices"].append(_notice("game_several", "This folder fits more than one engine. Choose the right one."))
        return info

    match = found[0]
    identity = {"game_type": match.game_type, "engine_label": match.label, "engine_version": match.version,
                "problem": match.problem, "path": path}
    info.update(identity, name=match.root.name)
    if match.problem:
        info["notices"].append(_notice(match.problem, ""))
    if match.problem == "game_problem_platform":
        return info  # the engine's library is missing: nothing of it can be loaded
    if not registry.is_available(match.game_type):
        info["notices"].append(_notice(
            "game_not_available", "This is a {engine} game. This version cannot translate it yet.", match.label))
        return info
    module = registry.load_module(match.game_type)
    run_path = module.run_path(Path(path), match.root)
    details = module.inspect(run_path, config)
    if "tl_languages" not in details:
        details["tl_languages"] = module.translated_languages(run_path, config)
    # Some problems only show once the game is opened: encrypted files behind a plain directory.
    problem = match.problem or details.get("problem", "")
    identity["problem"] = problem
    notices = []
    if problem and not solved_by_option(module, config, problem):
        notices.append(_notice(problem, ""))
    return {**info, **details, **identity, "run_path": str(run_path), "notices": notices + details.get("notices", [])}


def solved_by_option(module: Any, config: Any, problem: str) -> bool:
    """The user already gave what a ``Detection.problem`` asks for (a key, for example)."""
    return any(option.required_when == problem and module.option_value(config, option) for option in module.options())


def _notice(key: str, default: str, engine: str = "") -> Dict[str, str]:
    return {"level": "warn", "key": key, "default": default, "engine": engine}
