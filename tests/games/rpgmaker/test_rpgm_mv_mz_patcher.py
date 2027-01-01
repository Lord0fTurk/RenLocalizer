"""Tests for non-destructive MV/MZ runtime patching, pipeline overlay saves, and editor integration."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


from shop import make_shop
from src.games.rpgmaker.parser_factory import get_parser
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.parsers.remtairy_js_ui_parser import RemtairyTextManagerUiParser
from src.games.rpgmaker.patcher import (
    PATCH_DIR_NAME,
    PATCH_PLUGIN_NAME,
    PatchManager,
    build_runtime_plugin_source,
    load_manifest,
    resolve_mv_mz_web_root,
)
from src.games.rpgmaker.validation import Validator


def _make_mv_project(root: Path) -> Path:
    www = root / "www"
    data = www / "data"
    loc = www / "loc"
    plugins = www / "js" / "plugins"
    data.mkdir(parents=True)
    loc.mkdir(parents=True)
    plugins.mkdir(parents=True)
    (root / "package.json").write_text(json.dumps({"name": "Sample", "main": "www/index.html"}), encoding="utf-8")
    (www / "js" / "rpg_core.js").write_text("// rpg_core\n", encoding="utf-8")

    (data / "System.json").write_text(
        json.dumps({"gameTitle": "Sample Game", "currencyUnit": "G", "locale": "en_US", "terms": {"commands": ["Fight"]}}),
        encoding="utf-8",
    )
    (data / "Map001.json").write_text(
        json.dumps(
            {
                "displayName": "Starting Village",
                "events": [
                    None,
                    {
                        "id": 1,
                        "name": "Villager",
                        "pages": [
                            {
                                "conditions": {"switch1Valid": False},
                                "list": [
                                    {"code": 101, "indent": 0, "parameters": ["", 0, 0, 2, "Elder"]},
                                    {"code": 401, "indent": 0, "parameters": ["Welcome, traveler!"]},
                                    {"code": 401, "indent": 0, "parameters": ["The road ahead is dark."]},
                                    {"code": 0, "indent": 0, "parameters": []},
                                ],
                            }
                        ],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    (loc / "RemDesc_EN.json").write_text(
        json.dumps({"skill_1_desc": {"text": ["Strikes an enemy with fire."]}}),
        encoding="utf-8",
    )
    (plugins / "CustomUI.js").write_text(
        'Window_Custom.prototype.refresh = function() { this.drawText("Quest Log", 0, 0, 120); };\n',
        encoding="utf-8",
    )
    (plugins / "RemtairyTextManager.js").write_text("// stub\n", encoding="utf-8")
    (www / "js" / "plugins.js").write_text(
        "var $plugins =\n"
        + json.dumps(
            [
                {"name": "RemtairyTextManager", "status": True, "description": "", "parameters": {"RemLanguage": "1"}},
                {"name": "CustomUI", "status": True, "description": "", "parameters": {"Title": "Quests"}},
            ]
        )
        + ";\n",
        encoding="utf-8",
    )
    return www


class MvMzPatcherTests(unittest.TestCase):
    def test_runtime_plugin_passes_js_validation_and_web_root_resolution(self) -> None:
        js_src = build_runtime_plugin_source()
        self.assertTrue(Validator.validate_js_syntax(js_src).is_valid)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mv_www = _make_mv_project(root / "mv_game")
            self.assertEqual(os.path.normpath(str(mv_www)), os.path.normpath(resolve_mv_mz_web_root(str(root / "mv_game"))))
            self.assertEqual(os.path.normpath(str(mv_www)), os.path.normpath(resolve_mv_mz_web_root(str(mv_www / "data"))))

            mz_root = root / "mz_game"
            (mz_root / "data").mkdir(parents=True)
            (mz_root / "js").mkdir(parents=True)
            (mz_root / "js" / "plugins.js").write_text("var $plugins = [];\n", encoding="utf-8")
            self.assertEqual(os.path.normpath(str(mz_root)), os.path.normpath(resolve_mv_mz_web_root(str(mz_root))))

            ruby_root = root / "ruby_game"
            (ruby_root / "Data").mkdir(parents=True)
            (ruby_root / "Data" / "Actors.rvdata2").write_bytes(b"\x04\x080")
            self.assertIsNone(resolve_mv_mz_web_root(str(ruby_root)))

    def test_patch_manager_lifecycle_stale_detection_and_clean_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            www = _make_mv_project(Path(tmp))
            map_path = www / "data" / "Map001.json"
            orig_map_bytes = map_path.read_bytes()
            plugins_js = www / "js" / "plugins.js"
            orig_plugins_text = plugins_js.read_text(encoding="utf-8")

            mgr = PatchManager(str(www))
            translated_bytes = b'{"displayName": "Baslangic Koyu"}'
            entry = mgr.write_overlay_file(str(map_path), translated_bytes)
            self.assertEqual(orig_map_bytes, map_path.read_bytes())

            font_src = Path(tmp) / "custom.ttf"
            font_src.write_bytes(b"FAKE_TTF")
            font_rel = mgr.install_font(str(font_src))
            ui_rel = mgr.write_ui_strings({"Stamina": "Dayanıklılık", "Back": "Back"})

            mgr.register_runtime_plugin()
            # Idempotent second registration keeps only one entry at index 0
            mgr.register_runtime_plugin()
            self.assertTrue(Validator.validate_js_syntax(plugins_js.read_text(encoding="utf-8")).is_valid)
            raw_plugins = plugins_js.read_text(encoding="utf-8")
            arr = json.loads(raw_plugins[raw_plugins.find("[") : raw_plugins.rfind("]") + 1])
            self.assertEqual(PATCH_PLUGIN_NAME, arr[0]["name"])
            self.assertEqual(1, sum(1 for item in arr if item.get("name") == PATCH_PLUGIN_NAME))
            self.assertTrue((www / "js" / "plugins" / f"{PATCH_PLUGIN_NAME}.js").is_file())

            mgr.finalize_manifest(
                {"data/Map001.json": entry},
                engine="mv",
                target_lang="tr",
                ui_strings_file=ui_rel,
                font_file=font_rel,
                font_family="CustomFont",
            )
            status = mgr.get_status()
            self.assertTrue(status.installed)
            self.assertEqual(1, status.file_count)
            self.assertEqual([], status.stale_files)
            self.assertTrue(status.has_font_override)

            # Mutating source Map001.json must flag stale_files
            map_path.write_text(orig_map_bytes.decode("utf-8") + "\n", encoding="utf-8")
            stale_status = mgr.get_status()
            self.assertEqual(["data/Map001.json"], stale_status.stale_files)

            # Uninstall must restore plugins.js array cleanly and delete runtime plugin + patch dir
            self.assertTrue(mgr.uninstall_patch())
            self.assertFalse(mgr.is_installed())
            self.assertFalse((www / PATCH_DIR_NAME).exists())
            self.assertFalse((www / "js" / "plugins" / f"{PATCH_PLUGIN_NAME}.js").exists())
            restored_text = plugins_js.read_text(encoding="utf-8")
            restored_arr = json.loads(restored_text[restored_text.find("[") : restored_text.rfind("]") + 1])
            orig_arr = json.loads(orig_plugins_text[orig_plugins_text.find("[") : orig_plugins_text.rfind("]") + 1])
            self.assertEqual(orig_arr, restored_arr)

    def test_pipeline_patch_mode_writes_overlay_without_touching_original_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            www = _make_mv_project(root)
            map_path = www / "data" / "Map001.json"
            loc_path = www / "loc" / "RemDesc_EN.json"
            custom_js_path = www / "js" / "plugins" / "CustomUI.js"

            orig_map = map_path.read_bytes()
            orig_loc = loc_path.read_bytes()
            orig_custom_js = custom_js_path.read_bytes()

            pipeline = make_shop(
                {
                    "project_path": str(root),
                    "target_lang": "tr",
                    "mv_mz_patch_mode": True,
                    "use_cache": False,
                    "backup_enabled": False,
                }
            )
            map_parser = get_parser(str(map_path), pipeline.settings)
            loc_parser = get_parser(str(loc_path), {"remtairy_language": "EN", **pipeline.settings})
            js_parser = JsonParser()

            map_entries = map_parser.extract_text(str(map_path))
            loc_entries = loc_parser.extract_text(str(loc_path))
            custom_entries = [("0.@JS0", "Quest Log", "plugin_ui")]

            parsed_files = {
                str(map_path): (map_parser, map_entries),
                str(loc_path): (loc_parser, loc_entries),
                str(custom_js_path): (js_parser, custom_entries),
            }
            results_map = {
                (str(map_path), "displayName"): "Başlangıç Köyü",
                (str(map_path), "events.1.pages.0.list.1.parameters.0"): "Hoş geldin, gezgin!",
                (str(loc_path), "skill_1_desc.text.0"): "Düşmana ateşle vurur.",
                (str(custom_js_path), "0.@JS0"): "Görev Günlüğü",
            }
            pipeline._save_translations(parsed_files, results_map)

            # Original files must be byte-for-byte intact
            self.assertEqual(orig_map, map_path.read_bytes())
            self.assertEqual(orig_loc, loc_path.read_bytes())
            self.assertEqual(orig_custom_js, custom_js_path.read_bytes())

            # Overlay and UI strings must hold translations
            mgr = PatchManager(str(www))
            self.assertTrue(mgr.is_installed())
            manifest = load_manifest(str(www))
            self.assertIsNotNone(manifest)
            self.assertIn("data/Map001.json", manifest.overlay)
            self.assertIn("loc/RemDesc_EN.json", manifest.overlay)
            self.assertIsNotNone(manifest.ui_strings_file)

            ov_map = json.loads(Path(mgr.get_overlay_path(str(map_path))).read_text(encoding="utf-8"))
            self.assertEqual("Başlangıç Köyü", ov_map["displayName"])
            self.assertEqual("Hoş geldin, gezgin!", ov_map["events"][1]["pages"][0]["list"][1]["parameters"][0])

            ov_loc = json.loads(Path(mgr.get_overlay_path(str(loc_path))).read_text(encoding="utf-8"))
            self.assertEqual("Düşmana ateşle vurur.", ov_loc["skill_1_desc"]["text"][0])

            ui_map = json.loads((www / manifest.ui_strings_file).read_text(encoding="utf-8"))
            self.assertEqual("Görev Günlüğü", ui_map["Quest Log"])

    def test_review_retry_preserves_other_translations_in_same_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            www = _make_mv_project(root)
            path = str(www / "data" / "Map001.json")
            pipeline = make_shop({
                "project_path": str(root), "target_lang": "tr", "mv_mz_patch_mode": True,
                "use_cache": False, "backup_enabled": False,
            })
            parser = get_parser(path, pipeline.settings)
            parsed = {path: (parser, parser.extract_text(path))}
            pipeline._save_translations(parsed, {
                (path, "displayName"): "Başlangıç Köyü",
                (path, "events.1.pages.0.list.1.parameters.0"): "Eski çeviri",
            })
            pipeline.settings["retry_review_only"] = True
            pipeline._save_translations(parsed, {
                (path, "events.1.pages.0.list.1.parameters.0"): "Yeni çeviri",
            })
            overlay = PatchManager(str(www)).get_overlay_path(path)
            translated = json.loads(Path(overlay).read_text(encoding="utf-8"))
            self.assertEqual(translated["displayName"], "Başlangıç Köyü")
            self.assertEqual(translated["events"][1]["pages"][0]["list"][1]["parameters"][0], "Yeni çeviri")




    def test_remtairy_js_ui_parser_extracts_active_lang_only_and_refuses_direct_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            www = _make_mv_project(root)
            tm_path = www / "js" / "plugins" / "RemtairyTextManager.js"
            tm_path.write_text(
                "\n".join(
                    [
                        "const RemLanguageEN = 1;",
                        'const HPNameEN = "Stamina";',
                        'const HPNameJP = "体力";',
                        'const StateTooltipEN = "\\\\C[27]%1 is stunned!\\nSkip turn.";',
                        'const AsiHelpEN = "\\\\}Hold SHIFT to adjust.\\n\\\\{Save specific."',
                        'const XParamNameEN = [\n"Accuracy",\n"Evasion"\n];',
                        'const XParamNameJP = [\n"命中率",\n"回避率"\n];',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            parser = RemtairyTextManagerUiParser(active_language="EN")
            entries = parser.extract_text(str(tm_path))
            by_key = {path: text for path, text, _tag in entries}
            self.assertNotIn("const.RemLanguageEN", by_key)
            self.assertNotIn("const.HPNameJP", by_key)
            self.assertEqual("Stamina", by_key["const.HPNameEN"])
            self.assertEqual("\\C[27]%1 is stunned!\nSkip turn.", by_key["const.StateTooltipEN"])
            self.assertEqual("\\}Hold SHIFT to adjust.\n\\{Save specific.", by_key["const.AsiHelpEN"])
            self.assertEqual("Accuracy", by_key["const.XParamNameEN.0"])
            self.assertEqual("Evasion", by_key["const.XParamNameEN.1"])
            self.assertTrue(all(tag == "system" for _p, _t, tag in entries))
            self.assertIsNone(parser.apply_translation(str(tm_path), {"const.HPNameEN": "Dayanıklılık"}))
            self.assertIn("Direct write disabled", parser.last_apply_error or "")

    def test_pipeline_collects_remtairy_js_ui_surfaces_and_populates_ui_strings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            www = _make_mv_project(root)
            tm_path = www / "js" / "plugins" / "RemtairyTextManager.js"
            misc_path = www / "js" / "plugins" / "RemtairyMisc.js"
            tm_path.write_text(
                "\n".join(
                    [
                        "const RemLanguageEN = 1;",
                        'const HPNameEN = "Stamina";',
                        'const EnemyDamageEN = "%1 takes %2 damage!";',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            misc_path.write_text(
                "Window_TitleCommand.prototype.makeCommandList = function() {\n"
                "  this.addCommand('Website', 'remWebsite');\n"
                "  this.addCommand('Discord', 'remDiscord');\n"
                "  this.addCommand('Exit', 'exitGame');\n"
                "};\n",
                encoding="utf-8",
            )
            orig_tm = tm_path.read_bytes()
            orig_misc = misc_path.read_bytes()

            pipeline = make_shop(
                {
                    "project_path": str(root),
                    "target_lang": "tr",
                    "mv_mz_patch_mode": True,
                    "plugin_js_ui_extraction": True,
                    "use_cache": False,
                    "backup_enabled": False,
                }
            )
            collected = pipeline._collect_files(str(www / "data"))
            norm_collected = {os.path.normcase(os.path.abspath(p)) for p in collected}
            self.assertIn(os.path.normcase(os.path.abspath(tm_path)), norm_collected)
            self.assertIn(os.path.normcase(os.path.abspath(misc_path)), norm_collected)
            self.assertEqual("EN", pipeline.settings.get("remtairy_language"))

            tm_parser = get_parser(str(tm_path), pipeline.settings)
            self.assertIsInstance(tm_parser, RemtairyTextManagerUiParser)
            tm_entries = tm_parser.extract_text(str(tm_path))
            misc_parser = get_parser(str(misc_path), pipeline.settings)
            misc_entries = misc_parser.extract_text(str(misc_path))
            self.assertTrue(any(t == "Website" for _p, t, _tag in misc_entries))

            parsed_files = {
                str(tm_path): (tm_parser, tm_entries),
                str(misc_path): (misc_parser, misc_entries),
            }
            results_map: dict[tuple[str, str], str] = {
                (str(tm_path), "const.HPNameEN"): "Dayanıklılık",
                (str(tm_path), "const.EnemyDamageEN"): "%1 %2 hasar aldı!",
            }
            for path_key, text, _tag in misc_entries:
                if text == "Website":
                    results_map[(str(misc_path), path_key)] = "Web Sitesi"
            pipeline._save_translations(parsed_files, results_map)

            # Original .js source files remain untouched
            self.assertEqual(orig_tm, tm_path.read_bytes())
            self.assertEqual(orig_misc, misc_path.read_bytes())

            manifest = load_manifest(str(www))
            self.assertIsNotNone(manifest)
            self.assertIsNotNone(manifest.ui_strings_file)
            ui_map = json.loads((www / manifest.ui_strings_file).read_text(encoding="utf-8"))
            self.assertEqual("Dayanıklılık", ui_map["Stamina"])
            self.assertEqual("%1 %2 hasar aldı!", ui_map["%1 takes %2 damage!"])
            self.assertEqual("Web Sitesi", ui_map["Website"])


    def test_runtime_plugin_node_vm_intercepts_urls_textmanager_and_window_ui(self) -> None:
        if not shutil.which("node"):
            self.skipTest("Node.js not installed")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Karryn's Prison"
            www = _make_mv_project(root)
            mgr = PatchManager(str(www))
            ov_loc = mgr.write_overlay_file(
                str(www / "loc" / "RemDesc_EN.json"),
                json.dumps({"skill_1_desc": {"text": ["Düşmana ateşle vurur."]}}).encode("utf-8"),
            )
            ov_sys = mgr.write_overlay_file(
                str(www / "data" / "System.json"),
                json.dumps({"gameTitle": "Örnek Oyun"}).encode("utf-8"),
            )
            ui_rel = mgr.write_ui_strings(
                {
                    "Stamina": "Dayanıklılık",
                    "%1 takes %2 damage!": "%1 %2 hasar aldı!",
                    "Website": "Web Sitesi",
                    "Accuracy": "İsabet",
                    "Line1\nLine2": "Satır1\nSatır2",
                    "Help detail": "Yardım detayı",
                    "Battle hit": "Savaş vuruşu",
                }
            )
            mgr.register_runtime_plugin()
            mgr.finalize_manifest(
                {"loc/RemDesc_EN.json": ov_loc, "data/System.json": ov_sys},
                engine="mv",
                target_lang="tr",
                ui_strings_file=ui_rel,
            )

            plugin_js_path = www / "js" / "plugins" / f"{PATCH_PLUGIN_NAME}.js"
            node_script = r"""
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const pluginPath = process.argv[1];
const wwwDir = process.argv[2];
const code = fs.readFileSync(pluginPath, 'utf8');

