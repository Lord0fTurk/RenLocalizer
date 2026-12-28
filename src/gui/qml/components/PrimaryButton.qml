// The one main action of a page or a dialog.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

Button {
    id: control
    implicitHeight: 36
    leftPadding: 18; rightPadding: 18; topPadding: 0; bottomPadding: 0
    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: 8
        color: control.hovered ? Theme.accentHover : Theme.accent
        border.color: control.visualFocus ? Theme.txt : "transparent"; border.width: 2
    }
    contentItem: Label {
        text: control.text; color: Theme.textOnAccent
        font.pixelSize: 14; font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
