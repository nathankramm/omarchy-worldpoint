---
name: why-is-my-screen-time-so-high
description: >
  Explain why screen time on an Omarchy machine reads higher or lower than
  the user expects, from Worldpoint's own facts: the rule each minute
  follows, what stops the count, what today's Active time went to (by you,
  playing), what the laptop did on its own (agents, busy) and Idle, neither
  of them counted, the day the count
  began, round-the-clock days and the days with no record. Read only:
  it changes nothing and asks nothing. Use when the user doubts a total, or
  picks "Why is my screen time so high?" in the Worldpoint card. Triggers:
  why is my screen time so high, it says 23 hours, I was not at my computer
  that long, is this number right, does it count when I am away, why is it
  so low, missing days, does the screensaver count, what counts as screen
  time, does an agent's work count.
---

# Why the number reads as it does

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

An agent working or a busy program is the laptop on its own: kept in the
Ledger, never in the number. The answer is usually which of those the
minutes went to.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json counting
<plugin>/bin/worldpoint json ledger day
<plugin>/bin/worldpoint json day
<plugin>/bin/worldpoint json week
<plugin>/bin/worldpoint json averages
```

`counting` holds the facts: `what_counts` (the rule, in Worldpoint's own
words) and `what_pauses`; `stay_awake`, with `on`, `since_text` and a `text`
that says what it means; `first_ledger_day_text` (the day Worldpoint began
counting by the rule: nothing before it is counted or shown);
`days_of_23_hours_or_more` and the latest of them, each with its `day_text`
and `text`; `days_with_no_record`, the latest of them, and
`no_record_means`; `first_day_text` and `days_recorded`.

`ledger day` is today in the ledger's words: `awake_text`; `lines`, each
with its `name` and `text` (Active, then its parts "by you", "playing";
On its own, then "agents", "busy", when not zero; Idle; Paused and Not
recorded when not zero; asleep or off); `ran`, every app with its `name`, `text` and `tags_text`; `note`.
`day` and `week` are today and this week: `total_text` and `rows`, each
app's `name` and `text`. `averages` has each period's `line` against its
average.

A figures file whose `state` is `nothing` has no figures in it: its
`message` ("No screen time recorded yet") is the whole answer for that
period. Say it; never fill the gap.

## Its own rules

1. **Give the rule as Worldpoint words it.** `what_counts` and
   `what_pauses` may be said as they are, and so may the `text` under
   `stay_awake`.
2. **Show where today's minutes went.** Quote Active and its parts from
   `ledger day`'s `lines`. Never add the parts up yourself.
3. **On its own and Idle are not counted.** When the user thinks time away
   was counted, quote On its own's and Idle's `text`: those minutes are
   not in the number. On its own is the laptop working without anyone at
   it (an agent, a busy program); name the apps from `ran`.
4. **Say what happened, not what the user did.** "By you" means the
   keyboard, mouse or touchpad was used in that minute, or in a pause of
   under 5 minutes between two uses; do not say the user worked that long.
5. **Nothing before the first day is counted.** When the user asks about
   days before `first_ledger_day_text`, say Worldpoint counts from that day,
   by the same rule for everyone; what it counted before is not shown.
6. **A missing day is not a zero.** Say `no_record_means`.
7. **Offer only what Worldpoint's facts support:** Pause stops the count,
   and so does locking the screen unless something is playing. Do not
   invent a setting, a shortcut or a limit.
8. **The past stays as counted.** Worldpoint cannot take away time already
   recorded. Do not offer to correct old days.

## Answer

Lead with today's Active time and what it went to, in the lines' words.
Then the rule in a sentence, and On its own and Idle as not counted. Then this week's
total with its two or three largest apps. Then Stay Awake's text, the day the
count began, the round-the-clock days and the days with no record,
each only if it matters to what the user asked.
