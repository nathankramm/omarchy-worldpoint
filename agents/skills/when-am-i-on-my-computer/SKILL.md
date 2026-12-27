---
name: when-am-i-on-my-computer
description: >
  Say at which hours of the day, and on which days, an Omarchy machine is
  used most, from Worldpoint's own hour totals for this week, this month and
  this year, or any other period. Read only: it changes nothing and asks
  nothing. Use when the user asks when they are on the computer, or picks
  "When am I on my computer?" in the Worldpoint card. Triggers: when am I on
  my computer, what time of day, my busiest hours, busiest days, do I work
  late, morning or evening, which day do I use it most, hours of the day.
---

# When the computer is used

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

It keeps, for each day, how much of every clock hour was Active, and
adds those up over a period; you say what it found.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json hours week
<plugin>/bin/worldpoint json hours month
<plugin>/bin/worldpoint json hours year
```

Each is one period, from `first_day_text` to `last_day_text`: `hours`, the 24 clock
hours with their `label` ("9 AM") and `text`; `busiest_hours`, the three
hours with the most time, most first; `busiest_days`, the days with the most
time, each with its `label` and `text`; `days_with_hours` and
`days_without_hours`; and `note`.

For another period, the same command with its date after it prints it:
`json hours day 2026-11-24`, `json hours month 2026-10`, `json hours year
2025`. These commands only print. They are the only ones this task runs,
and only for a period the files do not hold (rule 3 of the shared rules).

## Its own rules

1. **Quote the hours as given.** `busiest_hours` is the answer to "when";
   an hour's time is its `text`. Never add hours together into "the
   morning" or "after work": name the hours.
2. **Say the `note` when there is one.** Days with a total and no hours are
   not in the hours at all, and a period with no hours has none: say that,
   never spread a day's total over the clock.
3. **An hour's time is its Active minutes, by the rule above.** An agent
   or a busy program working while the user was away is not in it. Do not
   conclude when the user sleeps, works or rests.
4. **A total over many days is not a usual day.** "9 AM: 40h" over a year is
   the sum of every day's 9 o'clock hour. Do not divide it.

## Answer

The busiest hours of this week, of this month and of this year, each with
its time. Then the busiest days of this month. Keep it short; give the full
24 hours only if asked.