const xhrCalls = [];
function FakeXHR() {}
FakeXHR.prototype.open = function(method, url) { xhrCalls.push(url); };
FakeXHR.prototype.send = function() {};

const TextManager = {};
Object.defineProperties(TextManager, {
    isEnglish: { get() { return true; }, configurable: true },
    stamina: { get() { return 'Stamina'; }, configurable: true },
    damagedMsg: { get() { return '%1 takes %2 damage!'; }, configurable: true },
    bioLines: { get() { return ['Line1\nLine2', 'Untranslated']; }, configurable: true }
});
TextManager.basic = function(id) { return id === 2 ? 'Stamina' : 'Other'; };
TextManager.xparam = function(id) { return id === 0 ? 'Accuracy' : 'Other'; };

const recorded = { cmds: [], textEx: null, help: null, blog: null, promisePath: null };
const fakeFs = Object.create(fs);
Object.defineProperty(fakeFs, 'promises', {
    value: { readFile: async (p) => p },
    configurable: true,
    writable: true,
});

function Window_Base() {}
Window_Base.prototype.drawText = function(t) { return t; };
Window_Base.prototype.drawTextEx = function(t) { recorded.textEx = t; return t; };
Window_Base.prototype.convertEscapeCharacters = function(t) { return t; };
function Window_Command() {}
Window_Command.prototype.addCommand = function(name, sym) { recorded.cmds.push([name, sym]); };
function Window_Help() {}
Window_Help.prototype.setText = function(t) { recorded.help = t; };
function Window_BattleLog() {}
Window_BattleLog.prototype.addText = function(t) { recorded.blog = t; };
function Game_Message() {}
Game_Message.prototype.add = function(t) { return t; };
function Scene_Boot() {}
Scene_Boot.prototype.create = function() {};
Scene_Boot.prototype.start = function() {};

