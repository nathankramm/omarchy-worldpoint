import QtQuick

// Side effects of both halves, one service the shell keeps loaded: the Time
// tracker (TimeService.qml), the Space tick (SpaceService.qml) and the work
// only both can do, Unused apps (UnusedService.qml). Each owns its own
// timers, files and processes; this file only hosts them and hands them the
// shell.
Item {
    id: root

    // Injected by omarchy-shell.
    property var shell: null
    // The code version the widget expects (BarWidget.qml expectedServiceVersion).
    // keepLoaded keeps an old Service running across an update until the shell
    // restarts; bump both together whenever this file, TimeService.qml,
    // SpaceService.qml, Model.js, State.js or SpaceModel.js change.
    readonly property int serviceVersion: 16
    // The halves, for the bar widget.
    readonly property alias time: timeService
    readonly property alias space: spaceService
    readonly property alias unused: unusedService

    TimeService {
        id: timeService
        shell: root.shell
    }

    SpaceService {
        id: spaceService
        shell: root.shell
        // the daily scan takes a moment the user is away (M62): what the Time
        // half's watcher knows of the lock and the screensaver
        away: timeService.sessionLocked || timeService.screensaverActive
    }

    UnusedService {
        id: unusedService
    }
}
