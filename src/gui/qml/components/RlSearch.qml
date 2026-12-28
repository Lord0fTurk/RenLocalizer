// A search box: RlField with a magnifier and a button that empties it.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

RlField {
    id: search
    leftPadding: 34; rightPadding: 34
    Icon { glyph: Icons.search; size: 14; color: Theme.txtDim; anchors.left: parent.left; anchors.leftMargin: 12; anchors.verticalCenter: parent.verticalCenter }
    Icon {
        visible: search.text.length > 0
        glyph: Icons.x; size: 14; color: clearMouse.containsMouse ? Theme.txt : Theme.txtDim
        anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
        MouseArea { id: clearMouse; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: search.text = "" }
    }
}
