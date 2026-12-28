// Confirms a reset of the whole program.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: factoryResetDialog
    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_title", "Reset the program")
    note: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_confirm", "All settings, API keys, the glossary and earlier translations are deleted for good. Your games and the translations in them are not touched.")
    buttons: [
        QuietButton {
            danger: true
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_btn", "Reset")
            onClicked: {
                factoryResetDialog.close()
                if (appBackend.factoryReset())
                    factoryResetDoneDialog.open()
            }
        },
        QuietButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("dialog_cancel", "Cancel"); onClicked: factoryResetDialog.close() }
    ]
}
