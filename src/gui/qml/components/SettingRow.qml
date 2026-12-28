// One setting: its name and what it does on the left, the control on the right.
// A wide control (a text box, a list) goes below with stacked: true.
//   SettingRow { title: "..."; hint: "..."; RlSwitch { ... } }
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

GridLayout {
    id: settingRow
    property string title: ""
    property string hint: ""
    property bool stacked: false
    property bool line: true         // the thin line under it
    default property alias control: holder.data

    Layout.fillWidth: true
    columns: stacked ? 1 : 2
    columnSpacing: 24; rowSpacing: 8

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 3
        Label {
            Layout.fillWidth: true
            text: settingRow.title
            color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold; wrapMode: Text.WordWrap
        }
        Label {
            Layout.fillWidth: true
            visible: text.length > 0
            text: settingRow.hint
            color: Theme.txt2; font.pixelSize: 12; wrapMode: Text.WordWrap
        }
    }
    RowLayout {
        id: holder
        spacing: 8
        Layout.fillWidth: settingRow.stacked
        Layout.alignment: settingRow.stacked ? Qt.AlignLeft : Qt.AlignRight | Qt.AlignVCenter
    }
    Rectangle {
        visible: settingRow.line
        Layout.columnSpan: settingRow.columns; Layout.topMargin: 6
        Layout.fillWidth: true; implicitHeight: 1
        color: Theme.cardBorder
    }
}
