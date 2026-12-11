pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/Contrast.js" as Contrast
import "../js/Pager.js" as Pager
import "../js/WorldLine.js" as WorldLine

// The screen-time hover card, 460 px wide. Five pages
// (TD16: hover = glance, click = detail): the GLANCE (hero · the top three
// rows, each with its share as a bar · Details ›); and four detail pages behind
// a Day, Week, Month, Year switch: the DAY (TD11: hero · the line vs the
// all-time average · the day by hour, TD42 · up to six rows and Other · the
// footer); the WEEK (TD19: hero · the week line · seven day bars · rows ·
// footer); the MONTH (V1:
// the Week's layout, a bar per day) and the YEAR (TD19b: twelve month bars).
// ‹ › on every detail page ask the owner for the neighbour's page (V1: the bar
// runs `card --page`, never a hover); until it comes the page shown stays.
// Fixed size, nothing scrolls: every section has a fixed height, the rows
// area always holds MAX_ROWS slots, and every detail page is the Day's size.
//
// THE PAINTER RULE (the Iron Rule): every string here is a whole field from
// the engine's card (python/screen_time.py, CARD CONTRACT). This file does no
// arithmetic on time and builds no text; its only sums are pixels (a 0..1
// value times a size). Every Text is PlainText (TD13).
Item {
    id: hc

    property var doc: null                 // the engine's card, or null
    property string fallbackText: ""       // one line, only while there is no card
    // #1/#3: one muted line ("Restart the shell to finish updating", "Not saving
    // history: update Worldpoint"), in the glance's footer and the pages' footer
    property string notice: ""
    property string noticeDetail: ""
    property color foreground: Commons.Color.foreground
    property color surface: Commons.Color.popups.background   // what the card is painted on
    property string fontFamily: Style.font.family
    property int cardWidth: Style.space(428)   // + the popup's insets = 460 on screen
    property string page: "glance"           // "glance" | "today" | "week" | "month" | "year"; the owner resets it on close
    // A past page per detail tab, from the owner's `card --page` runs (js/Pager.js
    // `shown`); a tab without one shows the engine card's current page.
    property var shown: null
    property string failedPage: ""           // the tab whose latest page run failed: one quiet line
    signal pageRequested(string page, string key)
    // a page per app (M58): {a row's name: its page's id}, from the stored
    // links, and the page a click on a row's name asks for
    property var appLinks: null
    signal appRequested(string pageId)
    // M154: "Ledger ›" on every detail page asks the owner for the Ledger
    // page of the period shown on that tab
    signal ledgerRequested(string page)
    // a tab's page as shown: the engine card's, or the past one paged to
    function pageView(page) {
        if (page === "today")
            return hc.dayPage;
        if (page === "week")
            return hc.weekPage;
        if (page === "month")
            return hc.monthPage;
        return page === "year" ? hc.yearPage : null;
    }

    readonly property var tnum: ({
            "tnum": 1
        })   // tabular figures: numbers that change keep their width
    readonly property int maxRows: 7       // Today: six named rows and Other
    readonly property int glanceRows: 3    // the glance: the top three named rows
    // Quiet text: the chassis's (4.5:1 and APCA Lc 45), so it is quieter
    // than the text on light and dark themes alike (a plain darker shade was
    // louder on light ones; audit C2).
    readonly property color muted: look.muted
    // Unlabelled chart bars (and zero ticks) need 3:1 against the surface
    // (WCAG 1.4.11); the faint 28 % / 18 % greys measured 1.5-2.0:1.
    readonly property color barColor: hc.readable(foreground, 3.0, 0.2)
    readonly property bool live: doc !== null && doc.state === "ok"
    readonly property var today: live && doc.today ? doc.today : null
    readonly property var rows: live && doc.rows ? doc.rows : []
    // the engine's rows are largest first with Other last: the glance takes the first three named
    readonly property var topRows: Pager.rowsWithShares(rows, segments).filter(r => !r.other).slice(0, glanceRows)
    readonly property var segments: live && doc.segments ? doc.segments : []
    readonly property var footer: live && doc.footer ? doc.footer : null
    // a row is its name, its bar close under it, and air before the next
    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(9)
    // The chassis's style on this card's own colours: the type scale and
    // the gaps (this card is painted from its own properties).
    CardStyle {
        id: look
        foreground: hc.foreground
        surface: hc.surface
        fontFamily: hc.fontFamily
        cardWidth: hc.cardWidth
    }
    readonly property int sideGap: look.sideGap
    readonly property int controlSize: look.controlSize
    // each detail tab's page: the past one asked for, else the card's current one
    readonly property var dayPage: hc.pageFor("today", "day")
    readonly property var dayHours: dayPage ? dayPage.hours : null
    readonly property var weekPage: hc.pageFor("week", "week")
    readonly property var monthPage: hc.pageFor("month", "month")
    readonly property var yearPage: hc.pageFor("year", "year")

    function pageFor(name, field) {
        if (!hc.live)
            return null;
        if (hc.shown && hc.shown[name])
            return hc.shown[name];
        return hc.doc[field] || null;
    }

    function faint(alpha) {
        return Qt.rgba(foreground.r, foreground.g, foreground.b, alpha);
    }
    // a colour, not data: the Iron Rule's arithmetic ban is about time
    function readable(fg, minRatio, from) {
        var c = Contrast.readablePainted(fg, hc.surface, minRatio, from);
        return Qt.rgba(c.r, c.g, c.b, 1);
    }

    width: parent ? parent.width : cardWidth
    implicitWidth: cardWidth
    // Each page has a fixed height; the glance is the short one.
    implicitHeight: page === "glance" ? glance_.implicitHeight : today_.implicitHeight + Style.space(6) + foot_.height

    // Secondary text: plain, muted, caption size (a colour or size may override it).
    component Caption: Text {
        textFormat: Text.PlainText
        color: hc.muted
        font.family: hc.fontFamily
        font.pixelSize: Style.font.caption
    }

    // A text link, in the control size: a hover-mode popup takes no focus,
    // but it takes clicks.
    component Link: Caption {
        id: link
        signal activated
        property bool current: false   // the page switch's highlight (TD19)
        // the current page reads in the text colour (accent text fell to 3.14:1 on
        // light themes); its accent underline is a graphic, which needs only 3:1
        color: link.current ? hc.foreground : linkArea.containsMouse ? Commons.Color.accent : hc.muted
        font.bold: link.current
        font.pixelSize: hc.controlSize

        Rectangle {
            visible: link.current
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
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: link.activated()
        }
    }

    // A hero: a total · its label, today's on the glance (no date pill: the bar's clock
    // shows the date, audit C6) and a page's in its header; while there is no card,
    // the fallback line takes its place.
    component Hero: Item {
        id: hero
        property var view: hc.today
        width: parent ? parent.width : hc.cardWidth
        height: Math.ceil(displayMetrics.height)

        Text {
            visible: !hc.live
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            textFormat: Text.PlainText
            text: hc.doc && !hc.live ? (hc.doc.message || "") : hc.fallbackText
            color: hc.foreground
            font.family: hc.fontFamily
            font.pixelSize: Style.font.body
            elide: Text.ElideRight
        }

        Text {
            id: heroTotal
            textFormat: Text.PlainText
            text: hero.view ? hero.view.total_text : ""
            color: hc.foreground
            font.family: hc.fontFamily
            font.pixelSize: Style.font.display
            font.bold: true
            font.features: hc.tnum
        }

        Caption {
            anchors.left: heroTotal.right
            anchors.leftMargin: Style.space(8)
            anchors.baseline: heroTotal.baseline
            text: hero.view ? hero.view.label : ""
        }
    }

    // An app row: its name, vs its average (Day only), its time, and
    // under the name its share of the total as a bar. Shared by the glance
    // and every detail page.
    component AppRow: Item {
        id: row
        required property var modelData
        // this app's page, when the stored links have one for its name; never
        // for Other, and never on the glance, which only looks
        readonly property string appPage: hc.page !== "glance" && hc.appLinks && !row.modelData.other && hc.appLinks[row.modelData.name] ? hc.appLinks[row.modelData.name] : ""
        width: parent ? parent.width : hc.cardWidth
        height: hc.rowHeight

        MouseArea {
            id: rowArea
            anchors.fill: parent
            enabled: row.appPage !== ""
            hoverEnabled: row.appPage !== ""
            cursorShape: row.appPage !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: hc.appRequested(row.appPage)
        }

        // its share of the period's total, as a bar under its name: the
        // rows add up to the whole, as the one segmented bar did. One
        // colour: which row a bar is, its place says; Other is quiet.
        Rectangle {
            objectName: "rowBar"
            visible: row.modelData.share > 0
            x: 0
            y: rowName.y + Math.ceil(bodyMetrics.height) + look.barGap
            width: Math.max(2, parent.width * row.modelData.share)
            height: look.barHeight
            radius: 1
            color: row.modelData.other ? hc.muted : hc.barColor
        }

        Text {
            id: rowName
            x: 0
            y: Style.space(2)
            width: rowSide.x - x - hc.sideGap
            textFormat: Text.PlainText
            text: row.modelData.name || ""
            color: row.modelData.other ? hc.muted : hc.foreground
            font.family: hc.fontFamily
            font.pixelSize: Style.font.body
            // a link says so under the pointer, not by colour alone
            font.underline: rowArea.containsMouse
            elide: Text.ElideRight
        }

        // the right side, one Row: the comparison, then the time in its
        // own column; the name is cut short before it
        Row {
            id: rowSide
            x: parent.width - width
            // the name's font, so the name's baseline
            y: rowName.y
            spacing: Style.space(14)

            Caption {
                id: rowVs
                // the glance is the least on screen: times only (audit P1); Day keeps the comparison
                visible: hc.page !== "glance" && text !== ""
                anchors.baseline: rowValue.baseline
                text: row.modelData.vs_text || ""
                font.features: hc.tnum
            }

            Text {
                id: rowValue
                // its column, and all of a time longer than the column
                // ("4182h 32m" in a year)
                width: Math.max(Style.space(64), implicitWidth)
                horizontalAlignment: Text.AlignRight
                textFormat: Text.PlainText
                text: row.modelData.value_text || ""
                color: hc.foreground
                font.family: hc.fontFamily
                font.pixelSize: Style.font.body
                font.features: hc.tnum
            }
        }
    }

    // The hairline above a footer (none while there is no card).
    component Rule: Rectangle {
        width: parent ? parent.width : hc.cardWidth
        height: 1
        color: hc.live ? hc.faint(0.18) : "transparent"
    }

    // The detail pages' footer, left: all-time · since the first day. Shared by
    // every detail page (TD19: the week total lives on the Week page).
    component AllTimeLine: Row {
        spacing: Style.space(6)

        Caption {
            text: hc.footer ? "all-time" : ""
        }
        Caption {
            text: hc.footer ? hc.footer.all_time_text : ""
            color: hc.foreground
            font.features: hc.tnum
        }
        Caption {
            text: hc.footer ? hc.footer.since_text : ""
        }
    }

    // The detail pages' footer, right: Day, Week, Month, Year, set apart by
    // room, the current page bold and underlined (TD19). "Day" is the page
    // called "today". Each names itself a page tab: the renders hold every
    // page's tabs to one height.
    component PageSwitch: Row {
        visible: hc.live
        spacing: look.tabGap

        Link {
            objectName: "pageTab"
            text: "Day"
            current: hc.page === "today"
            onActivated: hc.page = "today"
        }
        Link {
            objectName: "pageTab"
            text: "Week"
            current: hc.page === "week"
            onActivated: hc.page = "week"
        }
        Link {
            objectName: "pageTab"
            text: "Month"
            current: hc.page === "month"
            onActivated: hc.page = "month"
        }
        Link {
            objectName: "pageTab"
            text: "Year"
            current: hc.page === "year"
            onActivated: hc.page = "year"
        }
    }

    // The detail pages' footer: all-time on the left (or, when this tab's latest
    // page run failed, one quiet line in its place) · the switch on the right.
    component PageFooter: Item {
        id: pageFooter
        width: parent ? parent.width : hc.cardWidth
        height: Math.ceil(controlMetrics.height) + look.tabsFoot

        AllTimeLine {
            visible: hc.failedPage !== hc.page && hc.noticeDetail === ""
            anchors.bottom: pageSwitch.bottom
        }

        Caption {
            visible: hc.live && hc.failedPage === hc.page && hc.noticeDetail === ""
            anchors.bottom: pageSwitch.bottom
            text: "Couldn't load that page"
        }

        // #1/#3: the notice takes the all-time line's place; the card's size holds
        Caption {
            visible: hc.noticeDetail !== ""
            anchors.bottom: pageSwitch.bottom
            width: pageSwitch.x - hc.sideGap
            elide: Text.ElideRight
            text: hc.noticeDetail
        }

        PageSwitch {
            id: pageSwitch
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.bottomMargin: look.tabsFoot
        }
    }

    // A detail page's header: its total · its label; the date (the day, the week's
    // range, the month, the year) sits between ‹ and ›, each in a fixed slot, so
    // nothing moves when an arrow hides. Plain text: a pill round it was the
    // one rounded outline on the card. An arrow asks the owner for the engine's
    // prev/next page (V1); while there is no card, the fallback line shows instead.
    component PageHeader: Item {
        id: header
        property var view: null
        property string pageName: ""
        property string dateText: ""
        width: parent ? parent.width : hc.cardWidth
        height: Math.ceil(displayMetrics.height)

        Hero {
            view: header.view
        }

        // The header's right side: ‹, the date, ›. Named for the renders'
        // check, which finds a right side by where it ends: this one ends
        // inside its last slot (tools/render.py side_fails).
        Item {
            id: pager
            objectName: "rightSide"
            anchors.right: parent.right
            width: prevSlot.width + dateSlot.width + nextSlot.width
            height: parent.height

            Item {
                id: nextSlot
                anchors.right: parent.right
                width: Style.space(20)
                height: parent.height

                Link {
                    anchors.centerIn: parent
                    text: "›"
                    font.pixelSize: Style.font.body
                    visible: header.view !== null && header.view.next !== null
                    onActivated: hc.pageRequested(header.pageName, header.view.next)
                }
            }

            Item {
                id: dateSlot
                anchors.right: nextSlot.left
                width: Style.space(160)
                height: parent.height

                Caption {
                    id: dateLabel
                    visible: header.view !== null
                    anchors.centerIn: parent
                    text: header.dateText
                    color: hc.foreground
                    font.pixelSize: hc.controlSize
                    font.features: hc.tnum
                }
            }

            Item {
                id: prevSlot
                anchors.right: dateSlot.left
                width: Style.space(20)
                height: parent.height

                Link {
                    anchors.centerIn: parent
                    text: "‹"
                    font.pixelSize: Style.font.body
                    visible: header.view !== null && header.view.prev !== null
                    onActivated: hc.pageRequested(header.pageName, header.view.prev)
                }
            }
        }
    }

    // A page's line under the hero, in the engine's words (TD5: neutral colours):
    // the comparison with the all-time average, bold, or muted and regular while
    // there is not yet enough history for one ("average starts …", TD38) or on
    // the ledger's first day, which says from when ("ledger from 3:29 PM",
    // M155). TD41: the line is only
    // the comparison; "avg" always means the all-time average. "Ledger ›" at
    // its right end (M154), the glance's "Details ›" pattern: the comparison
    // is cut short first.
    component PageLine: Item {
        id: pageLine
        property var line: null
        property string pageName: ""
        readonly property bool warming: pageLine.line !== null && (pageLine.line.state === "baseline" || pageLine.line.state === "first")
        width: parent ? parent.width : hc.cardWidth
        height: Math.ceil(bodyMetrics.height)

        Text {
            width: ledgerLink.x - hc.sideGap
            anchors.verticalCenter: parent.verticalCenter
            textFormat: Text.PlainText
            text: pageLine.line ? pageLine.line.text : ""
            color: pageLine.warming ? hc.muted : hc.foreground
            font.family: hc.fontFamily
            font.pixelSize: Style.font.body
            font.bold: !pageLine.warming
            font.features: hc.tnum
            elide: Text.ElideRight
        }

        Link {
            id: ledgerLink
            objectName: "rightSide"
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            visible: hc.live && hc.pageView(pageLine.pageName) !== null && hc.pageView(pageLine.pageName).ledger !== undefined
            text: visible ? hc.pageView(pageLine.pageName).ledger.link_text : ""
            onActivated: hc.ledgerRequested(pageLine.pageName)
        }
    }

    // A chart's dashed line at the all-time average (TD38), the engine's y times
    // pixels; nothing while there is no average yet.
    component DashedMean: Canvas {
        id: dashed
        property var meanY: null
        onMeanYChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        function rgba(c, a) {
            return "rgba(" + Math.round(c.r * 255) + "," + Math.round(c.g * 255) + "," + Math.round(c.b * 255) + "," + a + ")";
        }
        onPaint: {
            var ctx = getContext("2d");
            ctx.reset();
            if (dashed.meanY === null)
                return;
            // dashes, four times the dots of what is to come (M144)
            ctx.setLineDash(WorldLine.MEAN_DASH);
            ctx.strokeStyle = rgba(hc.muted, 0.95);
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.moveTo(0, (1 - dashed.meanY) * height);
            ctx.lineTo(width, (1 - dashed.meanY) * height);
            ctx.stroke();
        }
    }

    // Its label, the chart's top right: the engine's "avg 2h 36m a day" (TD41).
    component MeanLabel: Text {
        y: Style.space(2)
        textFormat: Text.PlainText
        color: hc.muted
        font.family: hc.fontFamily
        font.pixelSize: Style.font.caption
        font.features: hc.tnum
    }

    // Every chart's bars, TD15 style (the Day's hours, TD42; the Week's, Month's
    // and Year's): the engine's x and y times pixels; today, this hour or this
    // month in the accent; a slot to come or before the first tracked day has
    // no bar and no outline: the line under the chart says which (M144).
    // The frame is untinted: a tint lowered every bar's contrast (audit: the
    // today bar fell to 2.92:1 on rose-pine).
    component PeriodPlot: Rectangle {
        id: plotFrame
        property var view: null
        property int gap: Style.space(4)    // between slots
        // TD43: the narrow left gutter the scale's labels sit in; the slots narrow for it
        readonly property int gutter: Style.space(30)
        width: parent ? parent.width : hc.cardWidth
        height: Style.space(96)
        radius: Style.cornerRadius
        color: "transparent"

        // ---- the time scale (TD43): the engine's ticks, each a faint solid line at
        //      its y (times the slots' height) and its label in the gutter, muted.
        //      Decorative: the dashed average and its label stay distinct.
        Repeater {
            model: plotFrame.view && plotFrame.view.ticks ? plotFrame.view.ticks : []

            Item {
                id: tick
                required property var modelData
                x: 0
                y: slots.y + (1 - tick.modelData.y) * slots.height
                width: plotFrame.width
                height: 1

                Rectangle {
                    x: plotFrame.gutter
                    width: parent.width - plotFrame.gutter
                    height: 1
                    color: hc.faint(0.14)
                }

                Caption {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 0
                    width: plotFrame.gutter - Style.space(4)
                    horizontalAlignment: Text.AlignRight
                    text: tick.modelData.text
                    font.features: hc.tnum
                }
            }
        }

        Item {
            id: slots
            anchors.fill: parent
            anchors.topMargin: captionMetrics.height + Style.space(4)
            anchors.bottomMargin: captionMetrics.height + Style.space(4)
            anchors.leftMargin: plotFrame.gutter
            // qualified, as AGENTS.md asks of delegate and outer reads
            readonly property var periodBars: plotFrame.view ? plotFrame.view.bars : []
            // n slots at x = i / (n - 1): a slot is 1/n of the width less its gap
            readonly property real slotWidth: slots.periodBars.length > 0 ? (slots.width - plotFrame.gap * (slots.periodBars.length - 1)) / slots.periodBars.length : 0

            Repeater {
                model: slots.periodBars

                Item {
                    id: periodBar
                    required property var modelData
                    readonly property bool isSlot: periodBar.modelData.state === "future" || periodBar.modelData.state === "before"
                    readonly property bool isCurrent: periodBar.modelData.state === "today" || periodBar.modelData.state === "current"
                    readonly property bool isZero: !(Number(periodBar.modelData.ms) > 0)
                    x: periodBar.modelData.x * (slots.width - slots.slotWidth)
                    width: slots.slotWidth
                    height: slots.height

                    Rectangle {
                        visible: !periodBar.isSlot
                        width: parent.width
                        height: periodBar.isZero ? 1 : Math.max(1, periodBar.modelData.y * parent.height)
                        y: parent.height - height
                        radius: periodBar.isZero ? 0 : 1
                        color: periodBar.isCurrent ? Commons.Color.accent : hc.barColor
                    }

                    Caption {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.top: parent.bottom
                        // clear of the point at now
                        anchors.topMargin: Style.space(5)
                        text: periodBar.modelData.label || ""
                        color: periodBar.isCurrent ? hc.foreground : hc.muted
                        // now is told by weight too, not by colour alone
                        font.bold: periodBar.isCurrent
                    }
                }
            }
        }

        // The line the chart stands on (M144): solid where the time was
        // lived, a ringed point at now, dotted for what is to come, nothing
        // before the first tracked day. Where each stretch runs is
        // js/WorldLine.js's; this only strokes them.
        Canvas {
            id: worldLine
            objectName: "worldLine"
            readonly property int reach: WorldLine.POINT_RADIUS + 1
            readonly property var spans: WorldLine.spans(slots.periodBars, slots.width, slots.slotWidth, plotFrame.gap)
            x: slots.x
            y: slots.y + slots.height - reach
            width: slots.width
            height: 2 * reach
            onSpansChanged: requestPaint()
            onWidthChanged: requestPaint()

            function rgba(c) {
                return "rgba(" + Math.round(c.r * 255) + "," + Math.round(c.g * 255) + "," + Math.round(c.b * 255) + "," + c.a + ")";
            }
            function stroke(ctx, list, dash, colour) {
                ctx.setLineDash(dash);
                ctx.strokeStyle = rgba(colour);
                ctx.lineWidth = 1;
                for (let i = 0; i < list.length; i++) {
                    ctx.beginPath();
                    ctx.moveTo(list[i][0], worldLine.reach + 0.5);
                    ctx.lineTo(list[i][1], worldLine.reach + 0.5);
                    ctx.stroke();
                }
            }
            onPaint: {
                var ctx = getContext("2d");
                ctx.reset();
                worldLine.stroke(ctx, worldLine.spans.solid, [], hc.barColor);
                worldLine.stroke(ctx, worldLine.spans.dotted, WorldLine.FUTURE_DASH, hc.muted);
                if (worldLine.spans.now < 0)
                    return;
                ctx.setLineDash([]);
                ctx.fillStyle = rgba(hc.surface);
                ctx.strokeStyle = rgba(Commons.Color.accent);
                ctx.lineWidth = 1.5;
                ctx.beginPath();
                ctx.arc(worldLine.spans.now, worldLine.reach + 0.5, WorldLine.POINT_RADIUS, 0, 2 * Math.PI);
                ctx.fill();
                ctx.stroke();
            }
        }

        DashedMean {
            anchors.fill: slots
            meanY: plotFrame.view && typeof plotFrame.view.mean_y === "number" ? plotFrame.view.mean_y : null
        }

        MeanLabel {
            anchors.right: parent.right
            text: plotFrame.view ? plotFrame.view.mean_text : ""
        }
    }

    // The Week, Month and Year pages: the Day's sections at the Day's heights, so
    // every detail page is the same fixed size. Header · line · bars · that
    // period's rows (always MAX_ROWS slots) · footer.
    component PeriodPage: Column {
        id: periodPage
        property var view: null
        property string pageName: ""
        property string dateText: ""
        property int gap: Style.space(4)
        width: parent ? parent.width : hc.cardWidth
        spacing: Style.space(6)

        PageHeader {
            view: periodPage.view
            pageName: periodPage.pageName
            dateText: periodPage.dateText
        }

        PageLine {
            line: periodPage.view ? periodPage.view.line : null
            pageName: periodPage.pageName
        }

        PeriodPlot {
            view: periodPage.view
            gap: periodPage.gap
        }

        Column {
            width: parent.width
            height: hc.maxRows * hc.rowHeight

            Repeater {
                model: periodPage.view ? Pager.rowsWithShares(periodPage.view.rows, periodPage.view.segments) : []

                AppRow {}
            }
        }
    }

    FontMetrics {
        id: displayMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.display
        font.bold: true
    }
    FontMetrics {
        id: bodyMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.body
    }
    FontMetrics {
        id: captionMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.caption
    }
    FontMetrics {
        id: controlMetrics
        font.family: hc.fontFamily
        font.pixelSize: hc.controlSize
    }

    // ---- the GLANCE (TD16): what hover shows, today only. Hero · the top
    //      three named rows (no Other) · Details ›. Fixed size:
    //      the rows area always holds glanceRows slots, whatever the data.
    Column {
        id: glance_
        visible: hc.page === "glance"
        width: parent.width
        spacing: Style.space(6)

        Hero {}

        Column {
            width: parent.width
            height: hc.glanceRows * hc.rowHeight

            Repeater {
                model: hc.topRows

                AppRow {}
            }
        }

        Rule {}

        // today only: the footer holds just the way to the detail (and, #1/#3, the
        // notice on its left)
        Item {
            width: parent.width
            height: Math.ceil(controlMetrics.height)

            Caption {
                visible: hc.notice !== ""
                width: detailsLink.x - hc.sideGap
                elide: Text.ElideRight
                text: hc.notice
            }

            Link {
                id: detailsLink
                anchors.right: parent.right
                visible: hc.live
                text: "Details ›"
                onActivated: hc.page = "today"
            }
        }
    }

    // ---- the DAY page (click / Details ›): any day, today first. Header · the
    //      line vs the average · the day by hour · rows · footer
    Column {
        id: today_
        visible: hc.page === "today"
        width: parent.width
        spacing: Style.space(6)

        PageHeader {
            view: hc.dayPage
            pageName: "today"
            dateText: hc.dayPage ? hc.dayPage.pill : ""
        }

        // ---- the day against the all-time average day (TD38)
        PageLine {
            line: hc.dayPage ? hc.dayPage.line : null
            pageName: "today"
        }

        // ---- the day by hour (TD42): 24 bars, 12 AM to 12 AM, in the shared bar plot
        //      (this hour in the accent, later hours empty slots); a day recorded
        //      in part draws the hours it has over the engine's muted caption,
        //      "hours from 12 PM" (TD48), in the same space; a day with no usable
        //      hours shows the engine's one muted line instead
        Item {
            id: plot
            width: parent.width
            height: Style.space(96)
            readonly property bool partial: hc.dayHours !== null && hc.dayHours.state === "partial"

            PeriodPlot {
                visible: hc.dayHours !== null && (hc.dayHours.state === "ok" || plot.partial)
                height: plot.partial ? plot.height - captionMetrics.height - Style.space(2) : plot.height
                view: hc.dayHours
                gap: Style.space(2)
            }

            Caption {
                visible: plot.partial
                anchors.bottom: parent.bottom
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: plot.partial ? hc.dayHours.text : ""
            }

            Caption {
                visible: hc.dayHours !== null && hc.dayHours.state === "pending"
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: hc.dayHours ? hc.dayHours.text : ""
            }
        }

        // ---- rows: always MAX_ROWS slots tall
        Column {
            width: parent.width
            height: hc.maxRows * hc.rowHeight

            Repeater {
                model: hc.dayPage ? Pager.rowsWithShares(hc.dayPage.rows, hc.dayPage.segments) : []

                AppRow {}
            }
        }
    }

    // ---- nothing recorded yet (M145): under the one line that says so, the
    //      mark's drawing and the engine's sentence saying what will appear.
    //      On the click card only: the hover stays its one line.
    CardEmpty {
        visible: hc.page !== "glance" && !hc.live && hc.doc !== null && (hc.doc.empty_text || "") !== ""
        y: Math.ceil(displayMetrics.height) + Style.space(20)
        cardStyle: look
        text: hc.doc ? (hc.doc.empty_text || "") : ""
    }

    // ---- the detail pages' foot: the hairline, all-time and the page
    //      switch, one copy pinned at the body's foot, so the tabs are at
    //      one height on every page of the card (Space's and Ask's are
    //      pinned the same way)
    Column {
        id: foot_
        visible: hc.page !== "glance"
        width: parent.width
        y: hc.height - height
        spacing: Style.space(6)

        Rule {}

        PageFooter {}
    }

    // ---- the WEEK page (TD19): seven day bars, Mon-Sun
    PeriodPage {
        id: week_
        visible: hc.page === "week"
        width: parent.width
        view: hc.weekPage
        pageName: "week"
        dateText: hc.weekPage ? hc.weekPage.range_text : ""
        gap: Style.space(10)
    }

    // ---- the MONTH page (V1): a bar per day of the month
    PeriodPage {
        id: month_
        visible: hc.page === "month"
        width: parent.width
        view: hc.monthPage
        pageName: "month"
        dateText: hc.monthPage ? hc.monthPage.range_text : ""
        gap: Style.space(2)
    }

    // ---- the YEAR page (TD19b): twelve month bars
    PeriodPage {
        id: year_
        visible: hc.page === "year"
        width: parent.width
        view: hc.yearPage
        pageName: "year"
        dateText: hc.yearPage ? hc.yearPage.key : ""
        gap: Style.space(4)
    }
}
