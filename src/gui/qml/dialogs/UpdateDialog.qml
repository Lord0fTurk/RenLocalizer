// Offers a newer release and drives its download, check and installation.
// Names that are not defined in this file (showToast(), appBackend,
// editorBackend) belong to Main.qml and resolve through the component context.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "../components"

RlDialog {
    id: updateDialog
    maxWidth: 480
    closePolicy: isBusy ? Popup.NoAutoClose : (Popup.CloseOnEscape | Popup.CloseOnPressOutside)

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

    readonly property bool canInstall: updateState === "idle" && appBackend.updateCanAutoUpdate

    component Line: Label { Layout.fillWidth: true; color: Theme.txt2; font.pixelSize: 14; wrapMode: Text.Wrap }

    heading: appBackend.uiTrigger, appBackend.getTextWithDefault("update_available_title", "A new version is available")
    note: (latestVersion ? "RenLocalizer " + latestVersion.replace(/^v/, "") : "")
        + (appBackend.updateAssetSizeMB.length > 0 ? " (" + appBackend.updateAssetSizeMB + ")" : "")

    Line {
        visible: updateDialog.updateState === "idle"
        text: appBackend.uiTrigger, appBackend.updateCanAutoUpdate
            ? appBackend.getTextWithDefault("update_auto_ready_hint", "It is downloaded, checked and installed, then the program restarts.")
            : appBackend.updateAutoReason === "translocated"
                ? appBackend.getTextWithDefault("update_macos_translocated_hint", "Move the program to the Applications folder to update from here. Until then you can download it from GitHub.")
                : appBackend.getTextWithDefault("update_available_click", "Download opens the page of the new version.")
    }
    Line {
        visible: updateDialog.updateState === "idle" && updateDialog.confirmDiscardEditor
        color: Theme.warn
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_unsaved_editor_warn", "There are unsaved changes on the Texts page. Press the button again to update without them.")
    }

    Line {
        visible: updateDialog.isBusy
        color: Theme.txt
        text: appBackend.uiTrigger, updateDialog.updateState === "downloading"
            ? appBackend.getTextWithDefault("update_stage_downloading", "Downloading...")
            : updateDialog.updateState === "verifying" ? appBackend.getTextWithDefault("update_stage_verifying", "Checking the download...")
            : updateDialog.updateState === "extracting" ? appBackend.getTextWithDefault("update_stage_extracting", "Unpacking...")
            : appBackend.getTextWithDefault("update_stage_applying", "Installing, the program restarts...")
    }
    ProgressBar {
        visible: updateDialog.isBusy
        Layout.fillWidth: true
        from: 0.0; to: 1.0
        value: updateDialog.downloadProgress
        indeterminate: updateDialog.updateState !== "downloading"
        Material.accent: Theme.accent
    }
    Line {
        visible: updateDialog.isBusy && updateDialog.progressText.length > 0
        font.pixelSize: 12
        text: updateDialog.progressText
    }

    Line {
        visible: updateDialog.updateState === "error"
        color: Theme.error
        text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_error_title", "The update did not work:")
    }
    Line { visible: updateDialog.updateState === "error"; font.pixelSize: 12; text: updateDialog.errorMessage }

    buttons: [
        PrimaryButton {
            visible: !updateDialog.isBusy
            text: appBackend.uiTrigger, updateDialog.canInstall
                ? appBackend.getTextWithDefault("update_now_btn", "Update now")
                : updateDialog.updateState === "error"
                    ? appBackend.getTextWithDefault("update_open_browser_btn", "Open in the browser")
                    : appBackend.getTextWithDefault("update_download_btn", "Download")
            onClicked: {
                if (updateDialog.canInstall) {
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
        },
        QuietButton {
            visible: !updateDialog.isBusy
            text: appBackend.uiTrigger, updateDialog.updateState === "error"
                ? appBackend.getTextWithDefault("btn_close", "Close")
                : appBackend.getTextWithDefault("factory_restart_later", "Later")
            onClicked: updateDialog.close()
        },
        QuietButton {
            visible: updateDialog.updateState === "idle" && updateDialog.latestVersion.length > 0
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("update_skip_version", "Skip this version")
            onClicked: {
                appBackend.skipUpdateVersion(updateDialog.latestVersion)
                updateDialog.close()
            }
        },
        QuietButton {
            visible: updateDialog.isBusy
            enabled: updateDialog.updateState !== "applying"
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("btn_cancel", "Cancel")
            onClicked: appBackend.cancelAutoUpdate()
        }
    ]
}
