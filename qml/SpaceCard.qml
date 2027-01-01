pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/SpaceModel.js" as Model
import "../js/Scanning.js" as Scanning
import "../js/Contrast.js" as Contrast

// The card: the Glance (hover) and Usage · Cleanup · Trend · setup (click, D40).
// The Iron Rule: every string is a whole engine field (docs/card-contract.md); the only sums are pixels.
Item {
    id: hc
    // tabular figures, so numbers line up
    readonly property var tnum: ({
            "tnum": 1
        })

    property var doc: null                 // the engine's card, or null
    property string fallbackText: ""       // one line, only while there is no card
    property color foreground: Commons.Color.foreground
    property color surface: Commons.Color.popups.background   // what the card is painted on
    property string fontFamily: Style.font.family
    property int cardWidth: Style.space(408)   // + the popup's insets = 440 on screen
    property string page: "glance"         // glance (quick view) | trend | reclaim | used | setup | panel (full view)
    property bool full: false
    // Epoch seconds now and whether the Service has stalled (D10, D67), from
    // the owner's one clock
    property real nowSec: Date.now() / 1000
    property bool stalled: false
    // The card's foot offers this page's task (Free up space at Low): the
    // page's own Ask agent gives way, one door to the agent, not two (M66).
    property bool taskOffered: false
    readonly property bool askShown: !(hc.taskOffered && hc.pageFooter.verb === "ask")

    readonly property bool live: doc !== null && doc.state === "ok"
    readonly property var glance: live ? doc.glance : null
    readonly property var level: live ? doc.level : null
    readonly property var trendLine: live && doc.trend ? doc.trend.line : null
    readonly property var trendDoc: live ? doc.trend : null
    readonly property var reclaim: live ? doc.reclaim : null
    readonly property var used: live ? doc.used : null
    // Service is scanning: every page a scan can be asked for on says so
    // (M312). Cleanup's and Usage's last rows stay under that, greyed and
    // not clickable, until the new scan lands (M103)
    property bool scanning: false
    // The engine's words and when the scan really started; the count, in
    // m:ss against the last scan's length, and how far along it is: the
    // one text the card puts together, in js/Scanning.js, because only the
    // card can count seconds (M91, M107).
    readonly property var scanningDoc: live && doc.scanning ? doc.scanning : null
    readonly property real scanFill: Scanning.fill(hc.scanningDoc, hc.nowSec)

    // A warning whose remedy is the scan says it itself, in its link's place
    // (M312): then the page has no second line for it.
    readonly property bool warningScans: hc.scanning && Model.warningSaysScan(hc.warnings)

    function scanningText(fallback) {
        return Scanning.title(hc.scanningDoc, hc.nowSec, fallback);
    }
    // the Service's setup (D80): idle · running · cancelled · needs-admin ·
    // terminal · failed
    property string setupState: "idle"
    // What the card may show exactly (D76, D77), from the owner: the whole
    // card, or only what is exact with one line, or the setup panel.
    property var exactness: null
    // Unused apps (Worldpoint, blueprint §5): the stored result's card part
    // (python/unused_store.py), or null. Its row sits at the foot of Cleanup,
    // its page lists at most unusedMax apps: the card never scrolls.
    property var unused: null
    readonly property int unusedMax: 6
    readonly property var unusedRows: hc.unused && hc.unused.rows ? hc.unused.rows.slice(0, hc.unusedMax) : []
    signal keepRequested(string key)
    // the keys whose Keep was clicked and is still being stored (M313)
    property var keeping: []
    // a page per app (M58): {an Unused apps key: its page's id}
    property var appLinks: null
    signal appRequested(string pageId)
    // Cleanup's cache folders, each with when its app was last opened (M59):
    // the stored list (python/apps_store.py J6), or null, and which of its
    // orders shows: by size, by least used, and, once a week of scans is
    // there, what grew this week beside its app's use (M61). Every order is
    // made by the store; nothing sorts here.
    property var caches: null
    // whether Disktree is there to open, by the engine: a folder is a link
    // into it only then (run 7f, 24C)
    readonly property bool disktree: hc.live && hc.doc.disktree === true
    property string cacheSort: "size"
    readonly property var cacheRows: hc.caches ? (hc.cacheSort === "last" ? hc.caches.last : hc.cacheSort === "grown" && hc.caches.grown ? hc.caches.grown : hc.caches.size) : []
    // an order's own words under the list, else the list's
    readonly property string cacheNote: hc.caches ? (hc.caches.notes && hc.caches.notes[hc.cacheSort] ? hc.caches.notes[hc.cacheSort] : hc.caches.note) : ""
    readonly property var panel: exactness ? exactness.panel : null
    readonly property bool showTabs: exactness === null || exactness.full === true
    readonly property var themePalette: live ? doc.palette : null
    // Every warning, gravest first (D119), and the shared words (Back, Copy).
    // While Service scans, the scan block says what the engine's "measuring"
    // warning would: one block, not two (M103).
    readonly property var warnings: live && doc.warnings ? (hc.scanning ? doc.warnings.filter(w => w.id !== "measuring") : doc.warnings) : []
    readonly property var words: live && doc.strings ? doc.strings : ({
            "back": "",
            "copy": "",
            "copied": ""
        })
    // A What now panel (D120): its id, and the page Back returns to
    property string panelId: ""
    property string backPage: "used"
    readonly property var panelDoc: live && doc.panels && panelId !== "" ? (doc.panels[panelId] || null) : null
    // The step whose command was just copied reads "Copied" for a moment
    property int copiedStep: -1
    Timer {
        id: copiedTimer
        interval: 1600
        onTriggered: hc.copiedStep = -1
    }
    // A warning's link: a panel opens here; the Update opens the password
    // dialog, as the setup page's button does, and shows that page for how
    // it goes (run 7e, item 22); anything else is the owner's
    function follow(link) {
        if (link.verb === "setup") {
            hc.page = "setup";
            hc.actionRequested("setup", []);
            return;
        }
        if (link.verb === "panel") {
            if (hc.page !== "panel")
                hc.backPage = hc.page;
            hc.panelId = link.panel;
            hc.copiedStep = -1;
            hc.page = "panel";
            return;
        }
        hc.actionRequested(link.verb, link.argv);
    }
    // Where the chart is on screen (IPC status: lets a test pointer hover it).
    function chartRect() {
        var p = trendChart.mapToGlobal(0, 0);
        return {
            "x": p.x,
            "y": p.y,
            "w": trendChart.width,
            "h": trendChart.height
        };
    }
    // The stalled line's words: the last step whose time has passed (D67:
    // "not updated since 14:54", then "…since yesterday 14:54", then a date).
    // A comparison of two engine epochs, as stale_after already is.
    readonly property string staleText: glance ? Model.staleText(glance.stale_steps, nowSec) : ""

    // Quiet text: the chassis's (4.5:1 and APCA Lc 45; a plain darker
    // shade, the first try, was louder than the text on light themes).
    readonly property color muted: look.muted
    // Accent as text (Worldpoint): the accent where it reads at 4.5:1 on the
    // surface, else moved toward the text colour only as far as it needs (the
    // raw accent fell to 4.3:1 on Catppuccin Latte). Bars and underlines keep
    // the raw accent: graphics need 3:1.
    readonly property color accentText: hc.opaque(Contrast.readableToward(Commons.Color.accent, hc.foreground, hc.surface, 4.5))
    // The Glance bar's free part: a neutral fill at 1.9:1 on the surface, so
    // it reads as "free", not as an empty track (D49).
    readonly property color freeFill: hc.readable(foreground, 1.9, 0.1)
    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(7)
    // The chassis's style on this card's own colours: the type scale, the
    // gaps, and what the shared parts (the sub-page head) are painted with.
    CardStyle {
        id: look
        foreground: hc.foreground
        surface: hc.surface
        fontFamily: hc.fontFamily
        cardWidth: hc.cardWidth
    }
    readonly property int sideGap: look.sideGap
    readonly property int controlSize: look.controlSize
    // The Trend rows' label column: as wide as the longest label (pixels).
    readonly property real trendLabelWidth: {
        let rows = trendDoc ? trendDoc.rows : [];
        let w = 0;
        for (let i = 0; i < rows.length; i++)
            w = Math.max(w, bodyMetrics.advanceWidth(rows[i].label));
        return Math.ceil(w);
    }

    function role(name) {
        return Model.colourOf(name, Commons.Color, hc.themePalette);
    }
    // A role for text: "muted" text takes the contrast-checked dim colour,
    // since the theme's muted token is meant for graphics and is too faint;
    // a level's colour goes through asText.
    function textRole(name) {
        return name === "muted" ? hc.muted : hc.asText(hc.role(name));
    }
    // A level's colour as text (M32, M138): itself where it reads at 4.5:1
    // on the surface, else moved toward the text colour only as far as it
    // needs (the raw red fell to 3.05:1 on Nord).
    function asText(c) {
        return hc.opaque(Contrast.readableToward(c, hc.foreground, hc.surface, 4.5));
    }
    readonly property color urgentText: hc.asText(Commons.Color.urgent)
    // A level's colour as a bar, a line or a point: 3:1 on the surface
    // (the chassis's asGraphic). The engine's yellow already is; the
    // theme's raw red and accent are not on every theme.
    function graphicRole(name) {
        return look.asGraphic(hc.role(name));
    }
    function faint(c, alpha) {
        return Qt.rgba(c.r, c.g, c.b, alpha);
    }
    // a colour, not data: the arithmetic ban is about sizes and time
    function opaque(c) {
        return Qt.rgba(c.r, c.g, c.b, 1);
    }
    function readable(fg, minRatio, from) {
        return hc.opaque(Contrast.readablePainted(fg, hc.surface, minRatio, from));
    }

    width: parent ? parent.width : cardWidth
    implicitWidth: cardWidth
    // The full view is as tall as its tallest page plus the pinned bottom, so
    // switching tabs moves nothing.
    readonly property real pagesHeight: Math.max(trend_.implicitHeight, reclaim_.implicitHeight, used_.implicitHeight, panel_.implicitHeight, unused_.implicitHeight, caches_.implicitHeight)
    // the setup panel is as tall as itself, with its own footer (D80)
    implicitHeight: !full ? glance_.implicitHeight : page === "setup" ? setup_.implicitHeight : !showTabs ? (page === "panel" ? panel_.implicitHeight + bottomZone.implicitHeight : Math.max(trend_.implicitHeight, unused_.implicitHeight)) : pagesHeight + bottomZone.implicitHeight

    FontMetrics {
        id: captionMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.caption
    }

    FontMetrics {
        id: bodyMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.body
    }

    FontMetrics {
        id: controlMetrics
        font.family: hc.fontFamily
        font.pixelSize: hc.controlSize
    }

    FontMetrics {
        id: displayMetrics
        font.family: hc.fontFamily
        font.pixelSize: Style.font.display
        font.bold: true
    }

    component CardText: Text {
        property bool tabular: false
        textFormat: Text.PlainText
        color: hc.foreground
        font.family: hc.fontFamily
        font.pixelSize: Style.font.body
        font.features: tabular ? hc.tnum : ({})
    }

    component CardCaption: CardText {
        color: hc.muted
        font.pixelSize: Style.font.caption
    }

    // A hairline with a gap above and below it; `line` false keeps the room.
    component CardDivider: Item {
        id: divider
        property real above: Style.space(8)
        property real below: 0
        property bool line: true
        width: parent ? parent.width : hc.cardWidth
        height: above + 1 + below

        Rectangle {
            visible: divider.line
            y: divider.above
            width: parent.width
            height: 1
            color: hc.faint(hc.foreground, 0.12)
        }
    }

    // A text link, in the control size; `active` (the current tab) reads in
    // the text colour, underlined in accent (a graphic, which needs only 3:1).
    // `action` (it does something here, the page stays): the action colour
    // and an underline at rest, as the chassis's CardLink.
    component CardLink: CardCaption {
        id: link
        signal activated
        property bool active: false
        property bool clickable: true
        property bool action: false
        property color restColour: link.action ? hc.accentText : hc.muted
        property color hoverColour: Commons.Color.accent
        color: link.active ? hc.foreground : linkArea.containsMouse ? link.hoverColour : link.restColour
        font.bold: link.active
        font.pixelSize: hc.controlSize
        font.underline: link.action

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

    // Usage · Cleanup · Trend (D61: nouns; the page ids stay used · reclaim · trend).
    component Tabs: Row {
        spacing: look.tabGap

        Repeater {
            model: [
                {
                    "text": "Usage",
                    "page": "used"
                },
                {
                    "text": "Cleanup",
                    "page": "reclaim"
                },
                {
                    "text": "Trend",
                    "page": "trend"
                }
            ]

            CardLink {
                id: tab
                required property var modelData
                objectName: "pageTab"
                text: tab.modelData.text
                // Unused apps and the cache list are pages of Cleanup
                active: hc.page === tab.modelData.page || ((hc.page === "unused" || hc.page === "caches") && tab.modelData.page === "reclaim")
                onActivated: hc.page = tab.modelData.page
            }
        }
    }

    // The Glance's footer: accent while the review condition holds (D58);
    // nothing at the right, the card is passive (D49).
    component Footer: Column {
        id: footer
        property string leftText: ""
        property string leftColour: "muted"
        width: parent ? parent.width : hc.cardWidth

        CardDivider {}
        Item {
            width: parent.width
            height: Style.space(8) + Math.ceil(captionMetrics.height) + 3

            CardCaption {
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 3
                text: footer.leftText
                color: footer.leftColour === "accent" ? hc.accentText : hc.muted
                tabular: true
            }
        }
    }

    // The hero: "27.4" "GiB" · caption; at the right the level word (absent
    // while Fine) or a time. The Glance's strings are the defaults.
    component Hero: Item {
        id: hero
        property string number: hc.glance ? hc.glance.hero_text : ""
        property string unit: hc.glance ? hc.glance.hero_unit : ""
        property string caption: hc.glance ? hc.glance.hero_caption : ""
        property string rightText: hc.level ? hc.level.word : ""
        property color rightColour: hc.textRole(hc.level ? hc.level.colour : "muted")
        property bool rightIsWord: true
        // with no number (before the first scan) this muted line takes the
        // number's place: never a lone "—" (D68)
        property string emptyText: ""
        // a link beside the right-hand text, and what a click on it asks for
        property string linkText: ""
        signal linkActivated
        // The right side has a line to itself, under the figure, when the
        // two sides would come closer than the gap ("148.4 GiB used of 951.9
        // GiB" beside "Scan now scanned yesterday 23:36", plan §30).
        readonly property bool stacked: hc.live && hero.number !== "" && heroRow.width + hc.sideGap + heroSide.width > hero.width
        // What stands at the left of that line once the right side has
        // moved under (M153): Usage's "145.7 GiB used", so the header reads
        // in order and the right side is not alone on its line. Only where
        // the two fit the gap apart: else the page keeps it on its own line.
        property string underText: ""
        readonly property bool shares: hero.stacked && hero.underText !== "" && heroUnder.implicitWidth + hc.sideGap + heroSide.width <= hero.width
        width: parent ? parent.width : hc.cardWidth
        // without a card the line wraps (an engine error must be read whole)
        height: !hc.live ? fallbackLine.implicitHeight : Math.ceil(displayMetrics.height) + (hero.stacked ? Math.ceil(controlMetrics.height) : 0)

        CardText {
            id: fallbackLine
            visible: !hc.live
            width: parent.width
            text: hc.doc && !hc.live ? (hc.doc.message || "") : hc.fallbackText
            wrapMode: Text.Wrap
            maximumLineCount: 3
            elide: Text.ElideRight
        }

        CardText {
            visible: hc.live && hero.number === ""
            anchors.verticalCenter: parent.verticalCenter
            text: hero.emptyText
            color: hc.muted
        }

        Row {
            id: heroRow
            visible: hc.live && hero.number !== ""
            spacing: Style.space(10)

            CardText {
                id: heroNumber
                text: hero.number
                font.pixelSize: Style.font.display
                font.bold: true
                tabular: true
            }
            CardText {
                anchors.baseline: heroNumber.baseline
                text: hero.unit
                font.pixelSize: Style.font.display
                font.bold: true
            }
            CardCaption {
                anchors.baseline: heroNumber.baseline
                text: hero.caption
            }
        }

        CardCaption {
            id: heroUnder
            objectName: "usedFigure"
            visible: hero.shares
            // on the right side's baseline (pixels: that text is in its Row)
            y: heroSide.y + heroRight.y + heroRight.baselineOffset - heroUnder.baselineOffset
            text: hero.underText
        }

        Row {
            id: heroSide
            visible: hc.live
            anchors.right: parent.right
            // on the hero number's baseline (pixels: the number is in its
            // own Row), or on the line under the figure
            y: hero.stacked ? Math.ceil(displayMetrics.height) : heroRow.y + heroNumber.y + heroNumber.baselineOffset - heroRight.baselineOffset
            spacing: Style.space(10)

            // "Scan now" beside "scanned …" (M91): the way to scan again
            // once a scan exists
            CardLink {
                visible: hero.linkText !== "" && hero.number !== ""
                anchors.baseline: heroRight.baseline
                text: hero.linkText
                // Scan now: it scans, the page stays
                action: true
                onActivated: hero.linkActivated()
            }
            CardCaption {
                id: heroRight
                text: hero.rightText
                color: hero.rightColour
                // the level's word is a title: "Low" at 13 bold is as
                // large as "LOW" at 10, without capitals
                objectName: hero.rightIsWord ? "levelWord" : ""
                font.bold: hero.rightIsWord
                font.pixelSize: hero.rightIsWord ? look.titleSize : look.noteSize
            }
        }
    }

    // Cleanup's and Usage's hero: their view's number, or the "never" line.
    component PageHero: Hero {
        required property var view
        number: view ? view.hero_text : ""
        emptyText: view ? (hc.scanning && !hc.warningScans ? hc.scanningText(view.running_text) : view.never_text) : ""
        unit: view ? view.hero_unit : ""
        caption: view ? view.hero_caption : ""
        rightText: view ? view.when_text : ""
        rightColour: hc.muted
        rightIsWord: false
        // not while a scan runs: it is already what was asked for
        linkText: view && view.scan_link && !hc.scanning ? view.scan_link.text : ""
        onLinkActivated: hc.actionRequested(view.scan_link.verb, [])
    }

    // Before the first scan (M145): the mark's drawing and the view's one
    // sentence saying what the page will hold. Not while a scan runs: the
    // hero says "Scanning…" then.
    component EmptyPage: Column {
        id: emptyPage
        required property var view
        readonly property string words: emptyPage.view ? (emptyPage.view.empty_text || "") : ""
        visible: hc.live && emptyPage.words !== "" && !hc.scanning
        width: parent ? parent.width : hc.cardWidth
        topPadding: Style.space(20)

        CardEmpty {
            cardStyle: look
            text: emptyPage.words
        }
    }

    // While Service scans (M91, M103, M107): one block, one line ("Scanning…
    // 3:12 of about 8 min") and under it a thin line that fills toward the
    // last scan's length and stays full once past it. No fill where no scan
    // has been timed or no start is known. Before the first scan the hero
    // says the line itself. It is words, never a link (M312).
    component ScanLine: Column {
        id: scanLine
        required property string fallback
        property bool titled: true
        width: parent ? parent.width : hc.cardWidth
        spacing: Style.space(5)

        // one line, its count in even-width digits so it does not jitter
        CardText {
            visible: scanLine.titled
            topPadding: Style.space(5)
            text: hc.scanningText(scanLine.fallback)
            tabular: true
        }
        Item {
            visible: hc.scanFill >= 0
            width: parent.width
            height: 2

            Rectangle {
                anchors.fill: parent
                radius: 1
                color: hc.freeFill
            }
            Rectangle {
                visible: width >= 1
                width: parent.width * Math.max(0, hc.scanFill)
                height: parent.height
                radius: 1
                color: Commons.Color.accent
            }
        }
    }

    // The whole disk (D49): used in the level's colour, a 2 px gap, then free in
    // a neutral fill at 1.9:1 on the surface (tests/contrast.test.js).
    component DiskBar: Column {
        id: diskBar
        readonly property var disk: hc.glance ? hc.glance.disk : null
        readonly property real used: disk ? Math.max(0, Math.min(1, disk.used)) : 0
        readonly property color usedColour: hc.graphicRole(disk ? disk.colour : "accent")
        readonly property real gap: used > 0 && used < 1 ? 2 : 0
        width: parent ? parent.width : hc.cardWidth
        spacing: Style.space(5)

        Item {
            width: parent.width
            height: 11

            Rectangle {
                id: usedPart
                objectName: "graphic:the disk bar's used part"
                visible: width >= 1
                width: (parent.width - diskBar.gap) * diskBar.used
                height: parent.height
                radius: 3
                color: diskBar.usedColour
            }
            Rectangle {
                visible: width >= 1
                x: usedPart.width + diskBar.gap
                width: parent.width - x
                height: parent.height
                radius: 3
                color: hc.freeFill
            }
        }

        Item {
            width: parent.width
            height: Math.ceil(captionMetrics.height)

            Row {
                spacing: Style.space(5)

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 7
                    height: 7
                    radius: 1.5
                    color: diskBar.usedColour
                }
                CardCaption {
                    text: diskBar.disk ? diskBar.disk.used_text : ""
                    tabular: true
                }
            }
            Row {
                anchors.right: parent.right
                spacing: Style.space(5)

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 7
                    height: 7
                    radius: 1.5
                    color: hc.freeFill
                }
                CardCaption {
                    text: diskBar.disk ? diskBar.disk.free_text : ""
                }
            }
        }
    }

    // A track with a share of it filled: 4 px, so a small share is still
    // a mark and not a hairline (docs/design-system.md, "the bar").
    component BarTrack: Rectangle {
        id: track
        property real fill: 0
        property color fillColour: Commons.Color.accent
        height: look.barHeight
        radius: 1
        color: hc.faint(hc.foreground, 0.12)

        Rectangle {
            objectName: "graphic:a row's bar"
            width: parent.width * track.fill
            height: parent.height
            radius: 1
            // already a graphic colour: every caller gives one (graphicRole)
            color: track.fillColour
        }
    }

    // One row: its label, a muted qualifier (no "·" between, D62) and its
    // value, over an optional track; the caller sets the height.
    component BarRow: Item {
        id: barRow
        property string label: ""
        property string qualifier: ""
        property string value: ""
        property color labelColour: hc.foreground
        property color valueColour: hc.foreground
        // a sign after the value, part of the right side (a row that opens
        // a page: "›")
        property string mark: ""
        property bool track: false
        property real fill: 0
        property color fillColour: Commons.Color.accent
        width: parent ? parent.width : hc.cardWidth

        Row {
            id: rowLabel
            y: Style.space(2)
            width: rowValue.x - hc.sideGap
            spacing: Style.space(10)
            clip: true

            CardText {
                id: rowName
                width: Math.min(implicitWidth, rowLabel.width)
                text: barRow.label
                color: barRow.labelColour
                elide: Text.ElideRight
            }
            CardText {
                visible: text !== ""
                width: Math.max(0, rowLabel.width - rowName.width - rowLabel.spacing)
                anchors.baseline: rowName.baseline
                text: barRow.qualifier
                color: hc.muted
                elide: Text.ElideRight
            }
        }
        Row {
            id: rowValue
            x: parent.width - width
            y: rowLabel.y
            spacing: Style.space(4)

            CardText {
                text: barRow.value
                color: barRow.valueColour
                tabular: true
            }
            CardText {
                visible: barRow.mark !== ""
                text: barRow.mark
                color: barRow.valueColour
            }
        }
        // close under its name, so the bar reads as that row's and the
        // air is between two rows
        BarTrack {
            objectName: "rowBar"
            visible: barRow.track
            y: rowLabel.y + Math.ceil(bodyMetrics.height) + look.barGap
            width: parent.width
            fill: barRow.fill
            fillColour: barRow.fillColour
        }
    }

    // One warning (D119): the fact (urgent for a read-only disk and Critical or
    // worse) as a title, so it is found first; what it means in the body
    // size and the text colour, wrapped over two lines at most, because it
    // is the sentence that says what to do; and in the full view at most
    // two links styled like the footer's.
    component Warning: Column {
        id: warn
        required property var warning
        property bool linked: hc.full
        // a scan is what it asks for, and one runs (M312)
        readonly property bool scans: hc.scanning && Model.healedByScan(warn.warning)
        readonly property var links: warn.scans ? warn.warning.links.filter(l => !Model.asksScan(l.verb)) : warn.warning.links
        // a link the page's footer already offers is not repeated (D131)
        property string footerAction: ""
        width: parent ? parent.width : hc.cardWidth
        topPadding: Style.space(5)
        spacing: Style.space(2)

        CardText {
            objectName: "warningFact"
            width: parent.width
            text: warn.warning.fact
            color: warn.warning.colour === "urgent" ? hc.urgentText : hc.foreground
            font.pixelSize: look.titleSize
            font.bold: true
            elide: Text.ElideRight
        }
        // the Glance (passive) says what a click on the bar does instead (D131)
        CardText {
            objectName: "warningMeaning"
            width: parent.width
            text: warn.linked ? warn.warning.meaning : warn.warning.glance
            font.pixelSize: look.bodySize
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        Row {
            visible: warn.linked && warn.links.length > 0
            topPadding: Style.space(1)
            spacing: Style.space(14)

            Repeater {
                model: warn.links

                CardLink {
                    required property var modelData
                    visible: modelData.text !== warn.footerAction
                    text: modelData.text
                    action: Model.isAction(modelData.verb)
                    restColour: hc.accentText
                    hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                    onActivated: hc.follow(modelData)
                }
            }
        }
        // where the link was: a click on it is answered here, at once
        ScanLine {
            visible: warn.scans
            fallback: hc.reclaim ? hc.reclaim.running_text : ""
        }
    }

    // Every warning under a page's hero; the Glance (passive) has no links.
    // In the full view, once the Service has stalled, since when comes first
    // (D67, M52): the figures under it are that old.
    component Warnings: Column {
        id: warns
        property bool linked: hc.full
        readonly property bool stale: hc.full && hc.stalled && hc.staleText !== ""
        visible: hc.warnings.length > 0 || warns.stale
        width: parent ? parent.width : hc.cardWidth
        // the links' row needs air above a page's first row
        bottomPadding: linked ? Style.space(6) : 0

        // a fact as a warning's is: since when the figures are this old
        CardText {
            objectName: "warningFact"
            visible: warns.stale
            topPadding: Style.space(5)
            width: parent.width
            text: hc.staleText
            color: hc.urgentText
            font.pixelSize: look.titleSize
            font.bold: true
            elide: Text.ElideRight
        }

        Repeater {
            model: hc.warnings

            Warning {
                required property var modelData
                warning: modelData
                linked: warns.linked
                footerAction: hc.full ? hc.pageFooter.action : ""
            }
        }
    }

    // A row at the foot of Cleanup that opens a page of its own: its label, an
    // optional value, and the line that says what the page holds.
    component PageEntry: Item {
        id: entry
        property string label: ""
        property string value: ""
        property string caption: ""
        signal opened
        width: parent ? parent.width : hc.cardWidth
        height: entry.visible ? Style.space(12) + hc.rowHeight + Math.ceil(captionMetrics.height) : 0
        function open() {
            entry.opened();
        }

        BarRow {
            y: Style.space(12)
            width: parent.width
            height: hc.rowHeight
            label: entry.label
            value: entry.value
            labelColour: entry.enabled ? hc.foreground : hc.muted
            valueColour: entry.enabled ? hc.foreground : hc.muted
        }
        CardCaption {
            id: entryCaption
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            text: entry.caption
            color: entryArea.containsMouse ? Commons.Color.accent : hc.muted
        }
        CardCaption {
            anchors.left: entryCaption.right
            anchors.leftMargin: Style.space(4)
            anchors.baseline: entryCaption.baseline
            text: "›"
            color: entryCaption.color
        }
        MouseArea {
            id: entryArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: entry.open()
        }
    }

    // Unused apps' row: "Unused apps" and its count and size, or "none yet",
    // with the chevron that opens its page. One row, no rule on it: the
    // page says the rule (M68). At the foot of Cleanup, and of Trend where
    // Cleanup cannot show (M53).
    component UnusedEntry: Item {
        id: unusedEntry
        width: parent ? parent.width : hc.cardWidth
        height: unusedEntry.visible ? Style.space(12) + hc.rowHeight : 0
        function openUnused() {
            hc.page = "unused";
        }

        BarRow {
            y: Style.space(12)
            width: parent.width
            height: hc.rowHeight
            label: hc.unused ? hc.unused.row.label : ""
            value: hc.unused ? hc.unused.row.value_text : ""
            mark: "›"
            labelColour: unusedEntry.enabled ? hc.foreground : hc.muted
            valueColour: !unusedEntry.enabled ? hc.muted : unusedArea.containsMouse ? Commons.Color.accent : hc.foreground
        }
        MouseArea {
            id: unusedArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: unusedEntry.openUnused()
        }
    }

    // Glance
    Column {
        id: glance_
        visible: !hc.full
        width: parent.width
        spacing: 0
        readonly property bool scanned: hc.glance !== null && hc.glance.scanned === true

        Hero {}

        Column {
            visible: hc.live
            width: parent.width

            // Only once the Service has stalled: when it last updated, in urgent
            // (D10, D67); a fresh Glance shows no time.
            CardCaption {
                visible: hc.stalled
                topPadding: Style.space(5)
                width: parent.width
                text: hc.staleText
                color: hc.urgentText
                elide: Text.ElideRight
            }

            // Every warning: the fact and what it means (D119).
            Warnings {
                linked: false
            }

            DiskBar {
                topPadding: Style.space(12)
                bottomPadding: Style.space(12)
            }

            // The trend line: "▼ 1.1 GiB a day · Critical in 9–14 days" (D65).
            CardText {
                bottomPadding: Style.space(8)
                text: hc.trendLine ? hc.trendLine.text : ""
                color: hc.trendLine && hc.trendLine.style === "dim" ? hc.muted : hc.foreground
                font.bold: hc.trendLine !== null && hc.trendLine.style === "bold"
                tabular: true
            }

            // What changed since the user last looked, only past 1 GiB (D115).
            CardText {
                visible: text !== ""
                width: parent.width
                bottomPadding: Style.space(8)
                text: hc.glance ? hc.glance.change_text : ""
                color: hc.muted
                elide: Text.ElideRight
                tabular: true
            }

            // The ledger's three biggest rows, straight under the bar's key, no
            // title (D49, D61); none before the first scan, only "Scanning…"
            // while it runs (D67).
            CardText {
                visible: !glance_.scanned && hc.scanning
                topPadding: Style.space(2)
                text: hc.glance ? hc.glance.running_text : ""
                color: hc.muted
            }

            Repeater {
                model: hc.glance && glance_.scanned ? hc.glance.where_rows : []

                BarRow {
                    required property var modelData
                    height: hc.rowHeight
                    label: modelData.label
                    value: modelData.text
                }
            }

            Footer {
                visible: glance_.scanned
                leftText: hc.glance ? hc.glance.footer_text : ""
                leftColour: hc.glance ? hc.glance.footer_colour : "muted"
            }

            // Not exact yet (D77): one muted line in place of the rows and the
            // footer ("Exact sizes need a one-time setup · open Space on the card").
            Footer {
                visible: !glance_.scanned && !hc.scanning && leftText !== ""
                leftText: hc.exactness ? hc.exactness.line : ""
            }
        }
    }

    // Trend
    Column {
        id: trend_
        visible: hc.full && hc.page === "trend"
        width: parent.width
        spacing: 0

        Hero {}

        Column {
            visible: hc.live
            width: parent.width

            Warnings {}

            // while Service scans, here too (M312): Rescan is asked for on
            // this page as well
            ScanLine {
                visible: hc.scanning && !hc.warningScans
                fallback: hc.reclaim ? hc.reclaim.running_text : ""
            }

            CardCaption {
                topPadding: Style.space(5)
                bottomPadding: Style.space(12)
                width: parent.width
                text: hc.trendDoc ? hc.trendDoc.sub_text : ""
            }

            TrendChart {
                id: trendChart
                // the widest size of the scale, "3000 GiB", and its gap
                gutter: Style.space(52)
                x: gutter
                width: parent.width - gutter
                height: Style.space(190)
                chart: hc.live ? hc.doc.chart : null
                foreground: hc.foreground
                muted: hc.muted
                surface: hc.surface
                fontFamily: hc.fontFamily
                colourOf: hc.role
                textOf: hc.asText
                graphicOf: look.asGraphic
                faint: hc.faint
            }

            Item {
                width: parent.width
                height: Style.space(8)
            }

            // Trend · Critical · Last hour · Big changes: label, value, note (D65).
            Repeater {
                model: hc.trendDoc ? hc.trendDoc.rows : []

                Item {
                    id: kv
                    required property var modelData
                    width: trend_.width
                    // a big change's breakdown wraps under itself (D118)
                    height: Math.max(hc.rowHeight, kvNote.y + kvNote.height + Style.space(4))

                    CardText {
                        id: kvLabel
                        y: Style.space(2)
                        text: kv.modelData.label
                        color: hc.muted
                    }
                    // the longest label plus the gap the other rows use (D68)
                    CardText {
                        id: kvValue
                        x: hc.trendLabelWidth + Style.space(12)
                        y: kvLabel.y
                        text: kv.modelData.value
                        tabular: true
                    }
                    CardText {
                        id: kvNote
                        visible: text !== ""
                        x: kvValue.x + kvValue.width + Style.space(6)
                        y: kvLabel.y
                        width: kv.width - x
                        text: kv.modelData.note
                        wrapMode: Text.WordWrap
                        // "fast" is urgent; every other note muted (D65)
                        color: hc.textRole(kv.modelData.note_colour || "muted")
                        tabular: true
                    }
                }
            }

            // Where Cleanup cannot show, Unused apps still can (M53): it judges
            // by screen time, not by measured folders.
            UnusedEntry {
                visible: hc.unused !== null && !hc.showTabs
            }

            // Sizes are not set up (M65): the setup is one optional line
            // here, in the engine's words, under the disk the visit opened on.
            // None where the engine gives none: the Update is its warning's
            // own link, at the top (run 7e, item 22).
            Item {
                visible: hc.panel !== null && hc.panel.offer !== "" && !hc.showTabs
                width: parent.width
                height: Style.space(10) + Math.ceil(controlMetrics.height) + 3

                CardLink {
                    id: setupLink
                    anchors.left: parent.left
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 3
                    text: hc.panel ? hc.panel.offer : ""
                    restColour: hc.accentText
                    hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                    onActivated: hc.page = "setup"
                }
                CardCaption {
                    anchors.left: setupLink.right
                    anchors.leftMargin: Style.space(4)
                    anchors.baseline: setupLink.baseline
                    text: "›"
                    color: setupLink.color
                }
            }
        }
    }

    // Cleanup (page id "reclaim")
    Column {
        id: reclaim_
        visible: hc.full && hc.page === "reclaim"
        width: parent.width
        spacing: 0

        PageHero {
            view: hc.reclaim
        }

        // Every warning, with its links (D119).
        Warnings {}

        EmptyPage {
            view: hc.reclaim
        }

        // While Service scans: the block, above the last rows (before the
        // first scan the hero says "Scanning…", D68, and the block its
        // second line)
        ScanLine {
            visible: hc.live && hc.scanning && !hc.warningScans
            titled: hc.reclaim !== null && hc.reclaim.state === "ok"
            fallback: hc.reclaim ? hc.reclaim.running_text : ""
        }

        Repeater {
            model: hc.reclaim ? hc.reclaim.groups : []

            Column {
                id: group
                required property var modelData
                width: reclaim_.width
                topPadding: Style.space(12)
                spacing: Style.space(2)

                // the snapshots sit below a hairline, not under a title (D62)
                CardDivider {
                    visible: group.modelData.hairline === true
                    above: 0
                }

                Item {
                    visible: group.modelData.title !== "" || group.modelData.total_text !== ""
                    width: parent.width
                    height: Math.ceil(captionMetrics.height) + Style.space(4)

                    CardCaption {
                        anchors.left: parent.left
                        anchors.bottom: parent.bottom
                        objectName: "sectionName"
                        text: group.modelData.title
                        font.bold: true
                    }
                    CardText {
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        text: group.modelData.total_text
                        color: hc.scanning ? hc.muted : hc.foreground
                        tabular: true
                    }
                }

                Repeater {
                    model: group.modelData.rows

                    BarRow {
                        required property var modelData
                        width: group.width
                        height: hc.rowHeight + 3
                        label: modelData.label
                        qualifier: modelData.qualifier
                        value: modelData.text
                        // greyed while a scan runs: the figures are about to change
                        labelColour: modelData.style === "dim" || hc.scanning ? hc.muted : hc.foreground
                        valueColour: modelData.style === "row" && !hc.scanning ? hc.foreground : hc.muted
                        // the bar on the page's largest row's scale
                        track: modelData.style === "row"
                        fill: modelData.bar
                        fillColour: hc.scanning ? hc.muted : Commons.Color.accent
                    }
                }
            }
        }

        // The cache folders one by one, each with when its app was last
        // opened (M59): one more row, opening its page
        PageEntry {
            id: cachesEntry
            readonly property bool cachesLink: true
            visible: hc.live && hc.caches !== null && hc.caches.count > 0
            // nothing acts on a figure about to change (M103)
            enabled: !hc.scanning
            label: hc.caches ? hc.caches.row.label : ""
            caption: hc.caches ? hc.caches.row.caption : ""
            onOpened: hc.page = "caches"
        }

        // Unused apps (Worldpoint, blueprint §5): one more row, opening its page
        UnusedEntry {
            visible: hc.live && hc.unused !== null
            enabled: !hc.scanning
        }
    }

    // The cache folders (page id "caches", M59): each with its app and when
    // that app was last opened, two facts side by side and no prediction. The
    // two orders are the store's; an app's name opens its page.
    Column {
        id: caches_
        visible: hc.full && hc.page === "caches"
        width: parent.width
        spacing: 0

        CardSubHead {
            cardStyle: look
            title: hc.caches ? hc.caches.row.label : ""
            back: "‹ Cleanup"
            onBackRequested: hc.page = "reclaim"
        }

        // Largest, Least used: which of the store's orders shows
        Row {
            topPadding: Style.space(2)
            spacing: look.tabGap

            Repeater {
                model: hc.caches ? hc.caches.sorts : []

                CardLink {
                    id: sortTab
                    required property var modelData
                    text: sortTab.modelData.text
                    active: hc.cacheSort === sortTab.modelData.page
                    onActivated: hc.cacheSort = sortTab.modelData.page
                }
            }
        }

        Repeater {
            model: hc.cacheRows

            Item {
                id: cacheRow
                required property var modelData
                readonly property string appPage: cacheRow.modelData.page
                // the folder opens in Disktree where its row has the command
                readonly property bool opens: hc.disktree && Model.opensDisktree(cacheRow.modelData.open)
                width: caches_.width
                height: Style.space(8) + hc.rowHeight + Math.ceil(controlMetrics.height)

                CardText {
                    id: cacheName
                    y: Style.space(8)
                    width: Math.min(implicitWidth, cacheSize.x - hc.sideGap)
                    text: cacheRow.modelData.name
                    font.underline: cacheNameArea.containsMouse
                    elide: Text.ElideMiddle

                    MouseArea {
                        id: cacheNameArea
                        anchors.fill: parent
                        enabled: cacheRow.opens
                        hoverEnabled: cacheRow.opens
                        cursorShape: cacheRow.opens ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: hc.actionRequested("disktree", cacheRow.modelData.open)
                    }
                }
                CardText {
                    id: cacheSize
                    x: parent.width - implicitWidth
                    y: cacheName.y
                    text: cacheRow.modelData.size_text
                    tabular: true
                }
                // whose it is: a link to that app's page where there is one
                CardCaption {
                    id: cacheApp
                    anchors.top: cacheName.bottom
                    width: Math.min(implicitWidth, parent.width / 2)
                    text: cacheRow.modelData.app_text
                    color: cacheRow.appPage !== "" ? hc.foreground : hc.muted
                    // a link is the control size; a note stays a note
                    font.pixelSize: cacheRow.appPage !== "" ? hc.controlSize : look.noteSize
                    font.underline: cacheAppArea.containsMouse
                    elide: Text.ElideRight

                    MouseArea {
                        id: cacheAppArea
                        anchors.fill: parent
                        anchors.margins: -Style.space(3)
                        enabled: cacheRow.appPage !== ""
                        hoverEnabled: cacheRow.appPage !== ""
                        cursorShape: cacheRow.appPage !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: hc.appRequested(cacheRow.appPage)
                    }
                }
                // when that app was last opened
                CardCaption {
                    anchors.right: parent.right
                    anchors.baseline: cacheApp.baseline
                    width: Math.min(implicitWidth, parent.width - cacheApp.width - hc.sideGap)
                    horizontalAlignment: Text.AlignRight
                    text: cacheRow.modelData.last_text
                    elide: Text.ElideRight
                }
            }
        }

        CardCaption {
            visible: text !== ""
            topPadding: Style.space(8)
            width: parent.width
            // the count of the folders past the list; the grown ones all fit
            text: hc.caches && hc.cacheSort !== "grown" ? hc.caches.more_text : ""
        }

        CardCaption {
            topPadding: Style.space(8)
            width: parent.width
            wrapMode: Text.WordWrap
            text: hc.cacheNote
        }
    }

    // Unused apps (page id "unused", Worldpoint): one sentence saying when an
    // app shows up here, then each app with its reason, its size and Keep;
    // "Remove with agent ›" hands the report's section to the agent, one app
    // at a time (bin/worldpoint ask unused).
    Column {
        id: unused_
        visible: hc.full && hc.page === "unused"
        width: parent.width
        spacing: 0

        // back to where its row sits: Cleanup, or Trend alone (M53)
        CardSubHead {
            cardStyle: look
            title: hc.unused ? hc.unused.row.label : ""
            back: hc.showTabs ? "‹ Cleanup" : hc.words.back
            onBackRequested: hc.page = hc.showTabs ? "reclaim" : "trend"
        }

        // a result stored before M68 has no such line: nothing, not "undefined"
        CardCaption {
            visible: text !== ""
            topPadding: Style.space(6)
            width: parent.width
            wrapMode: Text.WordWrap
            text: hc.unused && hc.unused.intro ? hc.unused.intro : ""
        }

        Repeater {
            model: hc.unusedRows

            Item {
                id: unusedApp
                required property var modelData
                width: unused_.width
                height: Style.space(10) + hc.rowHeight + Math.ceil(controlMetrics.height)

                readonly property string appPage: hc.appLinks && hc.appLinks[unusedApp.modelData.key] ? hc.appLinks[unusedApp.modelData.key] : ""

                CardText {
                    id: appName
                    y: Style.space(10)
                    width: appSize.x - hc.sideGap
                    text: unusedApp.modelData.name
                    font.underline: appNameArea.containsMouse
                    elide: Text.ElideRight

                    // its name opens its page (M58)
                    MouseArea {
                        id: appNameArea
                        anchors.fill: parent
                        enabled: unusedApp.appPage !== ""
                        hoverEnabled: unusedApp.appPage !== ""
                        cursorShape: unusedApp.appPage !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: hc.appRequested(unusedApp.appPage)
                    }
                }
                CardText {
                    id: appSize
                    x: parent.width - implicitWidth
                    y: appName.y
                    text: unusedApp.modelData.size_text
                    tabular: true
                }
                CardCaption {
                    anchors.top: appName.bottom
                    width: keep.x - hc.sideGap
                    text: unusedApp.modelData.reason_text || ""
                    elide: Text.ElideRight
                }
                CardLink {
                    id: keep
                    anchors.right: parent.right
                    anchors.top: appName.bottom
                    // clicked, it says so until the row is gone (M313)
                    readonly property bool busy: hc.keeping.indexOf(unusedApp.modelData.key) >= 0
                    text: keep.busy ? "Keeping…" : "Keep"
                    clickable: !keep.busy
                    action: !keep.busy
                    onActivated: hc.keepRequested(unusedApp.modelData.key)
                }
            }
        }

        CardCaption {
            visible: hc.unusedRows.length === 0
            topPadding: Style.space(10)
            width: parent.width
            wrapMode: Text.WordWrap
            text: hc.unused ? hc.unused.empty_text : ""
        }

        CardCaption {
            topPadding: Style.space(12)
            width: parent.width
            wrapMode: Text.WordWrap
            text: hc.unused ? hc.unused.footer : ""
        }

        CardLink {
            visible: text !== ""
            topPadding: Style.space(6)
            text: hc.unused ? hc.unused.action : ""
            onActivated: hc.actionRequested("ask-unused", [])
        }
    }

    // Usage (page id "used")
    Column {
        id: used_
        visible: hc.full && hc.page === "used"
        width: parent.width
        spacing: 0

        // the headline is what is free (M145): the Free row's own figure
        // of the disk; what is used leads the line under it. A card from
        // before the field has none: then the used figure, as it was.
        PageHero {
            id: usedHero
            view: hc.used
            readonly property bool free: hc.used !== null && (hc.used.free_text || "") !== ""
            number: hc.used ? (free ? hc.used.free_text : hc.used.hero_text) : ""
            caption: hc.used ? (free ? hc.used.free_caption : hc.used.hero_caption) : ""
            // not while a scan runs: the line under says nothing of use then
            underText: free && !hc.scanning ? hc.used.used_text : ""
        }
        Warnings {}

        EmptyPage {
            view: hc.used
        }

        // The sub-line: what is used (M145; on the header's own second
        // line where the scan line moved there, M153), then a stale
        // ledger's age, else what changed since the last look. Where the engine names
        // the folder that grew, that part is a link that opens Disktree
        // there (M72): the chevron, the hand and the accent on hover say so.
        Item {
            id: usedSub
            readonly property var link: hc.used && hc.used.state === "ok" && !hc.scanning && hc.used.sub_link ? hc.used.sub_link : null
            // the used figure, and the dot between it and what follows
            readonly property real lead: usedFigure.visible ? usedFigure.width + (usedSubText.text !== "" ? usedDot.width + 2 * Style.space(6) : 0) : 0
            visible: hc.live && (usedSubText.text !== "" || usedFigure.text !== "") && !hc.scanning
            width: parent.width
            height: usedSub.visible ? usedSubText.implicitHeight : 0

            CardCaption {
                id: usedFigure
                objectName: "usedFigure"
                visible: text !== ""
                anchors.baseline: usedSubText.baseline
                text: usedHero.free && !usedHero.shares ? hc.used.used_text : ""
            }
            CardCaption {
                id: usedDot
                visible: usedFigure.visible && usedSubText.text !== ""
                anchors.left: usedFigure.right
                anchors.leftMargin: Style.space(6)
                anchors.baseline: usedSubText.baseline
                text: "·"
            }
            CardText {
                id: usedSubText
                x: usedSub.lead
                topPadding: Style.space(5)
                width: Math.min(implicitWidth, parent.width - x - (usedSub.link ? usedSubChevron.implicitWidth + Style.space(4) : 0))
                // before the first scan the hero says it (D68)
                text: hc.used && hc.used.state === "ok" ? hc.used.sub_text : ""
                color: usedSubArea.containsMouse ? Commons.Color.accent : hc.used ? hc.textRole(hc.used.sub_colour) : hc.muted
                // a link is the control size; a note stays a note
                font.pixelSize: usedSub.link !== null ? hc.controlSize : look.noteSize
                elide: Text.ElideRight
            }
            CardText {
                id: usedSubChevron
                visible: usedSub.link !== null
                anchors.left: usedSubText.right
                anchors.leftMargin: Style.space(4)
                anchors.baseline: usedSubText.baseline
                text: "›"
                color: usedSubText.color
                font.pixelSize: usedSubText.font.pixelSize
            }
            MouseArea {
                id: usedSubArea
                // the change line alone: the used figure opens nothing
                anchors.fill: parent
                anchors.leftMargin: usedSub.lead
                enabled: usedSub.link !== null
                hoverEnabled: usedSub.link !== null
                cursorShape: usedSub.link !== null ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: hc.actionRequested(usedSub.link.verb, usedSub.link.argv)
            }
        }

        // while Service scans, in the sub-line's place, above the last rows
        // (before the first scan the hero says "Scanning…", D68)
        ScanLine {
            visible: hc.live && hc.scanning && !hc.warningScans && hc.used !== null
            titled: hc.used !== null && hc.used.state === "ok"
            fallback: hc.used ? hc.used.running_text : ""
        }

        Item {
            visible: hc.live
            width: parent.width
            height: Style.space(6)
        }

        Repeater {
            model: hc.used ? hc.used.rows : []

            Column {
                id: urow
                required property var modelData
                // its sub-line in parts, each folder a link into Disktree:
                // the engine gives them only while Disktree is installed
                readonly property var subParts: !urow.modelData.dim && urow.modelData.sub_parts ? urow.modelData.sub_parts : []
                width: used_.width
                spacing: 0

                // a dim row (metadata, reserved, the remainder) has no bar and
                // no track (D68); the bar is a true share of the disk
                BarRow {
                    height: urow.modelData.dim ? hc.rowHeight - Style.space(4) : hc.rowHeight + 3
                    label: urow.modelData.label
                    // a dim row's note sits beside its name, as a Cleanup
                    // row's does: the two lines that saved make room for the
                    // sub-line above, so the card is one height with it or
                    // without (M76). A row whose name is jargon (Swap,
                    // Snapshots) says what it is there too
                    qualifier: urow.modelData.dim ? urow.modelData.sub : (urow.modelData.qualifier || "")
                    value: urow.modelData.text
                    // greyed while a scan runs: the figures are about to change (M103)
                    labelColour: urow.modelData.dim || hc.scanning ? hc.muted : hc.foreground
                    valueColour: urow.modelData.dim || hc.scanning ? hc.muted : hc.foreground
                    track: !urow.modelData.dim
                    fill: urow.modelData.bar
                    fillColour: hc.scanning ? hc.muted : hc.graphicRole(urow.modelData.colour)
                }

                CardCaption {
                    visible: text !== "" && urow.subParts.length === 0
                    leftPadding: Style.space(18)
                    topPadding: Style.space(3)
                    bottomPadding: Style.space(2)
                    width: parent.width
                    text: urow.modelData.dim ? "" : urow.modelData.sub
                    elide: Text.ElideRight
                    tabular: true
                }

                // the same line, each folder a link (24C): the hand, the
                // underline and the accent on hover say so
                Row {
                    visible: urow.subParts.length > 0
                    leftPadding: Style.space(18)
                    topPadding: Style.space(3)
                    bottomPadding: Style.space(2)
                    width: parent.width
                    clip: true
                    spacing: Style.space(5)

                    Repeater {
                        model: urow.subParts

                        Row {
                            id: subPart
                            required property var modelData
                            readonly property bool opens: subPart.modelData.argv.length > 0
                            spacing: Style.space(5)

                            // the line's parts are links (the engine
                            // gives them only with Disktree): the control size
                            CardCaption {
                                visible: text !== ""
                                text: subPart.modelData.lead
                                font.pixelSize: hc.controlSize
                                tabular: true
                            }
                            CardCaption {
                                text: subPart.modelData.text
                                font.pixelSize: hc.controlSize
                                tabular: true
                                color: subPartArea.containsMouse ? Commons.Color.accent : hc.muted
                                font.underline: subPartArea.containsMouse

                                MouseArea {
                                    id: subPartArea
                                    anchors.fill: parent
                                    enabled: subPart.opens
                                    hoverEnabled: subPart.opens
                                    cursorShape: subPart.opens ? Qt.PointingHandCursor : Qt.ArrowCursor
                                    onClicked: hc.actionRequested("disktree", subPart.modelData.argv)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // A What now panel (D120): a sub-page's head with ‹ Back, at most three
    // short steps, a command beside a step with Copy.
    Column {
        id: panel_
        visible: hc.full && hc.page === "panel"
        width: parent.width
        spacing: 0

        CardSubHead {
            cardStyle: look
            title: hc.panelDoc ? hc.panelDoc.title : ""
            note: hc.panelDoc ? hc.panelDoc.caption : ""
            back: hc.words.back
            onBackRequested: hc.page = hc.backPage
        }

        Item {
            width: parent.width
            height: Style.space(6)
        }

        Repeater {
            model: hc.panelDoc ? hc.panelDoc.steps : []

            Column {
                id: stepRow
                required property var modelData
                required property int index
                width: panel_.width
                topPadding: Style.space(6)
                spacing: Style.space(3)

                Row {
                    width: parent.width
                    spacing: Style.space(8)

                    CardText {
                        id: stepNumber
                        text: String(stepRow.index + 1)
                        color: hc.muted
                        tabular: true
                    }
                    CardText {
                        width: parent.width - stepNumber.width - parent.spacing
                        text: stepRow.modelData.text
                        elide: Text.ElideRight
                    }
                }
                Item {
                    visible: stepRow.modelData.command !== ""
                    width: parent.width
                    height: Math.ceil(bodyMetrics.height)

                    Row {
                        x: stepNumber.width + Style.space(8)
                        width: copyLink.x - x - hc.sideGap
                        spacing: Style.space(7)
                        clip: true

                        CardText {
                            text: stepRow.modelData.command
                            font.bold: true
                        }
                        // what the user types after the copied words (D131)
                        CardText {
                            visible: text !== ""
                            text: stepRow.modelData.placeholder
                            color: hc.muted
                        }
                    }
                    CardLink {
                        id: copyLink
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        text: hc.copiedStep === stepRow.index ? hc.words.copied : hc.words.copy
                        action: true
                        hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                        onActivated: {
                            hc.actionRequested("copy", stepRow.modelData.copy_argv);
                            hc.copiedStep = stepRow.index;
                            copiedTimer.restart();
                        }
                    }
                }
            }
        }

        Item {
            width: parent.width
            height: Style.space(8)
        }
    }

    // Setup (D80)
    readonly property bool setupBusy: hc.setupState === "running" || (hc.panel !== null && hc.panel.busy === true)
    readonly property var setupMessage: {
        const p = hc.panel;
        if (!p)
            return {
                "text": "",
                "urgent": false
            };
        const urgent = {
            "cancelled": p.cancelled,
            "needs-admin": p.needs_admin,
            "failed": p.failed
        }[hc.setupState];
        if (urgent && !hc.setupBusy)
            return {
                "text": urgent,
                "urgent": true
            };
        return {
            "text": hc.setupState === "terminal" && !hc.setupBusy ? p.terminal : p.note,
            "urgent": false
        };
    }

    Column {
        id: setup_
        visible: hc.full && hc.page === "setup"
        width: parent.width
        spacing: 0

        CardText {
            bottomPadding: Style.space(10)
            width: parent.width
            text: hc.panel ? hc.panel.title : ""
            font.pixelSize: Style.font.heading
            font.bold: true
        }
        CardText {
            bottomPadding: Style.space(10)
            width: parent.width
            text: hc.panel ? hc.panel.body : ""
            wrapMode: Text.Wrap
            lineHeight: 1.15
        }
        CardCaption {
            width: parent.width
            text: hc.setupMessage.text
            color: hc.setupMessage.urgent ? hc.urgentText : hc.muted
            wrapMode: Text.Wrap
        }
        CardDivider {
            above: Style.space(12)
            below: Style.space(8)
        }
        Item {
            width: parent.width
            height: setupButton.height

            CardLink {
                visible: !hc.setupBusy
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: hc.panel ? hc.panel.not_now : ""
                action: true
                onActivated: hc.actionRequested("not-now", [])
            }
            CardCaption {
                visible: hc.setupBusy
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: hc.panel ? hc.panel.running : ""
            }
            Rectangle {
                id: setupButton
                // not for a user who cannot authorize it: only Not now (D81)
                visible: !hc.setupBusy && hc.setupState !== "needs-admin"
                anchors.right: parent.right
                // the stock Button's padding and corner (Ui/Button.qml); filled,
                // which that Button does not paint
                width: setupLabel.implicitWidth + Style.spacing.controlPaddingX * 2
                height: setupLabel.implicitHeight + Style.spacing.controlPaddingY * 2
                radius: Style.cornerRadius
                color: setupArea.containsMouse ? Qt.lighter(Commons.Color.accent, 1.08) : Commons.Color.accent

                CardText {
                    id: setupLabel
                    anchors.centerIn: parent
                    text: hc.panel ? hc.panel.button : ""
                    // the surface where it reads at 4.5:1 on the accent, else
                    // white or black (tests/contrast.test.js)
                    color: hc.opaque(Contrast.labelOn(Commons.Color.accent, hc.surface, 4.5))
                    font.bold: true
                }
                MouseArea {
                    id: setupArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: hc.actionRequested("setup", [])
                }
            }
        }
        Item {
            width: parent.width
            height: 3
        }
    }

    // The full view's pinned bottom: its rows keep their height on every page.
    // The engine's footer for the page, idle or while Service scans (D94).
    readonly property var pageView: hc.page === "reclaim" ? hc.reclaim : hc.page === "used" ? hc.used : null
    readonly property var pageFooter: hc.page === "panel" && hc.panelDoc ? hc.panelDoc.footer : pageView ? (hc.scanning ? pageView.scanning_footer : pageView.footer) : {
        "left": "",
        "action": "",
        "verb": "",
        "argv": []
    }
    // A footer with nothing to say draws no hairline; its room stays, so the
    // tabs keep their place on every page.
    readonly property bool footerShown: pageFooter.left !== "" || pageFooter.action !== ""
    signal actionRequested(string verb, var argv)

    Column {
        id: bottomZone
        // nothing to pin where only Trend shows (D77): no tabs, no action;
        // a panel keeps its footer there too (D120)
        visible: hc.full && hc.page !== "setup" && (hc.showTabs || hc.page === "panel")
        width: parent.width
        y: hc.height - implicitHeight

        // The agent report's detail when it is totals only (D127).
        CardCaption {
            visible: text !== ""
            width: parent.width
            bottomPadding: Style.space(4)
            text: hc.page === "reclaim" && hc.reclaim ? hc.reclaim.mode_text : ""
            elide: Text.ElideRight
        }
        // The last cleanup's gap, named once (D116).
        CardCaption {
            visible: text !== ""
            width: parent.width
            bottomPadding: Style.space(6)
            text: hc.page === "reclaim" && hc.reclaim && !hc.scanning ? hc.reclaim.receipt_text : ""
            elide: Text.ElideRight
            tabular: true
        }
        CardDivider {
            line: hc.footerShown
        }
        Item {
            width: parent.width
            height: Style.space(8) + Math.ceil(controlMetrics.height)

            CardCaption {
                anchors.left: parent.left
                anchors.right: footerAction.left
                anchors.rightMargin: hc.sideGap
                anchors.bottom: parent.bottom
                text: hc.pageFooter.left
                elide: Text.ElideRight
                tabular: true
            }
            CardLink {
                id: footerAction
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                text: hc.askShown ? hc.pageFooter.action : ""
                clickable: hc.askShown && hc.pageFooter.verb !== ""
                action: Model.isAction(hc.pageFooter.verb)
                restColour: hc.accentText
                // the Set up button's hover: a lighter accent
                hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                onActivated: hc.actionRequested(hc.pageFooter.verb, hc.pageFooter.argv)
            }
        }
        // only what is exact (D77): the Trend page alone, no tabs
        Item {
            width: parent.width
            height: hc.showTabs ? Style.space(10) + Math.ceil(controlMetrics.height) + look.tabsFoot : 0

            Tabs {
                visible: hc.live && hc.showTabs
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.bottomMargin: look.tabsFoot
            }
        }
    }
}
