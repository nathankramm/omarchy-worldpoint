---
name: why-is-my-screen-time-so-high
description: >
  Explain why screen time on an Omarchy machine reads higher or lower than
  the user expects, from Worldpoint's own facts: what counts, what pauses
  the count, whether Stay Awake is on, the days that ran nearly round the
  clock and the days with no record. Read only: it changes nothing and asks
  nothing. Use when the user doubts a total, or picks "Why is my screen time
  so high?" in the Worldpoint card. Triggers: why is my screen time so high,
  it says 23 hours, I was not at my computer that long, is this number
  right, does it count when I am away, why is it so low, missing days, does
  the screensaver count, what counts as screen time.
---

# Why the number reads as it does

Worldpoint counts the time a window was in front while the screen was on.
That is not the same as time at the keyboard, and the difference is usually
the answer.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json counting
<plugin>/bin/worldpoint json day
<plugin>/bin/worldpoint json week
<plugin>/bin/worldpoint json averages
```

`counting` holds the facts: `what_counts` and `what_pauses`, in Worldpoint's
own words; `stay_awake`, with `on`, `since_text` and a `text` that says what
it means; `days_of_23_hours_or_more` and the latest of them, each with its
`day_text` and `text`; `days_with_no_record`, the latest of them, and `no_record_means`;
`first_day_text` and `days_recorded`. `day` and `week` are today and this week:
`total_text` and `rows`, each app's `name` and `text`. `averages` has each
period's `line` against its average.

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **Give the facts as Worldpoint words them.** `what_counts`,
   `what_pauses` and the `text` under `stay_awake` may be said as they are.
2. **Stay Awake is the first thing to check.** If it is on, say so and
   since when, and say what its `text` says it means. If it is off, say
   that too: then the number is nearer to real use.
3. **Say what happened, not what the user did.** A day of 23 hours means a
   window was in front for 23 hours. Do not say the user worked 23 hours,
   and do not guess how much of it they were there for: Worldpoint does not
   know.
4. **A missing day is not a zero.** Say `no_record_means`.
5. **Offer only what Worldpoint's facts support:** locking the screen when
   walking away pauses the count; so does the screensaver. Do not invent a
   setting, a keyboard shortcut or a limit, and do not tell the user to
   turn Stay Awake off: say what it does and leave the choice to them.
6. **The past stays as counted.** Worldpoint cannot take away time already
   recorded. Do not offer to correct old days.

## Answer

Lead with the one fact that explains most: Stay Awake, if it is on. Then
what counts and what pauses it, in a sentence each. Then today's and this
week's totals with their two or three largest apps, so the user can see
which window was in front. Then the count of round-the-clock days and of
days with no record, if either is more than none.
