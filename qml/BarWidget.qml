pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.Ui
import qs.Commons
import qs.Commons as Commons
import "../js/Pager.js" as Pager
import "../js/SpaceModel.js" as SpaceModel

// Bar button (blueprint §5): the Worldpoint mark, the light cone (Mark.qml), always;
// from Low on the Space engine's drive glyph sits beside it with the free GiB,
// in the level's colour. Hover: the glance (GlanceCard.qml). Left-click: the
// card (ClickCard.qml, Time · Space · Ask). Right-click: the menu (bin/worldpoint). The
// engines run in Service on their own timers and the cards paint Service's
// last good results, so a hover never spawns a process. Only these run one: a
// right-click or the copy/save IPC verbs (bin/worldpoint, TD33), a ‹ › on a Time
// page (one `card --page kind:key` run, V1), a Space card's action, Keep, and
// turning to the Ask page (one `ask-page` run, M74).
BarWidget {
    id: root
    moduleName: "io.github.nathankramm.worldpoint"

    readonly property var service: bar && bar.shell ? bar.shell.serviceFor("io.github.nathankramm.worldpoint") : null
    // The halves of the Service.
    readonly property var timeService: root.service ? root.service.time : null
    readonly property var spaceService: root.service ? root.service.space : null
    readonly property var unusedService: root.service ? root.service.unused : null
    // The bar's own output scale, from Hyprland's monitor record as the shell's
    // Bar.qml reads it: Qt's devicePixelRatio says 2 on a 1.5 screen (M43).
    readonly property var barScreen: root.QsWindow.window ? root.QsWindow.window.screen : null
    readonly property var monitor: root.barScreen ? Hyprland.monitorFor(root.barScreen) : null
    readonly property real outputScale: root.monitor && root.monitor.lastIpcObject && root.monitor.lastIpcObject.scale > 0 ? root.monitor.lastIpcObject.scale : 0
    readonly property var card: root.timeService ? root.timeService.card : null
    readonly property var spaceDoc: root.spaceService ? root.spaceService.card : null
    readonly property var unusedCard: root.unusedService ? root.unusedService.card : null
    // a page per app: the stored pages and links (M58)
    readonly property var appsDoc: root.unusedService && root.unusedService.apps ? root.unusedService.apps : null
    // #1: the Service code version this widget was built with (Service.qml
    // serviceVersion). An update reloads this widget but keeps the old Service
    // running (keepLoaded) until the shell restarts: tracking runs old code,
    // and an old Model rejects a newer engine's card and keeps showing stale
    // numbers. Say so instead of staying silent.
    readonly property int expectedServiceVersion: 20
    readonly property bool serviceStale: root.service !== null && root.service.serviceVersion !== root.expectedServiceVersion
    // #3: the Service won't write a history.json it can't keep whole.
    readonly property bool historyBlocked: root.timeService !== null && root.timeService.historyReadOnly === true
    // One muted line, in the glance's footer and the pages' footer.
    // M154: else the ledger's own line, in the engine's words (paused, the
    // input monitor's fallback, a second shell)
    readonly property string ledgerNotice: root.timeService !== null && root.timeService.ledgerNotice ? root.timeService.ledgerNotice : (root.timeService !== null && root.timeService.freshNotice ? root.timeService.freshNotice : "")
    // M253: before it, the tracker's own line once the card has stopped
    // updating or the history is not being saved: the figures above it are
    // the last good card's, and nothing else on the card says they are old
    readonly property string timeTrouble: root.timeService !== null && root.timeService.troubleNotice ? root.timeService.troubleNotice : ""
    readonly property string timeNotice: root.timeTrouble !== "" ? root.timeTrouble : root.ledgerNotice
    readonly property string noticeShort: root.serviceStale ? "Restart the shell to finish updating" : (root.historyBlocked ? "Not saving history: update Worldpoint" : root.timeNotice)
    readonly property string noticeLong: root.serviceStale ? "Log out and back in to finish updating" : (root.historyBlocked ? "Not saving your history: update Worldpoint" : root.timeNotice)
    // Static UI text, shown only while there is no good card yet (TD14).
    readonly property string fallbackText: {
        if (!root.timeService)
            return "Screen time is not running";
        if (root.timeError !== "")
            return "Screen time isn't available right now";
        return "Screen time is starting";
    }
    readonly property string spaceFallbackText: {
        if (!root.spaceService)
            return "Disk space is not running";
        if (root.spaceError !== "")
            return "Disk space isn't available right now";
        return "Disk space is starting";
    }
    // An engine's own error line is for whoever looks into it: the shell's log
    // and `status`. The card says only that it is not available (M55).
    readonly property string timeError: root.timeService ? root.timeService.engineError || "" : ""
    readonly property string spaceError: root.spaceService ? root.spaceService.engineError || "" : ""
    onTimeErrorChanged: {
        if (root.timeError !== "")
            console.warn("worldpoint: screen time: " + root.timeError);
    }
    onSpaceErrorChanged: {
        if (root.spaceError !== "")
            console.warn("worldpoint: disk space: " + root.spaceError);
    }

    // ---- the drive glyph beside the mark (docs/space-decisions.md D59, §5) ----
    // From Low on, and with a warning whose What now a click opens (M52): the
    // engine's level ids and its click_panel, never a number compared here.
    readonly property var face: root.spaceDoc ? root.spaceDoc.bar : null
    readonly property string levelId: root.spaceDoc && root.spaceDoc.level ? root.spaceDoc.level.id : "fine"
    readonly property bool diskShown: SpaceModel.diskShown(root.face, root.levelId)
    readonly property string diskGlyph: root.face ? root.face.glyph : ""
    // A vertical bar shows the glyph only; the number lives in the card.
    readonly property string number: root.diskShown && !root.vertical ? root.face.text : ""
    // The level in a word before the number (M146), the engine's: yellow
    // and red are two greys on a theme without colour, and Critical and
    // Blocked one red on every theme. A card from before the field has none.
    readonly property string word: root.diskShown && !root.vertical && root.face.word ? root.face.word : ""
    // Once the Space Service has stalled the glyph dims, Omarchy's "inactive"
    // (D67): the engine names the colour; the Service says whether it
    // stalled, by awake time (D150). The one clock is refreshed every 30 s
    // and when a card opens.
    property real nowSec: Date.now() / 1000
    readonly property bool stalled: spaceDoc !== null && spaceService !== null && spaceService.stalled === true
    readonly property color tint: SpaceModel.colourOf(face ? (stalled ? face.stale_colour : face.colour) : "muted", Commons.Color, spaceDoc ? spaceDoc.palette : null)
    // Before the exact measure is set up only the setup panel (D80); where
    // nothing more is exact, only Trend (D77)
    readonly property var exactness: root.spaceDoc && root.spaceDoc.exactness ? root.spaceDoc.exactness : null

    Timer {
        interval: 30 * 1000
        repeat: true
        running: true
        onTriggered: root.nowSec = Date.now() / 1000
    }

    // While the Service scans, a card counts its seconds (M91, M107): the
    // clock every second, from the scan's real start, which the engine
    // gives. Only while a card is open (M272): the bar itself shows nothing
    // of a scan, and a card reads the clock as it opens (cardOpened).
    readonly property bool spaceScanning: root.spaceService ? root.spaceService.scanning === true : false
    onSpaceScanningChanged: root.nowSec = Date.now() / 1000
    Timer {
        interval: 1000
        repeat: true
        running: root.spaceScanning && (hoverPopup.open || fullPopup.open)
        onTriggered: root.nowSec = Date.now() / 1000
    }

    // The widget settings (manifest barWidget.schema) are the Space half's:
    // handed to its Service, which passes them to every tick, and which ticks
    // only once it has them (docs/space-decisions.md D29).
    readonly property var spaceSettings: ({
            "watch": root.setting("watchGiB", 50),
            "low": root.setting("lowGiB", 30),
            "critical": root.setting("criticalGiB", 15),
            "horizon": root.setting("slowHorizonDays", 14),
            "notifications": root.setting("notifications", true),
            "numberOnBar": root.setting("numberOnBar", true),
            "totalsOnly": root.setting("totalsOnly", false)
        })
    onSpaceSettingsChanged: root.handOver()
    onSpaceServiceChanged: root.handOver()
    function handOver() {
        if (root.spaceService && typeof root.spaceService.configure === "function")
            root.spaceService.configure(root.spaceSettings);
    }

    // M270: the bar follows the shell's own lock by event and says so only
    // to a widget; each change goes to the Time half, whose own watcher
    // asks once a minute. An unlocked bar at the start is no news (the
    // watcher may know of another locker), and a widget with no bar says
    // nothing.
    readonly property bool barLocked: root.bar ? root.bar.sessionLocked === true : false
    onBarLockedChanged: root.handLock()
    function handLock() {
        if (!root.bar)
            return;
        if (root.timeService && typeof root.timeService.takeBarLock === "function")
            root.timeService.takeBarLock(root.barLocked);
    }

    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight

    // The card paints in the popup's colours, one CardStyle for both cards.
    CardStyle {
        id: look
        foreground: Commons.Color.popups.text
        surface: Commons.Color.popups.background
        fontFamily: root.bar ? root.bar.fontFamily : Style.font.family
    }

    // ---- the hover card: qml/HoverMachine.qml opens and closes it (TD16),
    //      never over the click card. However it closed, the Time pager goes
    //      back to every tab's current page; a page run still out paints
    //      nothing (V1).
    readonly property alias hoverState: hover.hoverState

    HoverMachine {
        id: hover
        popup: hoverPopup
        bar: root.bar
        buttonHovered: button.tooltipHovered === true
        blocked: fullPopup.open
        onClosed: {
            if (!fullPopup.open)
                root.pager = Pager.reset(root.pager);
        }
    }

    function openHoverCard() {
        hover.openNow();
    }

    function closeHoverCard() {
        hover.close();
    }

    // Opening either card refreshes the one clock, and ticks the Space half
    // when its data is older than a tick (D150).
    function cardOpened() {
        root.nowSec = Date.now() / 1000;
        if (root.spaceService && root.spaceService.serviceVersion >= 2)
            root.spaceService.catchUp();
    }

    PopupCard {
        id: hoverPopup
        anchorItem: button
        bar: root.bar
        triggerMode: "hover"
        // contentWidth/contentHeight are the WHOLE popup, padding and border
        // included, so the insets are added here: 460 on screen.
        contentWidth: hoverPopup.fittedContentWidth(glanceCard.implicitWidth + hoverPopup.padding * 2 + Border.left(hoverPopup.borderSpec) + Border.right(hoverPopup.borderSpec))
        contentHeight: hoverPopup.fittedContentHeight(glanceCard.implicitHeight)
        onOpenChanged: {
            if (hoverPopup.open)
                root.cardOpened();
        }

        GlanceCard {
            id: glanceCard
            cardStyle: look
            timeDoc: root.card
            spaceDoc: root.spaceDoc
            fallbackText: root.card ? "" : root.fallbackText
            notice: root.noticeShort
            noticeDetail: root.noticeLong
            stalled: root.stalled
            nowSec: root.nowSec
            scanning: root.spaceScanning
            onDetailsRequested: root.openFullView("time", "today")
            // the hover card is never closed inside a click in it (M64): the
            // click card opens over it on the next turn of the event loop
            onSpaceRequested: Qt.callLater(root.openSpace)
        }
    }

    // ---- the click card (Card A): it takes focus, so an outside click,
    //      Escape or a second click closes it. It opens on Time's Day page;
    //      at Low and worse, or with a warning to show, on the Space page the
    //      engine names (D117, D131).
    function openFullView(half, page) {
        hover.close();
        fullPopup.open = true;
        maCard.show(half, half === "ask" ? "" : half === "time" ? (page || "today") : (page || "used"));
        maCard.forceActiveFocus();
    }

    // The Space half came up, from the bar or the card's own Time · Space
    // switch: a cancelled or refused setup reads fresh, Cleanup counts as seen
    // and the engine notes the visit (D58, D115).
    function spaceShown() {
        if (!fullPopup.open || !root.spaceService)
            return;
        if (maCard.spaceCard.page === "setup")
            root.spaceService.resetSetup();
        root.noteSeen();
        root.spaceService.viewed();
    }

    function closeFullView() {
        fullPopup.open = false;
    }

    // Cleanup shown counts as seen (D58): the engine records the reclaimable
    // now, which clears the review condition.
    function noteSeen() {
        if (fullPopup.open && maCard.half === "space" && maCard.spaceCard.page === "reclaim" && root.spaceService)
            root.spaceService.seen();
    }

    // The first measured scan after setup lands: the panel, or Trend alone while
    // it measured (D149), gives way to Usage with its exact numbers; a first
    // card that is not exact moves an open Usage to the entry page (M49).
    property bool wasTrendOnly: false
    onExactnessChanged: {
        if (fullPopup.open)
            maCard.spaceCard.page = SpaceModel.settledPage(maCard.spaceCard.page, root.exactness, root.wasTrendOnly);
        root.wasTrendOnly = root.exactness !== null && root.exactness.trend_only === true;
    }

    function toggleFullView() {
        if (fullPopup.open) {
            root.closeFullView();
            return;
        }
        if (root.diskShown) {
            root.openSpace();
            return;
        }
        root.openFullView("time", "today");
    }

    // The Space half as the disk's state asks for it (D117, D131): the page the
    // engine names, Cleanup when it names none, and a warning's What now panel
    // over it. Back from the panel lands on the page the visit opened on,
    // which always paints (M49).
    function openSpace() {
        const face = root.face;
        const panel = face && face.click_panel ? face.click_panel : "";
        root.openFullView("space", face && face.click_page ? face.click_page : "reclaim");
        if (panel === "")
            return;
        maCard.spaceCard.follow({
            "verb": "panel",
            "panel": panel,
            "argv": []
        });
    }

    // A Space card action (Ask agent, Rescan, Copy, Set up, a warning's link):
    // the engine's verb, and its command when it gives one (D94, D119).
    function spaceAction(verb, argv) {
        if (!root.spaceService)
            return;
        // Copy keeps the card open; the step reads "Copied" (D120)
        if (verb === "copy") {
            root.spaceService.runArgv(argv);
            return;
        }
        // Rescan and Scan now keep the card open, and the page they were
        // clicked on says the scan runs (M312); one that already runs is
        // the same answer
        if (SpaceModel.asksScan(verb)) {
            root.spaceService.scan();
            return;
        }
        // the setup panel (D80): Set up keeps it open on "Setting up…"
        if (verb === "setup") {
            root.spaceService.setup();
            return;
        }
        // Not now goes back to what is exact without setup: free space and
        // its trend. The panel is one line away from there (M49, M65).
        if (verb === "not-now") {
            root.spaceService.resetSetup();
            maCard.show("space", "trend");
            return;
        }
        // Unused apps' "Remove with agent ›": the one report, its last section
        if (verb === "ask-unused") {
            root.handOff(() => root.runReport("ask-unused"), true);
            return;
        }
        // M218: a folder's link comes from a stored file, and is run only
        // as Disktree's own command on one path
        if (verb === "disktree" && !SpaceModel.opensDisktree(argv))
            return;
        root.handOff(() => {
            if (argv.length > 0)
                root.spaceService.runArgv(argv);
            else
                root.spaceService.runBin(verb);
        }, verb === "ask");
    }

    // A link that leaves the card for another window (the agent, a terminal,
    // Disktree) never closes the card itself (M64). On the test laptop a click on
    // "Explain my week ›" closed the card under the pointer and the shell's
    // bar took what followed for a drag of this widget's slot, off the bar:
    // it wrote the widget out of shell.json. So the card stays as it is; the
    // shell closes it when the new window takes the focus, as it does for
    // any other window, and `handoffTimer` closes it if none does. One click,
    // one hand-off: a second click while one is under way does nothing.
    // Where the agent cannot start, bin/worldpoint says why and the card
    // paints that line; nothing is started.
    property string handoffNote: ""
    property var handoffStart: null
    // set here, not read from the process: a second click in the same
    // moment must already see it
    // A command whose answer the card reads runs in a login shell, so the
    // Omarchy commands and the user's PATH are found. A login shell's profile
    // may print too (a greeting, a tool's notice), and that is no answer
    // (M233): the outer shell keeps the answer's pipe as 3 and gives the
    // profile /dev/null; the command gets the pipe back. A detached run is
    // read by nobody and keeps the plain form.
    readonly property var answerShell: ["bash", "-c", "exec 3>&1 >/dev/null; exec bash -lc 'exec \"$@\" >&3 3>&-' bash \"$@\"", "bash"]

    property bool agentAsked: false
    readonly property bool handingOff: handoffTimer.running || root.agentAsked
    // M313: a click that starts something in the background is answered at
    // once, at the card's foot, until what it started has ended or the card
    // has closed; a click ignored because of it finds the same line there
    readonly property string busyNote: root.handingOff ? "One moment…" : maCard.askBusy ? "Working on it…" : Pager.waiting(root.pager) !== "" ? "Loading…" : ""

    function handOff(start, needsAgent) {
        if (root.handingOff)
            return;
        root.handoffNote = "";
        if (!needsAgent) {
            root.leaveFor(start);
            return;
        }
        root.handoffStart = start;
        root.agentAsked = true;
        agentCheck.command = root.answerShell.concat([root.reportScript, "agent-ready"]);
        agentCheck.running = true;
    }

    function leaveFor(start) {
        start();
        handoffTimer.restart();
    }

    // bin/worldpoint agent-ready prints nothing when an agent can open, else
    // the one line why not.
    function agentChecked(why) {
        const start = root.handoffStart;
        root.handoffStart = null;
        root.agentAsked = false;
        if (why.trim() !== "")
            root.handoffNote = why.trim();
        else if (start)
            root.leaveFor(start);
    }

    Timer {
        id: handoffTimer
        interval: 2500
        onTriggered: root.closeFullView()
    }

    Process {
        id: agentCheck
        stdout: StdioCollector {
            id: agentWhy
        }
        // QProcess::ExitStatus never loads into lint; the handler takes no args.
        onExited: root.agentChecked(agentWhy.text)
    }

    // A page's action (M58). Keep is the Unused apps service's; the two that
    // hand over to the agent run bin/worldpoint, which writes the report
    // first. Nothing here removes or clears anything.
    function appAction(verb, arg) {
        if (verb === "keep") {
            root.handoffNote = "";
            if (root.unusedService)
                root.unusedService.keep(arg);
            return;
        }
        if (verb === "ask-app")
            root.handOff(() => root.runReport("ask-app", arg), true);
        else if (verb === "ask-unused")
            root.handOff(() => root.runReport("ask-unused"), true);
    }

    PopupCard {
        id: fullPopup
        anchorItem: button
        bar: root.bar
        triggerMode: "click"
        contentWidth: fullPopup.fittedContentWidth(maCard.implicitWidth + fullPopup.padding * 2 + Border.left(fullPopup.borderSpec) + Border.right(fullPopup.borderSpec))
        contentHeight: fullPopup.fittedContentHeight(maCard.implicitHeight)
        onOpenChanged: {
            if (fullPopup.open) {
                root.cardOpened();
                return;
            }
            // a hand-off ends with the card, and its line with it (M64)
            handoffTimer.stop();
            root.handoffNote = "";
            // closing returns every Time tab to its current page (V1)
            root.pager = Pager.reset(root.pager);
            // and leaves an app's page (M58)
            maCard.appPage = "";
        }

        ClickCard {
            id: maCard
            cardStyle: look
            focus: true
            timeDoc: root.card
            spaceDoc: root.spaceDoc
            unusedCard: root.unusedCard
            apps: root.appsDoc
            onAppActionRequested: (verb, arg) => root.appAction(verb, arg)
            // a task for the agent (M63): bin/worldpoint starts the agent on
            // that task's skill
            onTaskRequested: (name, argument) => root.handOff(() => root.runReport("task", name, argument), true)
            // the Ask page (M74): its rows, and its last row, the AI with
            // the report and no task
            askDoc: root.askDoc
            askFallback: root.askFallbackText
            onAskElseRequested: root.handOff(() => root.runReport("ask"), true)
            // a row Worldpoint does itself, after its one question (M80)
            askBusy: askDoProc.running || (root.timeService !== null && root.timeService.lettingGo === true)
            onAskOwnRequested: (what, argument, second) => root.askDo(what, argument, second)
            handoffNote: root.handoffNote
            busyNote: root.busyNote
            // the line belongs to the place it was asked from
            onTaskChanged: root.handoffNote = ""
            timeFallback: root.fallbackText
            spaceFallback: root.spaceFallbackText
            notice: root.noticeShort
            noticeDetail: root.noticeLong
            shown: root.pager.shown
            failedPage: root.pager.failed
            scanning: root.spaceScanning
            setupState: root.spaceService ? root.spaceService.setupState || "idle" : "idle"
            nowSec: root.nowSec
            stalled: root.stalled
            exactness: root.exactness
            Keys.onEscapePressed: root.closeFullView()
            onPageRequested: (page, key) => root.requestPage(page, key)
            onActionRequested: (verb, argv) => root.spaceAction(verb, argv)
            onHalfShown: half => {
                if (half === "space")
                    root.spaceShown();
                else if (half === "ask")
                    root.loadAsk();
            }
            // the line belongs to the place it was asked from
            onHalfChanged: root.handoffNote = ""
            keeping: root.unusedService && root.unusedService.keeping ? root.unusedService.keeping : []
            onKeepRequested: key => root.appAction("keep", key)
        }
    }

    Connections {
        target: maCard.spaceCard
        function onPageChanged() {
            root.noteSeen();
        }
    }

    // ---- past Time pages (V1). The card holds only the current day, week,
    //      month and year; an arrow asks for one other page: one engine run,
    //      here, never in Service and never on a hover. js/Pager.js decides
    //      what paints: the latest request only, the last good page kept until
    //      it does.
    property var pager: Pager.initial()

    function requestPage(page, key) {
        // an earlier click's line would stand before this one's answer (M313)
        root.handoffNote = "";
        var current = root.card ? root.card[Pager.engineKind(page)] : null;
        var r = Pager.request(root.pager, page, key, current ? current.key : "");
        root.pager = r.state;
        root.runPage(r.spawn);
    }

    function runPage(request) {
        if (!request)
            return;
        if (!root.timeService || pageProc.running) {
            root.pageFinished("");
            return;
        }
        pageProc.command = ["timeout", "20", "/usr/bin/python3", root.timeService.enginePath, "card", "--page", Pager.engineKind(request.page) + ":" + request.key];
        pageProc.running = true;
    }

    function pageFinished(text) {
        var r = Pager.finished(root.pager, text);
        root.pager = r.state;
        // the queued request starts after this run's handler has returned
        if (r.spawn)
            Qt.callLater(root.runPage, r.spawn);
    }

    Process {
        id: pageProc
        stdout: StdioCollector {
            id: pageOut
        }
        // QProcess::ExitStatus never loads into lint; the handler takes no args.
        onExited: root.pageFinished(pageOut.text)
    }

    //   omarchy-shell io.github.nathankramm.worldpoint open|close|toggle   # the hover card
    //   omarchy-shell io.github.nathankramm.worldpoint full reclaim        # the click card on a Space page
    //   omarchy-shell io.github.nathankramm.worldpoint status | jq
    // bin/worldpoint: the right-click menu, copy or save the report (TD33). Run
    // detached through a login shell, as the shell's own bar.run does, so the
    // Omarchy commands it calls are on PATH.
    readonly property string reportScript: {
        var u = Qt.resolvedUrl("../bin/worldpoint").toString();
        return u.startsWith("file://") ? u.slice(7) : u;
    }
    function runReport(verb, argument, second) {
        // more words for a verb that takes them (ask-app: the page; task: its
        // id, and the period the card shows)
        const words = [verb];
        if (argument !== undefined && argument !== "")
            words.push(argument);
        if (second !== undefined && second !== "")
            words.push(second);
        Quickshell.execDetached(["bash", "-lc", 'exec "$@"', "bash", root.reportScript].concat(words));
    }

    // ---- the Ask page (M74): the catalog's rows under the default AI's
    //      name, one run of bin/worldpoint ask-page each time the page is
    //      turned to (a click, never a hover). The last good page stays
    //      until the next one arrives.
    property var askDoc: null
    property bool askFailed: false
    readonly property string askFallbackText: root.askFailed ? "Ask isn't available right now" : "Ask is starting"

    // Asked for while a read is out, it is read once more after that one,
    // which may have begun before the change it is to show (M313).
    property bool askAgain: false
    function loadAsk() {
        if (askProc.running) {
            root.askAgain = true;
            return;
        }
        askProc.command = root.answerShell.concat([root.reportScript, "ask-page"]);
        askProc.running = true;
    }

    function askLoaded(text) {
        let doc = null;
        try {
            doc = JSON.parse(text);
        } catch (e) {
            doc = null;
        }
        const good = doc !== null && typeof doc === "object" && doc.schema === 1 && Array.isArray(doc.tabs);
        root.askFailed = !good;
        if (good)
            root.askDoc = doc;
        else
            console.warn("worldpoint: ask: no page from bin/worldpoint ask-page");
    }

    // A row Worldpoint does itself (M80), after its yes in the card: one
    // `worldpoint do` run, never detached, so the card can say what happened.
    // The script prints one line; the card paints it at its foot and reads
    // the page again. The card stays open: nothing here closes it (M64).
    function askDo(what, argument, second) {
        if (askDoProc.running)
            return;
        const words = ["do", what];
        if (argument !== "")
            words.push(argument);
        if (second !== "")
            words.push(second);
        root.handoffNote = "";
        const command = root.answerShell.concat([root.reportScript]).concat(words);
        // M173: these two change the tracker's own files, so the tracker
        // runs them once it has let go; an older Service cannot, and says so
        if (what === "delete-my-history" || what === "restore") {
            if (root.serviceStale || root.timeService === null)
                root.handoffNote = root.noticeShort !== "" ? root.noticeShort : "That could not be done.";
            else
                root.timeService.runLetGo(command);
            return;
        }
        askDoProc.command = command;
        askDoProc.running = true;
    }

    Connections {
        target: root.timeService
        function onLetGoDone(text) {
            root.askDone(text);
        }
    }

    // a Keep that could not be stored: its row offers it again, and the foot
    // says why the click changed nothing (M313)
    Connections {
        target: root.unusedService
        ignoreUnknownSignals: true
        function onKeepFailed() {
            if (fullPopup.open)
                root.handoffNote = "That could not be done.";
        }
    }

    function askDone(text) {
        const line = text.trim().split("\n").pop();
        root.handoffNote = line !== "" ? line : "That could not be done.";
        root.loadAsk();
    }

    Process {
        id: askDoProc
        stdout: StdioCollector {
            id: askDoOut
        }
        // QProcess::ExitStatus never loads into lint; the handler takes no args.
        onExited: root.askDone(askDoOut.text)
    }

    Process {
        id: askProc
        stdout: StdioCollector {
            id: askOut
        }
        // QProcess::ExitStatus never loads into lint; the handler takes no args.
        onExited: {
            root.askLoaded(askOut.text);
            if (!root.askAgain)
                return;
            root.askAgain = false;
            Qt.callLater(root.loadAsk);
        }
    }

    IpcHandler {
        target: "io.github.nathankramm.worldpoint"
        function open(): void {
            root.openHoverCard();
        }
        function close(): void {
            root.closeHoverCard();
            root.closeFullView();
        }
        function show(): void {
            root.openHoverCard();
        }
        function hide(): void {
            root.closeHoverCard();
        }
        function toggle(): void {
            if (hoverPopup.open)
                root.closeHoverCard();
            else
                root.openHoverCard();
        }
        // the click card on a Time page: today | week | month | year
        function time(page: string): void {
            root.openFullView("time", page);
        }
        // the click card on a Space page: used | reclaim | trend | unused (the
        // setup panel or Trend alone where the card is not exact, as a click
        // opens it); a toast's click opens Cleanup (D145)
        function full(page: string): void {
            root.openFullView("space", page);
        }
        // the click card on its Ask page, on the tab for the view the card
        // was last on: the right-click menu's Ask (M74)
        function ask(): void {
            root.openFullView("ask", "");
        }
        // a What now panel, as its link opens it (D120; a screenshot aid)
        function panel(id: string): void {
            if (!fullPopup.open || maCard.half !== "space")
                root.openFullView("space", root.face && root.face.click_page ? root.face.click_page : "used");
            maCard.spaceCard.follow({
                "verb": "panel",
                "panel": id,
                "argv": []
            });
        }
        // the Ledger page of a Time page, as its link opens it: today | week
        // | month | year (run 8b-1; a screenshot aid, like panel)
        function ledger(page: string): void {
            if (["today", "week", "month", "year"].indexOf(page) < 0)
                return;
            root.openFullView("time", page);
            maCard.ledgerTab = page;
        }
        // the Space preview mode (D130): a saved fixture state's card in the
        // real card (tests/fixtures/preview/<name>); "" goes back to the live card
        function preview(name: string): void {
            if (root.spaceService)
                root.spaceService.preview(name);
        }
        // the setup panel's Set up, as clicked (D80)
        function setup(): void {
            if (root.spaceService && fullPopup.open && maCard.spaceCard.page === "setup")
                root.spaceService.setup();
        }
        // The report (TD33): `copy` to the clipboard, `save` to ~/Documents.
        // (`export` is a reserved word in QML's JavaScript, so it cannot name a verb.)
        function copy(): void {
            root.runReport("copy");
        }
        function save(): void {
            root.runReport("save");
        }
        // One JSON line: both halves' state, and this bar's cards. There is
        // no idle state.
        function status(): string {
            var out = root.timeService ? root.timeService.status() : {
                "service": "not running"
            };
            out.space = root.spaceService ? root.spaceService.status() : {
                "service": "not running"
            };
            out.unused_state = root.unusedService && root.unusedService.doc ? root.unusedService.doc.state : "";
            out.hover_state = hover.hoverState;
            out.hover_open = hoverPopup.open;
            out.full_open = fullPopup.open;
            out.half = maCard.half;
            out.ask_view = maCard.askView;
            out.page = maCard.half === "ask" ? maCard.askShownTab : maCard.half === "time" ? maCard.timeCard.page : maCard.spaceCard.page;
            // the past page each Time tab shows ("" = the current one), and page runs
            out.shown = {};
            for (let i = 0; i < Pager.PAGES.length; i++) {
                let shown = root.pager.shown[Pager.PAGES[i]];
                out.shown[Pager.PAGES[i]] = shown ? shown.key : "";
            }
            out.page_failed = root.pager.failed;
            out.widget_expects_service = root.expectedServiceVersion;
            out.notice = root.noticeShort;
            out.page_running = pageProc.running;
            out.disk_shown = root.diskShown;
            return JSON.stringify(out);
        }
    }

    WidgetButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        // No label: the mark and the drive glyph are drawn in their own slots,
        // each one icon slot wide, as the shell's icon buttons are.
        text: ""
        labelVisible: false
        hasVisualContent: true
        fixedWidth: root.vertical ? -1 : (root.diskShown ? Style.bar.iconSlot * 2 + levelText.implicitWidth + button.scaledHorizontalMargin : Style.bar.iconSlot)
        // a vertical bar stacks the drive glyph under the mark: one more slot
        fixedHeight: root.vertical ? (root.diskShown ? Style.bar.iconSlot * 2 : Style.bar.iconSlot) : -1
        horizontalMargin: 8.5
        // The cards replace the plain tooltip.
        tooltipText: ""
        // Left: the click card; right: the menu (TD33), never a card.
        onPressed: function (b) {
            if (b === Qt.LeftButton)
                root.toggleFullView();
            else if (b === Qt.RightButton)
                root.runReport("menu");
        }

        Mark {
            id: markBox
            width: root.diskShown && !root.vertical ? Style.bar.iconSlot : parent.width
            height: root.diskShown && root.vertical ? Style.bar.iconSlot : parent.height
            color: button.foreground
            outputScale: root.outputScale
            canvasSize: Style.bar.iconCanvas
        }

        Item {
            id: diskBox
            // beside the mark; under it on a vertical bar, which had no
            // warning at all before (M52)
            visible: root.diskShown
            x: root.vertical ? 0 : Style.bar.iconSlot
            y: root.vertical ? Style.bar.iconSlot : 0
            width: root.vertical ? parent.width : Style.bar.iconSlot
            height: root.vertical ? Style.bar.iconSlot : parent.height

            OpticalGlyph {
                anchors.fill: parent
                text: root.diskGlyph
                fontFamily: button.fontFamily
                fontSize: button.fontSize
                paintedSize: Style.bar.iconSize
                color: root.tint
            }
        }

        // "Low 27G": the level's word, then the number in bold. One Row,
        // so the button is as wide as what is shown and no wider.
        Row {
            id: levelText
            x: Style.bar.iconSlot * 2
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(5)

            Text {
                id: wordLabel
                visible: root.word !== ""
                text: root.word
                // never markup, whatever the engine prints (D114)
                textFormat: Text.PlainText
                color: root.tint
                font.family: button.fontFamily
                font.pixelSize: button.fontSize
                renderType: Text.NativeRendering
            }
            Text {
                id: numberLabel
                visible: root.number !== ""
                text: root.number
                // never markup, whatever the engine prints (D114)
                textFormat: Text.PlainText
                color: root.tint
                font.family: button.fontFamily
                font.pixelSize: button.fontSize
                font.bold: true
                renderType: Text.NativeRendering
            }
        }
    }
}
