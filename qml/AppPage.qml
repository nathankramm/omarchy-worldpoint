pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons

// One app, both halves (the bridge, M58): its time, its size and folders, and
// what can be done about it. Opened from any app's name: a Day, Week, Month or
// Year row, an Unused apps row. It paints one stored page (python/apps_store.py
// J5): every string is made there, "unknown" where a link is not exact. Back
// returns to exactly where the user was: the page lies over the half, whose
// own state it never touches.
Item {
    id: page

    required property var cardStyle
    // the stored page, or null
    property var doc: null
    signal backRequested
    signal actionRequested(string verb, string arg)
    // whether Disktree is installed, by the Space engine: a folder's path
    // is a link into it only then (run 7f, 24C)
    property bool disktree: false
    signal openRequested(var argv)

    readonly property var parts: page.doc ? [page.doc.time, page.doc.space] : []
    readonly property var actions: page.doc && page.doc.actions ? page.doc.actions : []
    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(6)

    width: parent ? parent.width : page.cardStyle.cardWidth
    implicitHeight: column.implicitHeight

    FontMetrics {
        id: bodyMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: Style.font.body
    }
    FontMetrics {
        id: captionMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: Style.font.caption
    }
    FontMetrics {
        id: titleMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: Style.font.subtitle
        font.bold: true
    }

    Column {
        id: column
        width: parent.width
        spacing: 0

        // the app's name, and the way back
        Item {
            width: parent.width
            height: Math.ceil(titleMetrics.height) + Style.space(6)

            CardText {
                id: title
                cardStyle: page.cardStyle
                anchors.left: parent.left
                anchors.right: back.left
                anchors.rightMargin: page.cardStyle.sideGap
                anchors.verticalCenter: parent.verticalCenter
                text: page.doc ? page.doc.title : ""
                font.pixelSize: Style.font.subtitle
                font.bold: true
                elide: Text.ElideRight
            }
            CardLink {
                id: back
                cardStyle: page.cardStyle
                anchors.right: parent.right
                anchors.baseline: title.baseline
                text: "‹ Back"
                onActivated: page.backRequested()
            }
        }

        Repeater {
            model: page.parts

            Column {
                id: part
                required property var modelData
                width: column.width
                topPadding: Style.space(8)

                CardCaption {
                    cardStyle: page.cardStyle
                    text: part.modelData.title
                    font.letterSpacing: 1.5
                    bottomPadding: Style.space(2)
                }

                Repeater {
                    model: part.modelData.rows

                    Item {
                        id: line
                        required property var modelData
                        readonly property bool hasSub: line.modelData.sub !== undefined && line.modelData.sub !== ""
                        readonly property bool opens: page.disktree && line.hasSub && line.modelData.open !== undefined && line.modelData.open.length > 0
                        width: part.width
                        height: page.rowHeight + (line.hasSub ? Math.ceil(captionMetrics.height) : 0)

                        CardText {
                            id: label
                            cardStyle: page.cardStyle
                            y: Style.space(2)
                            width: value.x - page.cardStyle.sideGap
                            text: line.modelData.label
                            color: page.cardStyle.muted
                            elide: Text.ElideRight
                        }
                        CardText {
                            id: value
                            cardStyle: page.cardStyle
                            x: parent.width - implicitWidth
                            y: label.y
                            text: line.modelData.value
                            tabular: true
                        }
                        // where it is: a folder's path or its package, cut in
                        // the middle so both ends stay readable
                        CardCaption {
                            cardStyle: page.cardStyle
                            visible: line.hasSub
                            anchors.top: label.bottom
                            width: Math.min(implicitWidth, parent.width)
                            text: line.hasSub ? line.modelData.sub : ""
                            font.underline: subArea.containsMouse
                            elide: Text.ElideMiddle

                            MouseArea {
                                id: subArea
                                anchors.fill: parent
                                enabled: line.opens
                                hoverEnabled: line.opens
                                cursorShape: line.opens ? Qt.PointingHandCursor : Qt.ArrowCursor
                                onClicked: page.openRequested(line.modelData.open)
                            }
                        }
                    }
                }

                CardCaption {
                    cardStyle: page.cardStyle
                    visible: text !== ""
                    topPadding: Style.space(3)
                    width: part.width
                    wrapMode: Text.WordWrap
                    text: part.modelData.note
                }
            }
        }

        // what can be done, each only where it can be carried out
        Row {
            visible: page.actions.length > 0
            topPadding: Style.space(12)
            spacing: Style.space(16)

            Repeater {
                model: page.actions

                CardLink {
                    required property var modelData
                    cardStyle: page.cardStyle
                    text: modelData.text
                    restColour: page.cardStyle.accentText
                    hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                    onActivated: page.actionRequested(modelData.verb, modelData.arg)
                }
            }
        }
    }
}
