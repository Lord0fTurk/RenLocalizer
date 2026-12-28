// Toolbox: shared tools first, then the ones of the selected game's engine
// (appBackend.toolbox.tools). Names that are not defined in this file
// (root, showToast(), navIndex, the file dialogs, ...) belong to Main.qml and
// resolve through the component that instantiates this one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Dialogs
import "../components"

Item {
    id: pageToolbox
    visible: navIndex === 3
    onVisibleChanged: if (visible) appBackend.toolbox.refresh()

    function t(pair) { return appBackend.uiTrigger, appBackend.getTextWithDefault(pair.key, pair.text) }

    // Some tools need a file or a folder first.
    property string pickingFor: ""
    function pick(actionId, what) {
        pickingFor = actionId
        if (what === "folder") toolFolderDialog.open()
        else toolFileDialog.open()
    }
    function picked(url) { appBackend.toolbox.runToolWith(pickingFor, "", appBackend.urlToPath(url.toString())) }
    FolderDialog { id: toolFolderDialog; onAccepted: pageToolbox.picked(selectedFolder) }
    FileDialog { id: toolFileDialog; onAccepted: pageToolbox.picked(selectedFile) }

    component ToolRow: ColumnLayout {
        id: toolRow
        required property var modelData
        readonly property var languages: appBackend.toolbox.languages
        Layout.fillWidth: true
        Layout.alignment: Qt.AlignTop
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Icon { glyph: Icons[toolRow.modelData.icon]; size: 16; color: Theme.txt2 }
            Label {
                Layout.fillWidth: true
                text: pageToolbox.t(toolRow.modelData.title); wrapMode: Text.WordWrap
                font.pixelSize: 14; font.weight: Font.DemiBold; color: Theme.txt
            }
        }
        Label {
            Layout.fillWidth: true; Layout.leftMargin: 26
            text: pageToolbox.t(toolRow.modelData.desc); wrapMode: Text.WordWrap
            font.pixelSize: 12; color: Theme.txt2
        }
        Flow {
            Layout.fillWidth: true; Layout.leftMargin: 26; Layout.topMargin: 6; Layout.bottomMargin: 14
            spacing: 8
            RlCombo {
                id: languageCombo
                objectName: "toolLanguageCombo"
                visible: toolRow.modelData.needsLanguage
                width: Math.min(toolRow.languages.length ? 200 : 420, parent.width)
                model: toolRow.languages
                label: function(folder) { return appBackend.languageLabel(folder) }
                enabled: toolRow.languages.length > 0
                currentIndex: Math.max(0, toolRow.languages.indexOf(appBackend.toolbox.defaultLanguage))
                emptyText: appBackend.uiTrigger, appBackend.getTextWithDefault("tool_no_translation", "This game has no translation yet")
            }
            Repeater {
                model: toolRow.modelData.actions
                QuietButton {
                    required property var modelData
                    text: pageToolbox.t(modelData.title)
                    width: Math.min(implicitWidth, parent.width)
                    enabled: !appBackend.toolbox.busy && (!modelData.needsLanguage || toolRow.languages.length > 0)
                    onClicked: {
                        if (modelData.needs === "") appBackend.toolbox.runTool(modelData.id, languageCombo.currentText)
                        else pageToolbox.pick(modelData.id, modelData.needs)
                    }
                }
            }
        }
        Item { Layout.fillHeight: true }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.cardBorder }
    }

    PageHeader {
        id: toolboxHeader
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        glyph: Icons.wrench
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_toolbox", "Toolbox")
        subtitle: appBackend.uiTrigger, appBackend.getTextWithDefault("toolbox_subtitle", "Helpers for the selected game.")
        maxContentWidth: 1100
    }

    ScrollView {
        id: viewToolbox
        anchors.top: toolboxHeader.bottom; anchors.bottom: parent.bottom
        anchors.left: parent.left; anchors.right: parent.right
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: RlScrollBar { view: viewToolbox }

        Item {
            width: viewToolbox.availableWidth
            implicitHeight: toolGrid.implicitHeight + 44
            GridLayout {
                id: toolGrid
                y: 20; x: (parent.width - width) / 2
                width: toolboxHeader.contentWidth
                columns: width < 900 ? 1 : 2
                columnSpacing: 40; rowSpacing: 18
                uniformCellWidths: true
                Repeater {
                    model: appBackend.toolbox.tools
                    ToolRow { Layout.fillHeight: true }
                }
            }
        }
    }
}
