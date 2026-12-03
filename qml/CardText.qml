import QtQuick
import qs.Commons

// Body text on the card. Always plain text: every string is engine or file
// data, and markup-shaped data must never load anything (Screen Time TD13).
Text {
    required property var cardStyle
    property bool tabular: false
    textFormat: Text.PlainText
    color: cardStyle.foreground
    font.family: cardStyle.fontFamily
    font.pixelSize: Style.font.body
    font.features: tabular ? cardStyle.tnum : ({})
}
