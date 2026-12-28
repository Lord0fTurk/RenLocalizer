// The one look of every dialog: a title, a sentence, the content, the buttons.
//   RlDialog { heading: "..."; note: "..."; <content>; buttons: [ QuietButton {}, PrimaryButton {} ] }
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

Dialog {
    id: dialog
    property string heading: ""
    property string note: ""
    property int maxWidth: 440
    default property alias body: bodyColumn.data
    property alias buttons: buttonRow.data

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(maxWidth, (parent ? parent.width : 0) - 48)
    padding: 24; topPadding: 24; bottomPadding: 24
    header: null
    footer: null
    modal: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    standardButtons: Dialog.NoButton

    Overlay.modal: Rectangle { color: Theme.alpha(Theme.black, 0.55) }
    background: Rectangle { color: Theme.card; radius: 12; border.color: Theme.borderControl; border.width: 1 }

    contentItem: ColumnLayout {
        spacing: 14
        Label {
            Layout.fillWidth: true
            visible: text.length > 0
            text: dialog.heading
            color: Theme.txt; font.pixelSize: 18; font.weight: Font.DemiBold; wrapMode: Text.WordWrap
        }
        Label {
            Layout.fillWidth: true
            visible: text.length > 0
            text: dialog.note; horizontalAlignment: Text.AlignLeft
            color: Theme.txt2; font.pixelSize: 14; wrapMode: Text.WordWrap
        }
        ColumnLayout {
            id: bodyColumn
            Layout.fillWidth: true
            visible: children.length > 0
            spacing: 12
        }
        // Long words (German, Russian) take a second line instead of running out
        Flow {
            id: buttonRow
            Layout.fillWidth: true
            Layout.topMargin: 6
            visible: children.length > 0
            layoutDirection: Qt.RightToLeft // the main button outside; mirrored with the rest
            spacing: 10
        }
    }
}
