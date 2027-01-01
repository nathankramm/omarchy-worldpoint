pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import "../js/Pager.js" as Pager
import "../js/SpaceModel.js" as SpaceModel

// The click card (Card A, blueprint §5): the Time half's pages (TimeCard.qml,
// Day · Week · Month · Year) or the Space half's (SpaceCard.qml, Usage ·
// Cleanup · Trend, the setup panel, the What now panels, and Unused apps on
// Cleanup), or the Ask page (AskPage.qml, M74), with Time · Space · Ask at
// its foot. Fixed size: the body has one set height (a half that needs more
// gets it), so switching moves nothing, and nothing scrolls. It paints only; every string
// is an engine's or the catalog's.
Item {
    id: card

    required property var cardStyle
    // the halves' engine cards, the stored Unused apps result
    property var timeDoc: null
    property var spaceDoc: null
    property var unusedCard: null
    // "time" | "space" | "ask"
    property string half: "time"
    // the Ask page (python/catalog.py page), the tab the user chose on it
    // ("" = the tab for the half they came from) and that half
    property var askDoc: null
    property string askTab: ""
    property string askFrom: "time"
    property string askFallback: ""
    // the page open over Ask's rows ("" | "settings" | "apps"), and whether
    // a change the user asked for is under way
    property string askView: ""
    property bool askBusy: false
    readonly property string askShownTab: card.askTab !== "" ? card.askTab : (card.askDoc && card.askDoc.opens_on ? card.askDoc.opens_on[card.askFrom] || "" : "")
    property alias timeCard: timeHalf
    property alias spaceCard: spaceHalf
    property alias appCard: appHalf
    property alias askPage: askHalf
    // the Time half's owner-held page state (js/Pager.js) and its notices
    property var shown: null
    property string failedPage: ""
    property string notice: ""
    property string noticeDetail: ""
    property string timeFallback: ""
    property string spaceFallback: ""
    // the Space half's owner-held state
    property bool scanning: false
    property string setupState: "idle"
    property real nowSec: Date.now() / 1000
    property bool stalled: false
    property var exactness: null

    signal pageRequested(string page, string key)
    signal actionRequested(string verb, var argv)
    signal keepRequested(string key)
    // a page per app (M58): the stored pages and links (python/apps_store.py),
    // the page shown over the half ("" = none), and what its actions ask
    property var apps: null
    property string appPage: ""
    readonly property var appLinks: card.apps && card.apps.links ? card.apps.links : null
    readonly property var appDoc: card.appPage !== "" && card.apps && card.apps.pages ? (card.apps.pages[card.appPage] || null) : null
    signal appActionRequested(string verb, string arg)
    // the Ledger page (M154): the Time tab it was opened from ("" = none);
    // it shows that tab's period, and follows it as ‹ › page
    property string ledgerTab: ""
    readonly property var ledgerView: card.ledgerTab !== "" ? timeHalf.pageView(card.ledgerTab) : null
    readonly property bool ledgerOpen: card.ledgerView !== null && card.appDoc === null
    // The task the card offers where the user is (M63): its name by the
    // model's rule, its words here. A click hands it to the owner, which
    // starts the agent on that task's skill.
    readonly property string levelId: card.spaceDoc && card.spaceDoc.level ? card.spaceDoc.level.id : ""
    readonly property bool growing: card.spaceDoc && card.spaceDoc.trend ? card.spaceDoc.trend.growing === true : false
    readonly property string task: SpaceModel.taskFor(card.half, spaceHalf.page, card.levelId, card.appDoc !== null, card.growing)
    // each link takes its row's words (agents/catalog.json; a test holds
    // the two equal): a hover never starts a process to read them
    readonly property var taskWords: ({
            "where-did-my-time-go": "Where did my time go? ›",
            "why-is-my-disk-filling-up": "Why is my disk filling up? ›",
            "free-up-space": "Free up space ›"
        })
    // the Time page's period, as the engine keys it ("month:2026-11"), so
    // the task answers for what the user is looking at
    readonly property string timePeriod: {
        const kind = Pager.engineKind(timeHalf.page);
        const past = card.shown ? card.shown[timeHalf.page] : null;
        const now = card.timeDoc ? card.timeDoc[kind] : null;
        const key = past && past.key ? past.key : (now && now.key ? now.key : "");
        return key !== "" ? kind + ":" + key : "";
    }
    // a task, and one more word for it ("" = none)
    signal taskRequested(string name, string argument)
    // Ask's last row: the AI with the report and no task
    signal askElseRequested
    // a row Worldpoint does itself, after its yes (M80): `worldpoint do`
    signal askOwnRequested(string what, string argument, string second)
    // the exact-sizes setup, from Ask's row: the Space half's own panel
    function openSetup() {
        card.show("space", "");
        spaceHalf.page = "setup";
    }
    // After the Update or the setup (run 7e, item 23): once the password
    // step is through and the measuring starts, the Space half turns to
    // Usage, where the scan's line shows. One turn, on that event only: a
    // cancelled or failed setup stays where it is.
    property bool setupLanding: false
    onSetupStateChanged: {
        if (card.setupState === "running")
            card.setupLanding = true;
        else if (card.setupState === "idle")
            card.landAfterSetup();
        else
            card.setupLanding = false;
    }
    onScanningChanged: {
        if (card.scanning && card.setupState === "running")
            card.landAfterSetup();
    }
    function landAfterSetup() {
        if (!card.setupLanding)
            return;
        card.setupLanding = false;
        spaceHalf.page = SpaceModel.entryPage("used", card.exactness);
    }
    // why the agent could not start, in bin/worldpoint's words (M64): the
    // footer's line, in the task link's place
    property string handoffNote: ""
    // what a click set going and has not ended (M313), in the owner's words:
    // the footer's line on every page, before anything else there
    property string busyNote: ""
    // a page of the Ledger that could not be loaded: Time's own pages say it
    // at their foot, and the Ledger page has no such line
    readonly property string failedNote: card.half === "time" && card.ledgerOpen && card.failedPage === card.ledgerTab ? "Couldn't load that page" : ""
    readonly property string footNote: card.busyNote !== "" ? card.busyNote : card.handoffNote !== "" ? card.handoffNote : card.failedNote
    // the apps whose Keep was clicked and is still being stored (M313)
    property var keeping: []
    // Open an app's page, when there is one: the half under it keeps its page,
    // its period and its past pages, so Back lands where the user was.
    function openApp(pageId) {
        if (card.apps && card.apps.pages && card.apps.pages[pageId])
            card.appPage = pageId;
    }
    // the half the switch turned to, once it shows
    signal halfShown(string half)

    // Turn to a half. Space always lands on a page that paints (M49): the page
    // the user was on when it still can show, else the engine's entry page.
    function show(half, page) {
        // turning to a half leaves an app's page and the Ledger page
        card.appPage = "";
        card.ledgerTab = "";
        if (half === "ask" && card.half !== "ask") {
            // Ask opens on the tab for the view the user was in, on its rows
            card.askFrom = card.half;
            card.askTab = "";
            card.askView = "";
        }
        if (half === "space")
            spaceHalf.page = SpaceModel.entryPage(page || spaceHalf.page, card.exactness);
        else if (half === "time" && page)
            timeHalf.page = page;
        card.half = half;
        card.halfShown(half);
    }

    // One height, set here and not by whichever page happens to be tallest
    // (M76): Usage's sub-line, a stale ledger and every other page paint
    // inside it. A half that needs more still gets it, so nothing is ever
    // cut off: a warning's lines, a long Cleanup list.
    readonly property real setBodyHeight: Style.space(404)
    readonly property real bodyHeight: Math.max(card.setBodyHeight, timeHalf.implicitHeight, spaceHalf.implicitHeight)

    width: parent ? parent.width : card.cardStyle.cardWidth
    implicitWidth: card.cardStyle.cardWidth
    implicitHeight: frame.implicitHeight

    // the shared frame: a fixed body, the footer and its Time · Space · Ask switch;
    // each half paints its own line while it has no card
    CardFrame {
        id: frame
        cardStyle: card.cardStyle
        live: true
        bodyHeight: card.bodyHeight
        halves: [
            {
                "text": "Time",
                "page": "time"
            },
            {
                "text": "Space",
                "page": "space"
            },
            {
                "text": "Ask",
                "page": "ask"
            }
        ]
        half: card.half
        onHalfChosen: half => card.show(half, "")
        footerLink: card.task !== "" && card.footNote === "" ? card.taskWords[card.task] : ""
        footerText: card.footNote
        onFooterLinkActivated: card.taskRequested(card.task, card.task === "where-did-my-time-go" ? card.timePeriod : "")

        TimeCard {
            id: timeHalf
            visible: card.half === "time" && card.appDoc === null && !card.ledgerOpen
            width: parent.width
            // the body's height, so the page's tabs are pinned at its foot
            height: card.bodyHeight
            appLinks: card.appLinks ? card.appLinks.names : null
            onAppRequested: pageId => card.openApp(pageId)
            onLedgerRequested: page => card.ledgerTab = page
            doc: card.timeDoc
            page: "today"
            fallbackText: card.timeDoc ? "" : card.timeFallback
            notice: card.notice
            noticeDetail: card.noticeDetail
            foreground: card.cardStyle.foreground
            surface: card.cardStyle.surface
            fontFamily: card.cardStyle.fontFamily
            cardWidth: card.cardStyle.cardWidth
            shown: card.shown
            failedPage: card.failedPage
            onPageRequested: (page, key) => card.pageRequested(page, key)
        }

        SpaceCard {
            id: spaceHalf
            visible: card.half === "space" && card.appDoc === null
            width: parent.width
            height: card.bodyHeight
            appLinks: card.appLinks ? card.appLinks.unused : null
            taskOffered: card.task === "free-up-space"
            caches: card.apps && card.apps.caches ? card.apps.caches : null
            onAppRequested: pageId => card.openApp(pageId)
            full: true
            // never the hover's "glance": in the full view that is no page
            page: "used"
            doc: card.spaceDoc
            unused: card.unusedCard
            fallbackText: card.spaceDoc ? "" : card.spaceFallback
            foreground: card.cardStyle.foreground
            surface: card.cardStyle.surface
            fontFamily: card.cardStyle.fontFamily
            cardWidth: card.cardStyle.cardWidth
            scanning: card.scanning
            setupState: card.setupState
            nowSec: card.nowSec
            stalled: card.stalled
            exactness: card.exactness
            onActionRequested: (verb, argv) => card.actionRequested(verb, argv)
            keeping: card.keeping
            onKeepRequested: key => card.keepRequested(key)
        }

        AskPage {
            id: askHalf
            visible: card.half === "ask" && card.appDoc === null
            width: parent.width
            height: card.bodyHeight
            cardStyle: card.cardStyle
            doc: card.askDoc
            tab: card.askShownTab
            fallbackText: card.askFallback
            view: card.askView
            busy: card.askBusy
            // the one exact-sizes row the engine names (M101)
            exactRow: card.exactness !== null && typeof card.exactness.ask_row === "string" ? card.exactness.ask_row : ""
            onTabChosen: tab => card.askTab = tab
            onViewChosen: view => card.askView = view
            onRowActivated: task => card.taskRequested(task, "")
            onPickActivated: (task, argument) => card.taskRequested(task, argument)
            onElseActivated: card.askElseRequested()
            onSetupRequested: card.openSetup()
            onOwnRequested: (what, argument, second) => card.askOwnRequested(what, argument, second)
        }

        LedgerPage {
            id: ledgerHalf
            visible: card.half === "time" && card.ledgerOpen
            width: parent.width
            // the body's height, so the period row is pinned at its foot
            height: card.bodyHeight
            cardStyle: card.cardStyle
            // one period for the whole Time half (M163): choosing one here
            // turns the half to it too, so Back lands on the period last shown
            period: card.ledgerTab
            onPeriodChosen: choice => {
                timeHalf.page = choice;
                card.ledgerTab = choice;
            }
            view: card.ledgerView
            dateText: !card.ledgerView ? "" : card.ledgerTab === "today" ? card.ledgerView.pill : card.ledgerTab === "year" ? card.ledgerView.key : card.ledgerView.range_text
            onBackRequested: card.ledgerTab = ""
            onNeighbourRequested: key => card.pageRequested(card.ledgerTab, key)
        }

        AppPage {
            id: appHalf
            visible: card.appDoc !== null
            width: parent.width
            height: card.bodyHeight
            cardStyle: card.cardStyle
            // the Time half's period (M163); this week's, as a page stored
            // before 0.9.7 shows, while the half is on none of the four
            period: ["today", "week", "month", "year"].indexOf(timeHalf.page) >= 0 ? timeHalf.page : "week"
            onPeriodChosen: choice => {
                timeHalf.page = choice;
                if (card.ledgerTab !== "")
                    card.ledgerTab = choice;
            }
            doc: card.appDoc
            keeping: card.keeping
            disktree: card.spaceDoc !== null && card.spaceDoc.disktree === true
            // a folder of the app's, in Disktree: the Space half's own action
            onOpenRequested: argv => card.actionRequested("disktree", argv)
            onBackRequested: card.appPage = ""
            onActionRequested: (verb, arg) => card.appActionRequested(verb, arg)
        }
    }
}
