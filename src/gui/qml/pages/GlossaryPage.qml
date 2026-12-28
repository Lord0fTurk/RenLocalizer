// Glossary: searchable term list, import/export.
// Names that are not defined in this file
// (root, showToast(), navIndex, the file dialogs, ...) belong to Main.qml and
// resolve through the component that instantiates this one.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

Item {
    id: pageGlossary
    visible: navIndex === 4
    Layout.fillWidth: true
    Layout.fillHeight: true

    property string searchQuery: ""

    Connections {
        target: appBackend.glossary
        function onGlossaryToast(msg, kind) {
            showToast(msg, kind)
        }
    }

    function filteredGlossaryModel() {
        appBackend.uiTrigger
        var list = appBackend.glossary.glossaryList || []
        var q = pageGlossary.searchQuery
        if (!q) return list
        var result = []
        for (var i = 0; i < list.length; i++) {
            var item = list[i]
            var s = (item.source || "").toLowerCase()
            var t = (item.target || "").toLowerCase()
            if (s.indexOf(q) !== -1 || t.indexOf(q) !== -1) {
                result.push(item)
            }
        }
        return result
    }

    readonly property int emptyCount: (appBackend.glossary.glossaryList || []).filter(function(item) { return !item.target }).length

    PageHeader {
        id: header
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        glyph: Icons.bookA
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_title", "Glossary")
        subtitle: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_subtitle", "Words that are always translated the way you write here.")
        maxContentWidth: 1100
        actions: [
            QuietButton {
                glyph: Icons.download
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_import", "Import")
                onClicked: importGlossaryDialog.open()
            },
            QuietButton {
                glyph: Icons.upload
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_export", "Export")
                onClicked: exportGlossaryDialog.open()
            },
            PrimaryButton {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_add", "Add a word")
                onClicked: addGlossaryDialog.openEmpty()
            }
        ]
        RowLayout {
            Layout.fillWidth: true; Layout.bottomMargin: 2
            spacing: 12
            RlSearch {
                Layout.fillWidth: true
                hint: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_search_placeholder", "Search the glossary")
                onTextChanged: pageGlossary.searchQuery = text.trim().toLowerCase()
            }
            Label {
                text: appBackend.uiTrigger, (pageGlossary.searchQuery ? pageGlossary.filteredGlossaryModel().length + " / " : "")
                    + (appBackend.glossary.glossaryList || []).length + " " + appBackend.getTextWithDefault("glossary_count", "words")
                color: Theme.txt2; font.pixelSize: 12
            }
        }
    }

    ScrollView {
        id: glossaryScroll
        anchors.top: header.bottom; anchors.bottom: parent.bottom
        anchors.left: parent.left; anchors.right: parent.right
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: RlScrollBar { view: glossaryScroll }

        Item {
            width: glossaryScroll.availableWidth
            implicitHeight: column.implicitHeight + 40

            ColumnLayout {
                id: column
                y: 16; x: (parent.width - width) / 2
                width: header.contentWidth
                spacing: 12

                // Words without a translation, and the two ways to fill them
                Rectangle {
                    visible: pageGlossary.emptyCount > 0
                    Layout.fillWidth: true
                    implicitHeight: emptyRow.implicitHeight + 20
                    radius: 8; color: Theme.inputDeep; border.color: Theme.cardBorder; border.width: 1
                    RowLayout {
                        id: emptyRow
                        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        anchors.leftMargin: 14; anchors.rightMargin: 10
                        spacing: 8
                        Label {
                            Layout.fillWidth: true
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_empty_count", "Words without a translation: {count}").replace("{count}", pageGlossary.emptyCount)
                            color: Theme.txt; font.pixelSize: 14; wrapMode: Text.WordWrap
                        }
                        QuietButton {
                            glyph: Icons.languages
                            enabled: !appBackend.glossary.isTranslating
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_translate", "Translate them")
                            onClicked: appBackend.glossary.translateEmptyGlossary()
                        }
                        QuietButton {
                            glyph: Icons.clipboardCopy
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_fill", "Keep the original")
                            onClicked: appBackend.glossary.fillEmptyGlossaryWithSource()
                        }
                    }
                }

                RowLayout {
                    visible: glossaryListView.count > 0
                    Layout.fillWidth: true
                    spacing: 10
                    Label { text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_col_source", "Original"); font.pixelSize: 12; color: Theme.txt2; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                    Label { text: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_col_target", "Translation"); font.pixelSize: 12; color: Theme.txt2; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                    Item { Layout.preferredWidth: 36 }
                }

                ColumnLayout {
                    visible: glossaryListView.count === 0
                    Layout.fillWidth: true; Layout.topMargin: 70
                    spacing: 12
                    Icon { glyph: Icons.bookOpen; size: 36; color: Theme.txtDim; Layout.alignment: Qt.AlignHCenter }
                    Label {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                        text: appBackend.uiTrigger, pageGlossary.searchQuery.length > 0
                            ? appBackend.getTextWithDefault("glossary_no_search_results", "No word matches your search.")
                            : appBackend.getTextWithDefault("glossary_empty_state", "No words yet. Add names and terms that should always be translated the same way.")
                        font.pixelSize: 14; color: Theme.txt2
                    }
                }

                ListView {
                    id: glossaryListView
                    Layout.fillWidth: true
                    Layout.preferredHeight: contentHeight
                    model: pageGlossary.filteredGlossaryModel()
                    interactive: false
                    spacing: 6
                    delegate: RowLayout {
                        width: glossaryListView.width; spacing: 10
                        RlField {
                            id: sourceInput
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            value: modelData.source
                            onEditingFinished: {
                                var nextSource = text.trim()
                                if (!nextSource) { text = modelData.source; return }
                                if (nextSource !== modelData.source)
                                    appBackend.glossary.updateGlossaryItem(modelData.source, nextSource, modelData.target || "")
                            }
                        }
                        RlField {
                            id: targetInput
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            value: modelData.target || ""
                            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_empty", "No translation")
                            onEditingFinished: {
                                var nextTarget = text.trim()
                                if (nextTarget !== (modelData.target || ""))
                                    appBackend.glossary.addGlossaryItem(modelData.source, nextTarget)
                            }
                        }
                        QuietButton {
                            Layout.preferredWidth: 36
                            leftPadding: 0; rightPadding: 0
                            link: true; implicitHeight: 36
                            Accessible.name: appBackend.uiTrigger, appBackend.getTextWithDefault("glossary_btn_remove", "Remove")
                            ToolTip.visible: hovered; ToolTip.delay: 500; ToolTip.text: Accessible.name
                            onClicked: appBackend.glossary.removeGlossaryItem(modelData.source)
                            Icon { anchors.centerIn: parent; glyph: Icons.x; size: 16; color: parent.hovered ? Theme.error : Theme.txtDim }
                        }
                    }
                }
            }
        }
    }
}
