---
name: when-will-i-run-out-of-space
description: >
  Say how fast free space on an Omarchy machine's disk is falling and when
  it would reach Worldpoint's warning lines, from Worldpoint's own trend.
  Read only: it changes nothing and asks nothing. Use when the user asks how
  long the disk will last, or picks "When will I run out of space?" in the
  Worldpoint card. Triggers: when will my disk be full, how long until I
  run out of space, how fast is my disk filling, days of space left, will I
  run out of space, is my disk growing, disk forecast, how much time do I
  have.
---

# How long the space lasts

Worldpoint notes free space every 15 minutes and fits a trend to it. You
say what the trend says, as far as it goes and no further.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json trend
```

`trend` is the card's Trend page, word for word: `free_text`; `line`, the
trend in one line; `rows`, each with a `label`, a `value` and sometimes a
`note` (the trend, when the Critical line is reached, the last hour, the
big changes); `covers`, the time it looks back over; `lines`, each warning
line's `name` and the free space it is drawn at, `below_text`; `updates`,
what Omarchy does when space runs short; and `level`, where the disk stands
now. A `note` at the top says when there is no trend yet.

## Its own rules

1. **The forecast is Worldpoint's, as written.** "in 11 days" or "in
   155–1110 days" is given as it stands, range and all. Never turn it into
   a date, and never narrow a range to one number.
2. **It forecasts the Critical line, not an empty disk.** Say which line
   the days lead to, and where that line is, from `lines`. Do not work out
   when the disk would be full.
3. **A trend is the recent past carried forward.** Say so in a sentence,
   and say what the big changes were if `rows` lists any. The Trend row's
   `note` says whether the rate holds them: "with big changes" when they
   keep coming and are counted, "without big changes" when one was left
   out. Say which, in those words; a rate without them is too slow if
   another comes.
4. **Steady, or no trend yet, is the whole answer** when that is what
   `line` or `note` says. Do not forecast from free space alone.
5. **If the user wants space back**, that is "Free up space".

## Answer

Lead with the forecast as Worldpoint words it. Then free space now and the
level. Then the line the forecast leads to and what `updates` says happens
below it. Then the big changes, if any.
