// The Translate page: one column that shows one thing at a time.
//
//   empty    pick the game (also while another one is being chosen)
//   ready    the game, two languages, one button; the service and options below
//   running  the line being translated, how far it is, Stop
//   done     how it ended and what to do next (components/ResultView.qml)
//
// A game that cannot be translated yet stays in "ready" with the reason and the
// field that solves it. In a wide window the log runs along the right side. The
// accent colour appears only on the main button, the progress bar and focus.
//
// Names that are not defined in this file (root, navIndex, isTranslating,
// showToast(), the file dialogs, logModel, ...) belong to Main.qml and resolve
// through the component that instantiates this one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

Item {
    id: pageDashboard
    // Used by Main.qml (backend signal handlers, file dialogs, drag & drop).
    property alias logListView: logListView
    property alias progressBar: progressBar
    property alias progressLabel: progressLabel
    property alias projectPathField: projectPathField
    property alias sourceLangCombo: sourceLangCombo
    property alias targetLangCombo: targetLangCombo
    property alias result: resultView
    property bool optionsExpanded: false
    Layout.fillWidth: true
    Layout.fillHeight: true

    readonly property bool wide: width >= 1060
    readonly property var info: appBackend.projectInfo
    readonly property bool hasPath: projectPathField.text.trim().length > 0
    readonly property bool hasProject: hasPath && !!info && !!info.ok
    readonly property bool finished: statsVisible && !isTranslating
    // False when a run ended before it had any line to show (failed or stopped early).
    readonly property bool hasResult: finished && totalLines > 0 && appBackend.completionStats.outcome !== "failed"
    // The finished view was left for the game's page, or another game is being picked
    property bool resultSeen: false
    property bool choosing: false
    // A detected language has no name to translate into
    readonly property bool canSwap: !!sourceLangCombo.currentValue && sourceLangCombo.currentValue !== "auto"
    readonly property string view: isTranslating ? "running"
        : choosing || !hasPath ? "empty"
        : hasResult && !resultSeen ? "done" : "ready"
    // The game and the language, while it runs and afterwards
    readonly property string runText: (appBackend.uiTrigger, pageDashboard.gameName + (targetLangCombo.displayText ? ", " + targetLangCombo.shortName(targetLangCombo.displayText) : ""))
    readonly property string gameName: hasProject && info.name ? info.name : hasPath ? root.projectLabel(projectPathField.text.trim()) : ""

    function resultText() {
        return totalLines > 0
            ? appBackend.getTextWithDefault("dash_done", "Translated {done} of {total} lines").replace("{done}", translatedLines).replace("{total}", totalLines)
            : appBackend.getTextWithDefault("dash_nothing_done", "No lines were translated.")
    }
    // A stopped run of this game and language can be continued (pipeline/run_state.py).
    readonly property var resume: appBackend.resumeInfo
    readonly property bool canResume: !isTranslating && !!resume && resume.available === true
    readonly property var estimate: appBackend.estimate
    readonly property bool hasEstimate: !isTranslating && !!estimate && !!estimate.state
    function estimateText() {
        if (!estimate || !estimate.state) return ""
        if (estimate.state === "computing")
            return appBackend.getTextWithDefault("dash_estimate_computing", "Counting lines...")
        var key = estimate.seconds > 0 ? "dash_estimate_time" : "dash_estimate_lines"
        var def = estimate.seconds > 0 ? "About {lines} lines to translate, {time}" : "About {lines} lines to translate"
        return appBackend.getTextWithDefault(key, def)
            .replace("{lines}", estimate.left).replace("{time}", estimate.duration)
    }
    function resumeText() {
        return appBackend.getTextWithDefault("dash_resume_progress", "{done} of {total} lines done")
            .replace("{done}", resume.done).replace("{total}", resume.total)
    }
    readonly property string serviceName: {
        appBackend.uiTrigger
        var list = appBackend.engineList
        for (var i = 0; i < list.length; i++)
            if (list[i].id === appBackend.selectedEngine) return list[i].name.split(" (")[0]
        return ""
    }

    // Main.qml writes the run's progress here.
    QtObject { id: progressBar; property real value: 0.0 }
    QtObject {
        id: progressLabel
        property int done: 0
        property int total: 0
        property string timeLeft: ""
        readonly property string count: total > 0
            ? (appBackend.uiTrigger, appBackend.getTextWithDefault("dash_lines_count", "{done} / {total} lines")
                .replace("{done}", done.toLocaleString()).replace("{total}", total.toLocaleString()))
            : ""
    }
    // 0 preparing (checks, archives, reading the scripts), 1 translating, 2 saving
    readonly property int runStep: currentStage === "translating" ? 1
        : (currentStage === "saving" || currentStage === "completed" ? 2 : 0)

    // The line being translated (speaker, original, translation), once per batch.
    property string liveSpeaker: ""
    property string liveOriginal: ""
    property string liveTranslation: ""
    Connections {
        target: appBackend
        function onLineTranslated(speaker, original, translation) {
            pageDashboard.liveSpeaker = speaker
            pageDashboard.liveOriginal = original
            pageDashboard.liveTranslation = translation
        }
        function onTranslationStarted() {
            pageDashboard.liveSpeaker = ""; pageDashboard.liveOriginal = ""; pageDashboard.liveTranslation = ""
            pageDashboard.resultSeen = false
            pageDashboard.choosing = false
        }
    }
    Connections {
        target: appBackend.game
        function onNotReady(message) {
            projectPathField.triggerShake()
            showToast(message, "warning")
        }
    }

    // "Translate" in the menu while this page is open: from the result to the game
    function leaveResult() {
        if (view === "done") resultSeen = true
    }

    function startOrStop() {
        if (isTranslating) {
            appBackend.stopTranslation()
            return
        }
        if (!pageDashboard.hasPath) {
            projectPathField.triggerShake()
            showToast(appBackend.getTextWithDefault("log_select_game", "Please select a game folder or EXE."), "warning")
            return
        }
        appBackend.startTranslation()
    }
    function openGame(path) {
        appBackend.setProjectPath(path)
        projectPathField.text = path
        choosing = false
    }

    function outputFolder() {
        return ((info && info.output) || "").replace("{language}", appBackend.getTargetLanguage() || "")
    }

    // Some games are changed in place and have no folder of ours to name.
    function outputText() {
        var folder = outputFolder()
        return folder.length > 0
            ? appBackend.getTextWithDefault("dash_output_goes", "Output goes to {path}.").replace("{path}", folder)
            : appBackend.getTextWithDefault("dash_output_in_place", "The translation is written into the game's own files. The originals are kept.")
    }

    // ── small building blocks ────────────────────────────────────────────

    component Hairline: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.cardBorder }
    component Small: Label {
        Layout.fillWidth: true
        color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignLeft
    }

    // The one main action: starts, continues or stops the run.
    component RunButton: Button {
        id: run
        implicitHeight: 46
        topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
        leftPadding: 20; rightPadding: 20; topPadding: 0; bottomPadding: 0
        enabled: !isTranslating || currentStage !== "idle"
        text: appBackend.uiTrigger, pageDashboard.canResume, isTranslating
            ? appBackend.getTextWithDefault("dash_stop", "Stop")
            : (pageDashboard.canResume
                ? appBackend.getTextWithDefault("dash_continue", "Continue")
                : appBackend.getTextWithDefault("dash_translate", "Translate"))
        onClicked: pageDashboard.startOrStop()
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        background: Rectangle {
            radius: 8
            color: isTranslating ? (run.hovered ? Theme.cardHover : Theme.input)
                                 : (run.hovered ? Theme.accentHover : Theme.accent)
            border.color: run.visualFocus ? Theme.txt : isTranslating ? Theme.borderControl : "transparent"
            border.width: 1
            opacity: (!isTranslating && !(pageDashboard.hasPath && appBackend.game.ready)) ? 0.45 : 1.0
        }
        contentItem: Label {
            text: run.text
            color: isTranslating ? Theme.txt : Theme.textOnAccent
            font.pixelSize: 14; font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        }
    }

    // One stage of the run: done (check), current (bold), or still to come (dim).
    component RunStep: RowLayout {
        id: step
        property int index: 0
        property string label: ""
        readonly property bool passed: pageDashboard.runStep > index
        readonly property bool current: pageDashboard.runStep === index
        spacing: 6
        Item {
            implicitWidth: 14; implicitHeight: 14
            Icon { anchors.centerIn: parent; visible: step.passed; glyph: Icons.circleCheck; size: 14; color: Theme.txt2 }
            Rectangle {
                anchors.centerIn: parent; visible: !step.passed
                width: 8; height: 8; radius: 4
                color: step.current ? Theme.accent : "transparent"
                border.width: 1; border.color: step.current ? Theme.accent : Theme.txtDim
            }
        }
        Label {
            text: step.label
            font.pixelSize: 12; font.weight: step.current ? Font.DemiBold : Font.Normal
            color: step.current ? Theme.txt : Theme.txt2
        }
    }
    component StepLink: Rectangle { Layout.fillWidth: true; Layout.minimumWidth: 8; implicitHeight: 1; color: Theme.cardBorder }

    // ── the column ───────────────────────────────────────────────────────

    ScrollView {
        id: scroll
        anchors.left: parent.left; anchors.top: parent.top
        anchors.right: logPane.visible ? logPane.left : parent.right
        anchors.bottom: noteBar.visible ? noteBar.top : parent.bottom
        clip: true
        contentWidth: availableWidth
        contentHeight: sheet.height
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: RlScrollBar { view: scroll }

        Item {
            id: sheet
            width: scroll.availableWidth
            // Not scroll.height: before the anchors apply, that follows this very height
            readonly property real room: pageDashboard.height - (noteBar.visible ? noteBar.height : 0)
            height: Math.max(room, column.implicitHeight + 64)

            ColumnLayout {
                id: column
                width: Math.min(sheet.width - 48, pageDashboard.wide ? 600 : 520)
                x: (sheet.width - width) / 2
                // A result starts at the top, so that the way out is always in the same place
                y: pageDashboard.view === "done" ? 24 : Math.max(32, (sheet.height - implicitHeight) * 0.42)
                spacing: 0

                // ── empty: pick the game ─────────────────────────────────
                ColumnLayout {
                    visible: pageDashboard.view === "empty"
                    Layout.fillWidth: true
                    spacing: 16

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: dropColumn.implicitHeight + 72
                        radius: 12; color: Theme.surfaceSubtle
                        border.color: Theme.borderControl; border.width: 1
                        ColumnLayout {
                            id: dropColumn
                            anchors.centerIn: parent
                            width: parent.width - 48
                            spacing: 0
                            Icon { Layout.alignment: Qt.AlignHCenter; glyph: Icons.gamepad2; size: 36; color: Theme.txt2 }
                            Label {
                                Layout.fillWidth: true; Layout.topMargin: 16
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_empty_title", "Which game do you want to translate?")
                                font.pixelSize: 24; font.weight: Font.DemiBold; color: Theme.txt
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                            }
                            Label {
                                Layout.fillWidth: true; Layout.topMargin: 8
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_drop_hint", "Drop its folder here or choose it. Ren'Py, Unity, Godot, RPG Maker and WOLF games are recognized.")
                                color: Theme.txt2; font.pixelSize: 14
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                            }
                            Small {
                                Layout.topMargin: 8; horizontalAlignment: Text.AlignHCenter
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_supported", "Works with: {engines}").replace("{engines}", appBackend.game.supported.join(", "))
                            }
                            Flow {
                                Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 20
                                Layout.maximumWidth: parent.width
                                spacing: 10
                                PrimaryButton {
                                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("browse_folder", "Choose folder")
                                    onClicked: folderDialog.open()
                                }
                                QuietButton {
                                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("browse_exe", "Choose game file")
                                    onClicked: fileDialog.open()
                                }
                            }
                        }
                    }

                    // Recent games, a few of them
                    ColumnLayout {
                        visible: appBackend.recentProjects.length > 0
                        Layout.fillWidth: true
                        spacing: 0
                        RowLayout {
                            Layout.fillWidth: true
                            Label {
                                Layout.fillWidth: true
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("recent_projects", "Recent games")
                                color: Theme.txt2; font.pixelSize: 12
                            }
                            QuietButton {
                                link: true; size: 12
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("recent_projects_clear", "Clear list")
                                onClicked: appBackend.clearRecentProjects()
                            }
                        }
                        Repeater {
                            model: allRecent.shown ? appBackend.recentProjects : appBackend.recentProjects.slice(0, 3)
                            delegate: ItemDelegate {
                                id: recentRow
                                required property string modelData
                                Layout.fillWidth: true
                                implicitHeight: 40
                                leftPadding: 10; rightPadding: 10; topPadding: 0; bottomPadding: 0
                                onClicked: pageDashboard.openGame(modelData)
                                background: Rectangle { radius: 6; color: recentRow.hovered ? Theme.cardHover : "transparent"; border.width: 1; border.color: recentRow.visualFocus ? Theme.accent : "transparent" }
                                contentItem: RowLayout {
                                    spacing: 14
                                    Label { text: root.projectLabel(recentRow.modelData); color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.maximumWidth: 220; elide: Text.ElideRight }
                                    Label { text: recentRow.modelData; color: Theme.txt2; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideMiddle }
                                }
                            }
                        }
                        QuietButton {
                            id: allRecent
                            property bool shown: false
                            visible: appBackend.recentProjects.length > 3
                            link: true; size: 12
                            text: appBackend.uiTrigger, shown ? appBackend.getTextWithDefault("show_less", "Show less") : appBackend.getTextWithDefault("show_all", "Show all")
                            onClicked: shown = !shown
                        }
                    }
                    QuietButton {
                        visible: pageDashboard.choosing && pageDashboard.hasPath
                        link: true
                        text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_back_to", "Back to {name}").replace("{name}", pageDashboard.gameName)
                        onClicked: pageDashboard.choosing = false
                    }
                }

                // ── the game ─────────────────────────────────────────────
                Rectangle {
                    visible: pageDashboard.view === "ready"
                    Layout.fillWidth: true
                    implicitHeight: gameRow.implicitHeight + 28
                    radius: 8; color: "transparent"
                    border.color: Theme.cardBorder; border.width: 1
                    RowLayout {
                        id: gameRow
                        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        anchors.leftMargin: 14; anchors.rightMargin: 14
                        spacing: 14
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Label {
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: pageDashboard.gameName; horizontalAlignment: Text.AlignLeft
                                font.pixelSize: 16; font.weight: Font.DemiBold; color: Theme.txt
                            }
                            Small {
                                id: factsLine
                                readonly property string engineName: pageDashboard.hasPath && appBackend.game.info.label
                                    ? (appBackend.game.info.label + " " + (appBackend.game.info.version || "")).trim() : ""
                                visible: text.length > 0
                                text: {
                                    var parts = factsLine.engineName ? [factsLine.engineName] : []
                                    var info = pageDashboard.info
                                    if (pageDashboard.hasProject && info.game_version)
                                        parts.push(appBackend.getTextWithDefault("dash_game_version", "version {version}").replace("{version}", info.game_version))
                                    if (pageDashboard.hasProject && info.facts && !info.tl_mode && appBackend.developerMode) // sizes and file counts
                                        info.facts.forEach(function(fact) { parts.push(fact[0] + ": " + fact[1]) })
                                    return appBackend.uiTrigger, parts.join(", ")
                                }
                            }
                            Small {
                                visible: pageDashboard.hasProject && !pageDashboard.info.tl_mode
                                         && !!pageDashboard.info.tl_languages && pageDashboard.info.tl_languages.length > 0
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("project_existing_translations", "Translations in the game") + ": "
                                    + ((pageDashboard.info && pageDashboard.info.tl_languages) ? pageDashboard.info.tl_languages.map(function(folder) { return appBackend.languageLabel(folder) }).join(", ") : "")
                            }
                        }
                        QuietButton {
                            visible: pageDashboard.hasProject && !!pageDashboard.info.launcher
                            glyph: Icons.play
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_launch_game", "Start the game")
                            onClicked: appBackend.launchGame()
                        }
                        QuietButton {
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_change", "Change")
                            onClicked: pageDashboard.choosing = true
                        }
                    }
                }

                // The path: typed or pasted in the empty view, corrected for a game that was not recognized
                TextField {
                    id: projectPathField
                    visible: pageDashboard.view === "empty" || (pageDashboard.view === "ready" && !pageDashboard.hasProject)
                    Layout.fillWidth: true; Layout.topMargin: 14
                    implicitHeight: 36
                    topPadding: 0; bottomPadding: 0; leftPadding: 12; rightPadding: 12
                    topInset: 0; bottomInset: 0
                    verticalAlignment: TextInput.AlignVCenter
                    font.pixelSize: 14; color: Theme.txt
                    selectByMouse: true
                    enabled: !isTranslating
                    property bool hasError: false
                    placeholderText: (text.length === 0 && !activeFocus) ? (appBackend.uiTrigger, appBackend.getTextWithDefault("input_placeholder", "or paste the path of the game")) : ""
                    placeholderTextColor: Theme.txtDim
                    onTextChanged: { hasError = false; pageDashboard.resultSeen = true }
                    onEditingFinished: if (text.trim().length > 0 && text.trim() !== (pageDashboard.info && pageDashboard.info.path)) pageDashboard.openGame(text.trim())

                    transform: Translate { id: pathFieldShake; x: 0 }
                    SequentialAnimation {
                        id: shakeFieldAnim
                        alwaysRunToEnd: true
                        onStarted: projectPathField.hasError = true
                        NumberAnimation { target: pathFieldShake; property: "x"; to: -8; duration: 40; easing.type: Easing.OutQuad }
                        NumberAnimation { target: pathFieldShake; property: "x"; to: 8;  duration: 60; easing.type: Easing.InOutQuad }
                        NumberAnimation { target: pathFieldShake; property: "x"; to: -6; duration: 50; easing.type: Easing.InOutQuad }
                        NumberAnimation { target: pathFieldShake; property: "x"; to: 0;  duration: 40; easing.type: Easing.OutQuad }
                        PauseAnimation { duration: 1200 }
                        PropertyAction { target: projectPathField; property: "hasError"; value: false }
                    }
                    function triggerShake() { shakeFieldAnim.restart() }

                    background: Rectangle {
                        radius: 8; color: Theme.input
                        border.color: projectPathField.hasError ? Theme.error
                            : (projectPathField.activeFocus ? Theme.accent : Theme.borderControl)
                        border.width: 1
                    }
                }

                // ── ready ────────────────────────────────────────────────
                ColumnLayout {
                    visible: pageDashboard.view === "ready"
                    Layout.fillWidth: true; Layout.topMargin: 14
                    spacing: 14

                    // Anything that would stop the run, in plain words.
                    Repeater {
                        model: pageDashboard.hasPath && !!pageDashboard.info && !!pageDashboard.info.path ? (pageDashboard.info.notices || []) : []
                        delegate: RowLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 10
                            Icon {
                                glyph: modelData.level === "warn" ? Icons.triangleAlert : Icons.info
                                size: 16
                                color: modelData.level === "warn" ? Theme.warn : Theme.txt2
                                Layout.alignment: Qt.AlignTop; Layout.topMargin: 1
                            }
                            Label {
                                Layout.fillWidth: true; wrapMode: Text.WordWrap
                                text: appBackend.uiTrigger, root.stripLeadingEmoji(appBackend.getTextWithDefault(modelData.key, modelData.default)).replace(/\{engine\}/g, modelData.engine || "")
                                color: modelData.level === "warn" ? Theme.txt : Theme.txt2
                                font.pixelSize: 14
                            }
                        }
                    }
                    // The target language already has a translation made by someone else.
                    RowLayout {
                        objectName: "authorTranslationNotice"
                        Layout.fillWidth: true
                        spacing: 10
                        visible: pageDashboard.hasProject && appBackend.targetHasAuthorTranslation
                        Icon { glyph: Icons.info; size: 16; color: Theme.txt2; Layout.alignment: Qt.AlignTop; Layout.topMargin: 1 }
                        Label {
                            Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("project_author_translation", "This game already has a translation in this language that RenLocalizer did not make. It is kept; only missing lines are translated. Check in the game that you are happy with it.")
                            color: Theme.txt2; font.pixelSize: 14
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        LanguagePicker {
                            id: sourceLangCombo
                            source: true
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            Accessible.name: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_from_language", "The game's language")
                            ToolTip.visible: hovered && !popup.visible; ToolTip.delay: 600; ToolTip.text: Accessible.name
                        }
                        Button {
                            id: swapButton
                            enabled: pageDashboard.canSwap
                            opacity: enabled ? 1 : 0.4
                            implicitWidth: 36; implicitHeight: 36
                            padding: 0; leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
                            topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                            Accessible.name: appBackend.uiTrigger, appBackend.getTextWithDefault("swap_languages", "Swap the two languages")
                            ToolTip.visible: hovered; ToolTip.delay: 250; ToolTip.text: Accessible.name
                            background: Rectangle {
                                radius: 8; color: swapButton.hovered ? Theme.cardHover : "transparent"
                                border.color: swapButton.visualFocus ? Theme.accent : "transparent"; border.width: 1
                            }
                            contentItem: Item {
                                // Two arrows, one each way
                                Canvas {
                                    id: arrows
                                    readonly property color ink: swapButton.hovered ? Theme.txt : Theme.txt2
                                    anchors.centerIn: parent; width: 18; height: 16
                                    onInkChanged: requestPaint()
                                    onPaint: {
                                        var c = getContext("2d")
                                        c.reset(); c.strokeStyle = ink; c.lineWidth = 1.6; c.lineCap = "round"; c.lineJoin = "round"
                                        c.beginPath()
                                        c.moveTo(2, 5); c.lineTo(16, 5); c.moveTo(12.5, 1.5); c.lineTo(16, 5); c.lineTo(12.5, 8.5)
                                        c.moveTo(16, 11); c.lineTo(2, 11); c.moveTo(5.5, 7.5); c.lineTo(2, 11); c.lineTo(5.5, 14.5)
                                        c.stroke()
                                    }
                                }
                            }
                            onClicked: {
                                var from = appBackend.getSourceLanguage()
                                var to = appBackend.getTargetLanguage()
                                appBackend.setSourceLanguage(to)
                                appBackend.setTargetLanguage(from)
                                sourceLangCombo.sync()
                                targetLangCombo.sync()
                            }
                        }
                        LanguagePicker {
                            id: targetLangCombo
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            Accessible.name: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_to_language", "Translate into")
                            ToolTip.visible: hovered && !popup.visible; ToolTip.delay: 600; ToolTip.text: Accessible.name
                        }
                    }

                    // What the game itself needs (an encryption key), before the button
                    GameOptions {
                        Layout.fillWidth: true
                        visible: options.length > 0 && !optionsPanel.visible
                        expanded: false
                        gameType: appBackend.game.info.type || ""
                        options: appBackend.game.runOptions.filter(function(option) { return option.required })
                    }

                    RunButton { objectName: "runButton"; Layout.fillWidth: true }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        Label {
                            Layout.fillWidth: true; wrapMode: Text.WordWrap
                            Layout.alignment: Qt.AlignTop; topPadding: 6
                            color: Theme.txt2; font.pixelSize: 14
                            text: {
                                appBackend.uiTrigger
                                var lines = []
                                if (pageDashboard.finished && !pageDashboard.hasResult && !pageDashboard.resultSeen) lines.push(pageDashboard.resultText())
                                if (pageDashboard.canResume) lines.push(pageDashboard.resumeText())
                                if (pageDashboard.hasEstimate) lines.push(pageDashboard.estimateText())
                                lines.push(appBackend.getTextWithDefault("dash_service_used", "Service: {name}").replace("{name}", pageDashboard.serviceName))
                                return lines.join("\n")
                            }
                        }
                        Button {
                            id: optionsLink
                            objectName: "optionsLink"
                            Layout.alignment: Qt.AlignTop
                            implicitHeight: 28
                            leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
                            topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                            HoverHandler { cursorShape: Qt.PointingHandCursor }
                            onClicked: pageDashboard.optionsExpanded = !optionsPanel.visible
                            background: Rectangle { color: "transparent"; radius: 4; border.width: 1; border.color: optionsLink.visualFocus ? Theme.accent : "transparent" }
                            contentItem: RowLayout {
                                spacing: 4
                                Label {
                                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_options", "Service and options")
                                    color: Theme.txt; font.pixelSize: 14; font.underline: optionsLink.hovered
                                }
                                Chevron { pointing: optionsPanel.visible ? "up" : "down" }
                            }
                        }
                    }

                    // ── service and options ──────────────────────────────
                    ColumnLayout {
                        id: optionsPanel
                        // Opens by itself when the service cannot work without something
                        visible: pageDashboard.optionsExpanded || quickFields.missing
                        Layout.fillWidth: true
                        spacing: 16
                        Hairline {}
                        SettingRow {
                            title: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_engine", "Translation service")
                            stacked: optionsPanel.width < 440; line: false
                            RlCombo {
                                id: engineComboBox
                                objectName: "engineComboBox"
                                Layout.preferredWidth: 280; Layout.fillWidth: parent.width < 440
                                // One table for GUI, CLI and pipeline: src/utils/engine_registry.py
                                model: appBackend.uiTrigger, appBackend.engineList
                                textRole: "name"; valueRole: "id"
                                value: appBackend.selectedEngine || "google"
                                onActivated: { pageDashboard.optionsExpanded = true; appBackend.setSelectedEngine(currentValue); appBackend.refreshUI() }
                            }
                        }
                        ServiceFields { id: quickFields; Layout.fillWidth: true; visible: needed }
                        QuietButton {
                            visible: appBackend.selectedEngineIsLlm
                            link: true
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_more_ai", "More settings of this service")
                            onClicked: { pageSettings.settingsSubTab = 1; navIndex = 1 }
                        }

                        ColumnLayout {
                            visible: pageDashboard.hasProject && gameOptions.options.length > 0
                            Layout.fillWidth: true
                            spacing: 14
                            Hairline {}
                            Label {
                                Layout.fillWidth: true; wrapMode: Text.WordWrap
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("game_options_title", "Options for this game") + ". "
                                    + appBackend.getTextWithDefault("game_options_hint", "The defaults are fine for most games.")
                                color: Theme.txt2; font.pixelSize: 12
                            }
                            GameOptions {
                                id: gameOptions
                                Layout.fillWidth: true
                                gameType: appBackend.game.info.type || ""
                                options: appBackend.game.runOptions
                            }
                        }

                        Hairline {}
                        Small {
                            visible: pageDashboard.hasProject
                            text: appBackend.uiTrigger, pageDashboard.outputText()
                        }
                        Small {
                            visible: pageDashboard.hasProject && text.length > 0
                            text: appBackend.uiTrigger, pageDashboard.info && pageDashboard.info.tip && pageDashboard.info.tip.length > 0 && !pageDashboard.info.tl_mode
                                ? appBackend.getTextWithDefault(pageDashboard.info.tip[0], pageDashboard.info.tip[1]) : ""
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 20
                            QuietButton {
                                link: true
                                visible: factsLine.engineName.length > 0 || appBackend.game.choices.length > 0
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("game_change_engine", "Change game engine")
                                onClicked: chooseGameDialog.open()
                            }
                            QuietButton {
                                link: true
                                visible: pageDashboard.hasPath && appBackend.hasExistingTranslation
                                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_retranslate_scratch", "Translate from scratch")
                                onClicked: fromScratchDialog.open()
                            }
                        }
                    }
                    // The game may have been started from its own folder
                    GameHelp { visible: appBackend.hasExistingTranslation && cures.length > 0 }
                    // Only this folder's files are translated: say so without opening anything
                    Small {
                        visible: pageDashboard.hasProject && !!pageDashboard.info.tl_mode
                        text: appBackend.uiTrigger, pageDashboard.info && pageDashboard.info.tip && pageDashboard.info.tip.length > 0
                            ? appBackend.getTextWithDefault(pageDashboard.info.tip[0], pageDashboard.info.tip[1]) : ""
                    }
                }

                // ── running and done: which game, which language ─────────
                Label {
                    visible: pageDashboard.view === "running"
                    Layout.fillWidth: true; elide: Text.ElideRight
                    text: pageDashboard.runText
                    horizontalAlignment: Text.AlignLeft
                    color: Theme.txt2; font.pixelSize: 14
                }

                // ── running ──────────────────────────────────────────────
                ColumnLayout {
                    visible: pageDashboard.view === "running"
                    Layout.fillWidth: true
                    spacing: 0

                    // The line being translated, in focus. A fixed height: the page must not jump.
                    Item {
                        Layout.fillWidth: true; Layout.topMargin: 24
                        implicitHeight: 132
                        ColumnLayout {
                            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                            spacing: 6
                            visible: pageDashboard.liveTranslation.length > 0
                            Label {
                                visible: text.length > 0
                                text: pageDashboard.liveSpeaker; textFormat: Text.PlainText
                                color: Theme.txt2; font.pixelSize: 14
                            }
                            Label {
                                Layout.fillWidth: true; wrapMode: Text.WordWrap
                                maximumLineCount: 2; elide: Text.ElideRight
                                text: pageDashboard.liveOriginal; textFormat: Text.PlainText; horizontalAlignment: Text.AlignLeft
                                color: Theme.txt2; font.pixelSize: 14
                            }
                            Label {
                                Layout.fillWidth: true; wrapMode: Text.WordWrap
                                maximumLineCount: 3; elide: Text.ElideRight
                                text: pageDashboard.liveTranslation; textFormat: Text.PlainText; horizontalAlignment: Text.AlignLeft
                                color: Theme.txt; font.pixelSize: 20; font.weight: Font.DemiBold
                            }
                        }
                        Label {
                            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                            visible: pageDashboard.liveTranslation.length === 0
                            text: getStageDisplayText(currentStage)
                            color: Theme.txt; font.pixelSize: 20; font.weight: Font.DemiBold
                            wrapMode: Text.WordWrap
                        }
                    }

                    Rectangle {
                        Layout.topMargin: 12; Layout.fillWidth: true
                        implicitHeight: 6; radius: 3; color: Theme.cardBorder
                        Rectangle {
                            anchors.left: parent.left
                            width: parent.width * Math.max(0, Math.min(1, progressBar.value))
                            height: parent.height; radius: 3; color: Theme.accent
                            Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                        }
                    }
                    RowLayout {
                        Layout.topMargin: 10; Layout.fillWidth: true
                        spacing: 10
                        Label {
                            text: Math.round(progressBar.value * 100) + "%"
                            font.pixelSize: 14; font.weight: Font.DemiBold; color: Theme.txt
                        }
                        Label {
                            Layout.fillWidth: true; elide: Text.ElideRight
                            text: progressLabel.count
                            color: Theme.txt2; font.pixelSize: 14
                        }
                        Label { text: progressLabel.timeLeft; color: Theme.txt2; font.pixelSize: 14 }
                    }
                    RowLayout {
                        Layout.topMargin: 18; Layout.fillWidth: true
                        spacing: 8
                        RunStep { index: 0; label: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_step_prepare", "Prepare") }
                        StepLink {}
                        RunStep { index: 1; label: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_step_translate", "Translate") }
                        StepLink {}
                        RunStep { index: 2; label: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_step_save", "Save") }
                    }
                    RowLayout {
                        Layout.topMargin: 28; Layout.fillWidth: true
                        spacing: 14
                        RunButton { implicitHeight: 40 }
                        Small {
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_kept_note", "Lines translated so far are kept.")
                        }
                        QuietButton {
                            visible: !logPane.visible
                            link: true
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_log", "Log")
                            onClicked: navIndex = 2
                        }
                    }
                    Small {
                        Layout.topMargin: 16
                        visible: appBackend.enableDesktopNotifications
                        text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_running_note", "You can do something else meanwhile. The program will tell you when it is done.")
                    }
                }

                // ── done ─────────────────────────────────────────────────
                ResultView {
                    id: resultView
                    visible: pageDashboard.view === "done"
                    gameText: pageDashboard.runText
                    Layout.fillWidth: true
                    onContinueRun: pageDashboard.startOrStop()
                    onOtherGame: pageDashboard.choosing = true
                    onSameGame: pageDashboard.resultSeen = true
                }
            }
        }
    }

    // ── wide windows: the log beside the run ─────────────────────────────
    Rectangle {
        id: logPane
        visible: pageDashboard.wide && (pageDashboard.view === "running" || pageDashboard.view === "done")
        anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
        width: Math.min(400, pageDashboard.width * 0.32)
        color: Theme.surfaceSubtle
        Rectangle { width: 1; height: parent.height; color: Theme.cardBorder }
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_log", "Log")
                    color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold
                }
                QuietButton {
                    link: true; size: 12
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_open", "Open")
                    onClicked: navIndex = 2
                }
            }
            ListView {
                id: logListView
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                spacing: 6
                model: logModel
                ScrollBar.vertical: RlScrollBar {}
                // Wrapped rows change height with the width; stay at the newest line.
                onWidthChanged: Qt.callLater(positionViewAtEnd)
                onContentHeightChanged: Qt.callLater(positionViewAtEnd)
                delegate: RowLayout {
                    transform: Translate { x: appBackend.rightToLeft ? 12 : 0 }  // the bar is on the left then
                    width: logListView.width - 12
                    spacing: 10
                    Label { text: model.ts; color: Theme.txtDim; font.pixelSize: 12; Layout.alignment: Qt.AlignTop }
                    Label {
                        text: root.stripLeadingEmoji(model.message)
                        color: (model.level === "error" || model.level === "warning") ? logColor(model.level) : Theme.txt2
                        font.pixelSize: 12
                        Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.PlainText
                    }
                }
            }
        }
    }

    // ── the note about hidden settings: until it is dismissed ────────────
    Rectangle {
        id: noteBar
        objectName: "advancedNote"
        visible: appBackend.advancedNote && !isTranslating
        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
        implicitHeight: noteRow.implicitHeight + 20
        height: implicitHeight
        color: Theme.sidebar
        Rectangle { width: parent.width; height: 1; color: Theme.cardBorder }
        RowLayout {
            id: noteRow
            anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: 20; anchors.rightMargin: 12
            spacing: 12
            Icon { glyph: Icons.info; size: 16; color: Theme.txt2 }
            Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("advanced_note", "Some advanced settings are hidden. Turn on the developer settings to see them.")
                color: Theme.txt; font.pixelSize: 14
            }
            QuietButton {
                link: true
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("advanced_note_show", "Show in Settings")
                onClicked: pageSettings.showDeveloperSwitch()
            }
            Button {
                id: noteClose
                objectName: "advancedNoteClose"
                implicitWidth: 30; implicitHeight: 30
                padding: 0; leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
                topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                Accessible.name: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_close", "Close")
                background: Rectangle { radius: 6; color: noteClose.hovered ? Theme.cardHover : "transparent"; border.width: 1; border.color: noteClose.visualFocus ? Theme.accent : "transparent" }
                contentItem: Item { Icon { anchors.centerIn: parent; glyph: Icons.x; size: 14; color: Theme.txt2 } }
                onClicked: appBackend.dismissAdvancedNote()
            }
        }
    }

    RlDialog {
        id: fromScratchDialog
        heading: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_retranslate_scratch_title", "Translate from scratch?")
        note: appBackend.uiTrigger, appBackend.getTextWithDefault(
            "dash_retranslate_scratch_body",
            "Every line is translated again with the selected service; earlier answers are not reused. The present translation is backed up.\n\nIf you stop or something fails, the earlier translation comes back by itself."
        )
        buttons: [
            PrimaryButton {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_retranslate_scratch_confirm", "Translate again")
                onClicked: {
                    fromScratchDialog.close()
                    appBackend.startTranslationFromScratch()
                }
            },
            QuietButton {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_cancel", "Cancel")
                onClicked: fromScratchDialog.close()
            }
        ]
    }
}
