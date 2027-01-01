import QtQuick
import qs.Commons

// The hover card (Glance B, blueprint §5): the Time half's glance (today's
// total, the share bar, the top three apps) and one quiet disk line. No
// Unused apps on it (the owner, 2026-11-28: a rolling 90-day window does not
// match the card's periods). Its "Details ›" asks the owner for the click
// card's Day page; the disk line, when it has something to act on, for the
// Space half where that is said.
//
// An Item with a width of its own, never a bare Column: the popup sizes itself
// from this implicit width, and a Column's is its children's, which here
// follow the popup's. That loop settled at nothing: an empty box (M48).
Item {
    id: glance

    required property var cardStyle
    property var timeDoc: null
    property var spaceDoc: null
    property string fallbackText: ""
    property string notice: ""
    property string noticeDetail: ""
    // the Space half's stall flag and the owner's clock, for the disk line
    property bool stalled: false
    property real nowSec: 0
    // the Service is scanning (M312)
    property bool scanning: false
    signal detailsRequested
    signal spaceRequested

    width: parent ? parent.width : glance.cardStyle.cardWidth
    implicitWidth: glance.cardStyle.cardWidth
    implicitHeight: parts.implicitHeight

    Column {
        id: parts
        width: parent.width
        spacing: Style.space(4)

        TimeCard {
            id: timeGlance
            width: parent.width
            doc: glance.timeDoc
            page: "glance"
            fallbackText: glance.timeDoc ? "" : glance.fallbackText
            notice: glance.notice
            noticeDetail: glance.noticeDetail
            foreground: glance.cardStyle.foreground
            surface: glance.cardStyle.surface
            fontFamily: glance.cardStyle.fontFamily
            cardWidth: glance.cardStyle.cardWidth
            // "Details ›" turns the glance to the Day page: here it opens the
            // click card on it instead, and the glance stays a glance
            onPageChanged: {
                if (timeGlance.page === "glance")
                    return;
                timeGlance.page = "glance";
                glance.detailsRequested();
            }
        }

        DiskLine {
            cardStyle: glance.cardStyle
            doc: glance.spaceDoc
            stalled: glance.stalled
            nowSec: glance.nowSec
            scanning: glance.scanning
            onSpaceRequested: glance.spaceRequested()
        }
    }
}
