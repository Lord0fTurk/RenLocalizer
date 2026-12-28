// A filter: one of a few choices above a list, with how many lines it shows.
//   Chip { text: "Warnings"; count: 3; dot: Theme.warn; selected: ...; onClicked: ... }
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

Button {
    id: chip
    property bool selected: false
    property int count: -1
    property color dot: "transparent"
    implicitHeight: 28
    leftPadding: 11; rightPadding: 11; topPadding: 0; bottomPadding: 0
    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: 14
        color: chip.selected ? Theme.selected : chip.hovered ? Theme.cardHover : "transparent"
        border.color: chip.visualFocus ? Theme.accent : chip.selected ? Theme.txtDim : Theme.borderControl; border.width: 1
    }
    contentItem: Row {
        spacing: 6
        Rectangle { visible: chip.dot.a > 0; width: 8; height: 8; radius: 4; color: chip.dot; anchors.verticalCenter: parent.verticalCenter }
        Label {
            text: chip.text; color: chip.selected ? Theme.txt : Theme.txt2
            font.pixelSize: 12; font.weight: chip.selected ? Font.DemiBold : Font.Normal
            anchors.verticalCenter: parent.verticalCenter
        }
        Label { visible: chip.count >= 0; text: chip.count; color: Theme.txtDim; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter }
    }
}
