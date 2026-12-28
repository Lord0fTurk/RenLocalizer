// A text box with several lines. committed(text) comes when the user leaves it.
//   RlTextArea { value: backend.x; onCommitted: (text) => backend.x = text }
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

ScrollView {
    id: box
    property var value: undefined
    property bool wrap: true
    property alias text: area.text
    signal committed(string text)
    function take() { if (value !== undefined && !area.activeFocus && area.text !== String(value)) area.text = String(value) }
    onValueChanged: take()
    Component.onCompleted: take()

    clip: true
    background: Rectangle {
        radius: 8; color: Theme.input
        border.color: area.activeFocus ? Theme.accent : Theme.borderControl; border.width: 1
    }
    TextArea {
        id: area
        color: Theme.txt; font.pixelSize: 14
        wrapMode: box.wrap ? TextEdit.Wrap : TextEdit.NoWrap
        selectByMouse: true
        topPadding: 10; bottomPadding: 10; leftPadding: 12; rightPadding: 12
        background: null
        onEditingFinished: box.committed(text)
    }
}
