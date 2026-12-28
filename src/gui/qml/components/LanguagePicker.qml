// A language: a drop-down that opens a searchable list with the common ones on top.
//   LanguagePicker { source: true }      // the game's language, with "Auto-detect"
//   LanguagePicker { source: false }     // the language to translate into
// Names that are not defined in this file (root) belong to Main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ComboBox {
    id: picker
    property bool source: false
    readonly property var common: source
        ? ["auto", "japanese", "english", "chinese_s", "korean"]
        : [appBackend.systemLanguage, "english", "spanish", "german", "french", "russian", "japanese"]
            .filter(function(code, i, all) { return all.indexOf(code) === i }).slice(0, 6)

    function languages() { return (source ? appBackend.getSourceLanguages() : appBackend.getTargetLanguages()) || [] }
    function sync() {
        var code = source ? (appBackend.getSourceLanguage() || "auto") : (appBackend.getTargetLanguage() || appBackend.systemLanguage)
        var found = indexOfValue(code)
        if (found >= 0) currentIndex = found
    }
    function pick(code) {
        if (source) appBackend.setSourceLanguage(code)
        else appBackend.setTargetLanguage(code)
        sync()
        popup.close()
    }
    // "Türkçe (Turkish)" -> "Türkçe"
    function shortName(name) { return name.indexOf(" (") > 0 ? name.substring(0, name.indexOf(" (")) : name }

    model: appBackend.uiTrigger, languages()
    textRole: "name"; valueRole: "code"
    onModelChanged: { sync(); Qt.callLater(sync) }
    Component.onCompleted: sync()
    Connections { target: appBackend; function onUiTriggerChanged() { picker.sync(); Qt.callLater(picker.sync) } }
    onActivated: pick(currentValue)

    // Space under the field. Known before the list opens, or Qt would open it upwards.
    property real room: 400
    function measure() { room = root.height - mapToItem(null, 0, height).y - 16 }
    onPressedChanged: measure()
    onActiveFocusChanged: measure()

    implicitHeight: 46
    padding: 0; leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
    background: Rectangle {
        radius: 8; color: Theme.input
        border.color: picker.visualFocus || picker.popup.visible ? Theme.accent : picker.hovered ? Theme.txtDim : Theme.borderControl
        border.width: 1
    }
    indicator: Chevron { x: picker.mirrored ? 12 : picker.width - width - 12; y: (picker.height - height) / 2; pointing: picker.popup.visible ? "up" : "down" }
    contentItem: Label {
        leftPadding: picker.mirrored ? 34 : 14; rightPadding: picker.mirrored ? 14 : 34
        horizontalAlignment: Text.AlignLeft
        text: appBackend.uiTrigger, picker.displayText !== "" ? picker.shortName(picker.displayText)
                                                                : appBackend.getTextWithDefault("auto_detect", "Auto-detect")
        color: Theme.txt; font.pixelSize: 14
        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
    }

    popup: Popup {
        id: list
        y: picker.height + 4
        x: picker.source !== picker.mirrored ? 0 : picker.width - width
        width: Math.min(460, root.width - 48)
        // Below the field, as far as the window goes; the field itself stays in view
        height: Math.max(230, Math.min(400, picker.room))
        padding: 10
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        background: Rectangle { color: Theme.card; radius: 8; border.color: Theme.borderControl; border.width: 1 }

        property string filter: ""
        property var all: []
        readonly property var found: all.filter(function(item) {
            return filter === "" || (item.name || "").toLowerCase().indexOf(filter) !== -1
                                 || (item.code || "").toLowerCase().indexOf(filter) !== -1
        })
        onAboutToShow: { all = picker.languages(); search.text = ""; focusLater.restart() }
        Timer { id: focusLater; interval: 60; onTriggered: search.forceActiveFocus() }

        contentItem: ColumnLayout {
            spacing: 8
            RlField {
                id: search
                Layout.fillWidth: true
                hint: appBackend.uiTrigger, appBackend.getTextWithDefault("lang_search_placeholder", "Search language or code")
                onTextChanged: list.filter = text.trim().toLowerCase()
                onAccepted: if (list.found.length > 0) picker.pick(list.found[0].code)
            }
            Flow {
                Layout.fillWidth: true
                visible: list.filter === ""
                spacing: 6
                Repeater {
                    model: picker.common.filter(function(code) { return list.all.some(function(item) { return item.code === code }) })
                    QuietButton {
                        required property string modelData
                        implicitHeight: 28; leftPadding: 10; rightPadding: 10
                        size: 12
                        selected: picker.currentValue === modelData
                        text: {
                            for (var i = 0; i < list.all.length; i++)
                                if (list.all[i].code === modelData) return picker.shortName(list.all[i].name)
                            return ""
                        }
                        onClicked: picker.pick(modelData)
                    }
                }
            }
            GridView {
                id: grid
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                cellWidth: width > 400 ? Math.floor((width - 8) / 2) : width - 8
                cellHeight: 34
                model: list.found
                ScrollBar.vertical: ScrollBar {}
                delegate: ItemDelegate {
                    id: row
                    required property var modelData
                    readonly property bool current: picker.currentValue === modelData.code
                    width: grid.cellWidth; height: 32
                    leftPadding: 10; rightPadding: 10; topPadding: 0; bottomPadding: 0
                    onClicked: picker.pick(modelData.code)
                    background: Rectangle { radius: 6; color: row.current ? Theme.selected : row.hovered ? Theme.cardHover : "transparent" }
                    contentItem: RowLayout {
                        spacing: 8
                        Label {
                            Layout.fillWidth: true
                            text: row.modelData.name; elide: Text.ElideRight
                            color: Theme.txt; font.pixelSize: 14
                            font.weight: row.current ? Font.DemiBold : Font.Normal
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true
                    text: appBackend.uiTrigger, list.found.length + " " + appBackend.getTextWithDefault("languages_available", "languages")
                    font.pixelSize: 12; color: Theme.txtDim
                }
                Label {
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("lang_nav_hint", "Enter: select, Esc: close")
                    font.pixelSize: 12; color: Theme.txtDim
                }
            }
        }
    }
}