const baseUrl = 'file:///' + wwwDir.replace(/\\/g, '/').replace(/^\/?/, '');
const sandbox = {
    window: {
        location: {
            protocol: 'chrome-extension:',
            origin: 'chrome-extension://abcdefghijklmnop',
            pathname: '/www/index.html',
            href: 'chrome-extension://abcdefghijklmnop/www/index.html',
        },
        fetch: async (u) => ({ url: u }),
    },
    document: {
        currentScript: { src: baseUrl + '/js/plugins/RPGMLocalizer_Patch.js' },
        head: { appendChild() {} },
        createElement() { return {}; },
    },
    XMLHttpRequest: FakeXHR,
    require: (id) => (id === 'fs' ? fakeFs : require(id)),
    process: { platform: process.platform, cwd: () => path.dirname(wwwDir), mainModule: { filename: path.join(wwwDir, 'index.html') }, execPath: process.execPath },
    TextManager, Window_Base, Window_Command, Window_Help, Window_BattleLog, Game_Message, Scene_Boot,
    Map, Set, Object, Array, JSON, RegExp, String, Boolean, Error, setTimeout, decodeURIComponent, console,
};
sandbox.globalThis = sandbox;
vm.runInNewContext(code, sandbox);

const boot = new sandbox.Scene_Boot();
boot.create();
boot.start();

