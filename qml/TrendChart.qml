pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import qs.Commons
import qs.Commons as Commons
import "../js/SpaceModel.js" as Model

// The Trend chart from the engine's 0..1 `chart` (x: 90 days ago to the horizon):
// every position is a 0..1 value times a pixel size, every label an engine string.
Item {
    id: tc
    // tabular figures, so numbers line up
    readonly property var tnum: ({
            "tnum": 1
        })

    property var chart: null
    property color foreground: Commons.Color.foreground
    property color muted: Commons.Color.muted
    property color surface: Commons.Color.popups.background
    property string fontFamily: Style.font.family
    property var colourOf: function (role) {
        return tc.foreground;
    }
    // the card's faint(colour, alpha), passed in as colourOf is
    required property var faint
    // the card's asText(colour): a level's colour as a label reads at 4.5:1
    // (M138)
    property var textOf: function (colour) {
        return colour;
    }
    // the card's asGraphic(colour): a level's colour as a point or a line
    // reads at 3:1; the band is a faint wash with its label on it
    property var graphicOf: function (colour) {
        return colour;
    }

    readonly property var points: chart ? chart.points : []
    // the free-space scale's labels stand left of the plot, in a gutter the
    // card leaves for them (M148), as a Time chart's do
    property int gutter: 0
    // the note size: a label under it is not read (docs/design-system.md)
    readonly property int labelSize: Style.font.caption
    readonly property real plotH: height - axisH - noteH
    readonly property real axisH: Math.ceil(axisMetrics.height) + Style.space(6)
    // the note's own strip under the months, only while there is one: the
    // plot gives it up, so the chart keeps its height
    readonly property real noteH: noteText.text !== "" ? Math.ceil(axisMetrics.height) + Style.space(4) : 0

    function px(x) {
        return x * tc.width;
    }
    function py(y) {
        return tc.plotH - y * tc.plotH;
    }

    FontMetrics {
        id: axisMetrics
        font.family: tc.fontFamily
        font.pixelSize: tc.labelSize
    }

    component ChartText: Text {
        property bool tabular: false
        textFormat: Text.PlainText
        color: tc.muted
        font.family: tc.fontFamily
        font.pixelSize: tc.labelSize
        font.features: tabular ? tc.tnum : ({})
    }

    // The update-blocked band: 0 up to 10 GiB, faint urgent
    Rectangle {
        visible: tc.chart !== null
        x: 0
        y: tc.py(tc.chart ? tc.chart.band.y : 0)
        width: tc.width
        height: tc.plotH - y
        color: tc.faint(Commons.Color.urgent, 0.14)

        ChartText {
            // only where the band can hold it: on a roomy disk it is a sliver
            visible: parent.height >= implicitHeight
            x: Style.space(4)
            anchors.verticalCenter: parent.verticalCenter
            text: tc.chart ? tc.chart.band.text : ""
            color: tc.textOf(Commons.Color.urgent)
        }
    }

    // The free-space scale (M148): the engine's two ticks, each a faint
    // line at its y and its size in the gutter, quiet. From 0: py() is.
    Repeater {
        model: tc.chart && tc.chart.ticks ? tc.chart.ticks : []

        Item {
            id: tick
            required property var modelData
            y: tc.py(tick.modelData.y)
            width: tc.width
            height: 1

            Rectangle {
                width: parent.width
                height: 1
                color: tc.faint(tc.foreground, 0.14)
            }
            ChartText {
                objectName: "scale"
                anchors.verticalCenter: parent.verticalCenter
                x: -tc.gutter
                width: tc.gutter - Style.space(4)
                horizontalAlignment: Text.AlignRight
                text: tick.modelData.text
                tabular: true
            }
        }
    }

    // The level lines: solid hairlines, labelled at the left
    // A label sits above its line; where lines crowd (a roomy disk puts 50,
    // 30 and 15 GiB a few pixels apart) a label is drawn only when it clears
    // the one above it. The lines always draw. Pixels only, no data maths.
    readonly property real labelH: Math.ceil(axisMetrics.height) + 1
    readonly property var labelShown: {
        var out = [], lastY = -1e9;
        var lines = tc.chart ? tc.chart.lines : [];
        for (let i = 0; i < lines.length; i++) {
            let y = tc.py(lines[i].y);
            let room = y - lastY >= tc.labelH && y - tc.labelH >= 0;
            out.push(room);
            if (room)
                lastY = y;
        }
        return out;
    }

    Repeater {
        model: tc.chart ? tc.chart.lines : []

        Item {
            id: level
            required property var modelData
            required property int index
            readonly property color tint: tc.colourOf(level.modelData.colour)
            y: tc.py(level.modelData.y)
            width: tc.width

            // a line someone must find: the level's colour at 3:1, whole
            Rectangle {
                objectName: "graphic:a level's line"
                width: parent.width
                height: 1
                color: tc.graphicOf(level.tint)
            }
            ChartText {
                visible: tc.labelShown[level.index] === true
                x: Style.space(4)
                y: -implicitHeight - 1
                text: level.modelData.text
                color: tc.textOf(level.tint)
            }
        }
    }

    // Free space: one accent line, nothing filled under it (a fade there
    // lowered every level line it crossed)
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        visible: tc.points.length > 1

        ShapePath {
            strokeWidth: 1.5
            strokeColor: Commons.Color.accent
            fillColor: "transparent"
            joinStyle: ShapePath.RoundJoin
            capStyle: ShapePath.RoundCap
            PathPolyline {
                path: tc.linePath
            }
        }
    }

    readonly property var linePath: {
        var out = [];
        for (let i = 0; i < tc.points.length; i++)
            out.push(Qt.point(tc.px(tc.points[i].x), tc.py(tc.points[i].y)));
        return out;
    }

    // A single sample has no line to draw: a dot (D51).
    Rectangle {
        visible: tc.points.length === 1
        width: 5
        height: 5
        radius: 2.5
        color: Commons.Color.accent
        x: tc.points.length === 1 ? tc.px(tc.points[0].x) - 2.5 : 0
        y: tc.points.length === 1 ? tc.py(tc.points[0].y) - 2.5 : 0
    }

    // Now: the mark's point, ringed, on the last sample
    Rectangle {
        id: nowPoint
        readonly property var last: tc.points.length > 1 ? tc.points[tc.points.length - 1] : null
        visible: last !== null
        width: 9
        height: 9
        radius: 4.5
        color: tc.surface
        border.width: 2
        border.color: Commons.Color.accent
        x: last ? tc.px(last.x) - 4.5 : 0
        y: last ? tc.py(last.y) - 4.5 : 0
    }

    // No trend yet: one muted line from the engine says why (D51), under
    // the months. In the plot no place stays clear: free space may run
    // anywhere, and the levels and the scale run all across (M311).
    ChartText {
        id: noteText
        objectName: "chartNote"
        visible: text !== ""
        anchors.bottom: parent.bottom
        width: tc.width
        horizontalAlignment: Text.AlignHCenter
        text: tc.chart ? tc.chart.note_text : ""
        elide: Text.ElideRight
    }

    // The forecast: the only dotted line, to its dot and date. What is to
    // come is dotted on every chart of the card (M144)
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        visible: tc.chart !== null && tc.chart.forecast !== null

        ShapePath {
            strokeWidth: 1.5
            strokeColor: Commons.Color.accent
            strokeStyle: ShapePath.DashLine
            // round dots: in units of the 1.5 px stroke
            dashPattern: [0.7, 2.6]
            capStyle: ShapePath.RoundCap
            fillColor: "transparent"
            startX: tc.chart && tc.chart.forecast ? tc.px(tc.chart.forecast.from.x) : 0
            startY: tc.chart && tc.chart.forecast ? tc.py(tc.chart.forecast.from.y) : 0
            PathLine {
                x: tc.chart && tc.chart.forecast ? tc.px(tc.chart.forecast.to.x) : 0
                y: tc.chart && tc.chart.forecast ? tc.py(tc.chart.forecast.to.y) : 0
            }
        }
    }

    Rectangle {
        id: forecastDot
        objectName: "graphic:the forecast's point"
        visible: tc.chart !== null && tc.chart.forecast !== null && tc.chart.forecast.dot
        width: 6
        height: 6
        radius: 3
        color: tc.graphicOf(Commons.Color.urgent)
        x: tc.chart && tc.chart.forecast ? tc.px(tc.chart.forecast.to.x) - 3 : 0
        y: tc.chart && tc.chart.forecast ? tc.py(tc.chart.forecast.to.y) - 3 : 0
    }

    // The forecast's date, never on its own dotted line (M144): where,
    // is js/SpaceModel.js's
    ChartText {
        id: forecastDate
        objectName: "forecastDate"
        readonly property var forecast: tc.chart ? tc.chart.forecast : null
        readonly property var place: forecast ? Model.datePlace(tc.px(forecast.from.x), tc.py(forecast.from.y), tc.px(forecast.to.x), tc.py(forecast.to.y), implicitWidth, implicitHeight, tc.width, Style.space(4)) : ({
                "x": 0,
                "y": 0
            })
        visible: forecastDot.visible
        x: place.x
        y: place.y
        text: forecast ? forecast.label : ""
        color: tc.foreground
    }

    // The x axis: jump ticks and three month labels
    Rectangle {
        objectName: "chartAxis"
        y: tc.plotH
        width: tc.width
        height: 1
        color: tc.faint(tc.foreground, 0.12)
    }

    Repeater {
        model: tc.chart ? tc.chart.jumps : []

        Rectangle {
            required property var modelData
            x: tc.px(modelData.x)
            y: tc.plotH - Style.space(3)
            width: 1
            height: Style.space(6)
            color: tc.muted
        }
    }

    Repeater {
        model: tc.chart ? tc.chart.months : []

        ChartText {
            required property var modelData
            x: Math.max(0, Math.min(tc.width - implicitWidth, tc.px(modelData.x) - implicitWidth / 2))
            y: tc.plotH + Style.space(5)
            text: modelData.text
        }
    }

    // Hover: crosshair, a ringed dot and the point's own label
    property int hoverIndex: -1
    readonly property var hovered: hoverIndex >= 0 && hoverIndex < points.length ? points[hoverIndex] : null

    // The nearest point the engine gave, by pixel x.
    function nearest(mouseX) {
        var best = -1, bestD = 1e9;
        for (let i = 0; i < tc.points.length; i++) {
            let d = Math.abs(tc.px(tc.points[i].x) - mouseX);
            if (d < bestD) {
                bestD = d;
                best = i;
            }
        }
        return best;
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        onPositionChanged: mouse => tc.hoverIndex = tc.nearest(mouse.x)
        onExited: tc.hoverIndex = -1
    }

    Rectangle {
        visible: tc.hovered !== null
        x: tc.hovered ? Math.round(tc.px(tc.hovered.x)) : 0
        width: 1
        height: tc.plotH
        color: tc.faint(tc.foreground, 0.35)
    }

    Rectangle {
        visible: tc.hovered !== null
        width: 7
        height: 7
        radius: 3.5
        color: tc.surface
        border.width: 1.5
        border.color: tc.foreground
        x: tc.hovered ? tc.px(tc.hovered.x) - 3.5 : 0
        y: tc.hovered ? tc.py(tc.hovered.y) - 3.5 : 0
    }

    Rectangle {
        id: readout
        visible: tc.hovered !== null
        readonly property real gap: Style.space(6)
        readonly property real at: tc.hovered ? tc.px(tc.hovered.x) : 0
        width: readoutText.implicitWidth + Style.space(12)
        height: readoutText.implicitHeight + Style.space(6)
        radius: 3
        color: tc.faint(tc.foreground, 0.1)
        // right of the crosshair, or left of it near the right edge
        x: at + gap + width <= tc.width ? at + gap : at - gap - width
        y: Style.space(4)

        ChartText {
            id: readoutText
            anchors.centerIn: parent
            text: tc.hovered ? tc.hovered.label : ""
            color: tc.foreground
            tabular: true
        }
    }
}
