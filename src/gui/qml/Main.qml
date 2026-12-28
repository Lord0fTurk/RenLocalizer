// The window: the top bar, the pages, the dialogs and what the backend's signals do.
// It opens small (most people translate one game) and keeps the size it was given;
// pages use the room of a larger window.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Window
import "components"
import "pages"
import "dialogs"

ApplicationWindow {
    id: root
    title: appBackend.uiTrigger, (isTranslating && pageDashboard.runStep === 1 ? Math.round(pageDashboard.progressBar.value * 100) + "% - " : "")
        + appBackend.getTextWithDefault("app_title", "RenLocalizer") + " (" + appBackend.version + ")"

    // The last size, or less on a screen that is smaller
    width: Math.min(appBackend.windowWidth, Screen.desktopAvailableWidth || 860)
    height: Math.min(appBackend.windowHeight, (Screen.desktopAvailableHeight || 720) - 40)
    minimumWidth: Math.min(760, Screen.desktopAvailableWidth || 760)
    minimumHeight: Math.min(600, (Screen.desktopAvailableHeight || 640) - 40)
    visible: false // show() Python tarafından çağrılır

    Material.theme: Theme.themeMode === "daylight" ? Material.Light : Material.Dark
    Material.accent: Theme.accent
    Material.primary: Theme.primary

    color: Theme.bg

    // Persian: every row, anchor and control runs the other way round
    LayoutMirroring.enabled: appBackend.rightToLeft
    LayoutMirroring.childrenInherit: true



    // ── State & Navigasyon ────────────────────────────────────────────────
    property int    navIndex:        0 // 0: Dashboard, 1: Settings, 2: Logs, 3: Toolbox
    property bool   isTranslating:   false
    property string currentStage:    "idle"
    property string stageCustomName: ""
    // Wall-clock start and first count of the translating stage, for the time left
    property double runStartMs: 0
    property int runStartCount: 0
    property int    totalLines:      0
    property int    translatedLines: 0
    property real   successRate:     0.0
    property string outputPath:      ""
    property bool   statsVisible:    false

    // ── Evrensel Dil Adı ve Kodu Çözümleyici (Undefined Bugfix) ──────────
    function getLangText(modelData, model) {
        var n = ""
        var c = ""
        if (typeof model !== "undefined" && model && model.name !== undefined) {
            n = model.name
            c = model.code !== undefined ? model.code : ""
        } else if (typeof modelData !== "undefined" && modelData) {
            if (modelData.name !== undefined) n = modelData.name
            else if (typeof modelData === "string") n = modelData
            if (modelData.code !== undefined) c = modelData.code
        }
        if (!n || n === "undefined") n = "Auto-detect"
        if (c && c !== "auto" && c !== "undefined") return n + " (" + c + ")"
        return n
    }

    // ── Başlangıç ─────────────────────────────────────────────────────────
    function syncLanguageFields() {
        pageDashboard.targetLangCombo.sync()
        pageDashboard.sourceLangCombo.sync()
    }

    Component.onCompleted: {
        if (appBackend.legacy.ask) importOldAppsDialog.open()
        var last = appBackend.getLastProjectPath()
        if (last && last.length > 0)
            pageDashboard.projectPathField.text = last
        appBackend.refreshProjectInfo()

        syncLanguageFields()

        Theme.themeMode = appBackend.getCurrentThemeMode()
        Theme.accentPreset = appBackend.getCurrentAccentPreset()

        appBackend.checkForUpdates(false)
    }

    // ── Backend Sinyalleri ────────────────────────────────────────────────
    Connections {
        target: appBackend

        function onThemeModeChanged(mode) {
            Theme.themeMode = mode
        }

        function onAccentPresetChanged(preset) {
            Theme.accentPreset = preset
        }

        function onLogMessage(level, message) {
            appendLog(level, message)
        }

        function onProgressChanged(current, total, text) {
            // Only the translating stage reports lines, and the bar shows exactly their
            // share: 20 of 275 lines is 7%. The stages before it end at 2% and saving
            // starts at 99%, so the bar never runs back.
            if (total > 0) pageDashboard.progressBar.value = Math.max(0.02, Math.min(0.99, current / total))
            pageDashboard.progressLabel.done = current
            pageDashboard.progressLabel.total = total
            pageDashboard.progressLabel.timeLeft = timeLeftText(current, total)
        }

        function onStageChanged(stage, displayName) {
            currentStage = stage
            stageCustomName = cleanStageText(displayName)
            var stageProgress = {
                "idle": 0, "validating": 0, "unren": 1,
                "generating": 1, "parsing": 2,
                "saving": 99, "completed": 100, "error": 0
            }
            if (stage !== "translating" && stageProgress[stage] !== undefined)
                pageDashboard.progressBar.value = stageProgress[stage] / 100
            if (stage !== "translating") pageDashboard.progressLabel.timeLeft = ""
        }

        function onTranslationStarted() {
            runStartMs = 0
            runStartCount = 0
            isTranslating = true
            statsVisible = false
            pageDashboard.progressBar.value = 0
            pageDashboard.progressLabel.done = 0
            pageDashboard.progressLabel.total = 0
            pageDashboard.progressLabel.timeLeft = ""
            currentStage = "starting"
            navIndex = 0 // Akışı anlık izlemek için Dashboard sekmene geç
        }

        function onTranslationFinished(success, message) {
            isTranslating = false
            var outcome = appBackend.completionStats.outcome
            // The result page says it already; the note would lie over its first buttons
            var told = navIndex === 0 && pageDashboard.view === "done"
            if (outcome === "stopped" || (success && outcome === "partial")) {
                currentStage = outcome
                if (!told) showToast(getStageDisplayText(outcome), outcome === "stopped" ? "info" : "warning")
            } else if (success) {
                currentStage = "completed"
                pageDashboard.progressBar.value = 1.0
                if (!told) showToast(appBackend.getTextWithDefault("translation_completed", "Çeviri tamamlandı!"), "success")
            } else {
                currentStage = "error"
                if (!warningDialog.visible) // a failed run already explains itself in the box
                    showToast(appBackend.getTextWithDefault("pipeline_translate_failed", "Translation failed") + ": " + message, "error")
            }
        }

        function onStatsReady(total, translated, untranslated) {
            totalLines = total
            translatedLines = translated
            successRate = total > 0 ? (translated / total) * 100 : 0
            statsVisible = true
            if (total === 0) return // a run that failed early has nothing to count
            appendLog("success",
                appBackend.getTextWithDefault("original_text", "Toplam") + ": " + total +
                " | " + appBackend.getTextWithDefault("completed", "Çevrildi") + ": " + translated +
                " | " + appBackend.getTextWithDefault("untranslated", "Remaining") + ": " + untranslated +
                " | " + appBackend.getTextWithDefault("ratio", "Ratio") + ": " + successRate.toFixed(1) + "%"
            )
        }

        function onCompletionSummary(title, message, outPath, diagPath, reviewCount) {
            outputPath = outPath
            pageDashboard.result.summaryText = message
            pageDashboard.result.outputPath = outPath
        }

        function onWarningMessage(title, message) {
            warningDialog.titleText = title
            warningDialog.bodyText = message
            warningDialog.open()
        }

        function onUpdateAvailable(currentVersion, latestVersion, releaseUrl) {
            updateDialog.latestVersion = latestVersion
            updateDialog.releaseUrl = releaseUrl
            updateDialog.open()
        }

        function onUpdateCheckFinished(hasUpdate, message) {
            showToast(message, hasUpdate ? "success" : "info")
        }

        function onUpdateBootNotification(event, version, error) {
            if (event === "updated") {
                var okMsg = appBackend.getTextWithDefault("update_boot_success", "RenLocalizer {version} sürümüne güncellendi.").replace("{version}", version)
                showToast(okMsg, "success")
            } else if (event === "rolled_back" || event === "failed") {
                var failMsg = appBackend.getTextWithDefault("update_boot_rollback", "Güncelleme başarısız oldu ve önceki sürüme geri dönüldü.")
                showToast(failMsg + (error ? (" (" + error + ")") : ""), "warning")
            }
        }
    }

    // ── Yardımcı Log Fonksiyonları ────────────────────────────────────────
    ListModel { id: logModel }

    function appendLog(level, message) {
        var ts = new Date().toLocaleTimeString(Qt.locale(), "HH:mm:ss")
        logModel.append({ "level": level, "message": stripLeadingEmoji(message), "ts": ts })
        pageDashboard.logListView.positionViewAtEnd()
        pageLogs.logConsoleListView.positionViewAtEnd()
    }

    Connections {
        target: editorBackend
        function onNotify(level, message) {
            appendLog(level, message)
            if (!warningDialog.visible)
                showToast(message, level)
        }
    }

    property bool editorCloseConfirmed: false
    onClosing: function(close) {
        // Text typed into the editor but not applied yet counts as unsaved too.
        if (!editorCloseConfirmed) pageEditor.commitPending()
        if (!editorCloseConfirmed && editorBackend.hasUnsavedChanges) {
            close.accepted = false
            editorCloseDialog.open()
            return
        }
        // The size of a maximized window is the screen's, not the user's
        if (root.visibility === Window.Windowed) appBackend.saveWindowSize(root.width, root.height)
    }

    RlDialog {
        id: editorCloseDialog
        heading: appBackend.uiTrigger, appBackend.getTextWithDefault("editor_unsaved_title", "Unsaved changes")
        note: appBackend.uiTrigger, appBackend.getTextWithDefault("editor_unsaved_close", "The Texts page has changes that are not saved. They are lost if you close now.")
        buttons: [
            PrimaryButton {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("editor_go_to_editor", "Go to the texts")
                onClicked: { editorCloseDialog.close(); navIndex = 5 }
            },
            QuietButton {
                danger: true
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("editor_quit_discard", "Close without saving")
                onClicked: { editorCloseConfirmed = true; editorCloseDialog.close(); root.close() }
            }
        ]
    }

    // "about 4 min left", measured on this run only. Silent for the first
    // 20 s and 20 lines: before that the rate says nothing, and lines answered
    // from the cache arrive at once and would promise an impossible finish.
    function timeLeftText(current, total) {
        var now = Date.now()
        if (runStartMs === 0 || current < runStartCount) { runStartMs = now; runStartCount = current; return "" }
        var done = current - runStartCount
        var elapsed = (now - runStartMs) / 1000
        if (done < 20 || elapsed < 20 || current >= total) return ""
        var seconds = (total - current) / (done / elapsed)
        if (seconds < 60) return appBackend.getTextWithDefault("eta_under_minute", "less than a minute left")
        var minutes = Math.ceil(seconds / 60)
        return appBackend.getTextWithDefault("eta_minutes_left", "about %1 min left").replace("%1", minutes)
    }

    function showToast(msg, type) {
        toast.show(msg, type)
    }

    function logColor(level) {
        if (level === "error")   return Theme.error
        if (level === "warning") return Theme.warn
        if (level === "success") return Theme.success
        if (level === "debug")   return Theme.txtDim
        return Theme.txt
    }

    function logPrefix(level) {
        var trigger = appBackend.uiTrigger
        if (level === "error")   return appBackend.getTextWithDefault("log_tag_error", "Error")
        if (level === "warning") return appBackend.getTextWithDefault("log_tag_warn", "Warning")
        if (level === "success") return appBackend.getTextWithDefault("log_tag_ok", "Done")
        return appBackend.getTextWithDefault("log_tag_info", "Info")
    }

    // Messages of outside programs (llama.cpp, a game's own tools) may start with an emoji.
    function stripLeadingEmoji(str) {
        if (!str) return ""
        return str.replace(/^\s*(?:[\uD800-\uDBFF][\uDC00-\uDFFF]|[\u2190-\u2BFF])\uFE0F?\s*/, "")
    }

    function cleanStageText(str) {
        return stripLeadingEmoji(str).replace(/[\.\s…]+$/, "").trim()
    }

    // Son projeler listesindeki görünen ad: klasör adı (EXE seçildiyse onun klasörü)
    function projectLabel(path) {
        var parts = String(path || "").split(String.fromCharCode(92)).join("/").split("/").filter(function(x) { return x.length > 0 })
        var last = parts[parts.length - 1] || String(path || "")
        if (/\.(exe|sh|py)$/i.test(last) && parts.length > 1)
            return parts[parts.length - 2]
        return last
    }

    // Tamamlanma penceresinden: hedef dilin çevirisini editörde aç
    // status: which lines to show ("all", "rejected", ...)
    function openEditorForTarget(status) {
        navIndex = 5
        editorBackend.refreshLanguages()
        var lang = appBackend.getTargetLanguage()
        if (lang)
            pageEditor.openLanguage(lang)
        editorBackend.showStatus(status)
    }

    function getStageDisplayText(stage) {
        var trigger = appBackend.uiTrigger
        if (stage === "idle")
            return appBackend.getTextWithDefault("status_ready", "Ready - Waiting to Start")
        if (stage === "starting")
            return cleanStageText(appBackend.getTextWithDefault("starting_translation", "Starting translation..."))
        if (stage === "validating")
            return cleanStageText(appBackend.getTextWithDefault("stage_validating", "Validating..."))
        if (stage === "unren" || stage === "unrpa")
            return cleanStageText(appBackend.getTextWithDefault("stage_unren", "Decompiling (UnRen)..."))
        if (stage === "generating")
            return cleanStageText(appBackend.getTextWithDefault("stage_generating", "Generating Translation Files..."))
        if (stage === "parsing")
            return cleanStageText(appBackend.getTextWithDefault("stage_parsing", "Reading Files..."))
        if (stage === "translating")
            return cleanStageText(appBackend.getTextWithDefault("stage_translating", "Translating..."))
        if (stage === "saving")
            return cleanStageText(appBackend.getTextWithDefault("stage_saving", "Saving..."))
        if (stage === "completed")
            return appBackend.getTextWithDefault("stage_completed", "Done")
        if (stage === "stopped")
            return appBackend.getTextWithDefault("stage_stopped", "Stopped")
        if (stage === "partial")
            return appBackend.getTextWithDefault("stage_partial", "Some lines are left")
        if (stage === "error")
            return appBackend.getTextWithDefault("stage_error", "Error")
        return cleanStageText(stageCustomName.length > 0 ? stageCustomName : stage)
    }

    // ── Dosya ve Klasör Seçim Diyalogları ─────────────────────────────────
    FileDialog {
        id: fileDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("select_game_exe_title", "Oyun EXE Dosyasını Seç")
        // A Mac game is a package (Game.app); a web build of RPG Maker opens with its .html.
        nameFilters: [appBackend.getTextWithDefault("games_filter", "Games") + " (*.exe *.pck *.x86_64 *.app *.sh *.html)",
                      appBackend.getTextWithDefault("all_files_filter", "All files") + " (*)"]
        onAccepted: {
            var raw = selectedFile.toString()
            pageDashboard.openGame(appBackend.urlToPath(raw))
        }
    }

    FileDialog {
        id: ggufDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("select_gguf_title", "GGUF Model Dosyasını Seç")
        nameFilters: [appBackend.getTextWithDefault("gguf_files_filter", "GGUF models") + " (*.gguf)",
                      appBackend.getTextWithDefault("all_files_filter", "All files") + " (*)"]
        onAccepted: appBackend.localLlmGgufPath = appBackend.urlToPath(selectedFile.toString())
    }

    FileDialog {
        id: llamaServerDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("select_llama_server_title", "llama-server Dosyasını Seç")
        nameFilters: [appBackend.getTextWithDefault("all_files_filter", "All files") + " (*)"]
        onAccepted: appBackend.localLlmServerPath = appBackend.urlToPath(selectedFile.toString())
    }

    FolderDialog {
        id: folderDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("select_game_folder_title", "Oyun Klasörünü Seç")
        onAccepted: {
            var raw = selectedFolder.toString()
            pageDashboard.openGame(appBackend.urlToPath(raw))
        }
    }

    // ── Top bar and pages (the numbers are navIndex) ──────────────────────
    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        TopBar { id: topBar; Layout.fillWidth: true }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: navIndex

            DashboardPage { id: pageDashboard }     // 0
            SettingsPage { id: pageSettings }       // 1
            LogPage { id: pageLogs }                // 2
            ToolboxPage { id: pageToolbox }         // 3
            GlossaryPage { id: pageGlossary }       // 4
            EditorPage {                            // 5
                id: pageEditor
                visible: navIndex === 5
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
            DeveloperPage {                         // 6, with the developer settings on
                id: pageDeveloper
                visible: navIndex === 6
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
        }
    }

    Connections {
        target: appBackend
        function onDeveloperModeChanged() {
            if (!appBackend.developerMode && navIndex === 6) navIndex = 0
        }
    }

    // ── Toast Bildirim Köşesi (Fluent Glass & Slide-in) ────────────────────
    ToastNotification {
        id: toast
        parent: root.contentItem
    }

    // ── Uyarı ve Tamamlanma Popup Diyalogları ─────────────────────────────
    WarningDialog {
        id: warningDialog
    }

    UpdateDialog { id: updateDialog }

    FactoryResetDialog { id: factoryResetDialog }

    FactoryResetDoneDialog { id: factoryResetDoneDialog }

    ImportOldAppsDialog {
        id: importOldAppsDialog
        onTakenOver: root.syncLanguageFields()
    }

    ChooseGameDialog { id: chooseGameDialog }
    Connections {
        target: appBackend.game
        function onChooseRequested() { chooseGameDialog.open() }
    }

    ConfirmToolDialog { id: confirmToolDialog }
    Connections {
        target: appBackend.toolbox
        function onConfirmRequested(question) { confirmToolDialog.ask(question) }
        function onNotify(level, message) { showToast(stripLeadingEmoji(message), level) }
    }

    // ── Glossary Dialogs ─────────────────────────────────────────────────
    GlossaryAddDialog {
        id: addGlossaryDialog
    }

    FileDialog {
        id: importGlossaryDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_import", "Import Glossary")
        nameFilters: [appBackend.getTextWithDefault("glossary_title", "Glossary") + " (*.json *.csv *.xlsx)",
                      appBackend.getTextWithDefault("all_files_filter", "All files") + " (*)"]
        onAccepted: {
            var path = appBackend.urlToPath(selectedFile.toString())
            appBackend.glossary.importGlossary(path)
        }
    }

    FileDialog {
        id: exportGlossaryDialog
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_export", "Export Glossary")
        fileMode: FileDialog.SaveFile
        nameFilters: ["JSON (*.json)", "CSV (*.csv)", "Excel (*.xlsx)"]
        onAccepted: {
            var path = appBackend.urlToPath(selectedFile.toString())
            appBackend.glossary.exportGlossary(path)
        }
    }

    // Sürükle-bırak: oyun klasörü, EXE/.sh ya da .app pencerenin herhangi bir yerine bırakılabilir
    DropArea {
        id: gameDropArea
        anchors.fill: parent
        z: 1000
        enabled: !isTranslating
        keys: ["text/uri-list"]
        onDropped: function(drop) {
            if (!drop.hasUrls || drop.urls.length === 0)
                return
            var raw = drop.urls[0].toString()
            pageDashboard.openGame(appBackend.urlToPath(raw))
            navIndex = 0
            drop.acceptProposedAction()
        }

        Rectangle {
            anchors.fill: parent
            anchors.margins: 12
            visible: gameDropArea.containsDrag
            radius: 18
            color: Theme.alpha(Theme.bg, 0.88)
            border.color: Theme.accent
            border.width: 2
            ColumnLayout {
                anchors.centerIn: parent
                spacing: 14
                Icon { glyph: Icons.folderOpen; size: 48; color: Theme.accent; Layout.alignment: Qt.AlignHCenter }
                Label {
                    Layout.alignment: Qt.AlignHCenter
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("drop_game_here", "Drop the game folder or its EXE here")
                    color: Theme.txt; font.pixelSize: 18; font.bold: true
                }
            }
        }
    }
}
