import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/Contrast.js" as Contrast

// What every part of the card is painted with, one copy for both halves: the
// text and surface colours, the font, and the colours derived from them at a
// checked contrast (a plain darker shade, the first try, was
// louder than the text on light themes). Colours, not data: the Iron Rule's
// arithmetic ban is about time and sizes.
QtObject {
    id: style

    property color foreground: Commons.Color.foreground
    property color surface: Commons.Color.popups.background
    property string fontFamily: Style.font.family
    // + the popup's insets = 460 on screen (Screen Time's width; Space's 440 grows to it)
    property int cardWidth: Style.space(428)
    // The least room between a row's left side and its right side: a name
    // is cut short this far before its value, and what cannot be cut moves
    // to a line of its own. Under it the two read as one sentence
    // ("used of 951.9 Scan now ›", plan §30). tools/render.py measures it.
    readonly property int sideGap: Style.space(16)

    // tabular figures: numbers that change keep their width
    readonly property var tnum: ({
            "tnum": 1
        })
    // Secondary text: the dimmest mix of the text toward the surface that
    // still reads at 4.5:1 (WCAG 1.4.3).
    readonly property color muted: style.readable(style.foreground, 4.5, 0.4)
    // Unlabelled chart bars and ticks: 3:1 on the surface (WCAG 1.4.11).
    readonly property color barColor: style.readable(style.foreground, 3.0, 0.2)
    // A bar's free part: a neutral fill at 1.9:1, so it reads as "free", not
    // as an empty track (docs/space-decisions.md D49).
    readonly property color freeFill: style.readable(style.foreground, 1.9, 0.1)

    function opaque(c) {
        return Qt.rgba(c.r, c.g, c.b, 1);
    }
    function faint(c, alpha) {
        return Qt.rgba(c.r, c.g, c.b, alpha);
    }
    function readable(fg, minRatio, from) {
        return style.opaque(Contrast.readablePainted(fg, style.surface, minRatio, from));
    }
    // A colour meant for graphics, as text: moved toward the text colour only
    // as far as 4.5:1 needs (links in accent, a level's line).
    function asText(c) {
        // a palette's "#rrggbb" string and a colour alike (Qt.color takes both)
        return style.opaque(Contrast.readableToward(Qt.color(c), style.foreground, style.surface, 4.5));
    }
    readonly property color accentText: style.asText(Commons.Color.accent)
    // The label on a filled button: the surface where it reads at 4.5:1, else
    // white or black (docs/space-decisions.md D80).
    function labelOn(fill) {
        return style.opaque(Contrast.labelOn(fill, style.surface, 4.5));
    }
}
