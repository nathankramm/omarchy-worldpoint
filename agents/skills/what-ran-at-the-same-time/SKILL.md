---
name: what-ran-at-the-same-time
description: >
  List everything that ran on an Omarchy laptop over a day, week or month,
  from Worldpoint's ledger: each app's full time and what it did (open, used,
  worked, busy, played), overlaps kept, beside the time the card gave it.
  Read only: it changes nothing and asks nothing. Use when the user asks what
  ran alongside what, what was left open, or why the apps add up to more than
  the day, or picks "What ran at the same time?" in the Worldpoint card.
  Triggers: what ran at the same time, what was running in the background,
  why do the apps add up to more, what else was running, everything that ran
  today, full time per app, what played while I worked, background apps this
  week, what did I leave open, what was open.
---

# Everything that ran

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

The ledger also keeps everything that was open or at work in each minute:
every app with a window open, the one used, a player playing, an agent
working, a busy program. Those overlap, so they add up to more than the
card's time. You list them.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json ledger day
<plugin>/bin/worldpoint json ledger week
<plugin>/bin/worldpoint json ledger month
```

Each is one period: `ran`, every app that was open or ran, most time
first, with its `name`, its full time `text` and `tags_text`, what it did,
each with its own time: open (a window open), used (its time on the card,
by you or playing), worked, busy (the laptop on its own, never on the
card), played; `ran_note`, why they add up to more; `lines`, the period's accounting, each with its `name`
and `text`, Active first; `awake_text`; `note` and `state`. The time an app
reached the card is in the period's own figures: `json day`, `json week`,
`json month` print it as its rows.

For another period, the same command with its date after it prints it:
`json ledger week 2026-11-24`. These commands only print. They are the
only ones this task runs, and only for a period the files do not hold
(rule 3 of the shared rules).

## Its own rules

1. **Never add the `ran` times together.** They overlap: say `ran_note`.
2. **An app's full time and its card time are two figures.** Quote each as
   printed; never subtract one from the other.
3. **What it did is `tags_text`, word for word.** A day recorded before
   0.9.7 has no open time: the `note` says from when it was recorded.
4. **Say the `note` when there is one.**

## Answer

The apps that ran, each with its time and what it did, most first; then
the period's Active from `lines`, and `ran_note`. Keep it short; give the
whole list only if asked.
