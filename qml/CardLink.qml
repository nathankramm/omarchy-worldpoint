import QtQuick
import qs.Commons
import qs.Commons as Commons

// A small text link: a hover-mode popup takes no focus, but it takes clicks.
// `active` (the current tab) reads in the text colour, underlined in accent:
// accent text fell to 3.14:1 on light themes, and the underline is a graphic,
// which needs only 3:1.
CardCaption {
    id: link
    signal activated
    property bool active: false
    property bool clickable: true
    property color restColour: link.cardStyle.muted
    property color hoverColour: Commons.Color.accent
    color: link.active ? link.cardStyle.foreground : linkArea.containsMouse ? link.hoverColour : link.restColour
    font.bold: link.active

    Rectangle {
        visible: link.active
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.bottom
        anchors.topMargin: 1
        height: 2
        radius: 1
        color: Commons.Color.accent
    }

    MouseArea {
        id: linkArea
        anchors.fill: parent
        anchors.margins: -Style.space(4)
        enabled: link.clickable
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: link.activated()
    }
}
