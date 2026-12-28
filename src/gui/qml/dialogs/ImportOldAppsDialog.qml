// Offers to take over what an older, separate app knows. Its folder is only read.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: importOldAppsDialog
    objectName: "importOldAppsDialog"
    height: implicitHeight      // it opens before the window has its size; follow the content
    closePolicy: Popup.NoAutoClose
    signal takenOver()
    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_title", "Settings of your older apps were found")

    Repeater {
        model: appBackend.uiTrigger, appBackend.legacy.apps
        delegate: ColumnLayout {
            required property var modelData
            Layout.fillWidth: true
            spacing: 2
            Label { text: modelData.name; color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold }
            Label {
                Layout.fillWidth: true
                text: modelData.items; color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap
            }
        }
    }
    Label {
        Layout.fillWidth: true
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_note", "Only what you have not set here yet is copied. The old folders are not changed, and games you translated there are not sent to a service again.")
        color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap
    }
    buttons: [
        PrimaryButton {
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_take", "Take over")
            onClicked: {
                appBackend.legacy.takeOver()
                importOldAppsDialog.close()
                importOldAppsDialog.takenOver()
            }
        },
        QuietButton {
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("legacy_not_now", "Do not take over")
            onClicked: { appBackend.legacy.notNow(); importOldAppsDialog.close() }
        }
    ]
}
