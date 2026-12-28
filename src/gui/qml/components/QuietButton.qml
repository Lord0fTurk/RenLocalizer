// The ordinary button. Neutral: the accent belongs to the page's one main action.
//   QuietButton { text: "Open folder"; glyph: Icons.folderOpen; onClicked: ... }
// link: true is a text link; danger: true for what cannot be undone.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

Button {
    id: control
    property string glyph: ""
    property bool link: false
    property bool danger: false
    property bool selected: false
    property int size: 14
    readonly property color ink: danger ? Theme.error : link && !hovered ? Theme.txt2 : Theme.txt

    implicitHeight: link ? 28 : 36
    leftPadding: link ? 0 : 14; rightPadding: leftPadding; topPadding: 0; bottomPadding: 0
    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }

    background: Rectangle {
        radius: 8
        color: control.link ? "transparent" : control.selected ? Theme.selected : control.hovered ? Theme.cardHover : Theme.input
        border.color: control.visualFocus ? Theme.accent
            : control.link ? "transparent"
            : control.danger ? Theme.alpha(Theme.error, 0.5) : control.selected ? Theme.txtDim : Theme.borderControl
        border.width: 1
    }
    contentItem: Item {
        implicitWidth: label.implicitWidth; implicitHeight: label.implicitHeight
        IconLabel {
            id: label
            anchors.fill: parent
            alignment: control.link ? Qt.AlignLeft : Qt.AlignHCenter
            glyph: control.glyph; text: control.text
            color: control.ink
            iconColor: control.danger ? Theme.error : Theme.txt2
            font.pixelSize: control.size
            font.underline: control.link && control.hovered
            elide: Text.ElideRight
        }
    }
}
