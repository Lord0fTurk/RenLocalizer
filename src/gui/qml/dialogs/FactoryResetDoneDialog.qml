// Shown after a reset; restarts the program.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: factoryResetDoneDialog
    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_done_title", "The program was reset")
    note: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_reset_done_msg", "Restart the program to begin with fresh settings.")
    buttons: [
        PrimaryButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_restart_now", "Restart now"); onClicked: appBackend.restartApplication() },
        QuietButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("factory_restart_later", "Later"); onClicked: factoryResetDoneDialog.close() }
    ]
}
