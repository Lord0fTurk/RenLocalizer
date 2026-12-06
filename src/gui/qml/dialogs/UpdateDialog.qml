// Offers a newer release and drives in-app download/verification/apply.
// Names that are not defined in this file (root, showToast(), appBackend,
// editorBackend, ...) belong to Main.qml and resolve through the component context.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Window
import "../components"

Dialog {
    id: updateDialog
    anchors.centerIn: parent
    width: Math.min(500, root.width * 0.88)
    padding: 0
    header: null
    footer: null
    modal: true
    closePolicy: isBusy ? Popup.NoAutoClose : (Popup.CloseOnEscape | Popup.CloseOnPressOutside)
    standardButtons: Dialog.NoButton

    property string latestVersion: ""
    property string releaseUrl: ""
    property string updateState: "idle" // idle | downloading | verifying | extracting | applying | error | cancelled
    property real downloadProgress: 0.0
    property string progressText: ""
    property string errorMessage: ""
    property bool confirmDiscardEditor: false

    readonly property bool isBusy: updateState === "downloading"
                                || updateState === "verifying"
                                || updateState === "extracting"
                                || updateState === "applying"

    onAboutToShow: {
        updateState = "idle"
        downloadProgress = 0.0
        progressText = ""
        errorMessage = ""
        confirmDiscardEditor = false
    }

    Connections {
        target: appBackend
        function onUpdateDownloadProgress(progress, statusText) {
            updateDialog.downloadProgress = progress
            updateDialog.progressText = statusText
        }
        function onUpdateDownloadStateChanged(state, errorMessage) {
            if (state === "cancelled") {
                updateDialog.updateState = "idle"
                updateDialog.downloadProgress = 0.0
                updateDialog.progressText = ""
                showToast(appBackend.getTextWithDefault("update_cancelled_msg", "Güncelleme iptal edildi."), "info")
                return
            }
            updateDialog.updateState = state
            updateDialog.errorMessage = errorMessage || ""
        }
    }

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0.0; to: 1.0; duration: 180; easing.type: Easing.OutCubic }
        NumberAnimation { property: "scale"; from: 0.94; to: 1.0; duration: 180; easing.type: Easing.OutCubic }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; from: 1.0; to: 0.0; duration: 140; easing.type: Easing.InQuad }
        NumberAnimation { property: "scale"; from: 1.0; to: 0.96; duration: 140; easing.type: Easing.InQuad }
    }

    Overlay.modal: Rectangle {
        color: Theme.alpha(Theme.black, 0.65)
    }

    background: Rectangle {
        color: Theme.card
        radius: 10
        border.color: Theme.borderControl
        border.width: 1
        clip: true
    }

    contentItem: ColumnLayout {
        spacing: 16

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 18
            Layout.topMargin: 20
            spacing: 14

            Rectangle {
                width: 40; height: 40; radius: 20
                color: "transparent"
                border.color: Theme.borderControl; border.width: 1

                Icon {
                    anchors.centerIn: parent
                    glyph: Icons.rocket
                    size: 20
                    color: Theme.txt2
                }
            }

            ColumnLayout {
                spacing: 2
                Layout.fillWidth: true

                Label {
                    text: appBackend.uiTrigger, cleanModalTitle(appBackend.getTextWithDefault("update_available_title", "Yeni Sürüm Mevcut"))
                    font.pixelSize: 18; font.bold: true; color: Theme.txt
                }
                RowLayout {
                    spacing: 8
                    visible: updateDialog.latestVersion.length > 0
                    Label {
                        text: updateDialog.latestVersion.indexOf("v") === 0 ? updateDialog.latestVersion : ("v" + updateDialog.latestVersion)
                        font.pixelSize: 12; color: Theme.accent; font.bold: true
                    }
                    Label {
                        text: appBackend.updateAssetSizeMB.length > 0 ? ("(" + appBackend.updateAssetSizeMB + ")") : ""
                        font.pixelSize: 11; color: Theme.txt2
                        visible: text.length > 0
                    }
                }
            }

            Item { Layout.fillWidth: true }
            Rectangle {
                width: 30; height: 30; radius: 15
                visible: !updateDialog.isBusy
                color: closeUpdateMa.containsMouse ? Theme.alpha(Theme.white, 0.12) : "transparent"
                scale: closeUpdateMa.pressed ? 0.92 : (closeUpdateMa.containsMouse ? 1.08 : 1.0)
                Behavior on scale { NumberAnimation { duration: 120 } }
                Behavior on color { ColorAnimation { duration: 120 } }

                Label {
                    anchors.centerIn: parent
                    text: "✕"
                    color: closeUpdateMa.containsMouse ? Theme.white : Theme.txtDim
                    font.pixelSize: 13; font.bold: true
                }
                MouseArea {
                    id: closeUpdateMa
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: updateDialog.close()
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 20
            Layout.preferredHeight: updateBodyCol.implicitHeight + 28
            radius: 12
            color: Theme.input
            border.color: updateDialog.updateState === "error" ? Theme.error : Theme.borderControl
            border.width: 1

            ColumnLayout {
                id: updateBodyCol
                anchors.fill: parent
                anchors.margins: 14
                spacing: 8

                // Idle state message
                Label {
                    visible: updateDialog.updateState === "idle"
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_available_msg", "RenLocalizer'ın yeni bir sürümü yayınlandı.")
                    color: Theme.txt
                    font.pixelSize: 13
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
                Label {
                    visible: updateDialog.updateState === "idle"
                    text: appBackend.uiTrigger, appBackend.updateCanAutoUpdate
                        ? appBackend.getTextWithDefault("update_auto_ready_hint", "Uygulama içi otomatik güncelleme hazır. Şimdi Güncelle'ye tıklayarak indirip kurabilirsiniz.")
                        : (appBackend.updateAutoReason === "translocated"
                            ? appBackend.getTextWithDefault("update_macos_translocated_hint", "Otomatik güncelleme için uygulamayı Applications klasörüne taşıyın. Şimdilik GitHub üzerinden indirebilirsiniz.")
                            : appBackend.getTextWithDefault("update_available_click", "Güncellemeyi indirmek için İndir butonuna tıklayın."))
                    color: Theme.txt2
                    font.pixelSize: 12
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }

                // Unsaved editor warning
                Label {
                    visible: updateDialog.updateState === "idle" && updateDialog.confirmDiscardEditor
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_unsaved_editor_warn", "Editörde kaydedilmemiş değişiklikler var! Yine de güncellemek için Şimdi Güncelle'ye tekrar tıklayın.")
                    color: Theme.warn
                    font.pixelSize: 12
                    font.bold: true
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }

                // Progress states
                Label {
                    visible: updateDialog.isBusy
                    text: appBackend.uiTrigger, updateDialog.updateState === "downloading"
                        ? appBackend.getTextWithDefault("update_stage_downloading", "Güncelleme indiriliyor...")
                        : (updateDialog.updateState === "verifying"
                            ? appBackend.getTextWithDefault("update_stage_verifying", "SHA-256 bütünlük doğrulaması yapılıyor...")
                            : (updateDialog.updateState === "extracting"
                                ? appBackend.getTextWithDefault("update_stage_extracting", "Paket çıkartılıyor...")
                                : appBackend.getTextWithDefault("update_stage_applying", "Güncelleme uygulanıyor, yeniden başlatılıyor...")))
                    color: Theme.txt
                    font.pixelSize: 13
                    font.bold: true
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }

                ProgressBar {
                    visible: updateDialog.isBusy
                    Layout.fillWidth: true
                    from: 0.0
                    to: 1.0
                    value: updateDialog.downloadProgress
                    indeterminate: updateDialog.updateState !== "downloading"
                }

                Label {
                    visible: updateDialog.isBusy && updateDialog.progressText.length > 0
                    text: updateDialog.progressText
                    color: Theme.txt2
                    font.pixelSize: 11
                    Layout.fillWidth: true
                }

                // Error state
                Label {
                    visible: updateDialog.updateState === "error"
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_error_title", "Otomatik güncelleme başarısız oldu:")
                    color: Theme.error
                    font.pixelSize: 13
                    font.bold: true
                    Layout.fillWidth: true
                }
                Label {
                    visible: updateDialog.updateState === "error"
                    text: updateDialog.errorMessage
                    color: Theme.txt2
                    font.pixelSize: 12
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
            }
        }

        // Action Buttons
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 20
            Layout.bottomMargin: 20
            spacing: 10

            // Skip this version (idle only)
            Button {
                visible: updateDialog.updateState === "idle" && updateDialog.latestVersion.length > 0
                Layout.preferredHeight: 38
                Layout.preferredWidth: implicitContentWidth + 24
                scale: down ? 0.97 : (hovered ? 1.02 : 1.0)
                Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                onClicked: {
                    appBackend.skipUpdateVersion(updateDialog.latestVersion)
                    updateDialog.close()
                }
                background: Rectangle {
                    radius: 10
                    color: parent.down ? Theme.alpha(Theme.white, 0.08) : (parent.hovered ? Theme.alpha(Theme.white, 0.04) : "transparent")
                    border.color: parent.hovered ? Theme.txt2 : Theme.cardBorder
                    border.width: 1
                }
                contentItem: Label {
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_skip_version", "Bu Sürümü Atla")
                    color: Theme.txtDim
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }

            // Later / Close (idle or error)
            Button {
                visible: updateDialog.updateState === "idle" || updateDialog.updateState === "error"
                Layout.fillWidth: true; height: 38
                scale: down ? 0.97 : (hovered ? 1.02 : 1.0)
                Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                onClicked: updateDialog.close()

                background: Rectangle {
                    radius: 10
                    color: parent.down ? Theme.alpha(Theme.white, 0.08) : (parent.hovered ? Theme.alpha(Theme.white, 0.05) : "transparent")
                    border.color: parent.hovered ? Theme.txt2 : Theme.cardBorder
                    border.width: 1
                }
                contentItem: Label {
                    text: appBackend.uiTrigger, updateDialog.updateState === "error"
                        ? appBackend.getTextWithDefault("btn_close", "Kapat")
                        : appBackend.getTextWithDefault("factory_restart_later", "Daha Sonra")
                    color: Theme.txt2
                    font.pixelSize: 13
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }

            // Cancel (while downloading/verifying/extracting)
            Button {
                visible: updateDialog.isBusy
                enabled: updateDialog.updateState !== "applying"
                Layout.fillWidth: true; height: 38
                onClicked: appBackend.cancelAutoUpdate()
                background: Rectangle {
                    radius: 10
                    color: parent.down ? Theme.alpha(Theme.white, 0.08) : (parent.hovered ? Theme.alpha(Theme.white, 0.05) : "transparent")
                    border.color: parent.hovered ? Theme.error : Theme.cardBorder
                    border.width: 1
                }
                contentItem: Label {
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_cancel", "İptal")
                    color: Theme.txt2
                    font.pixelSize: 13
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }

            // Primary action: Auto Update Now OR Open Browser fallback
            Button {
                id: updateDownloadBtn
                visible: updateDialog.updateState === "idle" || updateDialog.updateState === "error"
                Layout.preferredWidth: 160; height: 38
                scale: down ? 0.97 : (hovered ? 1.02 : 1.0)
                Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                onClicked: {
                    if (updateDialog.updateState === "idle" && appBackend.updateCanAutoUpdate) {
                        if (typeof editorBackend !== "undefined" && editorBackend.hasUnsavedChanges && !updateDialog.confirmDiscardEditor) {
                            updateDialog.confirmDiscardEditor = true
                            return
                        }
                        appBackend.startAutoUpdate()
                    } else {
                        if (updateDialog.releaseUrl) Qt.openUrlExternally(updateDialog.releaseUrl)
                        updateDialog.close()
                    }
                }

                background: Rectangle {
                    radius: 10
                    color: updateDownloadBtn.hovered ? Theme.accentHover : Theme.accent
                    Behavior on color { ColorAnimation { duration: 140 } }
                }
                contentItem: IconLabel {
                    glyph: Icons.download
                    text: appBackend.uiTrigger, (updateDialog.updateState === "idle" && appBackend.updateCanAutoUpdate)
                        ? appBackend.getTextWithDefault("update_now_btn", "Şimdi Güncelle")
                        : (updateDialog.updateState === "error"
                            ? appBackend.getTextWithDefault("update_open_browser_btn", "Tarayıcıda Aç")
                            : appBackend.getTextWithDefault("update_download_btn", "İndir"))
                    color: Theme.textOnAccent
                    font.bold: true
                    font.pixelSize: 13
                }
            }
        }
    }
}
