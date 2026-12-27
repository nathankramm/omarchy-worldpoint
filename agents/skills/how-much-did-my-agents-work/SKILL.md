---
name: how-much-did-my-agents-work
description: >
  Say how much the AI agents on an Omarchy laptop worked over a day, week,
  month or year, from Worldpoint's ledger: each agent's worked time and the
  busy time of the programs it started, while nobody was using the laptop. Read only: it changes nothing and asks nothing. Use when the user
  asks how long an agent ran or picks "How much did my agents work?" in the
  Worldpoint card. Triggers: how much did my agents work, how long did
  Claude Code work, how much did the AI do this week, agent time this month,
  how long did Codex run, what did my agents do this year, agent hours,
  how much work happened while I was away, how busy were my agents.
---

# How much the agents worked

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

An agent's minutes are the laptop on its own: never in the card's time,
every one kept in the Ledger. You say how much each agent worked.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json ledger day
<plugin>/bin/worldpoint json ledger week
<plugin>/bin/worldpoint json ledger month
<plugin>/bin/worldpoint json ledger year
```

Each is one period: `agents`, every agent the rule gave a minute in it,
most worked first, each with its `name`, `worked_text` (the minutes the
rule gave it; "none" when only the programs it started got any) and
`busy_text` (the busy minutes the rule gave the programs it started;
"none" when they got none); `agents_worked_text` and `agents_busy_text`,
what those lists add up to as shown; `agents_beside`, the names of the
agents that worked in the period only while the user was at the laptop or
something was playing, so the rule gave them no minute; `agents_note`, said
when no agent is listed or when the list leaves days out; `lines`, the
period's accounting, each with its `name` and `text` ("agents" and "busy"
are the whole of both, every program's busy time included); `note` and
`state`.

The worked times are parts of the "agents" line: with no app hidden and no
day left out they add up to it. No minute is counted for two agents.

For another period, the same command with its date after it prints it:
`json ledger week 2026-11-24`, `json ledger year 2025`. These commands only
print. They are the only ones this task runs, and only for a period the
files do not hold (rule 3 of the shared rules).

## Its own rules

1. **Each time is a `text`, word for word.** Never add an agent's worked
   and busy times together, and never work out a share of the day.
2. **Worked and busy are two figures.** Worked is the agent itself; busy is
   the programs it started (its tests, its builds). Give both, named.
3. **The agents' busy time is not all the busy time.** The "busy" line also
   holds programs no agent started: say so if you give it.
4. **An agent's time is not the user's.** Never call it screen time or time
   the user spent; it is what the laptop did on its own.
5. **Only the minutes the laptop was on its own.** A minute the user was
   at the laptop, or something was playing, went to that by the rule
   above, even while an agent worked: say so if the user asks why an
   agent's time looks short. When two agents worked in one minute, it went
   to the one that worked last.
6. **Name the agents in `agents_beside`, with no time.** They worked only
   while the user was at the laptop or something was playing; the figures
   hold no time for them, so give none.
7. **Say `agents_note` or the `note` when there is one.**

## Answer

The period's agents, most first, each with its worked time and its busy
time; then what the list adds up to. Keep it short. If the user asks about
one agent, give its two figures for each period asked about.
