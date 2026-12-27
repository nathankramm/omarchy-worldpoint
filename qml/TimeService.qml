import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Services.Mpris
import "../js/Model.js" as Model
import "../js/State.js" as State

// Functions and handlers cross-reference sibling ids; muted for the linter.
// qmllint disable unqualified

// Screen-time tracker: accrues focused time per app into per-day records.
// Persisted as history.json { schema, days: { "<YYYY-MM-DD>": { total, apps,
// hours } }, months, years, ext }; the 5 s heartbeat commits bound crash loss.
// Transitions live in State.js; this file owns timers, disk I/O, processes
// and bindings.
Item {
    id: root

    // Injected by omarchy-shell.
    property var shell: null
    // #1: this file's code version. The manifest is keepLoaded, so an update
    // reloads the bar widget but keeps this running Service (and its Model.js
    // and State.js) until the shell restarts; the new widget compares this with
    // the version it expects (BarWidget.qml expectedServiceVersion) and asks for
    // a restart when they differ. Screen Time 0.9.0's Service had no such property.
    // Bump both together whenever Service.qml, Model.js or State.js change.
    readonly property int serviceVersion: 6
    // Passed explicitly; QML JS modules don't share imports.
    readonly property var stateModel: Model

    readonly property string home: Quickshell.env("HOME")
    // The system Python (Arch's `python`, which Omarchy's base pulls in), never
    // a `python3` on PATH: a mise/pyenv/conda shim there may be older than the
    // 3.11 the engine needs (tomllib, datetime.UTC).
    readonly property string python: "/usr/bin/python3"
    readonly property string dataDir: home + "/.config/omarchy/worldpoint"
    // A file of this plugin as a path: Qt.resolvedUrl gives a file:// URL.
    function localPath(relative) {
        var u = Qt.resolvedUrl(relative).toString();
        return u.startsWith("file://") ? u.slice(7) : u;
    }
    readonly property string historyPath: dataDir + "/history.json"
    // TD20: days past keepDays, apps and all, live in archive/<year>.json
    readonly property string archiveDir: dataDir + "/archive"
    readonly property string archiverPath: root.localPath("../python/archive_days.py")
    // One archive run at a time; a failed run waits for the next day (or start).
    property bool archiveInFlight: false
    property string archiveFailedOn: ""
    readonly property string resolverPath: root.localPath("../python/resolve_app.py")

    // Terminals report the window class; resolve the pty foreground instead.
    // Wayland terminals report either a short binary name or a reverse-DNS
    // app id, depending on the desktop file they ship. Ghostty, Kitty and
    // WezTerm all use reverse-DNS under Hyprland, so matching short names
    // alone leaves them tracked as ordinary apps and skips the resolver that
    // attributes their time to the command being run.
    readonly property var terminalAppIds: ["foot", "alacritty", "kitty", "ghostty", "wezterm", "konsole", "gnome-terminal", "tilix", "xfce4-terminal", "termite", "st", "org.omarchy.terminal", "com.mitchellh.ghostty", "net.kovidgoyal.kitty", "org.wezfurlong.wezterm", "org.gnome.terminal", "org.gnome.console", "org.kde.konsole", "com.raggesilver.blackbox", "dev.warp.warp", "io.elementary.terminal"]

    // history.json's window in days, fixed: agx 1.6.2's default, so switching
    // from agx never moves a day it kept. Days that age past it move, apps and
    // all, to archive/<year>.json (TD20).
    readonly property int keepDays: 365

    // A tick later than this means the loop froze: suspend or clock jump.
    readonly property int suspendGapMs: 30 * 1000
    property double lastTick: 0

    // Live state: always REPLACED, never mutated, so bindings fire.
    property string todayKey: Model.dayKey(new Date())
    property var today: Model.newDay()
    // Disk mirror; root.today is the source of truth.
    property var days: ({})

    property string activeApp: ""
    property double activeStart: 0
    // Raw compositor appId; activeApp is the resolved name.
    property string rawApp: ""
    property string resolveForApp: ""
    property bool resolveInFlight: false
    // Generation tokens stop stale terminal resolves misattributing.
    property int resolveGeneration: 0
    property int resolveSpawnGen: 0
    property bool ready: false
    // Mirrors omarchy's first-party session services (omarchy.lock,
    // omarchy.idle) so tracking pauses during lock/screensaver without
    // touching the compositor or spawning helpers on the hot path.
    // startedAt timestamps only report pause durations in debug logs.
    property bool sessionLocked: false
    property bool screensaverActive: false
    property double lockStartedAt: 0
    property double screensaverStartedAt: 0
    // Debug timing logs for lock/screensaver intervals; off by default.
    property bool debugLogging: false
    property var lockService: null
    property var idleService: null
    // Shell injects the plugin API asynchronously; re-run lookups on change.
    onShellChanged: root.refreshShellServices()

    // ---- State transition helpers ------------------------------------------
    // Spread a State.js patch onto live props so bindings fire.
    function applyState(patch) {
        if (!patch)
            return;
        if (patch.today !== undefined)
            root.today = patch.today;
        if (patch.days !== undefined)
            root.days = patch.days;
        if (patch.todayKey !== undefined)
            root.todayKey = patch.todayKey;
        if (patch.activeApp !== undefined)
            root.activeApp = patch.activeApp;
        if (patch.activeStart !== undefined)
            root.activeStart = patch.activeStart;
        if (patch.lastTick !== undefined)
            root.lastTick = patch.lastTick;
        if (patch.resolveInFlight !== undefined)
            root.resolveInFlight = patch.resolveInFlight;
    }

    // ---- Tracking ----------------------------------------------------------

    function isTerminal(appId) {
        return appId && root.terminalAppIds.indexOf(appId.toLowerCase()) !== -1;
    }

    // Ignored apps are never counted (the list comes from names.json, below).
    // Normalized on write so readers compare lowercase keys only.
    // Names are display-only: stored keys are never renamed.
    property var ignoredApps: []
    function setIgnoredApps(ignored) {
        root.ignoredApps = Model.parseIgnoredApps(ignored);
        // An app ignored mid-focus stops accruing now, not at the next
        // focus switch.
        if (root.ready && root.activeApp && Model.isIgnoredApp(root.activeApp, root.ignoredApps)) {
            let now = Date.now();
            applyState(State.closeActiveBucket(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
            root.activeApp = "";
            root.activeStart = 0;
            root.persist();
        }
    }

    // names.json is the only source of the ignore list; renames and hides
    // there are display-only and belong to the engine. Watched live, because
    // editors and agents rewrite it at any time.
    readonly property string namesPath: dataDir + "/names.json"
    property var namesState: ({
            "ignore": [],
            "warned": false
        })
    // A names.json made after the start is seen by the watch (measured on
    // Quickshell 0.3.2: a file that appears in a folder that was there at
    // the view's last look). On a first start the folder is not there yet:
    // the view looks once more when it has been made (ensureDirProc). 0.3.1
    // watched only a file it had loaded once, so while the file is missing
    // it is still looked for, once a minute (M272; it was every 5 s).
    property bool namesMissing: false
    function onNamesEvent(kind, text) {
        var wasMissing = root.namesMissing;
        root.namesMissing = kind === "missing";
        if (kind === "missing" && wasMissing)
            return;
        var next = Model.applyNamesFile(root.namesState, kind, text);
        root.namesState = {
            "ignore": next.ignore,
            "warned": next.warned
        };
        if (next.warn)
            console.warn("worldpoint: " + next.warn);
        root.setIgnoredApps(next.ignore);
    }

    FileView {
        id: namesFile
        path: root.namesPath
        watchChanges: true
        printErrors: false
        onLoaded: root.onNamesEvent("loaded", text())
        onLoadFailed: function (error) {
            root.onNamesEvent(error === FileViewError.FileNotFound ? "missing" : "failed", "");
        }
        onFileChanged: reload()
    }

    Timer {
        id: namesRetryTimer
        interval: 60000
        repeat: true
        running: root.namesMissing
        onTriggered: namesFile.reload()
    }

    // ---- The engine (TD14) ---------------------------------------------------
    // python/screen_time.py computes everything the card shows. It runs here,
    // once for the whole shell (every bar's card paints `card`, so two docked
    // bars never mean two runs), at startup and every 60 s. Nothing spawns on
    // hover. A run that prints no readable card keeps the last good one.
    readonly property string enginePath: root.localPath("../python/screen_time.py")
    property var card: null
    property bool engineOk: false
    property string engineError: ""
    property double lastRunMs: 0
    property int engineRuns: 0
    // M253: runs in a row that printed no card. The card on show is then
    // the last good one, as many minutes old as there were runs.
    property int engineFailures: 0
    function applyEngineOutput(raw) {
        var result = Model.acceptCard(root.card, raw);
        root.card = result.card;
        root.engineOk = result.ok;
        root.engineError = result.error;
        root.engineFailures = result.ok ? 0 : root.engineFailures + 1;
        root.engineRuns++;
        root.lastRunMs = Date.now();
    }

    // M253: what the card must say of the tracker itself ("" while all is
    // well): it has stopped updating, or the history is not being saved.
    // The rule and the line are Model.js's; BarWidget paints the line
    // where the Time card's notices stand.
    readonly property string trouble: Model.timeTrouble(root.card !== null, root.engineFailures, root.ledgerState !== null, root.ledgerFailures, root.savesFailed)
    readonly property string troubleNotice: Model.troubleLine(root.trouble)

    // What the status IPC reports (5.4): states, ages and counts, no times
    // per app. names.ignore_list is this service's names.json reader (the
    // ignore list); names.engine is how the engine read it (renames, hides).
    function status() {
        return {
            "ready": root.ready,
            "engine_ok": root.engineOk,
            "engine_error": root.engineError,
            "engine_runs": root.engineRuns,
            "last_run_age_s": root.lastRunMs > 0 ? Math.round((Date.now() - root.lastRunMs) / 1000) : null,
            "card_state": root.card ? root.card.state : null,
            "card_schema": root.card ? root.card.schema : null,
            "service_version": root.serviceVersion,
            "history_read_only": root.historyReadOnly,
            "history_notice": root.historyNotice,
            "fresh_start": root.freshMove === null ? null : (root.freshMove.ok === true ? "ok" : "failed"),
            "fresh_notice": root.freshNotice,
            "stored_keys": Model.storedKeyCount(root.days),
            "ignored_apps": root.ignoredApps.length,
            "names": {
                "ignore_list": root.namesMissing ? "missing" : (root.namesState.warned ? "invalid" : "ok"),
                "engine": root.card && root.card.names ? root.card.names.state : null
            }
        };
    }

    // `timeout` bounds a hung run; the next tick starts a fresh one. Today's
    // records as the ledger holds them this minute go in on stdin (M154):
    // history.json gets them only when the tick asks for a save (a run
    // closed or checkpointed, an app's time changed), so an idle minute
    // writes nothing (M202).
    Process {
        id: engineProc
        property string live: ""
        command: ["timeout", "20", root.python, root.enginePath, "card", "--live", "-"]
        stdinEnabled: true
        onStarted: {
            write(live + "\n");
            live = "";
        }
        stdout: StdioCollector {
            id: engineOut
            waitForEnd: true
        }
        onExited: root.applyEngineOutput(engineOut.text)
    }

    // While the ledger answers, each answer runs the engine (onLedgerOutput):
    // the timer stands down so the card's engine starts once a minute, not
    // twice, and takes over again when the ledger cannot answer.
    Timer {
        id: engineTimer
        interval: 60000
        repeat: true
        running: root.ledgerState === null || root.ledgerFailures > 0
        triggeredOnStart: true
        onTriggered: root.runEngine()
    }

    function runEngine() {
        if (engineProc.running)
            return;
        engineProc.live = JSON.stringify({
            "days": root.ledgerRecords
        });
        engineProc.running = true;
    }

    // ---- The ledger (M154) -------------------------------------------------
    // Once a minute, just after it turns, python/minute_ledger.py takes what
    // this file observed since the last tick (each app's time in front, the
    // input-only idle monitor's changes, the players playing, the lock) and
    // decides: it labels the minutes, writes the ledger's runs when they
    // close, and hands back the days' records, which history.json takes.
    readonly property string ledgerPath: root.localPath("../python/minute_ledger.py")
    property var ledgerState: null
    property var ledgerRecords: ({})
    // M202: the records as history.json takes them, the live ones as of the
    // last answer that asked for a save. ledgerRecords are the card's alone:
    // merged into the days they would rewrite the file every awake minute.
    property var savedRecords: ({})
    property string ledgerNotice: ""
    property var frontSeen: null
    property var idleEdges: []
    property var playingSince: ({})
    property var playedSeen: ({})
    // M162: the apps with a window open since the last tick
    property var openSeen: []
    property var steamSeen: []
    property int ledgerFailures: 0

    // Input only: with respectInhibitors false the compositor's input-idle
    // notification ignores stay-awake and every inhibitor (M154), so a
    // caffeinated night is not use. A compositor without it falls back to
    // respecting inhibitors; the engine checks which (observe.input_only).
    IdleMonitor {
        id: inputMonitor
        enabled: root.ready
        timeout: 300
        respectInhibitors: false
        onIsIdleChanged: {
            root.idleEdges = root.idleEdges.concat([[Date.now(), inputMonitor.isIdle]]);
            // M271: the program in a terminal may have changed while nobody
            // was there. Ask as the input returns, not at the timer's next
            // turn: the first minute back goes to the one that runs now.
            if (!inputMonitor.isIdle && root.terminalInFront() && !root.resolveInFlight)
                root.beginResolve();
        }
    }

    function playersNow() {
        var out = [];
        var list = Mpris.players ? Mpris.players.values : [];
        for (let i = 0; i < list.length; i++) {
            let p = list[i];
            out.push({
                "key": p.desktopEntry || p.identity || "",
                "playing": p.isPlaying === true
            });
        }
        return out;
    }

    function windowIds() {
        var out = [];
        var list = Model.modelValues(ToplevelManager.toplevels);
        for (let i = 0; i < list.length; i++) {
            if (list[i] && list[i].appId)
                out.push(list[i].appId);
        }
        return out;
    }

    function ledgerInput(stopped) {
        var now = Date.now();
        var front = Model.frontNow(root.today, root.activeApp, root.activeStart, now);
        var inp = {
            "state": root.ledgerState,
            "at": now,
            "stopped": stopped === true,
            "input_only": true,
            "idle_now": inputMonitor.isIdle,
            "idle_edges": root.idleEdges,
            "front": root.frontSeen === null ? {} : Model.frontDeltas(root.frontSeen, front),
            "playing": root.playedSeen,
            "locked": root.sessionLocked || root.screensaverActive,
            "open": Model.openKeys(root.windowIds(), root.ignoredApps, root.openSeen),
            "steam": Model.steamWindows(root.windowIds(), root.ignoredApps, root.steamSeen),
            "ignored": root.ignoredApps
        };
        root.frontSeen = front;
        root.openSeen = [];
        root.steamSeen = [];
        root.idleEdges = [];
        root.playedSeen = Object.assign({}, root.playingSince);
        return JSON.stringify(inp);
    }

    function onLedgerOutput(text) {
        var out = null;
        try {
            out = JSON.parse(text);
        } catch (e) {
            out = null;
        }
        if (!out || typeof out !== "object" || !out.state) {
            root.ledgerFailures++;
            if (root.ledgerFailures === 1)
                console.warn("worldpoint: the ledger's tick gave no answer; it tries again next minute");
            return;
        }
        root.ledgerFailures = 0;
        root.ledgerState = out.state;
        root.ledgerOwner = out.owner === true;
        root.ledgerNotice = out.notice || "";
        // M180: a record for a day older than those kept goes into the days
        // before the trim. Only once the history is loaded: the tick hands
        // such a day back until history.json holds it.
        let days = root.ready ? Model.takeOlder(root.days, out.records, root.todayKey) : root.days;
        let older = days !== root.days;
        root.days = days;
        root.ledgerRecords = Model.keepRecords(root.ledgerRecords, out.records, root.todayKey);
        let asked = out.persist || older;
        root.savedRecords = Model.recordsToSave(root.savedRecords, root.ledgerRecords, asked);
        // M272: every answer compares, once a minute, and no heartbeat
        // does (persistOwnDay). The file is still written only when what
        // it is handed differs: the saved records, never the live (M202).
        root.persist();
        root.runEngine();
    }

    Process {
        id: ledgerProc
        property string request: ""
        command: ["timeout", "40", root.python, root.ledgerPath, "tick"]
        stdinEnabled: true
        onStarted: {
            write(request + "\n");
            request = "";
        }
        stdout: StdioCollector {
            id: ledgerOut
            waitForEnd: true
        }
        onExited: {
            root.ledgerSent = "";
            root.onLedgerOutput(ledgerOut.text);
        }
    }

    Timer {
        id: ledgerTimer
        interval: Model.msToNextMinute(Date.now())
        running: root.ready && !root.historyReadOnly && !root.lettingGo
        onTriggered: {
            if (!ledgerProc.running) {
                root.ledgerSent = root.ledgerInput(false);
                ledgerProc.request = root.ledgerSent;
                ledgerProc.running = true;
            }
            ledgerTimer.interval = Model.msToNextMinute(Date.now());
            ledgerTimer.restart();
        }
    }

    // M174: a shell that is asked to stop (an update, `omarchy restart
    // shell`) leaves the tick input it would have sent next, and the next
    // shell's first tick carries on from it: no minute reads Not recorded.
    // Only the shell that writes the ledger leaves one, and none while a
    // letting-go holds the files. One blocking write, because nothing
    // started here would outlive the shell. Measured on Quickshell 0.3.2:
    // an exit asked for over IPC runs this; a signal does not, and that
    // stop stays a crash's.
    property bool ledgerOwner: false
    property string ledgerSent: ""
    FileView {
        id: handoverFile
        path: root.dataDir + "/ledger/handover.json"
        preload: false
        printErrors: false
        atomicWrites: true
        blockWrites: true
    }

    // M246: Pause is the engine's file. It is read here, and only as the
    // shell stops: no tick can be asked any more, and a Pause switched on
    // since the last one is in nobody's answer.
    FileView {
        id: pauseFile
        path: root.dataDir + "/pause.json"
        preload: false
        printErrors: false
        blockLoading: true
    }

    function handOver() {
        if (root.ledgerState === null || !root.ledgerOwner || root.lettingGo || root.historyReadOnly)
            return;
        // a tick still out never answered: its own input is what is left
        var left = ledgerProc.running && root.ledgerSent !== "" ? root.ledgerSent : root.ledgerInput(true);
        pauseFile.reload();
        handoverFile.setText(Model.handOver(left, pauseFile.text()));
    }

    Component.onDestruction: root.handOver()

    // Screensaver/portal windows open no bucket.
    function shouldTrack(appId) {
        if (!appId)
            return false;
        var id = String(appId).toLowerCase();
        if (id === "org.omarchy.screensaver")
            return false;
        if (id.indexOf("xdg-desktop-portal") === 0)
            return false;
        if (Model.isIgnoredApp(appId, root.ignoredApps))
            return false;
        return true;
    }

    function switchActive() {
        // Pre-ready focus events open unguarded buckets (and defeat the
        // lastTick baseline); the load handlers call back once ready.
        if (!root.ready)
            return;
        var now = Date.now();
        applyState(State.closeActiveBucket(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
        root.persist();
        var tl = ToplevelManager.activeToplevel;
        var app = tl && tl.appId ? tl.appId : "";
        root.rawApp = app;
        root.resolveInFlight = false;
        // The old bucket is closed; a new one opens only for a tracked app.
        root.activeApp = "";
        root.activeStart = 0;
        // Paused (locked or screensaver up): keep the bucket closed.
        // Toplevel events still fire under lock; reopening here would
        // accrue straight through the pause.
        if (root.sessionLocked || root.screensaverActive)
            return;
        if (app && !root.shouldTrack(app))
            return;
        // a terminal, or a Steam game (steam_app_<id>: the name from its local
        // manifest): its bucket opens when the resolver answers
        if (app && (root.isTerminal(app) || app.toLowerCase().indexOf("steam_app_") === 0)) {
            root.beginResolve();
            return;
        }
        root.activeApp = Model.canonicalApp(app);
        root.activeStart = app ? now : 0;
    }

    // Re-resolve the focused terminal; a new request invalidates the running one.
    function beginResolve() {
        root.resolveForApp = root.rawApp;
        root.resolveInFlight = true;
        root.resolveGeneration++;
        if (!resolverProc.running) {
            root.resolveSpawnGen = root.resolveGeneration;
            resolverProc.running = true;
        }
    }

    // Refreshes terminals whose foreground changed mid-focus.
    function applyResolvedApp(name) {
        // Paused: drop the result so an in-flight resolver landing mid-lock
        // cannot reopen a bucket. Unlock re-resolves via switchActive().
        if (root.sessionLocked || root.screensaverActive) {
            root.resolveInFlight = false;
            root.resolveForApp = "";
            return;
        }
        var patch = State.applyResolvedApp(root, name, root.resolveForApp, root.todayKey, root.suspendGapMs, root.lastTick);
        // Always clear, even on no-op, so refresh isn't watchdog-gated.
        root.resolveInFlight = false;
        applyState(patch);
        if (patch)
            root.persist();
    }

    // Fold the in-flight bucket in; a crash loses at most one interval.
    function commitElapsed(now) {
        if (!root.ready || !root.activeApp || !root.activeStart)
            return;
        applyState(State.commitElapsed(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
    }

    function rolloverIfNeeded() {
        var key = Model.dayKey(new Date());
        var now = Date.now();
        // One transition owns midnight (close+carry+reopen); no ordering slip.
        var patch = State.advanceRollover(root, now, key, root.suspendGapMs, root.lastTick);
        if (!patch)
            return;
        applyState(patch);
        root.persist();
    }

    // ---- Persistence -------------------------------------------------------

    // Fold today into a fresh mirror object so the adapter notifier fires.
    // Writes wait while the corrupt-file backup runs.
    property bool backupPending: false
    // Worldpoint M8: the days as last handed to the adapter, serialized. A tick
    // that changed nothing (no focused app, the screensaver, a lock) hands
    // over nothing, so FileView writes nothing: Screen Time rewrote
    // history.json every 4.81 s, changed or not.
    property string persistedDays: ""
    function persist() {
        if (!root.ready || root.backupPending || root.historyReadOnly || root.lettingGo)
            return;
        // M154: history = ledger. The ledger's records stand in for the
        // tracker's days; the tracker's own today only until the ledger runs.
        // M202: the records the tick asked to save, never the live ones.
        var merged = Model.withLedger(root.days, root.today, root.todayKey, root.savedRecords, root.ledgerState !== null);
        // TD20: days past keepDays go to archive/<year>.json with their apps, and
        // leave history.json only once the archive confirms them (onArchived).
        // A save starts the archiver only when days have rolled out.
        var roll = Model.rolloutDays(merged, root.todayKey, root.keepDays);
        if (Model.shouldArchive(roll.out, root.archiveInFlight, root.archiveFailedOn, root.todayKey))
            root.startArchive(roll.out);
        root.days = merged;
        var text = JSON.stringify(merged);
        if (text === root.persistedDays && historyAdapter.schema === Model.HISTORY_SCHEMA)
            return;
        root.persistedDays = text;
        if (historyAdapter.schema !== Model.HISTORY_SCHEMA)
            historyAdapter.schema = Model.HISTORY_SCHEMA;
        historyAdapter.days = merged;
    }

    // M272: the clock's save. The tracker's own day is what reaches the
    // file only until the ledger answers; from then on persist() hands over
    // the ledger's saved records, which change at a tick's answer and
    // nowhere else, and that answer saves. So the heartbeat has nothing
    // left to compare: it turned every kept day to text twelve times a
    // minute, on the shell's own thread, to find it unchanged.
    function persistOwnDay() {
        if (root.ledgerState === null)
            root.persist();
    }

    function startArchive(out) {
        root.archiveInFlight = true;
        archiveProc.request = JSON.stringify({
            "dir": root.archiveDir,
            "days": out
        });
        archiveProc.expected = Object.keys(out).length;
        archiveProc.running = true;
    }

    // The archive confirmed `text`'s keys: drop exactly those from history.json.
    // Anything short of every rolled-out day marks today failed: no retry storm.
    function onArchived(text, expected) {
        root.archiveInFlight = false;
        var keys = Model.parseArchived(text);
        if (keys.length < expected) {
            root.archiveFailedOn = root.todayKey;
            console.warn("worldpoint: archive confirmed " + keys.length + " of " + expected + " days; they stay in history.json until the next try");
        }
        if (keys.length === 0)
            return;
        root.days = Model.confirmArchived(root.days, keys);
        root.persistedDays = JSON.stringify(root.days);
        historyAdapter.days = root.days;
    }

    // Failure streak; any scheduled save resets it.
    property int saveFailCount: 0
    // M253: saves in a row that failed, whatever was scheduled between
    // them (saveFailCount starts again at every change, so it never says
    // for how long nothing was saved). Only a save that worked ends it.
    property int savesFailed: 0

    // #3: set when history.json can't be written without losing data (a newer
    // schema, or top-level keys this version can't keep). The file is never
    // touched; the card shows `historyNotice`.
    property bool historyReadOnly: false
    property string historyNotice: ""

    function scheduleSave() {
        if (!root.ready || root.backupPending || root.historyReadOnly || root.lettingGo)
            return;
        // Start, never restart: continuous focus flapping must not defer
        // the write indefinitely past the crash window.
        if (!saveTimer.running)
            saveTimer.start();
    }

    function onHistoryLoaded() {
        // M203: Quickshell says `loaded` for text its JsonAdapter then only
        // warns at (no JSON, a file cut short, a byte that is no UTF-8, no
        // object). The adapter holds nothing of it and the first save would
        // replace the file: that is a failed load, and the file is set aside.
        if (Model.historyNotTaken(historyFile.text(), [historyAdapter.days, historyAdapter.months, historyAdapter.years, historyAdapter.ext])) {
            root.onHistoryLoadFailed(true);
            return;
        }
        // #3: never write a file this version can't keep whole.
        var block = Model.historyWriteBlock(Model.parseHistoryText(historyFile.text()));
        if (block !== "" && !root.historyReadOnly) {
            root.historyReadOnly = true;
            root.historyNotice = block + ": Worldpoint isn't writing to it. Update Worldpoint.";
            console.warn("worldpoint: " + block + "; not writing history.json");
        }
        // #3: older schemas step up through the (so far empty) migration chain.
        if (!root.historyReadOnly && historyAdapter.schema < Model.HISTORY_SCHEMA) {
            let migrated = Model.migrateHistory({
                "days": historyAdapter.days,
                "months": historyAdapter.months,
                "years": historyAdapter.years,
                "ext": historyAdapter.ext
            }, historyAdapter.schema);
            if (migrated.days !== historyAdapter.days)
                historyAdapter.days = migrated.days;
            if (migrated.months !== historyAdapter.months)
                historyAdapter.months = migrated.months;
            if (migrated.years !== historyAdapter.years)
                historyAdapter.years = migrated.years;
        }
        // Non-object sections are discarded with a single warning.
        var clean = Model.sanitizeHistory(historyAdapter.days, historyAdapter.months, historyAdapter.years);
        if (clean.days !== historyAdapter.days || clean.months !== historyAdapter.months || clean.years !== historyAdapter.years)
            console.warn("worldpoint: history.json has malformed sections; ignoring them");
        var d = clean.days;
        // M155: the days fresh_start.py set aside before this load go, and
        // the ledger's first day is its own record; once, at the first load.
        var fresh = Model.freshStart(d, historyAdapter.months, historyAdapter.years, root.ready ? null : root.freshMove);
        if (fresh.changed) {
            d = fresh.days;
            if (fresh.months !== historyAdapter.months)
                historyAdapter.months = fresh.months;
            if (fresh.years !== historyAdapter.years)
                historyAdapter.years = fresh.years;
        }
        // TD20: nothing is pruned at load; the first save hands days past the
        // window to the archiver. `months` and `years` (legacy lumps and the
        // totals-only archive) stay in the adapter, written back as read.
        root.days = d;
        if (!root.ready) {
            root.todayKey = Model.dayKey(new Date());
            let prev = d[root.todayKey];
            // TD42: Model.copyDay keeps the day's hours (a restart mid-hour loses none)
            root.today = prev && typeof prev === "object" ? Model.copyDay(prev) : Model.newDay();
            // M8: what the file already holds counts as handed over; only
            // when it holds today, so a day it lacks is still written, and
            // not after the fresh start let days go (M155): those are saved.
            if (prev && typeof prev === "object" && !fresh.changed) {
                let held = Object.assign({}, d);
                held[root.todayKey] = root.today;
                root.persistedDays = JSON.stringify(held);
            }
            root.ready = true;
            root.lastTick = Date.now();
            root.switchActive();
            if (fresh.changed)
                root.persist();
        } else {
            // Retry keeps the live bucket; refresh the mirror only.
            let nd = Object.assign({}, root.days);
            nd[root.todayKey] = root.today;
            root.days = nd;
        }
    }

    // `notTaken` (M203): the file loaded and the adapter took nothing of it.
    function onHistoryLoadFailed(notTaken) {
        // Corrupt files are preserved aside; tracking starts empty immediately.
        console.warn("worldpoint: history load failed, starting empty");
        if (!root.backupAttempted) {
            root.backupAttempted = true;
            root.backupPending = true;
            backupProc.notTaken = notTaken === true;
            backupProc.running = true;
        }
        if (!root.ready) {
            root.days = {};
            root.todayKey = Model.dayKey(new Date());
            root.ready = true;
            root.lastTick = Date.now();
            root.switchActive();
        }
    }

    // ---- Letting go (M173) ---------------------------------------------------
    // Delete my history and Restore change the tracker's own files, so the
    // tracker runs them itself: it stops writing, waits until no writer of
    // its own is running, runs the one command with WORLDPOINT_TRACKER_QUIET=1
    // (python/forget.py and backup.py refuse without it), then starts again
    // from what is on disk, as at the shell's start. The days it held go:
    // they are never written back over what the command left.
    property bool lettingGo: false
    property var letGoCommand: []
    // M216: a history write on its way, from the write until the file says
    // saved or failed. Quickshell writes on a thread of its own: a timer
    // that has fired says nothing of where its write is, and one that lands
    // after the command would put the old history back.
    property bool saveInFlight: false
    // M216: the command's limit, in seconds. One that hangs would leave the
    // tracker stopped, with no tick and no save, until the shell restarts.
    readonly property int letGoLimit: 300
    // M287: the wait's own limit, in seconds. A writer that never says it
    // has ended (a history write the file never answers for, a file system
    // that hangs) would leave the tracker stopped the same way. The longest
    // wait that ends by itself is a minute: a writer's own limit, a failed
    // save's last retry. Counted in the wait's own rounds, never by the
    // wall clock, which may be set while it waits.
    readonly property int letGoWaitLimit: 120
    property int letGoRounds: 0
    readonly property bool quiet: root.lettingGo && !ledgerProc.running && !archiveProc.running && !saveTimer.running && !saveRetryTimer.running && !backupProc.running && !freshProc.running && !ensureDirProc.running && !root.saveInFlight
    signal letGoDone(string text)

    function runLetGo(command) {
        if (root.lettingGo)
            return false;
        root.lettingGo = true;
        root.letGoCommand = command;
        root.letGoRounds = 0;
        letGoWait.start();
        return true;
    }

    // The wait passed its limit and nothing was run: nothing on disk has
    // changed, so the tracker goes on with what it holds. Never startAgain,
    // which drops that for what a command left.
    function letGoGivenUp() {
        letGoWait.stop();
        root.lettingGo = false;
        root.persist();
        root.letGoDone("");
    }

    function startAgain(text) {
        root.ready = false;
        root.todayKey = Model.dayKey(new Date());
        root.today = Model.newDay();
        root.days = {};
        root.activeApp = "";
        root.activeStart = 0;
        root.rawApp = "";
        root.resolveInFlight = false;
        root.ledgerState = null;
        root.ledgerOwner = false;
        root.ledgerRecords = {};
        root.savedRecords = {};
        root.frontSeen = null;
        root.idleEdges = [];
        root.openSeen = [];
        root.steamSeen = [];
        root.persistedDays = "";
        root.freshMove = null;
        root.backupAttempted = false;
        // M216: read-only was said of the file that was there. The load
        // that follows says it again of the one that is there now, or the
        // tracker would record nothing until the shell restarts.
        root.historyReadOnly = false;
        root.historyNotice = "";
        root.saveFailCount = 0;
        root.savesFailed = 0;
        // the file is let go before the adapter is emptied: nothing is
        // written while the path is empty, and a reload sets every field
        root.historyGate = false;
        historyAdapter.schema = 0;
        historyAdapter.days = {};
        historyAdapter.months = {};
        historyAdapter.years = {};
        historyAdapter.ext = {};
        root.lettingGo = false;
        ensureDirProc.running = true;
        root.letGoDone(text);
    }

    Timer {
        id: letGoWait
        interval: 250
        repeat: true
        onTriggered: {
            if (!root.quiet) {
                root.letGoRounds++;
                if (root.letGoRounds * letGoWait.interval >= root.letGoWaitLimit * 1000)
                    root.letGoGivenUp();
                return;
            }
            letGoWait.stop();
            // the one run that may change the tracker's files: told so
            // here, and stopped at its limit (M216)
            letGoProc.command = ["timeout", "-k", "10", String(root.letGoLimit), "env", "WORLDPOINT_TRACKER_QUIET=1"].concat(root.letGoCommand);
            letGoProc.running = true;
        }
    }

    Process {
        id: letGoProc
        stdout: StdioCollector {
            id: letGoOut
            waitForEnd: true
        }
        onExited: root.startAgain(letGoOut.text)
    }

    // M155: history.json is read only once fresh_start.py has answered, so
    // the tracker holds nothing of it while the old days move: one writer.
    property bool historyGate: false
    property var freshMove: null
    property string freshNotice: ""
    readonly property string freshPath: root.localPath("../python/fresh_start.py")
    function onFreshStart(text) {
        root.freshMove = Model.parseFreshStart(text);
        root.freshNotice = root.freshMove.ok === true ? "" : (root.freshMove.notice || Model.FRESH_NOTICE);
        if (root.freshNotice !== "")
            console.warn("worldpoint: " + root.freshNotice);
        root.historyGate = true;
        historyFile.reload();
    }

    Process {
        id: freshProc
        command: ["timeout", "60", root.python, root.freshPath, "move"]
        stdout: StdioCollector {
            id: freshOut
            waitForEnd: true
        }
        onExited: root.onFreshStart(freshOut.text)
    }

    FileView {
        id: historyFile
        path: root.historyGate ? root.historyPath : ""
        printErrors: true
        atomicWrites: true
        onAdapterUpdated: {
            // Fresh data resets the failure streak.
            root.saveFailCount = 0;
            root.scheduleSave();
        }
        onLoaded: root.onHistoryLoaded()
        onLoadFailed: root.onHistoryLoadFailed()
        onSaved: {
            root.saveInFlight = false;
            root.savesFailed = 0;
        }
        onSaveFailed: function (error) {
            root.saveInFlight = false;
            root.savesFailed++;
            // Retry with capped backoff; suspend after 6 straight failures.
            root.saveFailCount++;
            if (root.saveFailCount > 6) {
                console.warn("worldpoint: history save failed (" + FileViewError.toString(error) + "), suspending retries until next change");
                return;
            }
            var delay = Math.min(1500 * Math.pow(2, root.saveFailCount - 1), 60000);
            console.warn("worldpoint: history save failed (" + FileViewError.toString(error) + "), retrying in " + delay + "ms");
            saveRetryTimer.interval = delay;
            saveRetryTimer.restart();
        }

        // FileViewAdapter is C++-only in Quickshell: complete at runtime,
        // incomplete to the linter. Muted via the ini (UnresolvedType/
        // TypeError) instead of a scoped directive, because that directive
        // name is unknown to qmllint 6.4.
        JsonAdapter {
            id: historyAdapter
            // #3: the file's version (absent = 0 = agx 1.6.2 / Kanso 0.9's format)
            // and a reserved bag for future top-level data; both round-trip.
            property int schema: 0
            property var days: ({})
            property var months: ({})
            property var years: ({})
            property var ext: ({})
        }
    }

    // TD20: hand rolled-out days to python/archive_days.py, one JSON line on stdin.
    Process {
        id: archiveProc
        property string request: ""
        property int expected: 0
        command: ["timeout", "60", root.python, root.archiverPath]
        stdinEnabled: true
        onStarted: {
            write(request + "\n");
            request = "";
        }
        stdout: StdioCollector {
            id: archiveOut
        }
        onExited: root.onArchived(archiveOut.text, archiveProc.expected)
    }

    // QProcess::ExitStatus never loads into lint; handlers take no args.
    // Muted via the ini (BadSignalHandler/Parameters), see .qmllint.ini.
    // The history is private to the account: the folder is made under umask
    // 077 and set 0700 (its parent keeps the user's umask), and on every start
    // history.json, archive/*.json, the ledger's hand-over (written by a
    // FileView under the user's umask, M174) and any *.corrupt-* are set 0600, so older
    // installs (0755/0644 under umask 022) are fixed too. A save keeps that
    // mode: FileView's atomic write copies the old file's permissions
    // (measured on Quickshell 0.3.2; tests/test_private_files.py).
    // Never through a link (M231): a folder or a history that is a link is
    // left as it is, mode and all, and nothing is written where one leads.
    // A folder that is a link ends the start there: its archive folder and
    // a history not yet in it are reached through it too.
    // find stays without -L: it enters no linked folder and takes no link
    // for a file.
    Process {
        id: ensureDirProc
        command: ["bash", "-c", "d=\"$HOME/.config/omarchy/worldpoint\"; mkdir -p \"${d%/*}\"; (umask 077; mkdir -p \"$d\"); [[ -L \"$d\" ]] && exit 0; chmod 700 \"$d\"; [[ -d \"$d/archive\" && ! -L \"$d/archive\" ]] && chmod 700 \"$d/archive\"; f=\"$d/history.json\"; [[ -f \"$f\" || -L \"$f\" ]] || (umask 077; printf '{}\\n' > \"$f\"); find \"$d\" -maxdepth 2 -type f \\( -path \"$d/history.json\" -o -path \"$d/archive/*.json\" -o -path \"$d/ledger/handover.json\" -o -name '*.corrupt-*' \\) -exec chmod 600 {} +; exit 0"]
        onExited: {
            // the folder is there now: this look is what lets the watch see
            // a names.json made later (M272)
            namesFile.reload();
            freshProc.running = true;
        }
    }

    // A switch nobody announced: an app id that arrives after its window
    // took the front. Real switches come by event; this look rides on the
    // heartbeat (M272: it had a 2-second timer of its own, the largest
    // source of wake-ups).
    function frontMoved() {
        var tl = ToplevelManager.activeToplevel;
        var app = tl && tl.appId ? tl.appId : "";
        return app !== root.rawApp;
    }

    // Move aside non-empty files that fail to parse. The validity check
    // uses the system python3 (/usr/bin) when present, but the move itself never depends on
    // it: without python an unreadable file is still preserved aside
    // instead of being overwritten on the next save. The moved-aside copy is
    // set 0600, and an empty 0600 history.json takes its place: the next save
    // keeps the existing file's mode, where a new file would get the umask.
    property bool backupAttempted: false
    // $1 `not-taken` (M203): Quickshell loaded the file and its adapter took
    // nothing of it, so it is set aside whatever python makes of it (python
    // reads a list, or NaN, as good JSON). The replacement is written only
    // once the move has worked: a file that cannot be moved is not emptied.
    // The copy takes a name no file has: one set aside earlier in the same
    // second is the only copy of that history, and was written over.
    readonly property string setAsideScript: "f=\"$HOME/.config/omarchy/worldpoint/history.json\"; if [[ -s \"$f\" ]]; then if [[ \"$1\" != not-taken ]] && [ -x /usr/bin/python3 ] && /usr/bin/python3 -c 'import json,sys; json.load(open(sys.argv[1]))' \"$f\" 2>/dev/null; then :; else t=$(date +%s); c=\"$f.corrupt-$t\"; n=1; while [[ -e \"$c\" || -L \"$c\" ]]; do n=$((n + 1)); c=\"$f.corrupt-$t-$n\"; done; mv -n \"$f\" \"$c\" && [[ ! -e \"$f\" ]] && chmod 600 \"$c\" && (umask 077; printf '{}\\n' > \"$f\"); fi; fi" // own-file: history.json itself, set aside beside itself
    Process {
        id: backupProc
        property bool notTaken: false
        command: ["bash", "-c", root.setAsideScript, "history", backupProc.notTaken ? "not-taken" : "failed"]
        onExited: {
            // Unblock writes; queued state persists on the next tick.
            root.backupPending = false;
            root.persist();
        }
    }

    // Foreground can change without compositor notice; re-resolve live.
    // M271: only while somebody is there. With no input for five minutes,
    // under the lock or under the screensaver no minute is "by you", so
    // no answer would be shown; under the lock each was thrown away.
    function terminalInFront() {
        return root.ready && root.isTerminal(root.rawApp) && !root.sessionLocked && !root.screensaverActive;
    }
    Timer {
        id: terminalRefreshTimer
        interval: 5000
        repeat: true
        running: root.terminalInFront() && !inputMonitor.isIdle && !root.resolveInFlight
        onTriggered: root.beginResolve()
    }

    // Kill hung resolvers so refresh can start a fresh process.
    // No generation bump needed: every switchActive clears
    // resolveInFlight, and beginResolve re-syncs the tokens, so a late
    // exit only ever matches a live run of the same terminal.
    Timer {
        id: resolveWatchdog
        interval: 10000
        repeat: false
        running: root.resolveInFlight
        onTriggered: {
            root.resolveInFlight = false;
            if (resolverProc.running)
                resolverProc.running = false;
        }
    }

    // Empty stdout falls back to rawApp; stderr is logged so breakage is visible.
    // sh wrapper: a missing system python3 still exits 0 instead of stalling to watchdog.
    Process {
        id: resolverProc
        command: ["sh", "-c", "[ -x \"$0\" ] && exec \"$0\" \"$1\" || exit 0", root.python, root.resolverPath]
        stdout: StdioCollector {
            id: resolverOut
            waitForEnd: true
        }
        stderr: StdioCollector {
            id: resolverErr
            waitForEnd: true
        }
        onExited: {
            var err = resolverErr.text.trim();
            if (err)
                console.warn("worldpoint: resolver stderr:", err);
            root.applyResolvedApp(resolverOut.text.trim());
        }
    }

    // ---- Session pause (lock / screensaver) ----------------------------------
    // Lock state comes from omarchy.lock at the source instead of polling
    // loginctl, so lock/unlock needs no extra process spawning. The shell's
    // service registry fills asynchronously; lookups retry until both
    // services resolve, transitions are event-driven afterward.
    function refreshShellServices() {
        if (!root.shell)
            return;
        root.lockService = root.shell.serviceFor("omarchy.lock");
        root.idleService = root.shell.serviceFor("omarchy.idle");
        if (root.lockService) {
            root.setSessionLocked(root.lockService.locked);
            // Event-driven source wins once reachable; stop the fallback
            // watcher so it can't fight it or leak a bash loop.
            sessionStateWatcher.running = false;
        }
        if (root.idleService)
            root.setScreensaverActive(root.idleService.screensaverStartedThisCycle || root.idleService.screensaverWindowCount > 0);
        if (root.lockService && root.idleService)
            serviceLookupTimer.stop();
    }

    function setSessionLocked(locked) {
        locked = locked === true;
        if (locked === root.sessionLocked)
            return;
        root.sessionLocked = locked;
        if (locked) {
            root.lockStartedAt = Date.now();
            root.cancelResume();
            // Kill in-flight terminal resolves; their results would reopen
            // a bucket through the pause (see applyResolvedApp).
            root.resolveInFlight = false;
            root.resolveForApp = "";
            if (root.debugLogging)
                console.warn("worldpoint: lock started");
            let now = Date.now();
            applyState(State.closeActiveBucket(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
            root.persist();
        } else {
            let endedAt = Date.now();
            let duration = root.lockStartedAt ? endedAt - root.lockStartedAt : 0;
            if (root.debugLogging)
                console.warn("worldpoint: lock ended, duration=" + duration + "ms");
            root.lockStartedAt = 0;
            // Deferred: with 10s state sources an "unpaused" reading can be
            // stale (screensaver flag clearing just before lock engages).
            // applyResume re-validates both flags before reopening.
            root.scheduleResume();
        }
    }

    function setScreensaverActive(active) {
        active = active === true;
        if (active === root.screensaverActive)
            return;
        root.screensaverActive = active;
        if (active) {
            root.screensaverStartedAt = Date.now();
            root.cancelResume();
            if (root.debugLogging)
                console.warn("worldpoint: screensaver started");
            let now = Date.now();
            applyState(State.closeActiveBucket(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
            root.persist();
        } else {
            let endedAt = Date.now();
            let duration = root.screensaverStartedAt ? endedAt - root.screensaverStartedAt : 0;
            if (root.debugLogging)
                console.warn("worldpoint: screensaver ended, duration=" + duration + "ms");
            root.screensaverStartedAt = 0;
            if (!root.sessionLocked)
                root.scheduleResume();
        }
    }

    // Unpauses schedule a resume instead of reopening immediately, so a
    // stale reading from a ~10s state source can't briefly reopen a bucket.
    property bool resumePending: false
    Timer {
        id: resumeTimer
        interval: 2000
        repeat: false
        onTriggered: root.applyResume()
    }
    function scheduleResume() {
        root.resumePending = true;
        resumeTimer.restart();
    }
    function cancelResume() {
        root.resumePending = false;
        resumeTimer.stop();
    }
    function applyResume() {
        if (root.sessionLocked || root.screensaverActive) {
            root.resumePending = false;
            return;
        }
        if (!root.resumePending)
            return;
        root.resumePending = false;
        // Rebase to the resume instant: the pause may have ended up to two
        // seconds ago, and reopening must not bill from the stale lastTick.
        var now = Date.now();
        root.lastTick = now;
        root.switchActive();
    }

    // Omarchy scopes a third-party plugin's serviceFor to its own id, so these
    // lookups never resolve there; 40 tries (10 s) then stop for good, instead
    // of a 250 ms wakeup for the shell's whole life.
    property bool serviceLookupDone: false

    Timer {
        id: serviceLookupTimer
        interval: 250
        repeat: true
        running: root.ready && !root.serviceLookupDone && (!root.lockService || !root.idleService)
        property int attempts: 0
        onTriggered: {
            root.refreshShellServices();
            attempts++;
            if (attempts >= 40) {
                root.serviceLookupDone = true;
                // once: the timer never runs again after this
                console.info("worldpoint: omarchy.lock/omarchy.idle services not reachable from a plugin; " + "using the lock watcher (~10s pause accuracy)");
            }
        }
    }

    // M270: the shell's bar knows of its own lock by event, and says so
    // only to a bar widget (a Service is handed no lock). The widget hands
    // each change here, so the shell's lock and its end are known at once.
    // The watcher below still says what it reads every round: another
    // locker's, and the last word if a widget ever stops handing.
    function takeBarLock(locked) {
        root.barWordAt = Date.now();
        root.setSessionLocked(locked === true);
    }
    // M289: when the bar last said its word. A round of the watcher that
    // began before it read the lock before it, and is the older word even
    // when it arrives later (Model.watcherWord): it stood for a minute.
    property double barWordAt: 0

    // Fallback when sandboxed lookups can't reach lock/idle services: one
    // persistent watcher that says what it reads every round. Stops
    // automatically if event-driven lookups ever succeed. The shell's own
    // lock (isLocked) is the primary signal; when it says unlocked, Omarchy's
    // omarchy-hyprland-session-locked (exit 0 = locked) catches any other
    // ext-session-lock (hyprlock, swaylock). It asks once a minute while
    // it reads unlocked and every 10 s while it reads locked (M270): only
    // a late unlock costs counted time, the minute its bucket opens late in.
    // Each round says when it began (M289), by the shell's own clock
    // variable: no program is started for it.
    readonly property bool watcherWanted: root.ready && !root.lockService
    onWatcherWantedChanged: sessionStateWatcher.running = root.watcherWanted
    Process {
        id: sessionStateWatcher
        command: ["bash", "-c", "ppid=$PPID; last=''; while :; do " + "kill -0 $ppid 2>/dev/null || exit 0; " + "began=${EPOCHREALTIME/[.,]/}; cur=$(omarchy-shell lock isLocked 2>/dev/null); " + "if [ \"$cur\" = false ] && omarchy-hyprland-session-locked 2>/dev/null; then cur=true; fi; " + "if [ -n \"$cur\" ]; then printf '%s %s\\n' \"$cur\" \"$began\"; last=\"$cur\"; fi; " + "if [ \"$last\" = true ]; then sleep 10; else sleep 60; fi; done"]
        stdout: SplitParser {
            onRead: function (line) {
                var locked = Model.watcherWord(line, root.barWordAt);
                if (locked !== null)
                    root.setSessionLocked(locked);
            }
        }
        // A watcher that ends is started again from its own exit, 5 s on:
        // no timer looks every few seconds whether it is alive.
        onExited: {
            if (root.watcherWanted)
                watcherRestart.start();
        }
    }

    Timer {
        id: watcherRestart
        interval: 5000
        onTriggered: {
            if (root.watcherWanted && !sessionStateWatcher.running)
                sessionStateWatcher.running = true;
        }
    }

    // Screensaver fallback is an in-process toplevel scan (no spawning),
    // made only while the idle service is unreachable. It rides on the
    // heartbeat (M272: it had a 10-second timer of its own).
    function lookForScreensaver() {
        if (!root.idleService)
            root.setScreensaverActive(root.screensaverWindowVisible());
    }

    // omarchy launches the screensaver as "org.omarchy.screensaver", so a
    // toplevel scan is a reliable sandbox-visible proxy for "screensaver up".
    // The windows are an object model, not a list (M254): Model.js reads it.
    function screensaverWindowVisible() {
        return Model.screensaverUp(ToplevelManager.toplevels);
    }

    // Event-driven sources, used whenever the sandboxed lookups succeed.
    Connections {
        target: root.lockService
        function onLockedChanged() {
            root.setSessionLocked(root.lockService.locked);
        }
    }

    Connections {
        target: root.idleService
        function onScreensaverStartedThisCycleChanged() {
            root.setScreensaverActive(root.idleService.screensaverStartedThisCycle);
        }
        function onScreensaverWindowCountChanged() {
            root.setScreensaverActive(root.idleService.screensaverWindowCount > 0);
        }
    }

    // Fresh baseline resolves suspends down to ~30s. The tracker's one
    // clock: a second one every minute only did again what this one had
    // done five seconds before, and going off first after a sleep it hid
    // the gap from this one (M298).
    Timer {
        id: heartbeatTimer
        interval: 5000
        repeat: true
        running: root.ready
        onTriggered: {
            var now = Date.now();
            // M154: who played in this minute, kept until the ledger's tick
            root.playingSince = Model.playingNow(root.playingSince, root.playersNow(), now);
            root.playedSeen = Object.assign({}, root.playingSince, root.playedSeen);
            root.openSeen = Model.openKeys(root.windowIds(), root.ignoredApps, root.openSeen);
            root.steamSeen = Model.steamWindows(root.windowIds(), root.ignoredApps, root.steamSeen);
            if (State.isSuspendGap(now, root.lastTick, root.suspendGapMs)) {
                applyState(State.closeActiveBucket(root, root.activeApp, root.activeStart, now, root.todayKey, root.suspendGapMs, root.lastTick));
                // Roll past midnight before reopening, or wake seconds land on yesterday.
                root.rolloverIfNeeded();
                root.persist();
                root.switchActive();
            } else {
                root.rolloverIfNeeded();
                root.commitElapsed(now);
                root.persistOwnDay();
            }
            root.lastTick = now;
            root.lookForScreensaver();
            if (root.frontMoved())
                root.switchActive();
        }
    }

    // The one way a history write starts: in flight until the file says
    // saved or failed (M216).
    function writeHistory() {
        if (root.historyReadOnly)
            return;
        root.saveInFlight = true;
        historyFile.writeAdapter();
    }

    Timer {
        id: saveTimer
        interval: 1500
        repeat: false
        onTriggered: root.writeHistory()
    }

    // Save-retry driver (backoff computed in onSaveFailed).
    Timer {
        id: saveRetryTimer
        repeat: false
        onTriggered: root.writeHistory()
    }

    Connections {
        target: ToplevelManager
        function onActiveToplevelChanged() {
            root.switchActive();
        }
    }

    Component.onCompleted: {
        ensureDirProc.running = true;
    }
}
