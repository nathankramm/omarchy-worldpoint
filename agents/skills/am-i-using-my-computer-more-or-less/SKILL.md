---
name: am-i-using-my-computer-more-or-less
description: >
  Say whether screen time on an Omarchy machine is above or below its usual,
  from Worldpoint's own comparison: today, this week and this month against
  their averages, and this week and month beside the ones before. Read only:
  it changes nothing and asks nothing. Use when the user asks if they use
  the computer more or less than usual, or picks "Am I using my computer
  more or less?" in the Worldpoint card. Triggers: more or less than usual,
  is my screen time going up, am I on my computer more, compared to last
  week, compared to last month, above average, trend in my screen time, am I
  cutting down.
---

# More or less than usual

Worldpoint compares each period with its own average and says the result in
one line. You repeat that line; you never work a difference out.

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
<plugin>/bin/worldpoint json averages
<plugin>/bin/worldpoint json week
<plugin>/bin/worldpoint json last-week
<plugin>/bin/worldpoint json month
<plugin>/bin/worldpoint json last-month
```

`averages` has one entry in `pages` for today, this week, this month and
this year: `total_text` (the time so far), `average_text` (the usual for a
whole period of that kind), `average_of` (how many past periods the average
is of), `line` (Worldpoint's own comparison, as the card shows it) and
`note`. `how_to_read` says what an average is. The other four are one period
each: `label`, `total_text`, and `rows`, each app's `name` and `text`.

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **The comparison is the `line`, word for word.** "▲ 7h 48m above
   average" is the answer for that period. Never subtract two figures, and
   never give a percentage.
2. **"Still learning" is an answer.** Where `note` says there is no average
   yet, say so, and give the `line`, which says when the average starts.
   Never stand in for a missing average with another period's.
3. **A period still running is not a whole one.** This week so far beside
   last week whole is not a fair match: say "so far" with it. The week's
   `line` already compares up to the same day.
4. **Side by side, not subtracted.** For this week and last, or this month
   and last, give the two `total_text` figures next to each other.
5. Say what the time is: Active, by the rule above. Do not call the use
   good, bad, healthy or too much.

## Answer

One sentence for today, one for this week, one for this month, each with
its `line`. Then this week beside last week, and this month beside last
month. If the user asks which apps changed, give that app's `text` from both
periods.
