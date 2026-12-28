// The log: everything the program reported since it was opened.
// Names that are not defined in this file (logModel, logPrefix(), logColor(),
// showToast(), navIndex) belong to Main.qml and resolve through the component
// that instantiates this one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

Item {
    id: pageLogs
    // Used by Main.qml (backend signal handlers)
    property alias logConsoleListView: logConsoleListView
    visible: navIndex === 2
    Layout.fillWidth: true
    Layout.fillHeight: true

    property string selectedLevel: "ALL"
    property string logSearchQuery: ""

    PageHeader {
        id: header
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        maxContentWidth: 100000 // a list to read: the whole width
        glyph: Icons.terminal
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_logs", "Log")
        subtitle: appBackend.uiTrigger, logModel.count + " " + appBackend.getTextWithDefault("logs_count_label", "entries since the program was opened")
        actions: [
            QuietButton {
                glyph: Icons.copy
                enabled: logModel.count > 0
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("copy_log", "Copy the log")
                onClicked: {
                    var lines = []
                    for (var i = 0; i < logModel.count; i++) {
                        var item = logModel.get(i)
                        lines.push(item.ts + " [" + item.level.toUpperCase() + "] " + item.message)
                    }
                    appBackend.copyToClipboard(lines.join("\n"))
                    showToast(appBackend.getTextWithDefault("log_copied_clipboard", "The log was copied."), "info")
                }
            },
            QuietButton {
                glyph: Icons.trash2
                enabled: logModel.count > 0
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("clear_log", "Clear")
                onClicked: logModel.clear()
            }
        ]
        RowLayout {
            Layout.fillWidth: true; Layout.bottomMargin: 2
            spacing: 8
            Repeater {
                model: [
                    { label: "All", tag: "editor_status_all", key: "ALL", dot: "transparent" },
                    { label: "Info", tag: "log_tag_info", key: "INFO", dot: "transparent" },
                    { label: "Warning", tag: "log_tag_warn", key: "WARNING", dot: Theme.warn },
                    { label: "Error", tag: "log_tag_error", key: "ERROR", dot: Theme.error }
                ]
                Chip {
                    required property var modelData
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault(modelData.tag, modelData.label)
                    dot: modelData.dot
                    selected: pageLogs.selectedLevel === modelData.key
                    onClicked: pageLogs.selectedLevel = modelData.key
                }
            }
            RlSearch {
                Layout.fillWidth: true; Layout.leftMargin: 4
                hint: appBackend.uiTrigger, appBackend.getTextWithDefault("logs_search_placeholder", "Search the log")
                onTextChanged: pageLogs.logSearchQuery = text.trim().toLowerCase()
            }
        }
    }

    Label {
        anchors.centerIn: logConsoleListView
        visible: logModel.count === 0
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("logs_empty", "Nothing has happened yet. What the program does during a translation is listed here.")
        color: Theme.txt2; font.pixelSize: 14; wrapMode: Text.WordWrap
        width: Math.min(420, parent.width - 48); horizontalAlignment: Text.AlignHCenter
    }

    ListView {
        id: logConsoleListView
        anchors.top: header.bottom; anchors.bottom: parent.bottom
        anchors.topMargin: 12; anchors.bottomMargin: 16
        x: (parent.width - width) / 2; width: header.contentWidth
        clip: true
        model: logModel
        spacing: 0
        ScrollBar.vertical: RlScrollBar {}

        // Follow the newest line, unless the user scrolled up to read
        onCountChanged: if (atYEnd || logModel.count < 10) positionViewAtEnd()

        delegate: Item {
            id: logRow
            property bool matchesLevel: pageLogs.selectedLevel === "ALL" || (model.level || "").toUpperCase() === pageLogs.selectedLevel
            property bool matchesSearch: pageLogs.logSearchQuery.length === 0 || (model.message || "").toLowerCase().indexOf(pageLogs.logSearchQuery) !== -1
            property bool shown: matchesLevel && matchesSearch
            visible: shown
            transform: Translate { x: appBackend.rightToLeft ? 14 : 0 }  // the bar is on the left then
            width: logConsoleListView.width - 14  // room for the scroll bar
            height: shown ? entry.implicitHeight + 8 : 0
            RowLayout {
                id: entry
                anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                spacing: 12
                Label {
                    Layout.alignment: Qt.AlignTop; Layout.preferredWidth: 62
                    text: model.ts || ""
                    color: Theme.txtDim; font.pixelSize: 12; font.family: Theme.monoFamily
                }
                Label {
                    Layout.alignment: Qt.AlignTop; Layout.preferredWidth: 62
                    text: logPrefix(model.level)
                    color: logColor(model.level); font.pixelSize: 12; font.family: Theme.monoFamily
                    elide: Text.ElideRight
                }
                Label {
                    Layout.fillWidth: true
                    text: model.message || ""
                    color: logColor(model.level); font.pixelSize: 12; font.family: Theme.monoFamily
                    wrapMode: Text.Wrap; textFormat: Text.PlainText
                }
            }
        }
    }
}
