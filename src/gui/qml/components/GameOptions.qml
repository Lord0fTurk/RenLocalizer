// The options of the selected game, drawn from the list its module gives
// (appBackend.game). Nothing here may name an engine: a new one needs no QML.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Dialogs

ColumnLayout {
    id: gameOptions
    property string gameType: ""
    property var options: []
    property bool expanded: true         // closed, only what the game cannot do without is shown
    spacing: 14

    function label(pair) { return pair && pair.key ? appBackend.getTextWithDefault(pair.key, pair.text) : "" }
    function valueOf(id) {
        var all = appBackend.game.values[gameType]
        return all === undefined ? undefined : all[id]
    }

    Repeater {
        model: gameOptions.options
        delegate: ColumnLayout {
            id: row
            required property var modelData
            readonly property var value: gameOptions.valueOf(modelData.id)
            readonly property var choice: {
                for (var i = 0; i < modelData.choices.length; i++)
                    if (modelData.choices[i].value === value) return modelData.choices[i]
                return null
            }
            readonly property bool typed: ["text", "secret", "number", "file"].indexOf(modelData.kind) >= 0
            function store(newValue) { appBackend.game.setOption(gameOptions.gameType, modelData.id, newValue) }

            visible: gameOptions.expanded || modelData.required
            Layout.fillWidth: true
            spacing: 6

            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 3
                    Label {
                        Layout.fillWidth: true
                        text: appBackend.uiTrigger, gameOptions.label(row.modelData.title)
                        color: Theme.txt; font.pixelSize: 14; font.weight: Font.DemiBold
                        wrapMode: Text.WordWrap
                    }
                    Label {
                        visible: text.length > 0
                        Layout.fillWidth: true
                        text: appBackend.uiTrigger, gameOptions.label(row.modelData.hint)
                        color: Theme.txt2; font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                }
                RlSwitch {
                    visible: row.modelData.kind === "switch"
                    checked: row.value === true
                    onToggled: row.store(checked)
                }
            }

            Rectangle {
                visible: row.modelData.kind === "choice"
                implicitWidth: choiceRow.implicitWidth + 6; implicitHeight: 36
                radius: 6; color: Theme.input
                border.color: Theme.borderControl; border.width: 1
                Row {
                    id: choiceRow
                    anchors.centerIn: parent
                    Repeater {
                        model: row.modelData.choices
                        delegate: Button {
                            id: choiceButton
                            required property var modelData
                            readonly property bool active: row.value === modelData.value
                            implicitHeight: 30
                            topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                            leftPadding: 14; rightPadding: 14; topPadding: 0; bottomPadding: 0
                            text: appBackend.uiTrigger, gameOptions.label(modelData.title)
                            onClicked: row.store(modelData.value)
                            background: Rectangle {
                                radius: 5
                                color: choiceButton.active ? Theme.cardHover : "transparent"
                                border.color: choiceButton.visualFocus ? Theme.accent : "transparent"
                                border.width: 1
                            }
                            contentItem: Label {
                                text: choiceButton.text
                                color: choiceButton.active ? Theme.txt : Theme.txt2
                                font.pixelSize: 14
                                font.weight: choiceButton.active ? Font.DemiBold : Font.Normal
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }
            }
            Label {
                visible: text.length > 0
                Layout.fillWidth: true
                text: appBackend.uiTrigger, row.choice ? (row.choice.recommended ? appBackend.getTextWithDefault("badge_recommended", "Recommended") + ". " : "")
                                                         + gameOptions.label(row.choice.hint) : ""
                color: Theme.txt2; font.pixelSize: 12
                wrapMode: Text.WordWrap
            }

            RowLayout {
                visible: row.typed
                Layout.fillWidth: true
                spacing: 8
                TextField {
                    id: field
                    Layout.fillWidth: true
                    implicitHeight: 34
                    topPadding: 0; bottomPadding: 0; leftPadding: 12; rightPadding: 12
                    verticalAlignment: TextInput.AlignVCenter
                    font.pixelSize: 14; color: Theme.txt
                    selectByMouse: true
                    echoMode: row.modelData.kind === "secret" && !activeFocus ? TextInput.Password : TextInput.Normal
                    text: row.value === undefined || row.value === null ? "" : String(row.value)
                    onEditingFinished: if (text !== String(row.value)) row.store(text)
                    background: Rectangle {
                        radius: 6; color: Theme.input
                        border.color: field.activeFocus ? Theme.accent : Theme.borderControl; border.width: 1
                    }
                }
                Button {
                    id: browse
                    visible: row.modelData.kind === "file"
                    implicitHeight: 34
                    topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                    leftPadding: 12; rightPadding: 12; topPadding: 0; bottomPadding: 0
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("browse_file", "Choose file")
                    onClicked: picker.open()
                    background: Rectangle {
                        radius: 6; color: browse.hovered ? Theme.surfaceSubtle : "transparent"
                        border.color: browse.visualFocus ? Theme.accent : Theme.borderControl; border.width: 1
                    }
                    contentItem: IconLabel { glyph: Icons.folderOpen; text: browse.text; color: Theme.txt; iconColor: Theme.txt2; font.pixelSize: 14 }
                }
                FileDialog { id: picker; onAccepted: row.store(appBackend.urlToPath(selectedFile.toString())) }
            }
        }
    }
}
