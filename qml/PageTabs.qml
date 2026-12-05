pragma ComponentBehavior: Bound
import QtQuick

// A row of tabs, set apart by room and no dot: the current one bold and
// underlined. One copy for the card's switches (Time, Space, Ask; the Ask
// page's tabs). `tabs` is [{text, page}]; a click asks the owner.
Row {
    id: switcher
    required property var cardStyle
    property var tabs: []
    property string current: ""
    signal chosen(string page)
    // which tabs these are, for the renders' checks ("pageTab": a page's
    // own tabs, held to one height on every page)
    property string role: ""
    spacing: switcher.cardStyle.tabGap

    Repeater {
        model: switcher.tabs

        CardLink {
            id: tab
            required property var modelData
            objectName: switcher.role
            cardStyle: switcher.cardStyle
            text: tab.modelData.text
            active: switcher.current === tab.modelData.page
            onActivated: switcher.chosen(tab.modelData.page)
        }
    }
}
