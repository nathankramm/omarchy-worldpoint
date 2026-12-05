import QtQuick
import QtQuick.Shapes
import qs.Commons
import qs.Commons as Commons

// A page with nothing on it yet (M145): the mark as a line drawing, and
// one sentence, the engine's, saying what will appear. The drawing is the
// bar's light cone in 1 px lines with the point at now ringed, as it is on
// the charts.
Item {
    id: empty

    required property var cardStyle
    property string text: ""
    readonly property int markSize: Style.space(48)

    width: parent ? parent.width : empty.cardStyle.cardWidth
    height: empty.markSize

    Item {
        id: drawing
        objectName: "emptyMark"
        width: empty.markSize
        height: empty.markSize

        Shape {
            width: 48
            height: 48
            scale: empty.markSize / 48
            transformOrigin: Item.TopLeft
            preferredRendererType: Shape.CurveRenderer

            ShapePath {
                strokeColor: empty.cardStyle.muted
                strokeWidth: 1
                fillColor: "transparent"
                capStyle: ShapePath.RoundCap
                // the two bars, and the cone's lines through the point
                PathSvg {
                    path: "M8 6.5H40M8 41.5H40M8 6.5L40 41.5M40 6.5L8 41.5"
                }
            }
        }
        Rectangle {
            anchors.centerIn: parent
            width: 9
            height: 9
            radius: 4.5
            color: empty.cardStyle.surface
            border.width: 1.5
            border.color: Commons.Color.accent
        }
    }

    CardText {
        objectName: "emptyText"
        cardStyle: empty.cardStyle
        anchors.left: drawing.right
        anchors.leftMargin: empty.cardStyle.sideGap
        anchors.right: parent.right
        anchors.verticalCenter: drawing.verticalCenter
        text: empty.text
        wrapMode: Text.WordWrap
        maximumLineCount: 3
        elide: Text.ElideRight
    }
}
