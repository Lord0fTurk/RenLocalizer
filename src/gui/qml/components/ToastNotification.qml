// ToastNotification.qml — Reusable Fluent Toast Notification Component
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: toast
    z: 999
    // Under the top bar, in the middle: the foot of the pages has buttons
    anchors.horizontalCenter: parent ? parent.horizontalCenter : undefined
    anchors.top: parent ? parent.top : undefined
    anchors.topMargin: 58
    width: Math.min(520, (parent ? parent.width : 600) - 48, toastText.implicitWidth + 64)
    radius: 8
    height: Math.max(42, toastText.implicitHeight + 24)

    property string message: ""
    property string toastType: "info"


    color: toastType === "success" ? Theme.toastSuccess :
           toastType === "error"   ? Theme.toastError :
           toastType === "warning" ? Theme.toastWarn : Theme.toastInfo
    border.color: toastType === "success" ? Theme.success :
                  toastType === "error"   ? Theme.error :
                  toastType === "warning" ? Theme.warn : Theme.accent
    border.width: 1

    opacity: 0.0
    visible: opacity > 0
    scale: opacity > 0 ? 1.0 : 0.94
    transformOrigin: Item.Top
    transform: Translate {
        y: toast.opacity > 0 ? 0 : -10
        Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    }
    Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    Behavior on opacity { NumberAnimation { duration: 200; easing.type: Easing.OutQuad } }

    function show(msg, type) {
        message = msg
        toastType = type || "info"
        opacity = 1.0
        toastTimer.restart()
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 14; anchors.rightMargin: 14
        spacing: 12
        Icon {
            glyph: toast.toastType === "success" ? Icons.circleCheck :
                   toast.toastType === "error"   ? Icons.circleX :
                   toast.toastType === "warning" ? Icons.triangleAlert : Icons.info
            color: toast.toastType === "success" ? Theme.success :
                   toast.toastType === "error"   ? Theme.error :
                   toast.toastType === "warning" ? Theme.warn : Theme.accent
            size: 18
        }
        Label {
            id: toastText
            text: toast.message
            color: Theme.txt
            font.pixelSize: 14
            Layout.fillWidth: true
            wrapMode: Text.Wrap
        }
    }
    TapHandler { onTapped: toast.opacity = 0.0 }
    Timer {
        id: toastTimer
        interval: 3500
        onTriggered: toast.opacity = 0.0
    }
}
