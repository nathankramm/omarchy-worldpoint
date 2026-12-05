import QtQuick
import qs.Commons
import qs.Commons as Commons

// The card's frame, one for both halves: a fixed width, a body of fixed
// height (the card never scrolls and never changes size between pages:
// Screen Time's rule), and a footer with one muted line on the left and the
// half switch on the right (Time · Space). While there is no good card the
// body shows one line instead (`message`, else `fallbackText`).
Item {
    id: frame

    required property var cardStyle
    // the engine's card is good: its body paints; else the one line
    property bool live: false
    property string message: ""
    property string fallbackText: ""
    // the footer's left line ("all-time 41h since Oct 4", a notice)
    property string footerText: ""
    property bool footerAccent: false
    // one link at the footer's left, in place of the line: a task for the
    // agent where its data is (M63); none when empty
    property string footerLink: ""
    signal footerLinkActivated
    // the switch at the footer's right; none when empty
    property var halves: []
    property string half: ""
    signal halfChosen(string half)
    // the body's fixed height, the tallest page of every half
    property real bodyHeight: 0
    default property alias content: body.data

    width: parent ? parent.width : frame.cardStyle.cardWidth
    implicitWidth: frame.cardStyle.cardWidth
    implicitHeight: frame.bodyHeight + footer.height

    FontMetrics {
        id: controlMetrics
        font.family: frame.cardStyle.fontFamily
        font.pixelSize: frame.cardStyle.controlSize
    }

    Item {
        id: body
        width: parent.width
        height: frame.bodyHeight
        visible: frame.live
    }

    CardText {
        id: fallback
        cardStyle: frame.cardStyle
        visible: !frame.live
        y: 0
        width: parent.width
        text: frame.message !== "" ? frame.message : frame.fallbackText
        elide: Text.ElideRight
    }

    Column {
        id: footer
        anchors.top: body.bottom
        width: parent.width

        CardDivider {
            cardStyle: frame.cardStyle
            line: frame.live
        }

        Item {
            width: parent.width
            height: Style.space(8) + Math.ceil(controlMetrics.height) + 3

            CardLink {
                cardStyle: frame.cardStyle
                visible: frame.live && frame.footerLink !== ""
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 3
                text: frame.footerLink
                restColour: frame.cardStyle.accentText
                onActivated: frame.footerLinkActivated()
            }

            CardCaption {
                cardStyle: frame.cardStyle
                visible: frame.footerLink === ""
                anchors.left: parent.left
                anchors.right: switcher.left
                anchors.rightMargin: frame.cardStyle.sideGap
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 3
                elide: Text.ElideRight
                text: frame.footerText
                color: frame.footerAccent ? Commons.Color.accent : frame.cardStyle.muted
                tabular: true
            }

            PageTabs {
                id: switcher
                cardStyle: frame.cardStyle
                visible: frame.live && frame.halves.length > 0
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 3
                tabs: frame.halves
                current: frame.half
                onChosen: page => frame.halfChosen(page)
            }
        }
    }
}
