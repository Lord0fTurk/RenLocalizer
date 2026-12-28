// Asks which engine a game is made with: once when a folder fits several, or
// when the user corrects the detected one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: chooseGameDialog
    function choose(type) { chooseGameDialog.close(); appBackend.game.chooseGame(type) }
    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("game_choose_title", "Which engine is this game made with?")
    note: appBackend.uiTrigger, appBackend.getTextWithDefault("game_choose_desc", "Your answer is remembered for this folder.")

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: appBackend.game.choices
            QuietButton {
                required property var modelData
                Layout.fillWidth: true
                text: modelData.label
                selected: appBackend.game.info.type === modelData.type
                onClicked: chooseGameDialog.choose(modelData.type)
            }
        }
        QuietButton {
            Layout.fillWidth: true
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("game_choose_auto", "Detect automatically")
            onClicked: chooseGameDialog.choose("")
        }
    }
}
