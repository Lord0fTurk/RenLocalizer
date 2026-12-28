// A message the user has to see: why a translation did not start, for example.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

RlDialog {
    id: warningDialog
    property string titleText: ""
    property string bodyText: ""
    maxWidth: 480
    heading: titleText.length > 0 ? titleText : (appBackend.uiTrigger, appBackend.getTextWithDefault("warning_title", "Please note"))
    // Long messages (a list of files) scroll instead of leaving the window
    ScrollView {
        id: scroll
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(message.implicitHeight, Math.max(120, (warningDialog.parent ? warningDialog.parent.height : 600) - 260))
        contentWidth: availableWidth
        clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Label {
            id: message
            width: scroll.availableWidth
            text: warningDialog.bodyText
            color: Theme.txt2; font.pixelSize: 14; wrapMode: Text.Wrap
        }
    }
    buttons: [
        QuietButton { text: appBackend.uiTrigger, appBackend.getTextWithDefault("dialog_ok", "OK"); onClicked: warningDialog.close() }
    ]
}
