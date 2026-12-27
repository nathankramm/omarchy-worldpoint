pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import "../js/SpaceModel.js" as Model

// Side effects only (§5): the tick, the scan, setup, notifications and the last good
// card. Every number and string comes from the engine; a hover starts a process only
// for a tick that is due (D150).
Item {
    id: root

    // Injected by omarchy-shell.
    property var shell: null
    // The code version the widget expects (BarWidget.qml expectedServiceVersion);
    // keepLoaded keeps an old Service running across an update until restart.
    readonly property int serviceVersion: 2

    // The system Python: a mise/pyenv shim on PATH may be older than 3.11.
    readonly property string python: "/usr/bin/python3"
    readonly property string enginePath: root.localPath("../python/disk_space.py")
    readonly property string binPath: root.localPath("../bin/worldpoint-space")
    function localPath(relative) {
        var u = Qt.resolvedUrl(relative).toString();
        return u.startsWith("file://") ? u.slice(7) : u;
    }
    // A login shell, so the Omarchy commands and the user's PATH are found.
    readonly property var loginShell: ["bash", "-lc", 'exec "$@"', "bash"]

    // M253: no run of the engine is without a limit. A first tick that never
    // exited left "Disk space is starting" on the card for good, and a scan
    // that never exited kept "Scan now" from starting another. `timeout`
    // ends the run and all it started. In seconds: a tick or a card takes
    // one; a scan takes its walk and the helper's 11 minutes at most, and
    // is given two hours, because a scan cut short has measured nothing.
    property int runLimit: 120
    property int scanLimit: 2 * 3600
    function limited(seconds, command) {
        return ["timeout", String(seconds)].concat(command);
    }

    // An engine verb with the widget settings, and its run: the card it prints
    // is accepted (with its notifications only from a tick).
    function engineCmd(verb) {
        return root.limited(verb === "scan" ? root.scanLimit : root.runLimit, [root.python, root.enginePath, verb].concat(root.settingArgs()));
    }
    component EngineProc: Process {
        id: proc
        property bool sendNotes: false
        signal accepted
        stdout: StdioCollector {
            id: out
        }
        stderr: StdioCollector {
            id: err
        }
        property bool preview: false
        onExited: {
            root.accept(out.text, err.text, proc.sendNotes, proc.preview);
            proc.accepted();
        }
    }

    // The last good card (schema 8) and the last engine failure ("" when fine).
    property var card: null
    property string engineError: ""

    // The widget settings, handed over by the bar widget (the Service has no
    // settings of its own). Until then the engine uses what the last tick
    // stored, else its defaults (D29).
    property var settings: null
    function configure(next) {
        var changed = JSON.stringify(next) !== JSON.stringify(root.settings);
        root.settings = next;
        if (changed)
            settleTimer.restart();
    }

    // The widget hands over its defaults, then its shell.json values a moment
    // later; tick once, on the settled lines.
    Timer {
        id: settleTimer
        interval: 300
        onTriggered: root.start()
    }

    function settingArgs() {
        var s = root.settings;
        if (!s)
            return [];
        return ["--watch", String(s.watch), "--low", String(s.low), "--critical", String(s.critical), "--horizon", String(s.horizon), "--notifications", s.notifications ? "1" : "0", "--number-on-bar", s.numberOnBar ? "1" : "0", "--totals-only", s.totalsOnly ? "1" : "0"];
    }

    // The tick, every 15 minutes by the wall clock (D150): the first waits for the
    // widget's settings, so a start ticks once with the right lines (with no
    // widget, after 10 s).
    function start() {
        firstTickFallback.stop();
        clockTimer.start();
        root.tick();
    }

    Timer {
        id: firstTickFallback
        interval: 10 * 1000
        running: true
        onTriggered: root.start()
    }

    // A Timer counts awake time only, so a 15-minute one would fire as late after
    // a resume as the sleep was long: every 30 s of awake time the wall clock
    // says whether a tick is due, so one runs within 30 s of a resume.
    readonly property int tickEvery: 15 * 60
    property real lastTickAt: 0
    Timer {
        id: clockTimer
        interval: 30 * 1000
        repeat: true
        onTriggered: {
            root.countAwake(clockTimer.interval / 1000);
            root.upFor += clockTimer.interval / 1000;
            if (root.scanDue)
                root.dueFor += clockTimer.interval / 1000;
            root.scanIfDue();
            root.catchUp();
        }
    }

    // A tick when one is due: from the clock, and when a card opens (D150).
    function catchUp() {
        if (clockTimer.running && Model.tickDue(root.lastTickAt, Date.now() / 1000, root.tickEvery))
            root.tick();
    }

    // Stalled (D67, D150): the engine's deadline counted in awake time, so a
    // wake from sleep is not a stall; a tick overdue while awake is.
    property real awakeLeft: 0
    property real seenStaleAfter: 0
    readonly property real staleAfter: root.card && root.card.glance ? root.card.glance.stale_after : 0
    readonly property bool stalled: Model.stalled(root.staleAfter, root.awakeLeft)
    onStaleAfterChanged: root.countAwake(0)
    function countAwake(seconds) {
        root.awakeLeft = Model.awakeLeft(root.awakeLeft, root.staleAfter, root.seenStaleAfter, Date.now() / 1000, seconds);
        root.seenStaleAfter = root.staleAfter;
    }

    function tick() {
        if (tickProc.running) {
            root.tickQueued = true;
            return;
        }
        root.lastTickAt = Date.now() / 1000;
        tickProc.command = root.engineCmd("tick");
        tickProc.running = true;
    }
    property bool tickQueued: false

    EngineProc {
        id: tickProc
        sendNotes: true
        onAccepted: {
            if (root.tickQueued) {
                root.tickQueued = false;
                Qt.callLater(root.tick);
            }
        }
    }

    // A card replaces the last one only when it parsed and the engine says ok;
    // anything else keeps the last good card and records why.
    function accept(text, err, sendNotes, fromPreview) {
        let doc = null;
        try {
            doc = JSON.parse(text);
        } catch (e) {
            doc = null;
        }
        const bad = !doc || doc.schema !== 8 || doc.state === "error";
        // A preview that gave no card ends itself: its fixtures are the dev
        // repo's and no installed copy has them, and a preview left on would
        // hold the live card back for good.
        if (bad && fromPreview)
            root.previewing = "";
        if (!doc || doc.schema !== 8) {
            root.engineError = (err || "no output").trim().split("\n").pop();
            return;
        }
        if (doc.state === "error") {
            root.engineError = doc.message;
            return;
        }
        root.engineError = "";
        // a preview holds the card until it ends (D130); notes still go out
        if (root.previewing === "" || fromPreview)
            root.card = doc;
        if (sendNotes) {
            root.notify(doc.notify || []);
            root.noteDue(doc);
        }
    }

    // The scan: when the engine says one is due (daily, a current helper not yet
    // run, after a cleanup: D94, D95), or on demand. A due scan that may wait
    // (the daily one, exactness.scan_may_wait) takes the first good moment of
    // the session, by js/SpaceModel.js scanStarts (M62); every other starts at
    // once. The moments: this tick, the 30 s clock, and the user going away.
    readonly property bool scanning: scanProc.running
    // The user is away: the session locked or the screensaver up (the Time
    // half's watcher), handed in by the host Service.
    property bool away: false
    onAwayChanged: root.scanIfDue()
    // What the last tick said of the scan, and for how many awake seconds it
    // has been due in this session: a night asleep is not two hours waited,
    // and a resume is as busy a moment as a login.
    property bool scanDue: false
    property bool scanMayWait: false
    property bool dueAtStart: false
    property bool heardOnce: false
    property real dueFor: 0
    // Awake seconds since the shell started (the 30 s clock counts them).
    property real upFor: 0

    function noteDue(doc) {
        const due = doc.exactness.scan_due === true;
        if (due && !root.scanDue)
            root.dueFor = 0;
        if (!root.heardOnce)
            root.dueAtStart = due;
        else if (!due)
            root.dueAtStart = false;
        root.heardOnce = true;
        root.scanDue = due;
        root.scanMayWait = doc.exactness.scan_may_wait === true;
        root.scanIfDue();
    }

    function scanIfDue() {
        if (Model.scanStarts(root.scanDue, root.scanMayWait, root.upFor, root.away, root.dueAtStart, root.dueFor))
            root.scan();
    }

    function scan() {
        if (scanProc.running)
            return;
        // a scan answers the due one, however it was asked for
        root.scanDue = false;
        scanProc.cards = 0;
        scanProc.command = root.engineCmd("scan");
        scanProc.running = true;
    }

    // A scan that runs the helper prints the card as it starts (measuring, D149),
    // then the final card: each line is accepted as it comes.
    Process {
        id: scanProc
        property int cards: 0
        stdout: SplitParser {
            onRead: line => {
                scanProc.cards += 1;
                root.accept(line, "", false, false);
            }
        }
        stderr: StdioCollector {
            id: scanErr
        }
        onExited: code => {
            if (scanProc.cards === 0)
                root.accept("", scanErr.text, false, false);
            // a scan that died mid-run leaves its card measuring: the engine
            // says what is true now (D149)
            if (code !== 0)
                root.refresh();
            // the first measured scan after setup has landed (D80)
            if (root.setupState === "running")
                root.setupState = "idle";
        }
    }

    // The card from the state as it is, no new sample.
    function refresh() {
        if (cardProc.running)
            return;
        cardProc.command = root.engineCmd("card");
        cardProc.running = true;
    }

    EngineProc {
        id: cardProc
    }

    // Setup (D80) through bin's setup (the polkit dialog), then a scan.
    // idle · running · cancelled · needs-admin · terminal · failed
    property string setupState: "idle"
    readonly property var setupExits: ({
            "10": "cancelled",
            "11": "needs-admin",
            "12": "terminal"
        })

    function setup() {
        if (setupProc.running || root.setupState === "running")
            return;
        root.setupState = "running";
        setupProc.command = root.loginShell.concat([root.binPath, "setup"]);
        setupProc.running = true;
    }

    // Not now: the panel opens fresh on the next click.
    function resetSetup() {
        if (root.setupState !== "running")
            root.setupState = "idle";
    }

    Process {
        id: setupProc
        onExited: code => {
            if (code !== 0) {
                root.setupState = root.setupExits[String(code)] || "failed";
                return;
            }
            // "Setting up…" stays until the measured scan lands
            if (scanProc.running)
                root.setupState = "idle";
            else
                root.scan();
        }
    }

    // Seen (D58): Cleanup opened, or Ask agent; the engine records the baseline.
    function seen() {
        if (seenProc.running)
            return;
        seenProc.command = root.engineCmd("seen");
        seenProc.running = true;
    }

    EngineProc {
        id: seenProc
    }

    // A visit to the full view (D115): the engine's "since you last looked".
    function viewed() {
        if (viewedProc.running)
            return;
        viewedProc.command = root.engineCmd("viewed");
        viewedProc.running = true;
    }

    EngineProc {
        id: viewedProc
    }

    // The preview mode (D130): a saved fixture state painted in the real card,
    // read from the plugin's tests/fixtures/preview/<name>; nothing is
    // measured or written. "" ends it and ticks for the live card.
    property string previewing: ""
    readonly property string previewRoot: root.localPath("../tests/fixtures/preview")
    function preview(name) {
        // a fixture's folder name, never a path
        if (!/^[a-z0-9-]*$/.test(name))
            return;
        root.previewing = name;
        if (name === "") {
            root.tick();
            return;
        }
        previewProc.command = root.limited(root.runLimit, [root.python, root.enginePath, "preview", root.previewRoot + "/" + name]);
        previewProc.running = true;
    }

    EngineProc {
        id: previewProc
        preview: true
    }

    // The engine's notify list: each argv is the whole omarchy-notification-send
    // command.
    function notify(notes) {
        for (let i = 0; i < notes.length; i++)
            root.runArgv(notes[i].argv);
    }

    // An engine-given command (Used's "Explore in dua ›"), or bin's verb.
    function runArgv(argv) {
        Quickshell.execDetached(root.loginShell.concat(argv));
    }

    // bin/worldpoint-space: ask | copy | save | menu
    function runBin(verb) {
        root.runArgv([root.binPath, verb]);
    }

    function status() {
        return {
            "service_version": root.serviceVersion,
            "engine_error": root.engineError,
            "card_state": root.card ? root.card.state : "none",
            "card_as_of": root.card ? root.card.as_of : 0,
            "settings": root.settings,
            "tick_running": tickProc.running,
            "last_tick_at": root.lastTickAt,
            "awake_left": root.awakeLeft,
            "stalled": root.stalled,
            "scanning": scanProc.running,
            "setup_state": root.setupState,
            "scan_at": root.card ? root.card.scan_at : 0,
            "scan_due": root.scanDue,
            "scan_may_wait": root.scanMayWait,
            "up_for": root.upFor,
            "away": root.away,
            "previewing": root.previewing
        };
    }
}
