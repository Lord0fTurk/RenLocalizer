// Asks before a tool takes something out of the game.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: confirmToolDialog
    property var question: ({})
    function ask(what) { question = what; open() }
    heading: question.button || ""
    note: question.text || ""
    buttons: [
        QuietButton {
            danger: true
            text: confirmToolDialog.question.button || ""
            onClicked: { confirmToolDialog.close(); appBackend.toolbox.confirmTool() }
        },
        QuietButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_cancel", "Cancel"); onClicked: confirmToolDialog.close() }
    ]
}
