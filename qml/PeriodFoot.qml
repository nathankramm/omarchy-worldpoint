import QtQuick
import qs.Commons

// The Time half's period row on a page over it, the Ledger page's and an
// app's (M163): Day · Week · Month · Year at the body's foot, where the Time
// pages have theirs, so the tabs are at one height on every page. One period
// for the whole half: a choice here is the half's own (the owner sets it).
Column {
    id: foot

    required property var cardStyle
    property string current: ""
    signal chosen(string page)

    width: parent ? parent.width : foot.cardStyle.cardWidth

    FontMetrics {
        id: controlMetrics
        font.family: foot.cardStyle.fontFamily
        font.pixelSize: foot.cardStyle.controlSize
    }

    CardDivider {
        cardStyle: foot.cardStyle
        line: false
    }
    Item {
        width: parent.width
        height: Style.space(8) + Math.ceil(controlMetrics.height) + foot.cardStyle.tabsFoot

        PageTabs {
            cardStyle: foot.cardStyle
            role: "pageTab"
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.bottomMargin: foot.cardStyle.tabsFoot
            // "Day" is the page called "today", as on the Time pages
            tabs: [
                {
                    "text": "Day",
                    "page": "today"
                },
                {
                    "text": "Week",
                    "page": "week"
                },
                {
                    "text": "Month",
                    "page": "month"
                },
                {
                    "text": "Year",
                    "page": "year"
                }
            ]
            current: foot.current
            onChosen: page => foot.chosen(page)
        }
    }
}
