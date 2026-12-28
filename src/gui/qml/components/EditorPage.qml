// Translation editor page: browse and hand-edit game/tl/<language>/*.rpy.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

Item {
    id: page

    // Wide enough for the list and the text side by side
    readonly property bool wide: width >= 1060
    // Too low for everything: the text boxes matter more than the lines around them
    readonly property bool low: !wide && height < 600
    property string pendingLanguage: ""

    function t(key, fallback) {
        return appBackend.uiTrigger, appBackend.getTextWithDefault(key, fallback)
    }

    // Push the text in the translation box into the store before anything
    // that changes the selection or writes files.
    function commitPending() {
        if (!editorBackend.selected || editorBackend.selected.id === undefined || editorBackend.locked)
            return
        if (transArea.text !== (editorBackend.selected.translated || ""))
            editorBackend.applyEdit(transArea.text)
    }

    // Warning for the text being typed; the row itself is updated when the
    // edit is committed (moving to another line, saving, filtering...).
    property string liveProblem: ""

    // Ctrl+Enter: keep the edit and move to the next line (next page at the end).
    function selectNext() {
        commitPending()
        var rows = editorBackend.rows
        var id = editorBackend.selected.id
        for (var i = 0; i < rows.length; i++) {
            if (rows[i].id !== id)
                continue
            if (i + 1 < rows.length) {
                editorBackend.select(rows[i + 1].id)
                rowList.positionViewAtIndex(i + 1, ListView.Contain)
            } else if (editorBackend.page < editorBackend.pageCount) {
                editorBackend.setPage(editorBackend.page + 1)
                rowList.positionViewAtBeginning()
            }
            break
        }
        transArea.forceActiveFocus()
        transArea.cursorPosition = transArea.length
    }

    // Shift+click checks a range, a plain or Ctrl click one line.
    function pickRow(id, modifiers) {
        if (modifiers & Qt.ShiftModifier)
            editorBackend.pickRange(id)
        else
            editorBackend.togglePick(id)
    }

    function openLanguage(name) {
        if (!name || name === editorBackend.language && editorBackend.loaded)
            return
        commitPending()
        if (editorBackend.hasUnsavedChanges) {
            pendingLanguage = name
            unsavedDialog.open()
            return
        }
        editorBackend.loadLanguage(name)
    }

    function statusColor(row) {
        if (row.problem) return Theme.warn
        if (row.modified) return Theme.accent
        if (row.status === "translated") return Theme.success
        return Theme.txtDim
    }

    function start() {
        editorBackend.refreshLanguages()
        if (!editorBackend.loaded) {
            var lang = editorBackend.preferredLanguage()
            if (lang) editorBackend.loadLanguage(lang)
        }
    }

    onVisibleChanged: if (visible) start()

    Shortcut {
        sequences: ["Ctrl+S"]
        enabled: page.visible
        onActivated: { page.commitPending(); editorBackend.save() }
    }

    Connections {
        target: editorBackend
        function onSelectedChanged() {
            transArea.text = editorBackend.selected.translated || ""
            page.liveProblem = editorBackend.selected.problemText || ""
        }
        function onPageChanged() {
            if (searchField.text !== editorBackend.search) {
                searchField.text = editorBackend.search
                searchTimer.stop()
            }
        }
    }

    Timer {
        id: liveCheckTimer
        interval: 300
        onTriggered: page.liveProblem = editorBackend.selected.id === undefined ? "" : editorBackend.problemFor(transArea.text)
    }

    // Selection mark: an empty ring, or a ticked one.
    component PickBox: Item {
        property bool checked: false
        implicitWidth: 16; implicitHeight: 16
        Rectangle {
            anchors.centerIn: parent
            width: 14; height: 14; radius: 7
            visible: !parent.checked
            color: "transparent"
            border.color: Theme.txtDim
        }
        Icon { anchors.centerIn: parent; visible: parent.checked; glyph: Icons.circleCheck; size: 16; color: Theme.txt }
    }

    // A line of advice about the selected text
    component Advice: RowLayout {
        property alias text: adviceText.text
        Layout.fillWidth: true
        spacing: 8
        Icon { glyph: Icons.triangleAlert; size: 14; color: Theme.warn; Layout.alignment: Qt.AlignTop; Layout.topMargin: 1 }
        Label { id: adviceText; Layout.fillWidth: true; color: Theme.warn; font.pixelSize: 12; wrapMode: Text.WordWrap }
    }
    // The line before or after the selected one in the game
    component Neighbour: RowLayout {
        property string speaker: ""
        property string line: ""
        property alias pointing: arrow.pointing
        visible: line.length > 0 && !page.low
        Layout.fillWidth: true
        spacing: 6
        Chevron { id: arrow; size: 7; color: Theme.txtDim }
        Label {
            Layout.fillWidth: true
            text: (parent.speaker ? parent.speaker + ": " : "") + parent.line
            color: Theme.txtDim; font.pixelSize: 12; elide: Text.ElideRight; textFormat: Text.PlainText
        }
    }
    component PageButton: QuietButton {
        property alias pointing: turn.pointing
        implicitWidth: 36; leftPadding: 0; rightPadding: 0
        Chevron { id: turn; anchors.centerIn: parent }
    }
    component FilterChip: Chip {
        property string key: ""
        selected: editorBackend.statusFilter === key
        onClicked: { page.commitPending(); editorBackend.setStatusFilter(key) }
    }

    PageHeader {
        id: editorHeader
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        maxContentWidth: 100000 // a list to work in: the whole width
        glyph: Icons.squarePen
        title: page.t("editor_title", "Texts")
        subtitle: editorBackend.gameName ? editorBackend.gameName : page.t("editor_subtitle", "Read and correct the translation of a game line by line")
        actions: [
            RlCombo {
                id: langCombo
                objectName: "editorLanguageCombo"
                Layout.preferredWidth: 170
                model: editorBackend.languages
                label: function(folder) { return appBackend.languageLabel(folder) }
                enabled: !editorBackend.busy && count > 0
                currentIndex: Math.max(0, editorBackend.languages.indexOf(editorBackend.language))
                onActivated: page.openLanguage(currentText)
            },
            QuietButton {
                glyph: Icons.refreshCw
                text: page.t("editor_reload", "Reload")
                enabled: !editorBackend.busy
                onClicked: { page.commitPending(); page.start(); if (editorBackend.loaded) editorBackend.reload() }
            },
            PrimaryButton {
                text: page.t("editor_save", "Save") + (editorBackend.stats.modified ? " (" + editorBackend.stats.modified + ")" : "")
                enabled: editorBackend.loaded && !editorBackend.busy && !editorBackend.locked
                onClicked: { page.commitPending(); editorBackend.save() }
            }
        ]
    }

    ColumnLayout {
        anchors.top: editorHeader.bottom; anchors.topMargin: 14
        anchors.bottom: parent.bottom; anchors.bottomMargin: 14
        anchors.horizontalCenter: parent.horizontalCenter
        width: editorHeader.contentWidth
        spacing: 10

        // ── Notices ──────────────────────────────────────────────────
        Rectangle {
            Layout.fillWidth: true
            visible: editorBackend.locked
            implicitHeight: 34; radius: 8
            color: Theme.warnDim; border.color: Theme.warn
            IconLabel {
                anchors.centerIn: parent
                glyph: Icons.lock
                text: page.t("editor_locked", "A translation is running; the editor is read-only until it finishes.")
                color: Theme.warn; font.pixelSize: 12
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.topMargin: 70
            visible: !editorBackend.busy && editorBackend.languages.length === 0
            spacing: 12
            Icon { glyph: Icons.squarePen; size: 36; color: Theme.txtDim; Layout.alignment: Qt.AlignHCenter }
            Label {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: page.t("editor_no_languages", "This game has no translation yet. Select a game and run a translation first.")
                color: Theme.txt2; font.pixelSize: 14; wrapMode: Text.WordWrap
            }
        }
        BusyIndicator {
            Layout.alignment: Qt.AlignHCenter
            visible: editorBackend.busy && !editorBackend.loaded
            running: visible
        }
        // The row list is the only item that takes the spare height; while it
        // is hidden this keeps the header and the notices at the top.
        Item {
            Layout.fillHeight: true
            visible: !editorBackend.loaded
        }

        // ── Stats and filters ────────────────────────────────────────
        Flow {
            Layout.fillWidth: true
            visible: editorBackend.loaded
            spacing: 8
            FilterChip { key: "all"; text: page.t("editor_status_all", "All"); count: editorBackend.stats.total || 0 }
            FilterChip { key: "untranslated"; dot: Theme.txtDim; text: page.t("editor_status_untranslated", "Untranslated"); count: (editorBackend.stats.empty || 0) + (editorBackend.stats.source_copy || 0) }
            FilterChip { key: "translated"; dot: Theme.success; text: page.t("editor_status_translated", "Translated"); count: Math.max(0, (editorBackend.stats.total || 0) - (editorBackend.stats.empty || 0) - (editorBackend.stats.source_copy || 0)) }
            FilterChip { key: "modified"; dot: Theme.accent; text: page.t("editor_status_modified", "Unsaved"); count: editorBackend.stats.modified || 0 }
            FilterChip { key: "warnings"; dot: Theme.warn; text: page.t("editor_status_warnings", "Warnings"); count: editorBackend.stats.warnings || 0 }
            FilterChip {
                key: "rejected"; dot: Theme.error; text: page.t("editor_status_rejected", "Rejected"); count: editorBackend.stats.rejected || 0
                visible: count > 0
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: editorBackend.loaded
            spacing: 8
            RlSearch {
                id: searchField
                Layout.fillWidth: true
                hint: page.t("editor_search_placeholder", "Search original, translation or speaker")
                onTextChanged: searchTimer.restart()
                Timer {
                    id: searchTimer
                    interval: 250
                    onTriggered: { page.commitPending(); editorBackend.setSearch(searchField.text) }
                }
            }
            RlCombo {
                id: fileCombo
                Layout.preferredWidth: page.wide ? 220 : 160
                model: [page.t("editor_all_files", "All files")].concat(editorBackend.files)
                currentIndex: editorBackend.fileFilter === "all" ? 0 : Math.max(0, editorBackend.files.indexOf(editorBackend.fileFilter) + 1)
                onActivated: function(index) {
                    page.commitPending()
                    editorBackend.setFileFilter(index === 0 ? "all" : editorBackend.files[index - 1])
                }
            }
            RlCombo {
                id: kindCombo
                Layout.preferredWidth: page.wide ? 180 : 130
                readonly property var keys: ["all", "dialogue", "string"]
                model: [page.t("editor_kind_all", "All types"), page.t("editor_kind_dialogue", "Dialogue"), page.t("editor_kind_string", "Interface text")]
                currentIndex: Math.max(0, keys.indexOf(editorBackend.kindFilter))
                onActivated: function(index) { page.commitPending(); editorBackend.setKindFilter(keys[index]) }
            }
            QuietButton {
                glyph: Icons.replace
                text: page.t("editor_replace", "Replace")
                enabled: !editorBackend.locked && !editorBackend.batchRunning
                onClicked: { page.commitPending(); replaceDialog.open() }
            }
        }

        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: editorBackend.loaded
            columns: page.wide ? 2 : 1
            columnSpacing: 16; rowSpacing: 10

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: page.wide ? 1.4 : -1
                spacing: 10

                // ── Line list ────────────────────────────────────────────────
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: page.low ? 108 : 160
                    radius: 8
                    color: Theme.card
                    border.color: Theme.cardBorder

                    ListView {
                        id: rowList
                        anchors.fill: parent
                        anchors.margins: 4
                        clip: true
                        model: editorBackend.rows
                        ScrollBar.vertical: RlScrollBar {}
                        delegate: Rectangle {
                            transform: Translate { x: appBackend.rightToLeft ? 12 : 0 }  // the bar is on the left then
                            width: rowList.width - 12  // room for the scroll bar
                            height: 50
                            radius: 6
                            readonly property bool current: editorBackend.selected.id === modelData.id
                            color: current ? Theme.selected : (rowMouse.containsMouse ? Theme.cardHover : "transparent")
                            MouseArea {
                                id: rowMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: function(mouse) {
                                    if (mouse.modifiers & (Qt.ShiftModifier | Qt.ControlModifier)) {
                                        page.pickRow(modelData.id, mouse.modifiers)
                                        return
                                    }
                                    var target = index
                                    page.commitPending()
                                    editorBackend.select(modelData.id)
                                    rowList.positionViewAtIndex(target, ListView.Contain)
                                }
                            }
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 10; anchors.rightMargin: 10
                                spacing: 10
                                PickBox {
                                    checked: editorBackend.pickedOnPage.indexOf(modelData.id) >= 0
                                    MouseArea {
                                        anchors.fill: parent; anchors.margins: -8
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: function(mouse) { page.pickRow(modelData.id, mouse.modifiers) }
                                    }
                                }
                                Rectangle { width: 8; height: 8; radius: 4; color: page.statusColor(modelData) }
                                Label {
                                    Layout.preferredWidth: page.wide ? 90 : 76
                                    text: modelData.speaker || (modelData.kind === "string" ? "UI" : "—")
                                    color: Theme.txt2; font.pixelSize: 12; elide: Text.ElideRight
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Label {
                                        Layout.fillWidth: true
                                        text: modelData.original; horizontalAlignment: Text.AlignLeft
                                        color: Theme.txt2; font.pixelSize: 12; elide: Text.ElideRight; textFormat: Text.PlainText
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: modelData.translated || "—"
                                        color: modelData.status === "translated" ? Theme.txt : Theme.txtDim
                                        horizontalAlignment: Text.AlignLeft
                                        font.pixelSize: 14; elide: Text.ElideRight; textFormat: Text.PlainText
                                    }
                                }
                                Label {
                                    text: modelData.file + ":" + modelData.line
                                    color: Theme.txtDim; font.pixelSize: 12
                                    visible: rowList.width > 460
                                }
                            }
                        }
                        Label {
                            anchors.centerIn: parent
                            visible: rowList.count === 0
                            text: page.t("editor_empty", "No lines match the filters.")
                            color: Theme.txtDim
                        }
                    }
                }

                // ── Paging ───────────────────────────────────────────────────
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    PickBox {
                        checked: rowList.count > 0 && editorBackend.pickedOnPage.length === rowList.count
                        Layout.leftMargin: 14
                        Layout.rightMargin: 4
                        MouseArea {
                            id: pageCheckMouse
                            anchors.fill: parent; anchors.margins: -8
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: editorBackend.togglePickPage()
                        }
                        ToolTip.visible: pageCheckMouse.containsMouse
                        ToolTip.text: page.t("editor_pick_page", "Check every line on this page")
                    }
                    QuietButton {
                        text: page.t("editor_pick_all", "Select all") + " (" + editorBackend.totalCount + ")"
                        enabled: editorBackend.totalCount > 0
                        onClicked: editorBackend.pickAll()
                    }
                    QuietButton {
                        visible: editorBackend.pickedCount > 0 && !editorBackend.batchRunning
                        text: page.t("editor_pick_clear", "Clear")
                        onClicked: editorBackend.clearPicks()
                    }
                    QuietButton {
                        objectName: "editorTranslatePicked"
                        glyph: Icons.sparkles
                        visible: !editorBackend.batchRunning
                        text: page.t("editor_translate_picked", "Translate selected") + " (" + editorBackend.pickedCount + ")"
                        enabled: editorBackend.pickedCount > 0 && !editorBackend.locked && !editorBackend.busy
                        onClicked: { page.commitPending(); editorBackend.translatePicked() }
                    }
                    BusyIndicator {
                        visible: editorBackend.batchRunning; running: visible
                        Layout.preferredWidth: 28; Layout.preferredHeight: 28
                    }
                    Label {
                        visible: editorBackend.batchRunning
                        text: editorBackend.batchDone + " / " + editorBackend.batchTotal
                        color: Theme.txt2; font.pixelSize: 12
                    }
                    QuietButton {
                        visible: editorBackend.batchRunning
                        text: page.t("editor_batch_stop", "Stop")
                        onClicked: editorBackend.stopBatch()
                    }
                    Item { Layout.fillWidth: true }
                    PageButton {
                        pointing: appBackend.rightToLeft ? "right" : "left"; Accessible.name: page.t("page_previous", "Previous page")
                        enabled: editorBackend.page > 1
                        onClicked: { page.commitPending(); editorBackend.setPage(editorBackend.page - 1) }
                    }
                    Label {
                        text: editorBackend.page + " / " + editorBackend.pageCount
                        color: Theme.txt2; font.pixelSize: 12
                    }
                    PageButton {
                        pointing: appBackend.rightToLeft ? "left" : "right"; Accessible.name: page.t("page_next", "Next page")
                        enabled: editorBackend.page < editorBackend.pageCount
                        onClicked: { page.commitPending(); editorBackend.setPage(editorBackend.page + 1) }
                    }
                }
            }

            // ── Detail ───────────────────────────────────────────────────
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                // Beside the list it has the whole height; under it 270 when there is
                // room, and on short windows it gives way down to 190 instead of
                // pushing its buttons out of the page.
                Layout.preferredWidth: page.wide ? 1 : -1
                Layout.preferredHeight: page.wide ? -1 : 270
                Layout.maximumHeight: page.wide ? Number.POSITIVE_INFINITY : 270
                Layout.minimumHeight: 190
                visible: editorBackend.selected.id !== undefined
                radius: 8
                color: Theme.card
                border.color: page.liveProblem ? Theme.warn : Theme.cardBorder

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: page.wide ? 16 : 12
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Label {
                            text: editorBackend.selected.speaker || (editorBackend.selected.kind === "string" ? page.t("editor_kind_string", "Interface text") : editorBackend.selected.kind === "text" ? "" : page.t("editor_narrator", "Narrator"))
                            color: Theme.txt; font.weight: Font.DemiBold; font.pixelSize: 14
                        }
                        Label {
                            Layout.fillWidth: true
                            text: (editorBackend.selected.file || "") + ":" + (editorBackend.selected.line || "")
                                  + (editorBackend.selected.sourceRef ? "  (" + editorBackend.selected.sourceRef + ")" : "")
                            color: Theme.txtDim; font.pixelSize: 12; elide: Text.ElideMiddle
                        }
                    }
                    Advice {
                        visible: !!page.liveProblem
                        text: page.liveProblem + " " + page.t("editor_problem_hint", "The next translation run would replace this line.")
                    }
                    Advice {
                        visible: !!editorBackend.selected.rejectedText
                        text: page.t("editor_rejected_note", "The last run rejected the service's translation of this line and kept the original:") + " " + (editorBackend.selected.rejectedText || "")
                    }
                    Advice {
                        visible: !!editorBackend.selected.id && !editorBackend.selected.rejectedText
                                 && ["empty", "source_copy"].indexOf(editorBackend.selected.status) >= 0
                        text: editorBackend.selected.status === "empty"
                              ? page.t("editor_missing_empty", "This line has no saved translation.")
                              : page.t("editor_missing_source", "The saved text matches the original.")
                    }
                    Neighbour { pointing: "up"; speaker: editorBackend.selected.prevSpeaker || ""; line: editorBackend.selected.prevText || "" }
                    GridLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        columns: page.wide ? 1 : 2
                        columnSpacing: 10; rowSpacing: 10
                        // A TextArea only scrolls inside a ScrollView/Flickable; without
                        // one the lines below the box are unreachable.
                        ScrollView {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            Layout.preferredWidth: 1; Layout.preferredHeight: 1
                            clip: true
                            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            TextArea {
                                readOnly: true
                                selectByMouse: true
                                wrapMode: TextEdit.Wrap
                                textFormat: TextEdit.PlainText
                                topInset: 0; bottomInset: 0; padding: 10; topPadding: 10
                                text: editorBackend.selected.original || ""
                                color: Theme.txt2; font.pixelSize: 14
                                background: Rectangle { radius: 8; color: Theme.inputDeep; border.color: Theme.cardBorder }
                            }
                        }
                        ScrollView {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            Layout.preferredWidth: 1; Layout.preferredHeight: 1
                            clip: true
                            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            TextArea {
                                id: transArea
                                objectName: "editorTranslationArea"
                                readOnly: editorBackend.locked || editorBackend.batchRunning
                                selectByMouse: true
                                wrapMode: TextEdit.Wrap
                                textFormat: TextEdit.PlainText
                                topInset: 0; bottomInset: 0; padding: 10; topPadding: 10
                                color: Theme.txt; font.pixelSize: 14
                                background: Rectangle { radius: 8; color: Theme.input; border.color: transArea.activeFocus ? Theme.accent : Theme.borderControl }
                                onTextChanged: liveCheckTimer.restart()
                                Keys.onPressed: function(event) {
                                    if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && (event.modifiers & Qt.ControlModifier)) {
                                        page.selectNext()
                                        event.accepted = true
                                    }
                                }
                            }
                        }
                    }
                    Neighbour { pointing: "down"; speaker: editorBackend.selected.nextSpeaker || ""; line: editorBackend.selected.nextText || "" }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        // Codes of the original: a click puts one into the translation
                        ListView {
                            id: tokenList
                            Layout.fillWidth: true; implicitHeight: 26
                            visible: count > 0
                            orientation: ListView.Horizontal; clip: true
                            spacing: 6
                            model: editorBackend.selected.tokens || []
                            delegate: Chip {
                                required property string modelData
                                implicitHeight: 26
                                text: modelData
                                onClicked: if (!editorBackend.locked && !editorBackend.batchRunning) { transArea.insert(transArea.cursorPosition, modelData); transArea.forceActiveFocus() }
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            visible: !tokenList.visible
                            text: page.t("editor_next_hint", "Ctrl+Enter: next line")
                            color: Theme.txtDim; font.pixelSize: 12; wrapMode: Text.WordWrap
                        }
                        QuietButton {
                            glyph: Icons.undo2
                            text: page.t("editor_revert", "Revert")
                            enabled: !editorBackend.locked && !editorBackend.batchRunning && !!editorBackend.selected.modified
                            onClicked: editorBackend.revertSelected()
                        }
                        QuietButton {
                            glyph: Icons.sparkles
                            text: page.t("editor_retry_selected", "Translate this line again")
                            enabled: !editorBackend.locked && !editorBackend.busy
                            onClicked: { page.commitPending(); editorBackend.suggest() }
                        }
                    }
                }
            }
        }
    }

    RlDialog {
        id: replaceDialog
        heading: page.t("editor_replace", "Replace")
        note: page.t("editor_replace_hint", "Only translations shown by the current filters change. Tags and [variables] are never touched.")
        RlField { id: findField; Layout.fillWidth: true; hint: page.t("editor_find", "Find") }
        RlField { id: replaceField; Layout.fillWidth: true; hint: page.t("editor_replace_with", "Replace with") }
        CheckBox { id: caseBox; text: page.t("editor_match_case", "Match case"); font.pixelSize: 14; Material.accent: Theme.accent }
        buttons: [
            PrimaryButton {
                text: page.t("editor_replace_apply", "Replace all")
                enabled: findField.text.length > 0
                onClicked: {
                    editorBackend.replaceAll(findField.text, replaceField.text, caseBox.checked)
                    replaceDialog.close()
                }
            },
            QuietButton { text: page.t("editor_cancel", "Cancel"); onClicked: replaceDialog.close() }
        ]
    }

    // Unsaved changes when another language is picked
    RlDialog {
        id: unsavedDialog
        heading: page.t("editor_unsaved_title", "Unsaved changes")
        note: page.t("editor_unsaved_switch", "Your unsaved edits will be lost if you open another language.")
        onRejected: langCombo.currentIndex = Math.max(0, editorBackend.languages.indexOf(editorBackend.language))
        buttons: [
            QuietButton {
                danger: true
                text: page.t("editor_discard", "Discard")
                onClicked: { unsavedDialog.close(); editorBackend.loadLanguage(page.pendingLanguage) }
            },
            QuietButton { text: page.t("editor_cancel", "Cancel"); onClicked: unsavedDialog.reject() }
        ]
    }
}
