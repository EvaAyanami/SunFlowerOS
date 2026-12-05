import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Sunflower
import Sunflower.Native

SfAppWindow {
    id: win
    appName: Tr.app_learning
    appSubtitle: Tr.welcome_app_sub
    appGlyph: "✎"
    queue: actions
    readonly property var courses: learn.courses
    readonly property var st: learn.stats
    pages: {
        var out = [{ label: Tr.learn_nav_home, glyph: "✿" }]
        for (var i = 0; i < courses.length; i++)
            out.push({ label: courses[i].title, glyph: courses[i].glyph, header: i === 0 ? Tr.learn_nav_courses : undefined })
        return out
    }
    SfConfirm { id: confirm }

    // Bloc de code / terminal (toujours sombre, comme un vrai terminal).
    component CodeBlock: Rectangle {
        property alias text: codeText.text
        Layout.fillWidth: true
        implicitHeight: codeText.implicitHeight + 24
        radius: Theme.radiusMd
        color: Theme.highContrast ? "#000000" : "#1B1E24"
        border.width: Theme.borderWidth
        border.color: Theme.highContrast ? Theme.border : "transparent"
        TextEdit {
            id: codeText
            x: 14; y: 12
            width: parent.width - 28
            readOnly: true
            selectByMouse: true
            wrapMode: TextEdit.Wrap
            color: "#E9E6DF"
            selectionColor: "#5A4300"
            font.family: Theme.mono
            font.pixelSize: Theme.fSmall
        }
    }

    // 0 — Accueil ---------------------------------------------------------------------------------
    SfPage {
        title: Tr.learn_home_title
        subtitle: Tr.learn_home_sub
        SfBanner { visible: learn.errors !== ""; tone: "danger"; text: Tr.learn_course_errors.arg(learn.errors) }
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.sp(4)
            Repeater {
                model: [{ v: win.st.xp, l: Tr.learn_xp }, { v: win.st.lessonsDone + " / " + win.st.lessonsTotal, l: Tr.learn_lessons_done },
                        { v: win.st.badges ? win.st.badges.filter(function (b) { return b.earned }).length : 0, l: Tr.learn_badges }]
                SfCard {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    SfLabel { text: String(modelData.v); variant: "display"; color: Theme.accentText }
                    SfLabel { text: modelData.l; variant: "muted" }
                }
            }
        }
        SfBanner { tone: "info"; glyph: "✓"; text: Tr.learn_safe_note }

        SfLabel { text: Tr.learn_nav_courses; variant: "title"; Layout.topMargin: 4 }
        GridLayout {
            Layout.fillWidth: true
            columns: width > 700 ? 2 : 1
            columnSpacing: Theme.sp(4)
            rowSpacing: Theme.sp(4)
            Repeater {
                model: win.courses
                SfCard {
                    id: cc
                    required property var modelData
                    required property int index
                    readonly property int done: win.st.perCourse ? win.st.perCourse[modelData.id] || 0 : 0
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.fillHeight: true
                    title: modelData.title
                    glyph: modelData.glyph
                    SfLabel { text: cc.modelData.description; variant: "muted"; Layout.fillWidth: true }
                    Item { Layout.fillHeight: true }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        SfProgress { Layout.fillWidth: true; value: cc.done / Math.max(1, cc.modelData.lessons.length) }
                        SfLabel { text: Tr.learn_progress.arg(cc.done).arg(cc.modelData.lessons.length); variant: "caption" }
                        SfButton {
                            compact: true
                            variant: cc.done === 0 ? "primary" : "secondary"
                            text: cc.done === 0 ? Tr.learn_start : cc.done === cc.modelData.lessons.length ? Tr.learn_review : Tr.learn_continue
                            onClicked: win.currentPage = cc.index + 1
                        }
                    }
                }
            }
        }

        SfLabel { text: Tr.learn_badges; variant: "title"; Layout.topMargin: 4 }
        Flow {
            Layout.fillWidth: true
            spacing: Theme.sp(3)
            Repeater {
                model: win.st.badges || []
                Rectangle {
                    required property var modelData
                    width: 200; height: 70
                    radius: Theme.radiusLg
                    color: modelData.earned ? Theme.accentSoft : Theme.surface
                    border.width: Theme.borderWidth
                    border.color: modelData.earned ? Theme.soft(Theme.accent, 0.6) : Theme.border
                    opacity: modelData.earned ? 1 : 0.6
                    Accessible.role: Accessible.StaticText
                    Accessible.name: modelData.title + (modelData.earned ? "" : " — " + Tr.learn_badge_locked)
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10
                        Text { text: modelData.earned ? "★" : "☆"; font.pixelSize: 22; color: modelData.earned ? Theme.accentText : Theme.textMuted }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            SfLabel { text: modelData.title; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                            SfLabel { text: modelData.desc; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideRight; maximumLineCount: 2 }
                        }
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            SfLabel { text: Tr.learn_progress_file.arg(learn.progressFile); variant: "caption"; Layout.fillWidth: true }
            SfButton {
                compact: true; variant: "ghost"; text: Tr.learn_reset
                onClicked: confirm.ask(Tr.learn_reset_title, Tr.learn_reset_text, function () { learn.reset() })
            }
        }
    }

    // 1…n — un cours par page -----------------------------------------------------------------
    Repeater {
        model: win.courses.length
        SfPage {
            id: page
            required property int index
            objectName: "course_" + index
            readonly property var course: win.courses[index]
            property int lessonIdx: -1
            readonly property var lesson: lessonIdx >= 0 && course ? course.lessons[lessonIdx] : null
            property var log: []
            property var quiz: ({})
            property string feedback: ""
            property string feedbackTone: "info"
            property bool showHint: false
            property bool showSolution: false
            onLessonIdxChanged: { log = []; quiz = {}; feedback = ""; showHint = false; showSolution = false; termIn.text = ""; aiQ.text = "" }
            title: lesson ? lesson.title : (course ? course.title : "")
            subtitle: lesson ? Tr.learn_lesson_of.arg(lessonIdx + 1).arg(course.lessons.length).arg(course.title) : (course ? course.description : "")
            headerExtra: [
                SfButton { visible: page.lesson !== null; compact: true; text: Tr.learn_back; onClicked: page.lessonIdx = -1 },
                SfButton {
                    visible: page.lesson !== null && page.lessonIdx < page.course.lessons.length - 1
                    compact: true; variant: "primary"; text: Tr.learn_next
                    onClicked: page.lessonIdx++
                }
            ]
            function run() {
                var r = learn.submit(course.id, lesson.id, termIn.text)
                if (r.status === "empty") return
                log = log.concat([{ cmd: termIn.text.trim(), r: r }])
                feedback = r.explain
                feedbackTone = r.status === "ok" ? "success" : r.status === "danger" ? "danger" : r.status === "mistake" ? "warning" : "info"
                termIn.text = ""
            }

            // Liste des leçons
            SfCard {
                visible: page.lesson === null
                padding: 8
                spacing: 2
                Repeater {
                    model: page.course ? page.course.lessons : []
                    ItemDelegate {
                        id: row
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        implicitHeight: 58
                        hoverEnabled: true
                        onClicked: page.lessonIdx = index
                        Accessible.name: modelData.title
                        background: Rectangle { radius: Theme.radiusMd; color: row.down ? Theme.pressed : row.hovered || row.visualFocus ? Theme.hover : "transparent" }
                        contentItem: RowLayout {
                            spacing: 12
                            Rectangle {
                                width: 30; height: 30; radius: 15
                                color: row.modelData.done ? Theme.soft(Theme.success, 0.18) : Theme.surfaceAlt
                                Text { anchors.centerIn: parent; text: row.modelData.done ? "✓" : String(row.index + 1); color: row.modelData.done ? Theme.success : Theme.textMuted; font.pixelSize: Theme.fBody; font.weight: Font.DemiBold }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                SfLabel { text: row.modelData.title; font.weight: Font.Medium; Layout.fillWidth: true }
                                SfLabel { text: row.modelData.prompt; variant: "caption"; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                            }
                            SfBadge {
                                text: row.modelData.done ? Tr.learn_done : row.modelData.exerciseDone ? Tr.learn_quiz_left : Tr.learn_todo
                                tone: row.modelData.done ? "success" : row.modelData.exerciseDone ? "info" : "neutral"
                            }
                            Text { text: "›"; color: Theme.textMuted; font.pixelSize: 18 }
                        }
                    }
                }
            }

            // Leçon : explication
            SfCard {
                visible: page.lesson !== null
                title: Tr.learn_explanation
                glyph: "i"
                SfLabel { text: page.lesson ? page.lesson.explanation : ""; Layout.fillWidth: true; lineHeight: 1.15 }
                SfLabel { text: Tr.learn_example; variant: "caption"; font.weight: Font.DemiBold }
                CodeBlock { text: page.lesson ? page.lesson.example : "" }
            }

            // Exercice simulé
            SfCard {
                visible: page.lesson !== null
                title: Tr.learn_exercise
                subtitle: page.lesson ? page.lesson.prompt : ""
                glyph: page.lesson && page.lesson.kind === "python" ? "π" : "›_"
                headerExtra: SfBadge { tone: page.lesson && page.lesson.exerciseDone ? "success" : "info"; text: page.lesson && page.lesson.exerciseDone ? Tr.learn_exercise_ok : Tr.learn_simulated }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: termCol.implicitHeight + 24
                    radius: Theme.radiusMd
                    color: Theme.highContrast ? "#000000" : "#1B1E24"
                    border.width: Theme.borderWidth
                    border.color: termIn.activeFocus ? Theme.focus : (Theme.highContrast ? Theme.border : "transparent")
                    ColumnLayout {
                        id: termCol
                        x: 14; y: 12
                        width: parent.width - 28
                        spacing: 4
                        Repeater {
                            model: page.log
                            ColumnLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 2
                                Text {
                                    Layout.fillWidth: true
                                    text: (page.lesson.kind === "python" ? ">>> " : "eleve@sunflower:~$ ") + modelData.cmd
                                    color: "#E9E6DF"; font.family: Theme.mono; font.pixelSize: Theme.fSmall; wrapMode: Text.WrapAnywhere
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: text !== ""
                                    text: modelData.r.status === "ok" ? modelData.r.output
                                        : modelData.r.status === "danger" ? Tr.learn_term_blocked : Tr.learn_term_unexpected
                                    color: modelData.r.status === "ok" ? "#C9C5BC" : modelData.r.status === "danger" ? "#FF8A80" : "#FFC933"
                                    font.family: Theme.mono; font.pixelSize: Theme.fSmall; wrapMode: Text.WrapAnywhere
                                }
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            Text { text: page.lesson && page.lesson.kind === "python" ? ">>> " : "eleve@sunflower:~$ "; color: "#FFC933"; font.family: Theme.mono; font.pixelSize: Theme.fSmall }
                            TextInput {
                                id: termIn
                                objectName: "termIn"
                                Layout.fillWidth: true
                                color: "#F3F1EC"
                                selectionColor: "#5A4300"
                                selectByMouse: true
                                font.family: Theme.mono
                                font.pixelSize: Theme.fSmall
                                Accessible.name: Tr.learn_term_a11y
                                Accessible.role: Accessible.EditableText
                                onAccepted: page.run()
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    SfButton { variant: "primary"; text: Tr.learn_check; enabled: termIn.text.trim() !== ""; onClicked: page.run() }
                    SfButton { variant: "ghost"; text: Tr.learn_hint; onClicked: page.showHint = true }
                    SfButton { variant: "ghost"; text: Tr.learn_solution; onClicked: page.showSolution = true }
                    Item { Layout.fillWidth: true }
                }
                SfBanner { visible: page.feedback !== ""; tone: page.feedbackTone; text: page.feedback }
                SfLabel { visible: page.showHint; text: "💡 " + (page.lesson ? page.lesson.hint : ""); variant: "muted"; Layout.fillWidth: true }
                SfLabel { visible: page.showSolution; text: Tr.learn_solution_is.arg(page.lesson ? page.lesson.solution : ""); variant: "muted"; Layout.fillWidth: true; textFormat: Text.PlainText }
            }

            // Quiz
            SfCard {
                visible: page.lesson !== null
                title: Tr.learn_quiz
                glyph: "?"
                Repeater {
                    model: page.lesson ? page.lesson.quiz : []
                    ColumnLayout {
                        id: qcol
                        required property var modelData
                        required property int index
                        readonly property var res: page.quiz[index]
                        Layout.fillWidth: true
                        Layout.bottomMargin: 8
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            SfLabel { text: (qcol.index + 1) + ". " + qcol.modelData.question; font.weight: Font.Medium; Layout.fillWidth: true }
                            SfBadge { visible: qcol.modelData.solved; tone: "success"; text: Tr.learn_quiz_solved }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Repeater {
                                model: qcol.modelData.choices
                                SfButton {
                                    required property var modelData
                                    required property int index
                                    compact: true
                                    text: modelData
                                    variant: qcol.res && qcol.res.choice === index ? (qcol.res.correct ? "primary" : "danger") : "secondary"
                                    onClicked: {
                                        var r = learn.answer(page.course.id, page.lesson.id, qcol.index, index)
                                        r.choice = index
                                        var q = Object.assign({}, page.quiz); q[qcol.index] = r; page.quiz = q
                                    }
                                }
                            }
                        }
                        SfLabel {
                            visible: qcol.res !== undefined
                            Layout.fillWidth: true
                            variant: "caption"
                            color: qcol.res && qcol.res.correct ? Theme.success : Theme.textMuted
                            text: qcol.res ? (qcol.res.correct ? Tr.learn_quiz_right : Tr.learn_quiz_wrong) + " " + qcol.res.explanation : ""
                        }
                    }
                }
            }

            // Demander à l'IA (Ollama local, facultatif)
            SfCard {
                visible: page.lesson !== null
                title: Tr.learn_ai_title
                subtitle: learn.aiState === "ready" ? Tr.learn_ai_ready.arg(learn.aiModel)
                        : learn.aiState === "nomodel" ? Tr.learn_ai_nomodel
                        : learn.aiState === "checking" ? Tr.common_loading : Tr.learn_ai_stopped
                glyph: "✦"
                headerExtra: [
                    SfBadge { provenance: "local"; text: Tr.badge_local },
                    SfButton { compact: true; variant: "ghost"; text: Tr.common_refresh; onClicked: learn.checkAi() }
                ]
                RowLayout {
                    Layout.fillWidth: true
                    SfTextField { id: aiQ; Layout.fillWidth: true; placeholderText: Tr.learn_ai_placeholder; enabled: learn.aiState === "ready"; onAccepted: learn.ask(page.course.id, page.lesson.id, text) }
                    SfButton {
                        text: learn.aiBusy ? Tr.preview_stop : Tr.learn_ai_ask
                        enabled: learn.aiState === "ready" && (learn.aiBusy || aiQ.text.trim() !== "")
                        onClicked: learn.aiBusy ? learn.stopAi() : learn.ask(page.course.id, page.lesson.id, aiQ.text)
                    }
                }
                SfLabel { visible: learn.aiAnswer !== ""; text: learn.aiAnswer; Layout.fillWidth: true; textFormat: Text.PlainText }
            }
        }
    }
}
