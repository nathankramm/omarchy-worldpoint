---
name: how-was-my-year
description: >
  Look back on a year of screen time on an Omarchy machine, from Worldpoint's
  own figures: the year's total, its largest apps, each month, the average
  per day and the busiest hours. Read only: it changes nothing and asks
  nothing. Use when the user asks for their year, or picks "How was my
  year?" in the Worldpoint card. Triggers: how was my year, year in review,
  my year of screen time, what did I use most this year, my top apps this
  year, busiest month, yearly summary, wrapped.
---

# A year of screen time

Worldpoint has every day of the year it recorded. It adds them up; you tell
the year from its figures.

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json year
<plugin>/bin/worldpoint json last-year
<plugin>/bin/worldpoint json averages
<plugin>/bin/worldpoint json hours year
```

`year` and `last-year` are one year each: `label`, `total_text`, `rows`
(each app's `name` and `text`, largest first) and `months` (each month's
`label` and `text`). `averages` has the year's own `line` in its `pages`
(the entry whose `kind` is `year`): the average per day since counting
began, and `all_time_text`, which says since when Worldpoint has counted.
`hours year` has the year's `busiest_hours` and `busiest_days`.

For another year, `json year 2025` prints it. These commands only print.
They are the only ones this task runs, and only for a period the files do
not hold (rule 3 of the shared rules).

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **Every figure is a `text`, word for word.** The busiest month is the
   month whose figure is the largest: finding the largest of the figures
   given is reading them. Adding months together or averaging them is not.
2. **Say since when.** A year Worldpoint counted only part of is not a
   whole year: give `all_time_text`, and never scale a part up to twelve
   months.
3. **Last year with no record has none.** Say so. Do not compare against
   nothing.
4. **Tell it, do not judge it.** The time is Active, by the rule above.
   No praise, no warning.

## Answer

The year's total and since when. The three or four largest apps. The
busiest month and the quietest month that has a record. The average per
day, as the year's `line` says it. The busiest hours. Last year beside this
one if it has a record.
