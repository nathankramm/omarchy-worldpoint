pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/SpaceModel.js" as SpaceModel

// The hover card's disk line (Glance B, blueprint §5): "Disk 856 GiB free ·
// steady", in the muted colour while all is well. Under it, only when there
// is something to say, one line of words: the gravest warning's fact, or,
// once the plugin has stalled, since when (M52). With either, or from Low on,
// the line ends in "›" and a click opens the Space half where that is said:
// trouble is never told by colour alone. Every part is a whole field of the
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
    signal spaceRequested

    readonly property bool live: line.doc !== null && line.doc.state === "ok" && line.doc.glance !== undefined
    readonly property string levelId: line.live && line.doc.level ? line.doc.level.id : "fine"
    // Low, Critical and Blocked: the engine's own level ids, never a number here
    readonly property bool alarming: line.levelId === "low" || line.levelId === "critical" || line.levelId === "blocked"
    // the words under the line: a warning's fact, or since when it stalled
    readonly property string note: line.live ? SpaceModel.diskNote(line.doc, line.stalled, line.nowSec) : ""
    // a click leads somewhere only when there is something to act on
    readonly property bool linked: line.alarming || line.note !== ""
    // the level's colour is the engine's, at 3:1 for graphics; as this small
    // text it moves toward the text colour as far as 4.5:1 needs
    readonly property color tint: line.alarming ? line.cardStyle.asText(SpaceModel.colourOf(line.doc.bar.colour, Commons.Color, line.doc.palette)) : line.cardStyle.muted
    readonly property real rowHeight: Math.ceil(metrics.height)

    visible: line.live
    width: parent ? parent.width : line.cardStyle.cardWidth
    height: line.live ? line.rowHeight + Style.space(6) + (line.note !== "" ? line.rowHeight + Style.space(3) : 0) : 0

    FontMetrics {
        id: metrics
        font.family: line.cardStyle.fontFamily
        font.pixelSize: Style.font.caption
    }

    Row {
        id: parts
        y: Style.space(6)
        spacing: Style.space(4)

        CardCaption {
            cardStyle: line.cardStyle
            text: "Disk"
            color: line.tint
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: line.live ? line.doc.glance.hero_text : ""
            color: line.tint
            tabular: true
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: line.live ? line.doc.glance.hero_unit : ""
            color: line.tint
        }
        CardCaption {
            cardStyle: line.cardStyle
            text: "free"
            color: line.tint
        }
        CardCaption {
            cardStyle: line.cardStyle
            visible: trendText.text !== ""
            text: "·"
            color: line.tint
        }
        CardCaption {
            id: trendText
            cardStyle: line.cardStyle
            width: Math.min(implicitWidth, line.width - parts.x - x - more.width - parts.spacing)
            elide: Text.ElideRight
            text: line.live && line.doc.trend && line.doc.trend.line ? line.doc.trend.line.text : ""
            color: line.tint
            tabular: true
        }
        CardCaption {
            id: more
            cardStyle: line.cardStyle
            visible: line.linked
            width: line.linked ? implicitWidth : 0
            text: "›"
            color: line.tint
        }
    }

    // What is wrong, in words: urgent, as the card's own warnings are.
    CardCaption {
        id: noteText
        cardStyle: line.cardStyle
        visible: line.note !== ""
        y: parts.y + line.rowHeight + Style.space(3)
        width: parent.width
        elide: Text.ElideRight
        text: line.note
        color: line.cardStyle.asText(Commons.Color.urgent)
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
