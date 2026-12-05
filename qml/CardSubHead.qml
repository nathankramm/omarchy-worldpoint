import QtQuick

// A sub-page's head, one for every page that lies over another (an app's
// page, Unused apps, Caches by app, a What now panel, the Ask page's own
// pages): its title in the title size, an optional note beside it, and the
// way back at the right, always in the same place. tools/render.py holds
// the title to one size and Back to one place in every scene.
Item {
    id: head

    required property var cardStyle
    property string title: ""
    // a few quiet words after the title (a panel's "what now")
    property string note: ""
    // the way back, in the owner's words ("‹ Back", "‹ Cleanup")
    property string back: ""
    signal backRequested

    width: parent ? parent.width : head.cardStyle.cardWidth
    height: head.cardStyle.subHeadHeight

    CardText {
        id: headTitle
        objectName: "subTitle"
        cardStyle: head.cardStyle
        anchors.verticalCenter: parent.verticalCenter
        width: Math.min(implicitWidth, headBack.x - head.cardStyle.sideGap)
        text: head.title
        font.pixelSize: head.cardStyle.titleSize
        font.bold: true
        elide: Text.ElideRight
    }
    CardCaption {
        cardStyle: head.cardStyle
        visible: text !== ""
        anchors.left: headTitle.right
        anchors.leftMargin: head.cardStyle.sideGap / 2
        anchors.baseline: headTitle.baseline
        width: Math.max(0, Math.min(implicitWidth, headBack.x - head.cardStyle.sideGap - x))
        text: head.note
        elide: Text.ElideRight
    }
    CardLink {
        id: headBack
        objectName: "back"
        cardStyle: head.cardStyle
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        text: head.back
        restColour: head.cardStyle.accentText
        onActivated: head.backRequested()
    }
}
