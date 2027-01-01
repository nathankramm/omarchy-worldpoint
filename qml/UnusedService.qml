import QtQuick
import Quickshell
import Quickshell.Io

// Unused apps in the background (Worldpoint, blueprint §5): python/unused_store.py
// works the result out 90 s after the shell starts and every 6 hours after,
// into ~/.local/state/worldpoint/unused.json, which it writes only when it
// changed; this file reads that result for the card. A hover or a click never
// starts the work: the card paints what is stored. Keep runs the store's
// `keep`, which works it out again.
Item {
    id: root

    // The system Python: a mise/pyenv shim on PATH may be older than 3.11.
    readonly property string python: "/usr/bin/python3"
    readonly property string storePath: root.localPath("../python/unused_store.py")
    // The stores' folder, as python/unused_store.py finds it. Quickshell.env
    // gives null, not "", for a variable that is not set (M314), and a
    // session need not set XDG_STATE_HOME: never compare one with "".
    readonly property string stateDir: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/worldpoint"
    readonly property string statePath: root.stateDir + "/unused.json"
    // Use and space together (python/apps_store.py): each cache folder's app
    // and that app's time, for the one report. Worked out after Unused apps,
    // on the same timers, never on a hover or a click.
    readonly property string appsStorePath: root.localPath("../python/apps_store.py")
    // Asked for while one runs, it runs once more after that one, which may
    // have read the kept apps before the Keep that asked (M313).
    property bool appsAgain: false
    function computeApps() {
        if (appsProc.running) {
            root.appsAgain = true;
            return;
        }
        appsProc.command = ["nice", "-n", "10", root.python, "-I", root.appsStorePath, "compute"];
        appsProc.running = true;
    }
    function localPath(relative) {
        var u = Qt.resolvedUrl(relative).toString();
        return u.startsWith("file://") ? u.slice(7) : u;
    }

    // The stored result (python/unused_store.py), or null before the first.
    property var doc: null
    readonly property var card: root.doc && root.doc.card ? root.doc.card : null
    // Use and space together, and a page per app (python/apps_store.py), or
    // null before the first.
    property var apps: null
    readonly property string appsPath: root.stateDir + "/apps.json"
    // How long after the start the first run waits, and between runs.
    readonly property int firstDelay: 90 * 1000
    readonly property int every: 6 * 3600 * 1000

    function compute() {
        if (computeProc.running)
            return;
        computeProc.command = ["nice", "-n", "10", root.python, "-I", root.storePath, "compute"];
        computeProc.running = true;
    }

    // Keep: never list that candidate again (a key the stored result names).
    // A Keep clicked while another is still being stored waits its turn: a
    // second click must not be lost.
    property var waitingKeeps: []
    // The keys clicked and not yet gone from every page (M313): the card
    // says so in place of Keep. A key leaves when its Keep failed, or when
    // the apps' pages have been worked out after the last one stored.
    property var keeping: []
    signal keepFailed
    function keep(key) {
        if (typeof key !== "string" || !/^(package|webapp):/.test(key))
            return;
        if (root.keeping.indexOf(key) < 0)
            root.keeping = root.keeping.concat([key]);
        if (keepProc.running) {
            if (root.waitingKeeps.indexOf(key) < 0)
                root.waitingKeeps = root.waitingKeeps.concat([key]);
            return;
        }
        keepProc.key = key;
        keepProc.command = [root.python, "-I", root.storePath, "keep", key];
        keepProc.running = true;
    }

    Timer {
        id: firstTimer
        interval: root.firstDelay
        running: true
        onTriggered: root.compute()
    }

    Timer {
        id: everyTimer
        interval: root.every
        repeat: true
        running: true
        onTriggered: root.compute()
    }

    // The result arrives through the FileView below. A FileView may not
    // watch a file that was not there when it first looked (Quickshell 0.3.1;
    // 0.3.2 does), and on a first start the store's file is not: so each run
    // that ends reads it again, and the row shows without a shell restart.
    Process {
        id: computeProc
        onExited: {
            storeFile.reload();
            root.computeApps();
        }
    }

    Process {
        id: appsProc
        onExited: {
            appsFile.reload();
            if (root.appsAgain) {
                root.appsAgain = false;
                Qt.callLater(root.computeApps);
            } else if (!keepProc.running && root.waitingKeeps.length === 0) {
                root.keeping = [];
            }
        }
    }

    FileView {
        id: appsFile
        path: root.appsPath
        watchChanges: true
        printErrors: false
        onFileChanged: appsFile.reload()
        onLoaded: {
            try {
                root.apps = JSON.parse(appsFile.text());
            } catch (e) {
                root.apps = null;
            }
        }
        onLoadFailed: root.apps = null
    }

    Process {
        id: keepProc
        property string key: ""
        onExited: code => {
            storeFile.reload();
            if (code !== 0) {
                root.keeping = root.keeping.filter(k => k !== keepProc.key);
                root.keepFailed();
            }
            // a kept app's page loses Keep and Remove
            root.computeApps();
            if (root.waitingKeeps.length === 0)
                return;
            const next = root.waitingKeeps[0];
            root.waitingKeeps = root.waitingKeeps.slice(1);
            Qt.callLater(root.keep, next);
        }
    }

    FileView {
        id: storeFile
        path: root.statePath
        watchChanges: true
        printErrors: false
        onFileChanged: storeFile.reload()
        onLoaded: {
            try {
                root.doc = JSON.parse(storeFile.text());
            } catch (e) {
                root.doc = null;
            }
        }
        onLoadFailed: root.doc = null
    }
}
