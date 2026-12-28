"""Nothing the interface offered before the 3.0.0 redesign may get lost.

``interface_inventory.json`` lists what the QML used at commit 6c223c4: every
backend member, every text and every web address. Whatever the pages stop using
has to be named here, with the reason.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QML = ROOT / "src" / "gui" / "qml"

MEMBER = re.compile(r"\b((?:appBackend|editorBackend|developerBackend)(?:\.(?:game|proxy|toolbox|glossary|legacy))?\.[A-Za-z_]\w*)")
TEXT = re.compile(r'(?:getTextWithDefault|getText|page\.t|\bt|\btr)\(\s*"([\w.]+)"')
ADDRESS = re.compile(r"https?://[\w./%#?=&-]+")

# Not used any more, on purpose: name -> why.
GONE: dict[str, str] = {
    "completion_hint_blocked": "completion_left_title says it beside the button that opens those lines",
    "completion_tooltip_left": "split into completion_left_*, so that reasons that did not happen are not listed",
    "appBackend.proxy": "only listened to its signals; the proxy settings read its members directly",
    "https://api.deepseek.com/v1": "an example address in a field DeepSeek users never saw",
    "dash_game": "the game's name is the headline of the Translate page",
    "dash_languages": "the two language names say it themselves",
    "dash_run_empty_title": "the empty run panel is gone; the page asks for a game instead",
    "dash_run_empty_desc": "see dash_run_empty_title",
    "factory_reset_subtitle": "repeated the title",
    "factory_reset_done_sub": "repeated the title",
    "glossary_dlg_source_placeholder": "an example under a field that already has a name",
    "glossary_dlg_target_placeholder": "see glossary_dlg_source_placeholder",
    "hy_mt2_active_badge": "hy_mt2_detected says it in a sentence",
    "hy_mt2_inactive_badge": "hy_mt2_not_detected says it in a sentence",
    "hy_mt2_info": "hy_mt2_detected says what the profile does",
    "hy_mt2_profile_label": "the row is named by hy_mt2_title",
    "local_llm_model_label": "label_ollama_model names the same field on both pages now",
    "local_llm_url_label": "label_ollama_url names the same field on both pages now",
    "local_llm_server_state_label": "the state is a sentence of its own (local_server_ready ...)",
    "settings_desc": "the tabs name what is inside",
    "settings_section_ai": "a tab now (subtab_ai)",
    "settings_section_ui": "a tab now (subtab_general)",
    "update_available_msg": "the title says it and the version stands under it",
}


def used(folder: Path) -> dict[str, list[str]]:
    source = "\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.rglob("*.qml")))
    return {"members": sorted(set(MEMBER.findall(source))), "texts": sorted(set(TEXT.findall(source))),
            "addresses": sorted(set(ADDRESS.findall(source)))}


def test_everything_the_old_interface_offered_is_still_there():
    before = json.loads((Path(__file__).parent / "interface_inventory.json").read_text(encoding="utf-8"))
    now = used(QML)
    lost = [f"{kind}: {name}" for kind in before for name in before[kind] if name not in now[kind] and name not in GONE]
    assert not lost, "The interface no longer offers:\n" + "\n".join(lost)


def test_the_list_of_removed_things_is_up_to_date():
    now = used(QML)
    back = [name for name in GONE if any(name in names for names in now.values())]
    assert not back, f"Listed as removed but in use: {back}"
