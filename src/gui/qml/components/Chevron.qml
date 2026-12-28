// A small arrow head drawn from two lines, so no page needs an arrow character
// from whatever font the system has.
//   Chevron { pointing: "down" }     // "up" | "down" | "left" | "right"
import QtQuick

Item {
    id: chevron
    property string pointing: "down"
    property color color: Theme.txt2
    property real size: 8
    property real thickness: 1.5
    implicitWidth: size * 1.5; implicitHeight: size * 1.5
    rotation: pointing === "down" ? 0 : pointing === "up" ? 180 : pointing === "left" ? 90 : -90
    Behavior on rotation { NumberAnimation { duration: 120 } }

    readonly property real arm: size * 0.75
    readonly property real step: arm * 0.35355
    Rectangle {
        width: chevron.arm + chevron.thickness; height: chevron.thickness; radius: height / 2
        x: parent.width / 2 - chevron.step - width / 2; y: (parent.height - height) / 2
        rotation: 45; antialiasing: true; color: chevron.color
    }
    Rectangle {
        width: chevron.arm + chevron.thickness; height: chevron.thickness; radius: height / 2
        x: parent.width / 2 + chevron.step - width / 2; y: (parent.height - height) / 2
        rotation: -45; antialiasing: true; color: chevron.color
    }
}
