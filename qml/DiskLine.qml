pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/SpaceModel.js" as SpaceModel
import "../js/Scanning.js" as Scanning

// The hover card's disk line (Glance B, blueprint §5): "Disk 856 GiB free ·
// steady", in the muted colour while all is well. Under it, only when there
// is something to say, one line of words: the gravest warning's fact, or,
// once the plugin has stalled, since when (M52). With either, or from Low on,
// the line ends in "›" and a click opens the Space half where that is said:
// trouble is never told by colour alone. While a scan runs that the warning
// asks for, the note is the scan's own line, words and no link (M312). Every part is a whole field of the
// Space engine's card (hero_text, hero_unit, the trend line's text, a
// warning's fact, a stale step's text), painted side by side: this file
// builds no text (the Iron Rule).
Item {
    id: line

    required property var cardStyle
    // the Space engine's card, or null
    property var doc: null
    // the Service's stall flag and the owner's clock (D67, D150)
    property bool stalled: false
    property real nowSec: 0
    // the Service is scanning
    property bool scanning: false
    signal spaceRequested

    readonly property bool live: line.doc !== null && line.doc.state === "ok" && line.doc.glance !== undefined
    readonly property string levelId: line.live && line.doc.level ? line.doc.level.id : "fine"
    // Low, Critical and Blocked: the engine's own level ids, never a number here
    readonly property bool alarming: line.levelId === "low" || line.levelId === "critical" || line.levelId === "blocked"
    // the scan's line in the place of the warning a scan is the remedy of
    readonly property string scanNote: SpaceModel.noteIsScan(line.doc, line.stalled, line.scanning) ? Scanning.title(line.doc.scanning, line.nowSec, "") : ""
    // the words under the line: that, a warning's fact, or since when it
    // stalled
    readonly property string note: line.scanNote !== "" ? line.scanNote : line.live ? SpaceModel.diskNote(line.doc, line.stalled, line.nowSec) : ""
    readonly property bool noteUrgent: line.live && SpaceModel.diskNoteUrgent(line.doc, line.stalled)
    // a click leads somewhere only when there is something to act on
    readonly property bool linked: line.alarming || (line.note !== "" && line.scanNote === "")
    // the level's colour is the engine's, at 3:1 for graphics; as this small
    // text it moves toward the text colour as far as 4.5:1 needs
    readonly property color tint: line.alarming ? line.cardStyle.asText(SpaceModel.colourOf(line.doc.bar.colour, Commons.Color, line.doc.palette)) : line.cardStyle.muted
    readonly property real rowHeight: Math.ceil(metrics.height)
    // with something to act on the line is a link: the control size
    readonly property int lineSize: line.linked ? line.cardStyle.controlSize : line.cardStyle.noteSize

    visible: line.live
    width: parent ? parent.width : line.cardStyle.cardWidth
    height: line.live ? line.rowHeight + Style.space(6) + (line.note !== "" ? line.rowHeight + Style.space(3) : 0) : 0

    FontMetrics {
        id: metrics
        font.family: line.cardStyle.fontFamily
        font.pixelSize: line.cardStyle.controlSize
    }

    Row {
        id: parts
        y: Style.space(6)
        spacing: Style.space(4)

        CardCaption {
            cardStyle: line.cardStyle
            text: "Disk"
            color: line.tint
            font.pixelSize: line.lineSize
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: line.live ? line.doc.glance.hero_text : ""
            color: line.tint
            font.pixelSize: line.lineSize
            tabular: true
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: line.live ? line.doc.glance.hero_unit : ""
            color: line.tint
            font.pixelSize: line.lineSize
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: "free"
            color: line.tint
            font.pixelSize: line.lineSize
        }
        CardCaption {
            cardStyle: line.cardStyle
            visible: trendText.text !== ""
            text: "·"
            color: line.tint
            font.pixelSize: line.lineSize
        }
        CardCaption {
            id: trendText
            cardStyle: line.cardStyle
            width: Math.min(implicitWidth, line.width - parts.x - x - more.width - parts.spacing)
            elide: Text.ElideRight
            text: line.live && line.doc.trend && line.doc.trend.line ? line.doc.trend.line.text : ""
            color: line.tint
            font.pixelSize: line.lineSize
            tabular: true
        }
        CardCaption {
            id: more
            cardStyle: line.cardStyle
            visible: line.linked
            width: line.linked ? implicitWidth : 0
            text: "›"
            color: line.tint
            font.pixelSize: line.lineSize
        }
    }

    // What is wrong, in words: urgent only where the Space page's own
    // warning is, else plain text.
    CardCaption {
        id: noteText
        cardStyle: line.cardStyle
        visible: line.note !== ""
        y: parts.y + line.rowHeight + Style.space(3)
        width: parent.width
        elide: Text.ElideRight
        text: line.note
        // the scan's count in even-width digits, so it does not jitter
        tabular: line.scanNote !== ""
        color: line.noteUrgent ? line.cardStyle.asText(Commons.Color.urgent) : line.cardStyle.foreground
    }

    // With something to act on the whole line is a link; while calm it is
    // only words.
    MouseArea {
        anchors.fill: parent
        enabled: line.linked
        hoverEnabled: line.linked
        cursorShape: line.linked ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: line.spaceRequested()
    }
}