// Test XHR URL interception across relative, file:///, and same-origin chrome-extension://
new sandbox.XMLHttpRequest().open('GET', 'loc/RemDesc_EN.json');
new sandbox.XMLHttpRequest().open('GET', baseUrl + '/data/System.json?v=1');
new sandbox.XMLHttpRequest().open('GET', 'chrome-extension://abcdefghijklmnop/www/loc/RemDesc_EN.json');
new sandbox.XMLHttpRequest().open('GET', 'chrome-extension://otherext/www/data/System.json');
new sandbox.XMLHttpRequest().open('GET', 'loc/RemMap_EN.json');

// Exercise UI & TextManager hooks
const wb = new sandbox.Window_Base();
const wc = new sandbox.Window_Command();
const wh = new sandbox.Window_Help();
const wl = new sandbox.Window_BattleLog();
wc.addCommand('Website', 'remWebsite');
wb.drawTextEx('Line1\r\nLine2');
wh.setText('Help detail');
wl.addText('Battle hit');

fakeFs.promises.readFile(path.join(wwwDir, 'data', 'System.json')).then((resolvedPromPath) => {
    const out = {
        xhrCalls,
        isEnglish: sandbox.TextManager.isEnglish,
        stamina: sandbox.TextManager.stamina,
        damagedMsg: sandbox.TextManager.damagedMsg.replace('%1', 'Hero').replace('%2', '10'),
        bioLines: sandbox.TextManager.bioLines,
        basic2: sandbox.TextManager.basic(2),
        xparam0: sandbox.TextManager.xparam(0),
        recorded,
        resolvedPromPath: resolvedPromPath.replace(/\\/g, '/'),
        status: sandbox.window.__RPGMLocalizerPatchStatus,
    };
    setTimeout(() => {
        out.statusFileExists = fs.existsSync(path.join(wwwDir, 'rpgmlocalizer_patch', 'runtime_status.json'));
        if (out.statusFileExists) {
            out.statusFile = JSON.parse(fs.readFileSync(path.join(wwwDir, 'rpgmlocalizer_patch', 'runtime_status.json'), 'utf8'));
        }
        process.stdout.write(JSON.stringify(out));
    }, 500);
});
"""
            proc = subprocess.run(
                ["node", "-e", node_script, str(plugin_js_path), str(www)],
                capture_output=True,
                encoding="utf-8",
                timeout=120,
                check=False,
            )
            self.assertEqual(0, proc.returncode, msg=f"Node failed: {proc.stderr}")
            data = json.loads(proc.stdout)
            self.assertEqual(
                [
                    "rpgmlocalizer_patch/overlay/loc/RemDesc_EN.json",
                    "rpgmlocalizer_patch/overlay/data/System.json?v=1",
                    "rpgmlocalizer_patch/overlay/loc/RemDesc_EN.json",
                    "chrome-extension://otherext/www/data/System.json",
                    "loc/RemMap_EN.json",
                ],
                data["xhrCalls"],
            )
            self.assertIs(data["isEnglish"], True)
            self.assertEqual("Dayanıklılık", data["stamina"])
            self.assertEqual("Hero 10 hasar aldı!", data["damagedMsg"])
            self.assertEqual(["Satır1\nSatır2", "Untranslated"], data["bioLines"])
            self.assertEqual("Dayanıklılık", data["basic2"])
            self.assertEqual("İsabet", data["xparam0"])
            self.assertEqual([["Web Sitesi", "remWebsite"]], data["recorded"]["cmds"])
            self.assertEqual("Satır1\nSatır2", data["recorded"]["textEx"])
            self.assertEqual("Yardım detayı", data["recorded"]["help"])
            self.assertEqual("Savaş vuruşu", data["recorded"]["blog"])
            self.assertIn("rpgmlocalizer_patch/overlay/data/System.json", data["resolvedPromPath"])
            self.assertTrue(data["status"]["active"])
            self.assertGreaterEqual(data["status"]["textmanager_getters_wrapped"], 3)
            self.assertGreaterEqual(data["status"]["textmanager_methods_wrapped"], 2)
            self.assertGreater(data["status"]["ui_hits"], 0)
            self.assertIn("loc/RemDesc_EN.json", data["status"]["redirected_urls"])
            self.assertTrue(data["statusFileExists"])
            self.assertTrue(data["statusFile"]["active"])
            self.assertEqual(data["status"]["ui_hits"], data["statusFile"]["ui_hits"])
            self.assertEqual(mgr.read_runtime_diagnostics(), (True, ["loc/RemMap_EN.json"]))
            mgr.finalize_manifest({}, engine="mv", target_lang="tr")
            self.assertEqual(mgr.read_runtime_diagnostics(), (False, []))


if __name__ == "__main__":
    unittest.main()
