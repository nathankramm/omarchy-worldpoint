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
    // ("used of 951.9 Scan now", plan §30). tools/render.py measures it.
    readonly property int sideGap: Style.space(16)
    // The type scale (docs/design-system.md): five sizes, each a shell
    // token. Everything a person finds and clicks is the control size:
    // 10 px is every platform's floor, not a working size, and a tab or a
    // link at 10 px was the smallest text on the card.
    readonly property int figureSize: Style.font.display
    readonly property int titleSize: Style.font.subtitle
    readonly property int bodySize: Style.font.body
    readonly property int controlSize: Style.font.bodySmall
    readonly property int noteSize: Style.font.caption
    // between two tabs: room says they are apart, no dot needed
    readonly property int tabGap: Style.space(16)
    // every page's tabs end this far above the body's foot, so the
    // current tab's underline clears the hairline under it
    readonly property int tabsFoot: 3
    // a row's bar: 4 px, 2 px under its name
    readonly property int barHeight: 4
    readonly property int barGap: 2
    // a sub-page's head: its title and Back, one height on every page
    readonly property int subHeadHeight: Style.space(24)

    // tabular figures: numbers that change keep their width
    readonly property var tnum: ({
            "tnum": 1
        })
    // Quiet text: the dimmest mix of the text toward the surface that
    // still reads at 4.5:1 (WCAG 1.4.3) and at APCA Lc 45: at 4.5:1 alone
    // a grey on a dark surface is only Lc 30 to 43 (docs/design-system.md).
    readonly property color muted: style.opaque(Contrast.readableQuiet(style.foreground, style.surface, 4.5, 45, 0.4))
    // Unlabelled chart bars and ticks: 3:1 on the surface (WCAG 1.4.11).
    readonly property color barColor: style.readable(style.foreground, 3.0, 0.2)
    // A bar's free part: a neutral fill at 1.9:1, so it reads as "free", not
    // as an empty track (docs/space-decisions.md D49).
    readonly property color freeFill: style.readable(style.foreground, 1.9, 0.1)

    // under the pointer, a row that is one target: the shell's control
    // fill, of the text colour
    readonly property color hoverFill: style.faint(style.foreground, 0.08)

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
    // A level's colour as a bar, a line or a point: itself where it reads
    // at 3:1 on the surface (WCAG 1.4.11), else moved toward the text
    // colour only as far as it needs (the raw red was 2.30:1 on Miasma).
    function asGraphic(c) {
        return style.opaque(Contrast.readableToward(Qt.color(c), style.foreground, style.surface, 3.0));
    }
    // The label on a filled button: the surface where it reads at 4.5:1, else
    // white or black (docs/space-decisions.md D80).
    function labelOn(fill) {
        return style.opaque(Contrast.labelOn(fill, style.surface, 4.5));
    }
}
