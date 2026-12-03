---
name: where-did-my-time-go
description: >
  Explain where screen time went on an Omarchy machine, from Worldpoint's own
  figures: which apps took the time in any day, week, month or year, on which
  days, and how the period compares with the one before it. Read only: it
  changes nothing and asks nothing. Use when the user asks where their time
  went or what they did on a day, or picks "Where did my time go?" in the
  Worldpoint card. Triggers: where did my time go, what did I do today, what
  did I do last Tuesday, explain my day, explain my week, how did I spend my
  time, what took most of my time, time per app, this month, last month,
  this year, summarize my screen time.
---

# Explaining where the time went

Worldpoint counts the time each app's window was in front while the screen
was on. It computes every figure; you explain them.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up
(`.../agents/skills/where-did-my-time-go/SKILL.md`). This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files: the period the user was looking at and the one before it, or today,
this week, last week, this month and this year. Each file is what one of
these prints:

```
<plugin>/bin/worldpoint json day
<plugin>/bin/worldpoint json week
<plugin>/bin/worldpoint json last-week
<plugin>/bin/worldpoint json month
<plugin>/bin/worldpoint json year
```

Each is one period: `kind`, `label` (its dates), `total_text`, `rows` (each
app's `name` and `text`, largest first; `hidden` marks an app the user chose
to hide), and for a week or a month `days`, for a year `months` (each with
its `label` and `text`). Times ending in `_ms` are exact milliseconds; the
`text` beside each is how to say it.

If the user asks about another period ("last Tuesday", "October", "2025"),
that one command with its date after it prints it, and `last-` before the
kind prints the period before that date's:

```
<plugin>/bin/worldpoint json day 2026-11-24
<plugin>/bin/worldpoint json month 2026-10
<plugin>/bin/worldpoint json last-month 2026-10
```

A day and a week take a date (`YYYY-MM-DD`; the week is the Monday to Sunday
week holding it), a month `YYYY-MM`, a year `YYYY`. These commands only
print; they are the only ones this task runs.

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **Every time you state is a `text`** (or `total_text`) from the figures,
   word for word. To compare two periods, put the two figures side by side;
   do not subtract them.
2. **Say what the numbers cannot.** The time is the window in front, with
   the screen on: it includes time the user was away from the keyboard, and
   work an AI did on its own in that window. A terminal's time is filed under
   the program running in it. Do not guess what the user was doing.
3. **A period with no record has none.** Say so; do not fill it from the
   days around it.
4. Do not offer limits, blocking or reminders: Worldpoint has none.

## Answer

Lead with the period's total and its two or three largest apps. Then the
days (or months) that stand out, and how the total and the top apps compare
with the period before, figure beside figure. Keep it short. If the user
asks about one app, give its row from each period.
