---
name: how-long-was-i-in-each-app
description: >
  Say how long each app was used on an Omarchy machine, from Worldpoint's
  own figures: every app, not only the largest the card shows, for this
  week, this month, this year or any other week or month; or one app the
  user names. Read only: it changes nothing and asks nothing. Use when the
  user asks about time per app, or picks "How long was I in each app?" in
  the Worldpoint card. Triggers: how long was I in each app, time per app,
  all my apps and their time, how much time in one app, time spent in
  Chrome, hours in my editor, what is in Other, how long did I use it, how
  much did I play.
---

# Each app's time

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

It computes every figure; you find the app's and say them.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json week
<plugin>/bin/worldpoint json month
<plugin>/bin/worldpoint json year
<plugin>/bin/worldpoint json keys
<plugin>/bin/worldpoint json periods
```

`week`, `month` and `year` are one period each: `label` (its dates),
`total_text`, and `rows`, every app with its `name` and `text`, largest
first; `hidden` marks an app the user chose to hide. The card shows only the
largest apps and folds the rest into Other: here every app has its own row.
`keys` lists every app Worldpoint ever recorded, by its stored `key`, with
its `label` (the name the user gave it, or empty), whether it is `hidden`,
and its all-time `text`.

`periods` has the other weeks and months Worldpoint recorded, under `weeks`
and `months`, newest first: each one's `label`, its `total_text`, and
`apps`, its largest apps with their `name` and `text`. The file holds the
newest ones: `weeks_left_out` and `months_left_out` say how many older ones
it leaves out, and each period's `apps_left_out` how many smaller apps.

For one of those, a single day or another year, the same command with its
date after it prints it whole:
`json day 2026-11-24`, `json week 2026-11-24`, `json month 2026-10`, `json
year 2025`. These commands only print. They are the only ones this task
runs, and only for a period the files do not hold (rule 3 of the shared
rules).

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **Find the app by its name as recorded.** Match what the user said
   against `name` in the rows, and against `key` and `label` in `keys`. A
   terminal's time is filed under the program that ran in it, so "my
   terminal" may be several rows.
2. **Two apps that fit are two answers.** Give each under its own name. Do
   not add them together, and do not pick one for the user.
3. **No row is no time recorded.** If the app has no row in a period, say
   Worldpoint recorded none for it then. Do not look for it another way.
4. **Every time you state is a `text`**, word for word.
5. **With no app named, give every app** of the period asked about (this
   week if none was), largest first, each with its time: also the ones the
   card folds into Other. Past twenty, stop and say how many more there
   are, never what they come to.
6. **A week or month that is not this one is in `periods`**, found by its
   `label`. One Worldpoint has no record of is said so.

## Answer

For one app: its time this week, this month and this year, one line each,
under the period's own `label`. For every app: the period's `label` and
total, then each app with its time. Say when a hidden app is hidden, and
that hiding does not change what is counted.
