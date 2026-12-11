pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import "../js/LedgerFit.js" as LedgerFit

// The Ledger page (M154), opened by "Ledger ›" on a Day, Week, Month or Year
// page: the period's awake time and what every minute went to, the lines
// adding up to it by their shape; then every app that was open or ran, its
// tags each with their own minutes (M162), overlaps kept. It lies over the Time half like an
// app's page, whose state it never touches, so Back lands where the user
// was; ‹ › ask the owner for the neighbour period, as the half's own arrows
// do. It paints one engine doc (python/ledger_view.py page): every string is
// the engine's.
Item {
    id: page

    required property var cardStyle
    // the period's page as the Time half shows it, and its ledger doc
    property var view: null
    property string dateText: ""
    readonly property var doc: page.view && page.view.ledger ? page.view.ledger : null
    signal backRequested
    signal neighbourRequested(string key)
    // the Time half's period (M163): a choice here is the half's
    property string period: ""
    signal periodChosen(string page)

    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(4)
    // M168: every app the engine sent, and as many of them as the free
    // height holds, a name never cut to fit its tags (they go under it)
    readonly property var ranRows: page.doc && page.doc.ran_all ? page.doc.ran_all : []
    readonly property var ranFit: LedgerFit.fit(page.ranRows.map(r => [bodyMetrics.advanceWidth(r.name), tagsMetrics.advanceWidth(r.tags_text)]), page.doc && page.doc.ran_count ? page.doc.ran_count : 0, column.width, page.cardStyle.sideGap, page.rowHeight, periodFoot.y - ranHead.y - ranHead.height)
    readonly property var ranShown: page.ranRows.slice(0, page.ranFit.shown).map((r, i) => ({
                "row": r,
                "wrapped": page.ranFit.wrapped[i]
            }))

    width: parent ? parent.width : page.cardStyle.cardWidth
    implicitHeight: column.implicitHeight + periodFoot.implicitHeight

    FontMetrics {
        id: bodyMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: page.cardStyle.bodySize
    }
    FontMetrics {
        id: tagsMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: page.cardStyle.bodySize
        font.features: page.cardStyle.tnum
    }
    FontMetrics {
        id: figureMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: page.cardStyle.figureSize
        font.bold: true
    }

    Column {
        id: column
        width: parent.width
        spacing: 0

        CardSubHead {
            cardStyle: page.cardStyle
            title: page.doc ? page.doc.title : ""
            back: "‹ Back"
            onBackRequested: page.backRequested()
        }

        // the awake time · its label; the period between ‹ and ›
        Item {
            width: column.width
            height: Math.ceil(figureMetrics.height) + Style.space(4)

            CardText {
                id: awake
                cardStyle: page.cardStyle
                anchors.bottom: parent.bottom
                text: page.doc ? page.doc.awake_text : ""
                font.pixelSize: page.cardStyle.figureSize
                font.bold: true
                tabular: true
            }
            CardCaption {
                cardStyle: page.cardStyle
                visible: page.doc !== null && page.doc.awake_text !== ""
                anchors.left: awake.right
                anchors.leftMargin: Style.space(8)
                anchors.baseline: awake.baseline
                text: page.doc ? page.doc.label : ""
            }

            Row {
                objectName: "rightSide"
                anchors.right: parent.right
                anchors.verticalCenter: awake.verticalCenter
                spacing: Style.space(8)

                CardLink {
                    cardStyle: page.cardStyle
                    text: "‹"
                    visible: page.view !== null && page.view.prev !== null
                    onActivated: page.neighbourRequested(page.view.prev)
                }
                CardText {
                    cardStyle: page.cardStyle
                    text: page.dateText
                    font.pixelSize: page.cardStyle.controlSize
                    tabular: true
                }
                CardLink {
                    cardStyle: page.cardStyle
                    text: "›"
                    visible: page.view !== null && page.view.next !== null
                    onActivated: page.neighbourRequested(page.view.next)
                }
            }
        }

        // a period the ledger recorded in part
        CardCaption {
            cardStyle: page.cardStyle
            visible: text !== "" && page.doc.awake_text !== ""
            width: column.width
            topPadding: Style.space(6)
            wrapMode: Text.WordWrap
            text: page.doc ? page.doc.note : ""
        }

        // a period the ledger did not record: nothing on the page yet (M145)
        Item {
            visible: page.doc !== null && page.doc.awake_text === "" && page.doc.note !== ""
            width: column.width
            height: ledgerEmpty.height + Style.space(20)

            CardEmpty {
                id: ledgerEmpty
                y: Style.space(20)
                cardStyle: page.cardStyle
                text: page.doc ? page.doc.note : ""
            }
        }

        // the accounting: Active and its parts, On its own and its parts, Idle,
        // and the rest when not zero; asleep or off muted
        Column {
            width: column.width
            topPadding: Style.space(6)

            Repeater {
                model: page.doc ? page.doc.lines : []

                Item {
                    id: line
                    required property var modelData
                    width: column.width
                    height: page.rowHeight

                    CardText {
                        id: lineName
                        cardStyle: page.cardStyle
                        x: line.modelData.level > 0 ? Style.space(16) : 0
                        width: lineValue.x - page.cardStyle.sideGap - x
                        text: line.modelData.name
                        color: line.modelData.muted || line.modelData.level > 0 ? page.cardStyle.muted : page.cardStyle.foreground
                        font.bold: line.modelData.key === "active"
                        elide: Text.ElideRight
                    }
                    CardText {
                        id: lineValue
                        cardStyle: page.cardStyle
                        x: parent.width - implicitWidth
                        text: line.modelData.text
                        color: line.modelData.muted ? page.cardStyle.muted : page.cardStyle.foreground
                        font.bold: line.modelData.key === "active"
                        tabular: true
                    }
                }
            }
        }

        CardDivider {
            cardStyle: page.cardStyle
            visible: page.doc !== null && page.doc.ran.length > 0
        }

        // everything that ran: its title, why it adds up to more
        Item {
            id: ranHead
            visible: page.doc !== null && page.doc.ran.length > 0
            width: column.width
            height: page.rowHeight

            CardText {
                id: ranTitle
                cardStyle: page.cardStyle
                text: page.doc ? page.doc.ran_title : ""
                font.bold: true
            }
            CardCaption {
                cardStyle: page.cardStyle
                anchors.left: ranTitle.right
                anchors.leftMargin: page.cardStyle.sideGap / 2
                anchors.baseline: ranTitle.baseline
                width: Math.max(0, column.width - x)
                text: page.doc ? page.doc.ran_note : ""
                elide: Text.ElideRight
            }
        }

        Repeater {
            model: page.ranShown

            Item {
                id: ran
                required property var modelData
                width: column.width
                height: ran.modelData.wrapped ? 2 * page.rowHeight : page.rowHeight

                // the tags are the card's own words and are never cut; a name
                // that does not fit 16 px before them has the line to itself,
                // its tags on the next (M168), and only a name wider than the
                // whole row is cut at its end (M137)
                CardText {
                    id: ranName
                    objectName: "ledgerApp"
                    cardStyle: page.cardStyle
                    width: Math.max(0, Math.min(implicitWidth, ran.modelData.wrapped ? ran.width : ranTags.x - page.cardStyle.sideGap))
                    text: ran.modelData.row.name
                    elide: Text.ElideRight
                }
                CardText {
                    id: ranTags
                    cardStyle: page.cardStyle
                    x: parent.width - implicitWidth
                    y: ran.modelData.wrapped ? page.rowHeight : 0
                    text: ran.modelData.row.tags_text
                    tabular: true
                }
            }
        }

        // the rest, counted: Ask lists them all
        Item {
            visible: more.text !== ""
            width: column.width
            height: page.rowHeight

            CardCaption {
                id: more
                objectName: "ledgerMore"
                cardStyle: page.cardStyle
                // the engine's words for this many shown (M168)
                text: page.doc && page.doc.more_texts ? page.doc.more_texts[page.ranFit.shown] || "" : ""
            }
            CardCaption {
                cardStyle: page.cardStyle
                anchors.right: parent.right
                anchors.baseline: more.baseline
                text: more.text !== "" ? page.doc.left_out_note : ""
            }
        }
    }

    PeriodFoot {
        id: periodFoot
        y: page.height - implicitHeight
        cardStyle: page.cardStyle
        current: page.period
        onChosen: choice => page.periodChosen(choice)
    }
}
