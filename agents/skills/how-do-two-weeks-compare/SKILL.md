---
name: how-do-two-weeks-compare
description: >
  Put any two weeks, or any two months, of screen time on an Omarchy
  machine side by side, from Worldpoint's own totals: each period's time
  and every app's time in it. Read only: it changes nothing and asks
  nothing. Use when the user asks how one week or month compares with
  another, or picks "How do two weeks compare?" in the Worldpoint card.
  Triggers: compare two weeks, this week against last week, compare this
  month with last month, was last week busier, how does October compare
  with November, which week was my busiest, compare two months, week over
  week, did I use it more in the first week.
---

# Two periods, side by side

Worldpoint has the total of every week and every month it recorded, and
every app's time in each. You put two of them side by side. Which is more
is plain from the two figures; how much more is not yours to work out.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json periods
<plugin>/bin/worldpoint json averages
```

`periods` has `weeks` and `months`, newest first. Each is one period: its
`label` ("Mar 9 – 15, 2026"), its `total_text`, and `apps`, every app in it
with its `name` and `text`, largest first. `averages` has `pages`, where
this week and this month each carry `line`, Worldpoint's own comparison
with the average.

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer. Say it;
never fill the gap.

## Its own rules

1. **Find the two periods by their `label`.** "Last week" is the second of
   `weeks`; "the week of March 9" is the one whose label starts there. If
   the user named none, take the newest two weeks. If one they named is
   not there, say Worldpoint has no record of it.
2. **Two figures, side by side.** "10h 20m this week; 35h 20m the week
   before." You may say which is more. Never the difference, never a
   percentage, never "twice as much".
3. **Apps the same way.** The same app in both periods, each with its own
   `text`. An app that is in only one is said so.
4. **This week is not over.** Say so when it is one of the two: fewer days
   are in it.
5. **A week of `0m` has no record**, which is not the same as no use: the
   computer may have been off, or Worldpoint not running.

## Answer

The two periods by their labels, each with its total. Then the three or
four largest apps of each, side by side. Then, if this week or month is one
of them, Worldpoint's own line about it against the average.
