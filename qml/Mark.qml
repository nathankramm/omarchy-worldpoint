pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import "../js/Mark.js" as Mark

// The Worldpoint mark, the light cone (W2d), in one bar slot (blueprint §2;
// M43). js/Mark.js decides what is drawn: at scale 1.5 the h24 map and at 1
// the h16 map, one whole physical pixel per cell with anti-aliasing off; at
// any other scale the vector with its diagonals cut flush (round 4, slot 2),
// every part a fill (M46).
// The canvas is moved onto the physical pixel grid, or the hand-placed pixels
// would land between two of them and blur.
Item {
    id: mark

    // the foreground the bar paints its icons with
    required property color color
    // the output's scale as Hyprland reports it; 0 while unknown
    required property real outputScale
    // Style.bar.iconCanvas: the vector's size in logical px
    required property real canvasSize

    readonly property string kind: Mark.kindFor(mark.outputScale)
    readonly property var cells: Mark.cellsOf(mark.kind)
    readonly property int mapSize: Mark.mapFor(mark.kind).length
    // the map is one physical pixel per cell, so its logical size follows the scale
    readonly property real drawnSize: mark.mapSize > 0 ? mark.mapSize / mark.outputScale : mark.canvasSize
    readonly property color half: Qt.rgba(mark.color.r, mark.color.g, mark.color.b, Mark.HALF_OPACITY)

    // The slot's position in the window. Reading every ancestor's x and y makes
    // this binding run again whenever one of them moves, with no timer.
    readonly property point origin: {
        let x = 0;
        let y = 0;
        let item = mark;
        while (item) {
            x += item.x;
            y += item.y;
            item = item.parent;
        }
        return Qt.point(x, y);
    }

    Item {
        id: canvas
        width: mark.drawnSize
        height: mark.drawnSize
        x: Mark.snap(mark.origin.x, (mark.width - mark.drawnSize) / 2, mark.outputScale)
        y: Mark.snap(mark.origin.y, (mark.height - mark.drawnSize) / 2, mark.outputScale)

        // hand-placed: one physical pixel per cell, no anti-aliasing, no layer
        Repeater {
            model: mark.cells
            Rectangle {
                required property var modelData
                antialiasing: false
                x: modelData.x / mark.outputScale
                y: modelData.y / mark.outputScale
                width: 1 / mark.outputScale
                height: 1 / mark.outputScale
                color: modelData.half ? mark.half : mark.color
            }
        }

        // the vector: the bars, the flush-cut diagonals and the dot, all as
        // smooth fills with no layer (M46)
        Shape {
            visible: mark.kind === "vector"
            width: 24
            height: 24
            scale: mark.canvasSize / 24
            transformOrigin: Item.TopLeft
            preferredRendererType: Shape.CurveRenderer
            antialiasing: true
            // the bars apart: they overlap the diagonals' ends, which in one
            // path would cut holes there
            ShapePath {
                strokeColor: "transparent"
                strokeWidth: 0
                fillColor: mark.color
                PathSvg {
                    path: Mark.BARS
                }
            }
            ShapePath {
                strokeColor: "transparent"
                strokeWidth: 0
                fillColor: mark.color
                PathSvg {
                    path: Mark.FLUSH_DIAGONALS.join("") + Mark.DOT
                }
            }
        }
    }
}
