// Adds one word to the glossary.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

RlDialog {
    id: addGlossaryDialog
    function openEmpty() {
        sourceField.text = ""
        targetField.text = ""
        open()
    }
    function add() {
        if (sourceField.text.trim().length === 0) return
        appBackend.glossary.addGlossaryItem(sourceField.text.trim(), targetField.text.trim())
        close()
    }
    onOpened: sourceField.forceActiveFocus()
    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_add_title", "Add a word")
    note: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_add_sub", "It is always translated the way you write here. For a name that should stay as it is, write the same word twice.")

    SettingRow {
        stacked: true; line: false
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_source", "Original")
        RlField {
            id: sourceField
            objectName: "addGlossarySource"
            Layout.fillWidth: true
            onAccepted: targetField.forceActiveFocus()
        }
    }
    SettingRow {
        stacked: true; line: false
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_dlg_target", "Translation")
        RlField {
            id: targetField
            objectName: "addGlossaryTarget"
            Layout.fillWidth: true
            onAccepted: addGlossaryDialog.add()
        }
    }
    buttons: [
        PrimaryButton {
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_add_btn", "Add")
            enabled: sourceField.text.trim().length > 0
            onClicked: addGlossaryDialog.add()
        },
        QuietButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("dialog_cancel", "Cancel"); onClicked: addGlossaryDialog.close() }
    ]
}
