// Reports of the last run: lines that were rejected, warnings, texts missed in the game.
// Visible in navigation only when appBackend.developerMode is enabled.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

Item {
    id: pageDeveloper
    Layout.fillWidth: true
    Layout.fillHeight: true

    onVisibleChanged: if (visible) developerBackend.refresh()

    PageHeader {
        id: devPageHeader
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        maxContentWidth: 100000
        glyph: Icons.stethoscope
        title: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_developer", "Geliştirici")
        subtitle: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_page_desc", "Engellenen satırları, kapsam uyarılarını ve tanılama raporunu inceleyin.")
        actions: [
            RlCombo {
                id: devPageLangCombo
                Layout.preferredWidth: 170
                enabled: developerBackend.languages.length > 0
                model: developerBackend.languages
                label: function(folder) { return appBackend.languageLabel(folder) }
                currentIndex: Math.max(0, developerBackend.languages.indexOf(developerBackend.language))
                onActivated: developerBackend.loadLanguage(currentText)
            },
            QuietButton {
                id: devPageRefreshBtn
                glyph: Icons.refreshCw
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_refresh", "Yenile")
                onClicked: developerBackend.refresh()
            },
            QuietButton {
                id: devPageOpenJsonBtn
                glyph: Icons.fileJson
                enabled: developerBackend.reportPath.length > 0
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_open_raw_report", "Raporu Aç (JSON)")
                onClicked: developerBackend.openRawReport()
            }
        ]
    }

    ColumnLayout {
        anchors.top: devPageHeader.bottom; anchors.topMargin: 14
        anchors.bottom: parent.bottom; anchors.bottomMargin: 14
        anchors.horizontalCenter: parent.horizontalCenter
        width: devPageHeader.contentWidth
        spacing: 10

        // Notice bar + Engine provenance
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Icon { glyph: Icons.info; size: 14; color: Theme.txtDim }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                font.pixelSize: 12
                color: Theme.txt2
                text: appBackend.uiTrigger, appBackend.getTextWithDefault(
                    "dev_report_notice",
                    "Not: diagnostic_<dil>.json ve bu sayfadaki teknik detaylar geliştiriciler ve ileri düzey incelemeler içindir."
                )
            }
            Label {
                visible: (developerBackend.summary.engine || "").length > 0
                text: (developerBackend.summary.engine || "") + (developerBackend.summary.model ? " / " + developerBackend.summary.model : "")
                color: Theme.txtDim
                font.pixelSize: 12
            }
        }

        RlSearch {
            id: devPageSearchBox
            Layout.fillWidth: true
            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_search_placeholder", "Satır, dosya veya uyarı ara...")
            onTextChanged: developerBackend.setSearchQuery(text)
        }

        // Filters
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Chip {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_filter_all", "Tümü")
                selected: developerBackend.categoryFilter === "all"
                onClicked: developerBackend.setCategoryFilter("all")
            }
            Chip {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_filter_blocked", "Engellenenler")
                dot: Theme.error
                selected: developerBackend.categoryFilter === "blocked"
                onClicked: developerBackend.setCategoryFilter("blocked")
            }
            Chip {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_filter_warnings", "Kapsam Uyarıları")
                dot: Theme.warn
                selected: developerBackend.categoryFilter === "warnings"
                onClicked: developerBackend.setCategoryFilter("warnings")
            }
            Chip {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_filter_files", "Etkilenen Dosyalar")
                selected: developerBackend.categoryFilter === "files"
                onClicked: developerBackend.setCategoryFilter("files")
            }
            Chip {
                text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_filter_runtime", "Missed in game")
                selected: developerBackend.categoryFilter === "runtime"
                onClicked: developerBackend.setCategoryFilter("runtime")
            }

            Item { Layout.fillWidth: true }

            Label {
                text: developerBackend.items.length + ""
                color: Theme.txtDim
                font.pixelSize: 12
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.cardBorder }

        // Flat list rows (EditorPage / LogPage style)
        ListView {
            id: devPageList
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: developerBackend.items
            ScrollBar.vertical: RlScrollBar {}

            Label {
                anchors.centerIn: parent
                visible: devPageList.count === 0
                text: appBackend.uiTrigger, appBackend.getTextWithDefault(
                    "dev_empty_state",
                    "Gösterilecek tanılama kaydı yok. Bir proje seçip çeviri çalıştırdıktan sonra burada listelenir."
                )
                color: Theme.txtDim
                font.pixelSize: 14
                horizontalAlignment: Text.AlignHCenter
                width: Math.min(parent.width - 40, 460)
                wrapMode: Text.WordWrap
            }

            delegate: Item {
                id: devPageRowItem
                transform: Translate { x: appBackend.rightToLeft ? 12 : 0 }  // the bar is on the left then
                width: devPageList.width - 12  // room for the scroll bar
                height: devPageRowCol.implicitHeight + 16

                Rectangle {
                    anchors.fill: parent
                    color: devPageRowMa.containsMouse ? Theme.cardHover : "transparent"
                }

                MouseArea {
                    id: devPageRowMa
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton
                }

                ColumnLayout {
                    id: devPageRowCol
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 6
                    anchors.rightMargin: 12
                    spacing: 4

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        Rectangle {
                            radius: 4
                            color: Theme.selected
                            implicitWidth: devPageBadgeLbl.implicitWidth + 12
                            implicitHeight: 20
                            Label {
                                id: devPageBadgeLbl
                                anchors.centerIn: parent
                                text: modelData.badge
                                color: modelData.category === "blocked" ? Theme.error
                                     : (modelData.category === "warnings" ? Theme.warn : Theme.txt2)
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                        }

                        Label {
                            Layout.fillWidth: true
                            text: modelData.title
                            color: Theme.txt
                            font.pixelSize: 14
                            font.weight: Font.DemiBold
                            elide: Text.ElideRight
                        }

                        QuietButton {
                            visible: (modelData.fileRel || modelData.editorQuery || "").length > 0
                            glyph: Icons.languages
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_open_in_editor", "Editörde Aç")
                            onClicked: {
                                editorBackend.focusEntry(
                                    developerBackend.language,
                                    modelData.editorQuery || "",
                                    modelData.fileRel || "",
                                    modelData.category === "runtime"
                                )
                                navIndex = 5
                            }
                        }

                        QuietButton {
                            visible: (modelData.filePath || "").length > 0
                            glyph: Icons.squarePen
                            text: appBackend.uiTrigger, appBackend.getTextWithDefault("dev_open_external_editor", "Harici Editörde Aç")
                            onClicked: developerBackend.openInExternalEditor(modelData.filePath)
                        }
                    }

                    Label {
                        Layout.fillWidth: true
                        visible: modelData.category === "runtime" || (modelData.detail || "").length > 0
                        text: modelData.category === "runtime"
                              ? appBackend.getTextWithDefault("dev_runtime_miss_detail", "The game displayed this text without a matching runtime translation.") + " " + (modelData.detail || "")
                              : (modelData.detail || "")
                        color: Theme.txt2
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }

                    Label {
                        Layout.fillWidth: true
                        visible: (modelData.filePath || "").length > 0
                        text: (modelData.filePath || "") + (modelData.line > 0 ? (":" + modelData.line) : "")
                        color: Theme.txtDim
                        font.pixelSize: 12
                        elide: Text.ElideMiddle
                    }
                }

                Rectangle {
                    anchors.bottom: parent.bottom
                    anchors.left: parent.left
                    anchors.right: parent.right
                    height: 1
                    color: Theme.cardBorder
                }
            }
        }
    }
}
