// A one-line text box.
//   RlField { value: ...; hint: "sk-..."; secret: true; onEditingFinished: ... }
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

TextField {
    id: control
    property string hint: ""
    property bool secret: false
    // What the program holds: followed until the user types, and again afterwards
    property var value: undefined
    function take() { if (value !== undefined && !activeFocus && text !== String(value)) text = String(value) }
    onValueChanged: take()
    onActiveFocusChanged: if (!activeFocus) Qt.callLater(take)
    Component.onCompleted: take()
    implicitHeight: 36
    topPadding: 0; bottomPadding: 0; leftPadding: 12; rightPadding: 12
    topInset: 0; bottomInset: 0
    verticalAlignment: TextInput.AlignVCenter
    font.pixelSize: 14; color: Theme.txt
    selectByMouse: true
    echoMode: secret && !activeFocus ? TextInput.Password : TextInput.Normal
    // Material moves the placeholder above a box in use, over the label there
    placeholderText: (text.length === 0 && !activeFocus) ? hint : ""
    placeholderTextColor: Theme.txtDim
    background: Rectangle {
        radius: 8; color: Theme.input
        border.color: control.activeFocus ? Theme.accent : control.hovered ? Theme.txtDim : Theme.borderControl
        border.width: 1
    }
}
