import QtQuick

// The hover card's life, one copy for the bar (Screen Time's, which Disk
// Space copied). The hover card is a passive overlay with no focus
// grab, so its owner runs it:
//   open  after 250 ms of the button hovered;
//   stay  while the button or the card is hovered;
//   close 300 ms after both have left, and at once when another owner takes
//         the popout.
// A hover never starts a process: this only opens and closes the popup.
Item {
    id: machine

    // The popup this machine opens and closes: a PopupCard (open,
    // containsMouse, coordinatorKey), or null.
    property var popup: null
    // The bar whose activePopout says another owner took over.
    property var bar: null
    property bool buttonHovered: false
    // A hover may not open the card now (the full view is open).
    property bool blocked: false
    readonly property bool wanted: machine.buttonHovered || (machine.popup !== null && machine.popup.containsMouse === true)
    // closed | opening | open | closing | forced (named so: every Item has `state`)
    property string hoverState: "closed"
    readonly property int openDelay: 250
    readonly property int closeDelay: 300

    // However the card closed (a timer, IPC, another owner, the popup itself).
    signal closed

    onWantedChanged: {
        if (machine.wanted) {
            closeTimer.stop();
            if (!machine.isOpen()) {
                machine.hoverState = "opening";
                openTimer.restart();
            } else {
                machine.hoverState = "open";
            }
        } else {
            openTimer.stop();
            if (machine.isOpen()) {
                machine.hoverState = "closing";
                closeTimer.restart();
            } else {
                machine.hoverState = "closed";
            }
        }
    }

    function isOpen() {
        return machine.popup !== null && machine.popup.open === true;
    }

    // Open at once and stay open until told (IPC, a click).
    function openNow() {
        closeTimer.stop();
        if (machine.popup)
            machine.popup.open = true;
        machine.hoverState = "forced";
    }

    function close() {
        openTimer.stop();
        closeTimer.stop();
        if (machine.popup)
            machine.popup.open = false;
        machine.hoverState = "closed";
    }

    Timer {
        id: openTimer
        interval: machine.openDelay
        onTriggered: {
            if (machine.wanted && !machine.blocked && machine.popup) {
                machine.popup.open = true;
                machine.hoverState = machine.isOpen() ? "open" : "closed";
            } else if (!machine.isOpen()) {
                machine.hoverState = "closed";
            }
        }
    }

    Timer {
        id: closeTimer
        interval: machine.closeDelay
        onTriggered: {
            if (!machine.wanted)
                machine.close();
        }
    }

    Connections {
        target: machine.popup
        ignoreUnknownSignals: true
        function onOpenChanged() {
            if (machine.isOpen())
                return;
            // closed by anyone: the machine is closed too
            openTimer.stop();
            closeTimer.stop();
            machine.hoverState = "closed";
            machine.closed();
        }
    }

    Connections {
        target: machine.bar
        ignoreUnknownSignals: true
        function onActivePopoutChanged() {
            // Bar.requestPopout closes the old owner (whose release blanks
            // activePopout) before naming the new one: null here is that
            // hand-off passing through, not a takeover.
            var active = machine.bar ? machine.bar.activePopout : null;
            if (machine.isOpen() && active && active !== machine.popup.coordinatorKey)
                machine.close();
        }
    }
}
