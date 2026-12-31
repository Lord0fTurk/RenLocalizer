// How the run ended and what to do next. The way out comes first, then the one
// sentence that matters; the numbers are folded away unless lines are missing.
// Names that are not defined in this file (root, navIndex) belong to Main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ColumnLayout {
    id: result
    signal continueRun()
    signal otherGame()
    signal sameGame()      // back to the game's page

    property string gameText: ""       // the game and the language
    property string summaryText: ""
    property bool detailsShown: false
    property string outputPath: ""
    property alias helpShown: gameHelp.shown
    onVisibleChanged: {
        if (!visible) helpShown = true   // open again for the next result
        else detailsShown = unfinished
    }

    // "complete", "stopped" (by the user or a usage limit) or "partial" (the
    // service or the disk failed): app_backend._on_pipeline_finished.
    readonly property var st: appBackend.completionStats
    readonly property string outcome: (st && st.outcome) || "complete"
    readonly property bool unfinished: outcome === "stopped" || outcome === "partial"
    readonly property int leftCnt: (st && st.left) || 0
    // Files our own check refused would be refused again
    readonly property bool onlyOurFault: !!st && st.unwritten_files !== undefined && st.unwritten_files.length === 1
        && st.unwritten_files[0].why === "program" && !st.engine_failed && !st.not_reached
    readonly property bool canContinue: unfinished && !onlyOurFault && leftCnt > 0 && !!appBackend.resumeInfo && appBackend.resumeInfo.available === true
    readonly property bool canLaunch: !!appBackend.projectInfo.launcher
    // Refused translations: the only lines a person can correct by hand
    readonly property bool canFix: !unfinished && leftCnt > 0
    readonly property bool hasStats: !!st && st.total > 0

    function share(count) { return hasStats ? (count / st.total * 100).toLocaleString(Qt.locale(), "f", 1) + "%" : "" }
    // Why lines are left, without the reasons that did not happen
    function leftReasons() {
        return [["completion_left_failed", "Failed at the service: {count}", st.engine_failed],
                ["completion_left_blocked", "Held back to protect the game: {count}", st.guard_blocked],
                ["completion_left_unsent", "Not sent yet: {count}", st.not_reached],
                ["completion_left_unwritten", "Translated, but the file could not be written: {count}", st.unwritten]]
            .filter(function(reason) { return reason[2] > 0 })
            .map(function(reason) { return appBackend.getTextWithDefault(reason[0], reason[1]).replace("{count}", reason[2].toLocaleString()) })
            .join("\n")
    }
    // Which files are missing, why, and what helps: one paragraph for each reason
    function unwrittenText() {
        var advice = {
            busy: ["completion_why_busy", "Another program is using the file, or the system does not allow changing it. Close the game and translate again; finished lines are not translated a second time."],
            full: ["completion_why_full", "The disk is full. Make some room and translate again; finished lines are not translated a second time."],
            slow: ["completion_why_slow", "Writing took too long. Translate again; finished lines are not translated a second time."],
            program: ["completion_why_program", "This is a fault of RenLocalizer, not of your game or computer. Please send the developer the text on the Log page."]
        }
        return st.unwritten_files.map(function(group) {
            var names = group.files.slice(0, 3).join(", ") + (group.files.length > 3 ? " (+" + (group.files.length - 3) + ")" : "")
            return appBackend.getTextWithDefault("completion_hint_files", "Could not be written: {files}. Its texts stay in the original language in the game.").replace("{files}", names)
                + " " + appBackend.getTextWithDefault(advice[group.why][0], advice[group.why][1])
        }).join("\n")
    }
    function linesText() {
        return appBackend.getTextWithDefault("dash_done", "Translated {done} of {total} lines")
            .replace("{done}", (st.translated || 0).toLocaleString()).replace("{total}", (st.total || 0).toLocaleString())
    }
    function titleText() {
        if (outcome === "stopped") return appBackend.getTextWithDefault("completion_title_stopped", "Translation stopped")
        if (outcome === "partial") return appBackend.getTextWithDefault("completion_title_partial", "Translation not finished")
        return appBackend.getTextWithDefault("completion_summary_title", "The translation is ready")
    }
    // One sentence: what is missing and what to do about it.
    function hintText() {
        if (st && st.stop_reason === "quota")
            return appBackend.getTextWithDefault("completion_hint_quota", "The service's usage limit was reached. Wait a while or choose another service, then continue.")
        if (st && st.write_failures > 0)
            return unwrittenText()
        if (canContinue)
            return appBackend.getTextWithDefault("completion_hint_left", "{left} lines are still in the original language. Press Continue to translate the rest.").replace("{left}", leftCnt.toLocaleString())
        if (unfinished) // a from-scratch run was stopped: the older lines are still there
            return appBackend.getTextWithDefault("dash_kept_note", "Lines translated so far are kept.")
        if (hasStats) return linesText()
        return appBackend.getTextWithDefault("completion_summary_subtitle", "The translated texts are in the game.")
    }

    spacing: 20

    // ── The way out ──────────────────────────────────────────────────────
    RowLayout {
        Layout.fillWidth: true
        Button {
            id: backLink
            objectName: "resultBack"
            implicitHeight: 36
            leftPadding: 0; rightPadding: 6; topPadding: 0; bottomPadding: 0
            topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
            Accessible.name: backText.text
            HoverHandler { cursorShape: Qt.PointingHandCursor }
            onClicked: result.sameGame()
            background: Rectangle { color: "transparent"; radius: 4; border.width: 1; border.color: backLink.visualFocus ? Theme.accent : "transparent" }
            contentItem: RowLayout {
                spacing: 6
                Chevron { pointing: appBackend.rightToLeft ? "right" : "left"; color: Theme.txt }
                Label {
                    id: backText
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_translate_again", "Back to the Translate page")
                    color: Theme.txt; font.pixelSize: 14; font.underline: backLink.hovered
                }
            }
        }
        Item { Layout.fillWidth: true }
        QuietButton {
            objectName: "resultOther"
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dash_other_game", "Another game")
            onClicked: result.otherGame()
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 14
        Icon {
            Layout.alignment: Qt.AlignTop; Layout.topMargin: 2
            glyph: result.unfinished ? Icons.triangleAlert : Icons.circleCheck
            size: 20
            color: result.unfinished ? Theme.warn : Theme.success
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 4
            Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                text: appBackend.uiTrigger, result.titleText()
                color: Theme.txt; font.pixelSize: 18; font.weight: Font.DemiBold
            }
            Label {
                visible: text.length > 0
                Layout.fillWidth: true; elide: Text.ElideRight
                text: result.gameText; textFormat: Text.PlainText; horizontalAlignment: Text.AlignLeft
                color: Theme.txt2; font.pixelSize: 14
            }
            Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                text: appBackend.uiTrigger, result.hintText()
                color: Theme.txt2; font.pixelSize: 14
            }
        }
    }

    // ── What next ────────────────────────────────────────────────────────
    PrimaryButton {
        objectName: "resultPrimary"
        Layout.fillWidth: true; implicitHeight: 46
        font.pixelSize: 14
        visible: result.canContinue || result.canLaunch
        text: appBackend.uiTrigger, result.canContinue ? appBackend.getTextWithDefault("dash_continue", "Continue")
                                                       : appBackend.getTextWithDefault("completion_launch_game", "Start the game")
        onClicked: result.canContinue ? result.continueRun() : appBackend.launchGame()
    }
    Flow {
        visible: !result.canFix || (result.canContinue && result.canLaunch)
        Layout.fillWidth: true
        spacing: 8
        QuietButton {
            visible: result.canContinue && result.canLaunch
            glyph: Icons.play
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_launch_game", "Start the game")
            onClicked: appBackend.launchGame()
        }
        QuietButton {
            objectName: "resultTexts"
            visible: !result.canFix
            glyph: Icons.squarePen
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_open_editor", "Edit the texts")
            onClicked: root.openEditorForTarget("all")
        }
    }

    // Lines whose translation was refused, and the page where they are corrected
    Rectangle {
        visible: result.canFix
        Layout.fillWidth: true
        implicitHeight: fixRow.implicitHeight + 24
        radius: 8; color: "transparent"
        border.width: 1; border.color: Theme.borderControl
        RowLayout {
            id: fixRow
            anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: 14; anchors.rightMargin: 12
            spacing: 12
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                Label {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_left_title", "{count} lines stayed in the original language").replace("{count}", result.leftCnt.toLocaleString())
                    color: Theme.txt; font.pixelSize: 14
                }
                Label {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_left_why", "Their translation could break the game.")
                    color: Theme.txt2; font.pixelSize: 12
                }
            }
            QuietButton {
                objectName: "resultFix"
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_fix_lines", "Correct these lines")
                onClicked: root.openEditorForTarget("rejected")
            }
        }
    }

    // ── The numbers ──────────────────────────────────────────────────────
    ColumnLayout {
        visible: result.hasStats
        Layout.fillWidth: true
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Button {
                id: detailsLink
                objectName: "resultDetails"
                implicitHeight: 28
                leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
                topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                onClicked: result.detailsShown = !result.detailsShown
                background: Rectangle { color: "transparent"; radius: 4; border.width: 1; border.color: detailsLink.visualFocus ? Theme.accent : "transparent" }
                contentItem: RowLayout {
                    spacing: 4
                    Label {
                        text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_details", "Details")
                        color: Theme.txt; font.pixelSize: 14; font.underline: detailsLink.hovered
                    }
                    Chevron { pointing: result.detailsShown ? "up" : "down" }
                }
            }
            Label {
                visible: !!result.st.saved_count
                Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; elide: Text.ElideRight
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_saved_files", "{count} files updated").replace("{count}", result.st.saved_count || 0)
                color: Theme.txt2; font.pixelSize: 12
            }
        }
        Label {
            visible: result.detailsShown
            Layout.fillWidth: true; wrapMode: Text.WordWrap
            // An unfinished run is counted, never called playable.
            text: appBackend.uiTrigger, result.unfinished ? result.linesText()
                : appBackend.getTextWithDefault("completion_playable_rate", "{pct}% of the game is ready").replace("{pct}", (result.st.playable_pct !== undefined ? result.st.playable_pct : 100).toLocaleString(Qt.locale(), "f", 1))
            color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold
        }
        Rectangle {
            visible: result.detailsShown
            Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: Theme.cardBorder
            Rectangle {
                anchors.left: parent.left
                width: parent.width * Math.min(100, result.st.playable_pct !== undefined ? result.st.playable_pct : 100) / 100
                height: parent.height; radius: 3
                color: result.unfinished ? Theme.warn : Theme.success
            }
        }

        Repeater {
            model: appBackend.uiTrigger, result.hasStats && result.detailsShown ? [
                { name: appBackend.getTextWithDefault("completion_badge_translated", "Translated"), count: result.st.translated || 0, why: "", warn: false },
                { name: appBackend.getTextWithDefault("completion_badge_identical", "Kept as it is"), count: result.st.kept || 0, warn: false,
                  why: appBackend.getTextWithDefault("completion_tooltip_identical", "Names, sounds and symbols that stay the same.") },
                { name: appBackend.getTextWithDefault("completion_badge_left", "Not translated"), count: result.leftCnt, warn: result.leftCnt > 0,
                  why: result.leftReasons() }
            ] : []
            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 1
                    Label { text: modelData.name; color: Theme.txt; font.pixelSize: 14; Layout.fillWidth: true; elide: Text.ElideRight }
                    Label { visible: text.length > 0 && modelData.count > 0; text: modelData.why; color: Theme.txt2; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                }
                Label { text: result.share(modelData.count); color: Theme.txt2; font.pixelSize: 12; Layout.alignment: Qt.AlignTop }
                Label {
                    Layout.preferredWidth: 64; Layout.alignment: Qt.AlignTop
                    horizontalAlignment: Text.AlignRight
                    text: modelData.count.toLocaleString()
                    color: modelData.warn ? Theme.warn : Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold
                }
            }
        }
        Label {
            visible: result.detailsShown && result.outputPath.length > 0
            Layout.fillWidth: true
            text: result.outputPath; horizontalAlignment: Text.AlignLeft; color: Theme.txt2; font.pixelSize: 12; elide: Text.ElideMiddle
        }
    }
    Label {
        visible: !result.hasStats && text.length > 0
        Layout.fillWidth: true; wrapMode: Text.WordWrap
        text: result.summaryText; color: Theme.txt; font.pixelSize: 14
    }

    GameHelp { id: gameHelp }

    // From the third finished translation on, until it is dismissed
    RowLayout {
        visible: !!result.st && !!result.st.show_support
        Layout.fillWidth: true
        spacing: 10
        Icon { glyph: Icons.heart; size: 16; color: Theme.support }
        Label {
            Layout.fillWidth: true; wrapMode: Text.WordWrap
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_support_text", "If this tool saved you time, you can support its developer.")
            color: Theme.txt2; font.pixelSize: 12
        }
        QuietButton {
            size: 12; implicitHeight: 30
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_support_btn", "Support")
            onClicked: Qt.openUrlExternally("https://www.patreon.com/cw/LordOfTurk")
        }
        QuietButton {
            id: hideSupport
            property bool done: false
            visible: !done
            link: true; size: 12
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_support_hide", "Don't show again")
            onClicked: { appBackend.setHideSupportPrompt(true); parent.visible = false }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        QuietButton {
            visible: result.outputPath.length > 0
            link: true
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("open_output_folder", "Open the folder")
            ToolTip.visible: hovered; ToolTip.delay: 400; ToolTip.text: result.outputPath
            onClicked: appBackend.openLocalPath(result.outputPath)
        }
        Item { Layout.fillWidth: true }
        QuietButton {
            objectName: "removeTranslation"
            visible: appBackend.hasExistingTranslation
            enabled: !appBackend.toolbox.busy
            link: true
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_tool_revert", "Remove translation")
            onClicked: appBackend.toolbox.runTool("revert", appBackend.toolbox.defaultLanguage)
        }
    }
}
