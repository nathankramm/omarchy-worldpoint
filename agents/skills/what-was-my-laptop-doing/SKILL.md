---
name: what-was-my-laptop-doing
description: >
  Say what an Omarchy laptop was doing over a day, a night or an hour, from
  Worldpoint's ledger: how long it was awake, what each minute went to (you,
  something playing, an agent working, a busy program, or nothing) and which
  apps ran. Read only: it changes nothing and asks nothing. Use when the user
  asks what the laptop did while they were away, or picks "What was my laptop
  doing?" in the Worldpoint card. Triggers: what was my laptop doing, what
  happened overnight, what ran last night, was my laptop idle, what did the
  agent do while I was away, why was it awake, what happened at 3 AM, what
  was it doing this afternoon, account for my day.
---

# What the laptop was doing

Worldpoint's ledger follows its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

You say what it recorded.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json ledger day
<plugin>/bin/worldpoint json ledger-hours
<plugin>/bin/worldpoint json ledger week
```

`ledger day` and `ledger week` are one period each: `awake_text`; `lines`,
each with its `name` and `text` (Active and its parts "by you", "playing";
On its own and its parts "agents", "busy", when not zero; Idle; Paused and
Not recorded when not zero; asleep or off); `ran`, every app with its `name`, its `text` and `tags_text` (what it
did, each with its own time); `ran_note`; `note` and `state`. `ledger-hours` is today by clock hour:
each of `hours` has its `label` ("3 AM"), `active_text`, `own_text` and `parts`, each
with its `name` and `text`; `stretches`, the day as it went, each with its
`from` and `to` ("1 AM", "4:22 AM"), `what` (the line's name), `text` and
`who`, each app with its `name` and `text`; and `note`.

For another period, the same command with its date after it prints it:
`json ledger day 2026-11-24`, `json ledger-hours 2026-11-24`. These commands
only print. They are the only ones this task runs, and only for a period
the files do not hold (rule 3 of the shared rules).

## Its own rules

1. **Quote the lines as given.** Each line's time is its `text`. The lines
   under Active, and those under On its own, add up to it; never add them
   yourself or work out a share.
2. **A night is its stretches.** For "overnight" or "at 3 AM", read
   `ledger-hours` for that day and say its `stretches` in order: "From 1 AM
   to 4:22 AM, Claude Code worked 3h 22m". Take every time from `from`, `to`
   and `text`; never spread a day's total over its hours.
3. **Every app's times overlap.** An app's `ran` time can be more than
   the minutes it was given: say `ran_note` when you compare them.
4. **Say the `note` when there is one.** A period with no ledger says so,
   and one it covers in part says from when.

## Answer

The period's awake time and what it went to, in the lines' words and
times; then, for a night or an hour, those hours' parts. Name the top apps
that ran with what they did. Keep it short.
