// A drop-down list. Give model, textRole and valueRole as with any ComboBox;
// value: keeps the choice right when the list is built again (another language).
//   RlCombo { model: ...; textRole: "name"; valueRole: "id"; value: appBackend.x; onActivated: appBackend.x = currentValue }
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

ComboBox {
    id: control
    property var value: undefined
    property string emptyText: ""
    property var label: null   // function(text): what to show for an entry; currentText stays as it is
    function shown(text) { return label ? label(text) : text }
    function sync() {
        if (value === undefined) return
        var found = indexOfValue(value)
        if (found >= 0 && found !== currentIndex) currentIndex = found
    }
    onValueChanged: sync()
    onModelChanged: Qt.callLater(sync)
    Component.onCompleted: sync()

    implicitHeight: 36
    topPadding: 0; bottomPadding: 0; leftPadding: 0; rightPadding: 0
    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
    opacity: enabled ? 1 : 0.5
    background: Rectangle {
        radius: 8; color: Theme.input
        border.color: control.visualFocus || control.popup.visible ? Theme.accent : control.hovered ? Theme.txtDim : Theme.borderControl
        border.width: 1
    }
    indicator: Chevron { x: control.mirrored ? 11 : control.width - width - 11; y: (control.height - height) / 2; pointing: control.popup.visible ? "up" : "down" }
    contentItem: Label {
        leftPadding: control.mirrored ? 32 : 12; rightPadding: control.mirrored ? 12 : 32
        horizontalAlignment: Text.AlignLeft
        text: control.count === 0 && control.emptyText ? control.emptyText : control.shown(control.displayText)
        color: Theme.txt; font.pixelSize: 14
        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }
    delegate: ItemDelegate {
        id: option
        required property int index
        width: ListView.view ? ListView.view.width : control.width
        implicitHeight: 34
        topPadding: 0; bottomPadding: 0; leftPadding: 10; rightPadding: 10
        highlighted: control.highlightedIndex === index
        contentItem: Label {
            text: control.shown(control.textAt(option.index))
            color: Theme.txt; font.pixelSize: 14
            font.weight: control.currentIndex === option.index ? Font.DemiBold : Font.Normal
            verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
        }
        background: Rectangle { radius: 6; color: option.highlighted || option.hovered ? Theme.cardHover : "transparent" }
    }
    popup: Popup {
        y: control.height + 4; width: control.width
        implicitHeight: Math.min(contentItem.implicitHeight + 8, 320); padding: 4
        contentItem: ListView {
            clip: true; implicitHeight: contentHeight
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            ScrollBar.vertical: ScrollBar {}
        }
        background: Rectangle { color: Theme.card; radius: 8; border.color: Theme.borderControl; border.width: 1 }
    }
}
