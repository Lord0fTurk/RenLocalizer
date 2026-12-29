// The top of the window: name and version, the pages, run status, guide and support.
//
// Names that are not defined in this file (root, navIndex, isTranslating) belong
// to Main.qml and resolve through the component that instantiates this one.
//
// Quiet on purpose: the page in view is marked by weight and a neutral fill, not
// by the accent colour. When the texts of a language do not fit, the program's
// name goes first and the space around the words next; the version always stays.
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

Rectangle {
    id: topBar
    implicitHeight: 48
    color: Theme.sidebar

    // index = page in Main.qml's StackLayout; the order here is the order of use.
    readonly property var pages: [
        { index: 0, key: "nav_translate", fallback: "Translate" },
        { index: 5, key: "nav_editor",    fallback: "Texts" },
        { index: 4, key: "nav_glossary",  fallback: "Glossary" },
        { index: 3, key: "nav_toolbox",   fallback: "Tools" },
        { index: 2, key: "nav_logs",      fallback: "Log" },
        { index: 1, key: "nav_settings",  fallback: "Settings" },
        { index: 6, key: "nav_developer", fallback: "Developer", devOnly: true }
    ]
    readonly property var shown: pages.filter(function(page) { return !page.devOnly || appBackend.developerMode })
    readonly property real words: metrics.total
    // Everything but the words themselves, with 12 px (roomy) or at most 7 px (tight) around each
    readonly property real fixed: 16 + 28 + versionLabel.implicitWidth + 24 + tail.implicitWidth + 16
    readonly property bool roomy: width >= fixed + words + shown.length * 26
    // Linux fonts are wider: the space shrinks further before a page would cover the version
    readonly property real tight: Math.max(2, Math.min(7, Math.floor((width - fixed - words) / (2 * shown.length))))
    readonly property bool named: width >= fixed + words + shown.length * 26 + nameLabel.implicitWidth + 40

    Item {
        id: metrics
        property real total: 0
        function measure() {
            var sum = 0
            for (var i = 0; i < measured.count; i++) if (measured.itemAt(i)) sum += measured.itemAt(i).implicitWidth
            total = sum
        }
        Repeater {
            id: measured
            model: topBar.shown
            onCountChanged: metrics.measure()
            Label {
                visible: false
                text: appBackend.uiTrigger, appBackend.getTextWithDefault(modelData.key, modelData.fallback)
                font.pixelSize: 14; font.weight: Font.DemiBold
                onImplicitWidthChanged: metrics.measure()
            }
        }
    }

    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.cardBorder }

    RowLayout {
        id: brand
        anchors.left: parent.left; anchors.leftMargin: 16
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8
        Image {
            Layout.preferredWidth: 20; Layout.preferredHeight: 20
            source: appBackend.get_asset_url("src/gui/icons/icon-small.png")  // icon.png with bolder lines
            sourceSize: Qt.size(60, 60)
            fillMode: Image.PreserveAspectFit
            smooth: true; mipmap: true
        }
        Label {
            id: nameLabel
            visible: topBar.named
            text: appBackend.uiTrigger, appBackend.getTextWithDefault("app_title", "RenLocalizer")
            font.pixelSize: 14; font.weight: Font.DemiBold; color: Theme.txt
        }
        Label {
            id: versionLabel
            objectName: "versionLabel"
            text: appBackend.version
            font.pixelSize: 12; color: Theme.txt2
        }
    }

    Row {
        id: menu
        anchors.right: tail.left; anchors.rightMargin: topBar.roomy ? 12 : 4
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2
        Repeater {
            model: topBar.shown
            Button {
                id: navButton
                readonly property bool current: navIndex === modelData.index
                objectName: "nav_" + modelData.index
                implicitHeight: 32
                topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
                leftPadding: topBar.roomy ? 12 : topBar.tight; rightPadding: leftPadding; topPadding: 0; bottomPadding: 0
                Accessible.name: navLabel.text
                onClicked: {
                    if (modelData.index === 0 && navIndex === 0) pageDashboard.leaveResult()
                    navIndex = modelData.index
                }
                background: Rectangle {
                    radius: 6
                    color: navButton.current ? Theme.selected : navButton.hovered ? Theme.cardHover : "transparent"
                    border.color: navButton.visualFocus ? Theme.accent : "transparent"
                    border.width: 1
                }
                contentItem: Label {
                    id: navLabel
                    text: appBackend.uiTrigger, appBackend.getTextWithDefault(modelData.key, modelData.fallback)
                    font.pixelSize: 14
                    font.weight: navButton.current ? Font.DemiBold : Font.Normal
                    color: navButton.current ? Theme.txt : Theme.txt2
                    verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter
                }
            }
        }
    }

    component IconButton: Button {
        id: iconButton
        property string glyph: ""
        property string hint: ""
        property color ink: Theme.txt2
        implicitWidth: 32; implicitHeight: 32
        padding: 0; leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
        topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
        Accessible.name: hint
        ToolTip.visible: hovered; ToolTip.delay: 400; ToolTip.text: hint
        background: Rectangle {
            radius: 6; color: iconButton.hovered ? Theme.cardHover : "transparent"
            border.color: iconButton.visualFocus ? Theme.accent : "transparent"; border.width: 1
        }
        contentItem: Item { Icon { anchors.centerIn: parent; glyph: iconButton.glyph; size: 16; color: iconButton.ink } }
    }

    RowLayout {
        id: tail
        anchors.right: parent.right; anchors.rightMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2

        // Run status: seen from every page, so a run can be followed from the
        // texts or the log. A click goes back to it.
        Button {
            id: working
            objectName: "workingIndicator"
            visible: isTranslating
            implicitWidth: 28; implicitHeight: 32
            padding: 0; leftPadding: 0; rightPadding: 0; topPadding: 0; bottomPadding: 0
            topInset: 0; bottomInset: 0; leftInset: 0; rightInset: 0
            readonly property string hint: appBackend.uiTrigger, appBackend.getTextWithDefault("status_working", "Working...")
            Accessible.name: hint
            ToolTip.visible: hovered; ToolTip.text: hint
            onClicked: navIndex = 0
            background: Item {}
            contentItem: Item {
                Rectangle {
                    anchors.centerIn: parent
                    width: 8; height: 8; radius: 4
                    color: Theme.accent
                    SequentialAnimation on opacity {
                        running: isTranslating
                        loops: Animation.Infinite
                        NumberAnimation { from: 1.0; to: 0.3; duration: 700; easing.type: Easing.InOutQuad }
                        NumberAnimation { from: 0.3; to: 1.0; duration: 700; easing.type: Easing.InOutQuad }
                    }
                }
            }
        }
        IconButton {
            objectName: "guideLink"
            glyph: Icons.bookOpen
            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_wiki_guide", "User guide")
            onClicked: Qt.openUrlExternally("https://github.com/Lord0fTurk/RenLocalizer/wiki")
        }
        IconButton {
            objectName: "supportLink"
            glyph: Icons.heart
            ink: Theme.support
            hint: appBackend.uiTrigger, appBackend.getTextWithDefault("nav_patreon_support", "Support the developer")
            onClicked: Qt.openUrlExternally("https://www.patreon.com/cw/LordOfTurk")
        }
    }
}
