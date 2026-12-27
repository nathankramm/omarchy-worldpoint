pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons

// The Ask page (M74, M80): everything the user can ask for, as rows. It
// paints the page python/catalog.py prints (bin/worldpoint ask-page): the
// header that names the user's AI, one tab's rows, the last row and the four
// tabs; and the pages a row can open inside the card: the settings, the apps
// a user keeps, and the app a task acts on, picked before the AI opens (run
// 7e, item 26). A row an AI does starts its own task; a row
// Worldpoint does itself turns into its one question in place, opens a page,
// or opens the exact-sizes setup. Only the last row opens the AI without a
// task. It paints only: every string and every value a click may ask for is
// the catalog's or the settings module's; nothing is worked out here but
// which tab, which page and which row's question is showing.
Item {
    id: ask

    required property var cardStyle
    // the page (schema 1), or null while it has not arrived
    property var doc: null
    // the current tab's id; the owner holds it
    property string tab: ""
    // the page open over the rows: "" | "settings" | "apps" | "restore" | "pick:<row>";
    // the owner holds it
    property string view: ""
    // one line while there is no page
    property string fallbackText: ""
    // the one exact-sizes row to show, as the Space engine names it (its
    // exactness.ask_row, M101); "" shows neither
    property string exactRow: ""
    // a change is under way: no second one starts
    property bool busy: false

    readonly property bool live: ask.doc !== null && ask.doc.schema === 1 && Array.isArray(ask.doc.tabs)
    readonly property var tabs: ask.live ? ask.doc.tabs : []
    readonly property var current: {
        for (let i = 0; i < ask.tabs.length; i++) {
            if (ask.tabs[i].id === ask.tab)
                return ask.tabs[i];
        }
        return ask.tabs.length > 0 ? ask.tabs[0] : null;
    }
    // PageTabs' own shape: {text, page}
    readonly property var tabLinks: ask.tabs.map(t => ({
                "text": t.text,
                "page": t.id
            }))
    readonly property var pages: ask.live && ask.doc.pages ? ask.doc.pages : null
    // the current tab's rows; one marked shown_by exactness only when the
    // engine names it
    readonly property var shownRows: ask.current ? ask.current.rows.filter(r => r.shown_by !== "exactness" || r.id === ask.exactRow) : []
    readonly property var settings: ask.pages && ask.pages.settings ? ask.pages.settings : null
    readonly property var apps: ask.pages && ask.pages.apps ? ask.pages.apps : null
    // a list whose rows are each a question in place: the apps a user keeps,
    // or the backups to restore (M173), one shape
    readonly property var listPage: ask.view === "apps" ? ask.apps : (ask.view === "restore" && ask.pages && ask.pages.restore ? ask.pages.restore : null)
    // the row whose app is being picked, and its list
    readonly property string picking: ask.view.startsWith("pick:") ? ask.view.slice(5) : ""
    readonly property var pick: ask.picking !== "" && ask.pages && ask.pages.picks ? (ask.pages.picks[ask.picking] || null) : null
    // the row whose question shows in its place ("" = none): one at a time
    property string asking: ""
    onViewChanged: ask.asking = ""
    onTabChanged: ask.asking = ""
    // M217: a question takes no answer in its first moment. The second
    // click of a double click lands where its yes has just appeared, and
    // would answer it before it was read.
    property bool armed: false
    onAskingChanged: {
        ask.armed = false;
        if (ask.asking !== "")
            armTimer.restart();
        else
            armTimer.stop();
    }
    Timer {
        id: armTimer
        // the time in which a second click still makes a double click
        interval: 400
        onTriggered: ask.armed = true
    }

    signal tabChosen(string tab)
    signal viewChosen(string view)
    // a row an AI does: its task's id
    signal rowActivated(string task)
    // a row an AI does, with the app picked for it (`app:<id>`)
    signal pickActivated(string task, string argument)
    // the last row: the AI, with the report and no task
    signal elseActivated
    // the exact-sizes setup the Space half has
    signal setupRequested
    // a row Worldpoint does itself, after its yes: `worldpoint do <what> …`
    signal ownRequested(string what, string argument, string second)

    FontMetrics {
        id: bodyMetrics
        font.family: ask.cardStyle.fontFamily
        font.pixelSize: Style.font.body
    }
    FontMetrics {
        id: controlMetrics
        font.family: ask.cardStyle.fontFamily
        font.pixelSize: ask.cardStyle.controlSize
    }
    FontMetrics {
        id: noteMetrics
        font.family: ask.cardStyle.fontFamily
        font.pixelSize: ask.cardStyle.noteSize
    }
    // a Space page's row height, so the pages read as one card
    readonly property int rowHeight: Math.ceil(bodyMetrics.height) + Style.space(7)

    // One row: its words and what a click does. While it is asked, the row
    // is its question, with the two answers at the right.
    component AskRow: Item {
        id: row
        property string rowId: ""
        property string label: ""
        // at the right: a word of its own ("Never suggest", a size), or
        // "›" on a row that opens a page of the card. A row that starts
        // its task or asks its question carries none: the whole row is the
        // target, and it says so with the fill under the pointer.
        property string action: "›"
        property bool opensPage: false
        // its group's name, over the group's first row ("" on the others)
        property string sectionName: ""
        readonly property real nameHeight: row.sectionName !== "" ? Math.ceil(noteMetrics.height) + Style.space(8) : 0
        property string question: ""
        property string yes: ""
        property string no: ""
        readonly property bool asked: row.question !== "" && ask.asking === row.rowId
        signal opened
        signal confirmed
        width: parent ? parent.width : 0
        height: ask.rowHeight + row.nameHeight

        CardCaption {
            objectName: "sectionName"
            cardStyle: ask.cardStyle
            visible: row.sectionName !== ""
            y: row.nameHeight - implicitHeight - Style.space(1)
            text: row.sectionName
            font.bold: true
        }
        // under the pointer the row is filled: it is one target
        Rectangle {
            visible: rowArea.containsMouse && !row.asked
            anchors.fill: rowArea
            anchors.leftMargin: -Style.space(6)
            anchors.rightMargin: -Style.space(6)
            radius: 2
            color: ask.cardStyle.hoverFill
        }
        CardText {
            cardStyle: ask.cardStyle
            anchors.verticalCenter: rowArea.verticalCenter
            width: Math.min(implicitWidth, rowRight.x - ask.cardStyle.sideGap)
            text: row.asked ? row.question : row.label
            elide: Text.ElideRight
        }
        Row {
            id: rowRight
            x: parent.width - width
            anchors.verticalCenter: rowArea.verticalCenter
            spacing: row.asked ? ask.cardStyle.tabGap : Style.space(6)

            CardText {
                cardStyle: ask.cardStyle
                visible: !row.asked && (row.action !== "›" || row.opensPage)
                text: row.action
                font.pixelSize: row.action !== "›" ? Style.font.caption : Style.font.body
                color: rowArea.containsMouse ? ask.cardStyle.accentText : ask.cardStyle.muted
            }
            CardLink {
                cardStyle: ask.cardStyle
                visible: row.asked
                anchors.verticalCenter: parent.verticalCenter
                text: row.yes
                action: true
                clickable: row.asked && !ask.busy
                onActivated: {
                    if (!ask.armed)
                        return;
                    ask.asking = "";
                    row.confirmed();
                }
            }
            // the two answers are set apart by room, as tabs are
            CardLink {
                cardStyle: ask.cardStyle
                visible: row.asked
                anchors.verticalCenter: parent.verticalCenter
                text: row.no
                action: true
                clickable: row.asked
                onActivated: {
                    if (ask.armed)
                        ask.asking = "";
                }
            }
        }
        MouseArea {
            id: rowArea
            // the row itself, under its group's name
            y: row.nameHeight
            width: parent.width
            height: ask.rowHeight
            // the question's own links take the clicks while it is asked
            enabled: !row.asked
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                if (row.question !== "")
                    ask.asking = row.rowId;
                else
                    row.opened();
            }
        }
    }

    // A page's head: its title, and the way back to the rows.
    component PageHead: CardSubHead {
        cardStyle: ask.cardStyle
        back: ask.live && ask.doc.back ? ask.doc.back : ""
        onBackRequested: ask.viewChosen("")
    }

    CardText {
        cardStyle: ask.cardStyle
        visible: !ask.live
        width: parent.width
        text: ask.fallbackText
        elide: Text.ElideRight
    }

    // ---- the rows ----------------------------------------------------------
    Column {
        id: list
        visible: ask.live && ask.view === ""
        width: parent.width

        CardCaption {
            cardStyle: ask.cardStyle
            width: parent.width
            bottomPadding: ask.live && ask.doc.hint !== "" ? 0 : Style.space(6)
            text: ask.live ? ask.doc.header : ""
            elide: Text.ElideRight
        }
        // with no AI chosen: where to choose one
        CardCaption {
            cardStyle: ask.cardStyle
            visible: text !== ""
            width: parent.width
            bottomPadding: Style.space(6)
            text: ask.live ? ask.doc.hint : ""
            elide: Text.ElideRight
        }

        Repeater {
            model: ask.shownRows

            AskRow {
                id: task
                required property var modelData
                // by its id: the delegate's modelData is a copy of the row,
                // and `index` reads 0 beside a required modelData
                readonly property int place: ask.shownRows.findIndex(r => r.id === task.modelData.id)
                // the first row of its group: the questions, then the jobs
                sectionName: task.place === 0 || (task.place > 0 && ask.shownRows[task.place - 1].group !== task.modelData.group) ? task.modelData.group : ""
                opensPage: task.modelData.kind === "page" || task.modelData.kind === "pick" || task.modelData.kind === "setup"
                rowId: task.modelData.id
                label: task.modelData.text
                question: task.modelData.kind === "confirm" ? task.modelData.question : ""
                yes: task.modelData.kind === "confirm" ? task.modelData.yes : ""
                no: task.modelData.kind === "confirm" ? task.modelData.no : ""
                onOpened: {
                    if (task.modelData.kind === "page" || task.modelData.kind === "pick")
                        ask.viewChosen(task.modelData.page);
                    else if (task.modelData.kind === "setup")
                        ask.setupRequested();
                    else
                        ask.rowActivated(task.modelData.id);
                }
                onConfirmed: ask.ownRequested(task.modelData.id, "", "")
            }
        }

        Item {
            width: list.width
            height: ask.rowHeight

            CardLink {
                cardStyle: ask.cardStyle
                anchors.verticalCenter: parent.verticalCenter
                text: ask.live ? ask.doc.last : ""
                restColour: ask.cardStyle.accentText
                onActivated: ask.elseActivated()
            }
        }
    }

    // ---- the settings (python/settings.py): a switch for each yes or no,
    //      − and + for each number; a step that is not allowed is not offered
    Column {
        id: settingsView
        visible: ask.live && ask.view === "settings" && ask.settings !== null
        width: parent.width

        PageHead {
            title: ask.settings ? ask.settings.title : ""
        }

        // Lines out of order (set so in Omarchy's own settings, which knows
        // each range and not the order): the Space page's own warning, above
        // the rows, in the engine's words (M232). A page from a Service
        // loaded before this field has none, and paints none.
        Column {
            id: outOfOrder
            readonly property string fact: ask.settings && ask.settings.warning_title ? ask.settings.warning_title : ""
            visible: outOfOrder.fact !== ""
            width: parent.width
            bottomPadding: Style.space(4)
            spacing: Style.space(2)

            CardText {
                objectName: "warningFact"
                cardStyle: ask.cardStyle
                width: parent.width
                text: outOfOrder.fact
                font.pixelSize: ask.cardStyle.titleSize
                font.bold: true
                elide: Text.ElideRight
            }
            CardText {
                objectName: "warningMeaning"
                cardStyle: ask.cardStyle
                width: parent.width
                text: ask.settings && ask.settings.warning_text ? ask.settings.warning_text : ""
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }

        Repeater {
            model: ask.settings ? ask.settings.rows : []

            Column {
                id: setting
                required property var modelData
                readonly property bool number: setting.modelData.kind === "number"
                width: settingsView.width

                Item {
                    width: parent.width
                    height: ask.rowHeight

                    CardText {
                        cardStyle: ask.cardStyle
                        anchors.verticalCenter: parent.verticalCenter
                        width: Math.min(implicitWidth, settingRight.x - ask.cardStyle.sideGap)
                        text: setting.modelData.label
                        elide: Text.ElideRight
                    }
                    Row {
                        id: settingRight
                        x: parent.width - width
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: Style.space(8)

                        CardLink {
                            cardStyle: ask.cardStyle
                            visible: setting.number
                            anchors.verticalCenter: parent.verticalCenter
                            text: "−"
                            font.pixelSize: Style.font.body
                            clickable: setting.number && setting.modelData.minus !== "" && !ask.busy
                            opacity: setting.number && setting.modelData.minus !== "" ? 1 : 0
                            restColour: ask.cardStyle.accentText
                            onActivated: ask.ownRequested("set", setting.modelData.key, "minus")
                        }
                        CardText {
                            cardStyle: ask.cardStyle
                            anchors.verticalCenter: parent.verticalCenter
                            width: setting.number ? Math.max(implicitWidth, Style.space(30)) : implicitWidth
                            horizontalAlignment: Text.AlignHCenter
                            text: setting.modelData.value_text
                            tabular: true
                        }
                        CardLink {
                            cardStyle: ask.cardStyle
                            visible: setting.number
                            anchors.verticalCenter: parent.verticalCenter
                            text: "+"
                            font.pixelSize: Style.font.body
                            clickable: setting.number && setting.modelData.plus !== "" && !ask.busy
                            opacity: setting.number && setting.modelData.plus !== "" ? 1 : 0
                            restColour: ask.cardStyle.accentText
                            onActivated: ask.ownRequested("set", setting.modelData.key, "plus")
                        }
                        // a switch: its place says on or off, and the word beside it does too
                        Rectangle {
                            visible: !setting.number
                            anchors.verticalCenter: parent.verticalCenter
                            width: Style.space(26)
                            height: Style.space(14)
                            radius: height / 2
                            color: setting.modelData.on === true ? Commons.Color.accent : ask.cardStyle.barColor

                            Rectangle {
                                width: Style.space(10)
                                height: width
                                radius: width / 2
                                y: Style.space(2)
                                x: setting.modelData.on === true ? parent.width - width - Style.space(2) : Style.space(2)
                                color: ask.cardStyle.surface
                            }
                            MouseArea {
                                anchors.fill: parent
                                anchors.margins: -Style.space(4)
                                enabled: !setting.number && !ask.busy
                                cursorShape: Qt.PointingHandCursor
                                onClicked: ask.ownRequested("set", setting.modelData.key, "toggle")
                            }
                        }
                    }
                }
                CardCaption {
                    cardStyle: ask.cardStyle
                    visible: text !== ""
                    width: parent.width
                    bottomPadding: Style.space(2)
                    text: setting.modelData.note
                    elide: Text.ElideRight
                }
            }
        }

        CardCaption {
            cardStyle: ask.cardStyle
            width: parent.width
            topPadding: Style.space(6)
            text: ask.settings ? ask.settings.note : ""
            elide: Text.ElideRight
        }
    }

    // ---- the apps a user keeps (Unused apps' stored result): each row is
    //      its question, a kept app's the undo; and the backups to restore
    Column {
        id: appsView
        visible: ask.live && ask.listPage !== null
        width: parent.width

        PageHead {
            title: ask.listPage ? ask.listPage.title : ""
        }
        CardCaption {
            cardStyle: ask.cardStyle
            width: parent.width
            bottomPadding: Style.space(6)
            text: ask.listPage ? ask.listPage.intro : ""
            elide: Text.ElideRight
        }
        CardText {
            cardStyle: ask.cardStyle
            visible: text !== ""
            width: parent.width
            color: ask.cardStyle.muted
            text: ask.listPage ? ask.listPage.empty_text : ""
            elide: Text.ElideRight
        }

        Repeater {
            model: ask.listPage ? ask.listPage.rows : []

            AskRow {
                id: app
                required property var modelData
                rowId: app.modelData.key
                label: app.modelData.name
                action: app.modelData.action
                question: app.modelData.question
                yes: app.modelData.yes
                no: app.modelData.no
                onConfirmed: ask.ownRequested(app.modelData.verb, app.modelData.key, "")
            }
        }
    }

    // ---- the app a task acts on (python/catalog.py picks_page): a tap
    //      starts the task with that app, so its plan is written before the
    //      AI opens; "Another app" starts it with none, and the AI asks
    Column {
        id: pickView
        visible: ask.live && ask.pick !== null
        width: parent.width

        PageHead {
            title: ask.pick ? ask.pick.title : ""
        }
        CardCaption {
            cardStyle: ask.cardStyle
            width: parent.width
            bottomPadding: Style.space(6)
            text: ask.pick ? ask.pick.intro : ""
            elide: Text.ElideRight
        }
        CardText {
            cardStyle: ask.cardStyle
            visible: text !== ""
            width: parent.width
            color: ask.cardStyle.muted
            text: ask.pick ? ask.pick.empty_text : ""
            elide: Text.ElideRight
        }

        Repeater {
            model: ask.pick ? ask.pick.rows : []

            AskRow {
                id: picked
                required property var modelData
                rowId: picked.modelData.key
                label: picked.modelData.name
                action: picked.modelData.action
                onOpened: ask.pickActivated(ask.picking, picked.modelData.key)
            }
        }

        Item {
            width: pickView.width
            height: ask.rowHeight

            CardLink {
                cardStyle: ask.cardStyle
                anchors.verticalCenter: parent.verticalCenter
                text: ask.pick ? ask.pick.another : ""
                restColour: ask.cardStyle.accentText
                onActivated: ask.rowActivated(ask.picking)
            }
        }
    }

    // the page's tabs, pinned at the foot of the body as Space's are
    Column {
        visible: ask.live && ask.view === ""
        width: parent.width
        y: ask.height - implicitHeight

        CardDivider {
            cardStyle: ask.cardStyle
            line: false
        }
        Item {
            width: parent.width
            height: Style.space(8) + Math.ceil(controlMetrics.height) + ask.cardStyle.tabsFoot

            PageTabs {
                cardStyle: ask.cardStyle
                role: "pageTab"
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.bottomMargin: ask.cardStyle.tabsFoot
                tabs: ask.tabLinks
                current: ask.current ? ask.current.id : ""
                onChosen: page => ask.tabChosen(page)
            }
        }
    }
}
