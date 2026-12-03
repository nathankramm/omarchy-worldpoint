import QtQuick
import qs.Commons

// A hairline with a gap above and below it; `line` false keeps the room.
Item {
    id: divider
    required property var cardStyle
    property real above: Style.space(8)
    property real below: 0
    property bool line: true
    width: parent ? parent.width : divider.cardStyle.cardWidth
    height: divider.above + 1 + divider.below

    Rectangle {
        visible: divider.line
        y: divider.above
        width: parent.width
        height: 1
        color: divider.cardStyle.faint(divider.cardStyle.foreground, 0.12)
    }
}
