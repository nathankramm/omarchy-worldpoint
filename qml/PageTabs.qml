pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons

// A row of tabs, "A · B · C": the current one bold and underlined. One copy
// for every switch on the card (Time · Space; Day · Week · Month · Year;
// Usage · Cleanup · Trend). `tabs` is [{text, page}]; a click asks the owner.
Row {
    id: tabs
    required property var cardStyle
    property var tabs: []
    property string current: ""
    signal chosen(string page)
    spacing: Style.space(6)

    Repeater {
        model: tabs.tabs

        Row {
            id: tab
            required property var modelData
            required property int index
            spacing: Style.space(6)

            CardCaption {
                cardStyle: tabs.cardStyle
                visible: tab.index > 0
                text: "·"
            }
            CardLink {
                cardStyle: tabs.cardStyle
                text: tab.modelData.text
                active: tabs.current === tab.modelData.page
                onActivated: tabs.chosen(tab.modelData.page)
            }
        }
    }
}
