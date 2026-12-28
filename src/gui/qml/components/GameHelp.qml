// "Is something wrong in the game?": from what the player sees to the tool that helps.
// appBackend and navIndex belong to Main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ColumnLayout {
    id: help
    property bool shown: true
    // The tools that cure something seen in the game (ToolSpec.symptom), each engine's own
    readonly property var cures: appBackend.toolbox.tools.filter(function(tool) { return !!tool.symptom })
    visible: cures.length > 0
    Layout.fillWidth: true
    spacing: 4
    Button {
        id: helpLink
        objectName: "resultHelp"
        implicitHeight: 28
        leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
        topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        onClicked: help.shown = !help.shown
        background: Rectangle { color: "transparent"; radius: 4; border.width: 1; border.color: helpLink.visualFocus ? Theme.accent : "transparent" }
        contentItem: RowLayout {
            spacing: 4
            Label {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("completion_help", "Is something wrong in the game?")
                color: Theme.txt; font.pixelSize: 14; font.underline: helpLink.hovered
            }
            Chevron { pointing: help.shown ? "up" : "down" }
        }
    }
    Repeater {
        model: help.shown ? help.cures : []
        RowLayout {
            required property var modelData
            Layout.fillWidth: true
            spacing: 12
            Label {
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                text: appBackend.uiTrigger, appBackend.getTextWithDefault(modelData.symptom.key, modelData.symptom.text)
                color: Theme.txt2; font.pixelSize: 14
            }
            QuietButton {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault(modelData.title.key, modelData.title.text)
                onClicked: navIndex = 3
            }
        }
    }
}
