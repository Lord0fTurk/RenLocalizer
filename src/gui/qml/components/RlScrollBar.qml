// A scroll bar that stays visible while there is something to scroll. The
// Material one fades out after a moment, and inside a ScrollView a replaced bar
// is not placed by Qt at all, so it never appeared.
//   ListView:   ScrollBar.vertical: RlScrollBar {}
//   ScrollView: ScrollBar.vertical: RlScrollBar { view: theScrollView }
import QtQuick
import QtQuick.Templates as T

T.ScrollBar {
    id: control
    property Item view: null

    Binding { target: control; property: "parent"; value: control.view; when: control.view !== null }
    Binding { target: control; property: "x"; value: control.view ? control.view.width - control.width : 0; when: control.view !== null }
    Binding { target: control; property: "height"; value: control.view ? control.view.height : 0; when: control.view !== null }

    implicitWidth: 12
    implicitHeight: 12
    padding: 2
    minimumSize: 0.06
    visible: control.size < 1.0

    contentItem: Rectangle {
        implicitWidth: 8
        implicitHeight: 8
        radius: 4
        color: control.pressed || control.hovered ? Theme.txt2 : Theme.txtDim
        opacity: control.pressed || control.hovered ? 1.0 : 0.6
    }
}
