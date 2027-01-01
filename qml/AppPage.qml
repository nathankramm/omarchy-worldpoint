pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "../js/SpaceModel.js" as SpaceModel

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
    // the keys whose Keep was clicked and is still being stored (M313)
    property var keeping: []
    // whether Disktree is installed, by the Space engine: a folder's path
    // is a link into it only then (run 7f, 24C)
    property bool disktree: false
    signal openRequested(var argv)
    // the Time half's period (M163): the time part for it, and a choice
    // here is the half's; a page stored before 0.9.7 has only this week's
    property string period: ""
    signal periodChosen(string page)
    readonly property bool hasPeriods: page.doc !== null && page.doc.times !== undefined && page.doc.times[page.period] !== undefined

    readonly property var parts: page.doc ? [page.hasPeriods ? page.doc.times[page.period] : page.doc.time, page.doc.space] : []
    readonly property var actions: page.doc && page.doc.actions ? page.doc.actions : []
    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(6)

    width: parent ? parent.width : page.cardStyle.cardWidth
    implicitHeight: column.implicitHeight + (page.hasPeriods ? periodFoot.implicitHeight : 0)

    FontMetrics {
        id: bodyMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: Style.font.body
    }
    // a row's second line is a link where Disktree is installed: the
    // control size's height either way, so the page does not move with it
    FontMetrics {
        id: controlMetrics
        font.family: page.cardStyle.fontFamily
        font.pixelSize: page.cardStyle.controlSize
    }

    Column {
        id: column
        width: parent.width
        spacing: 0

        // the app's name, and the way back
        CardSubHead {
            cardStyle: page.cardStyle
            title: page.doc ? page.doc.title : ""
            back: "‹ Back"
            onBackRequested: page.backRequested()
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
                    objectName: "sectionName"
                    text: part.modelData.title
                    font.bold: true
                    bottomPadding: Style.space(2)
                }

                Repeater {
                    model: part.modelData.rows

                    Item {
                        id: line
                        required property var modelData
                        readonly property bool hasSub: line.modelData.sub !== undefined && line.modelData.sub !== ""
                        readonly property bool opens: page.disktree && line.hasSub && SpaceModel.opensDisktree(line.modelData.open)
                        width: part.width
                        height: page.rowHeight + (line.hasSub ? Math.ceil(controlMetrics.height) : 0)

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
                            // a link is the control size; a note stays a note
                            font.pixelSize: line.opens ? page.cardStyle.controlSize : page.cardStyle.noteSize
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
                    id: act
                    required property var modelData
                    // a Keep still being stored says so in its place (M313)
                    readonly property bool busy: act.modelData.verb === "keep" && page.keeping.indexOf(act.modelData.arg) >= 0
                    cardStyle: page.cardStyle
                    text: act.busy ? "Keeping…" : act.modelData.text
                    clickable: !act.busy
                    // Keep is done here; the two others open the AI
                    action: act.modelData.verb === "keep" && !act.busy
                    restColour: act.busy ? page.cardStyle.muted : page.cardStyle.accentText
                    hoverColour: Qt.lighter(Commons.Color.accent, 1.08)
                    onActivated: page.actionRequested(act.modelData.verb, act.modelData.arg)
                }
            }
        }
    }

    PeriodFoot {
        id: periodFoot
        visible: page.hasPeriods
        y: page.height - implicitHeight
        cardStyle: page.cardStyle
        current: page.period
        onChosen: choice => page.periodChosen(choice)
    }
}
