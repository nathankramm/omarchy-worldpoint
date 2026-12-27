---
name: what-kept-my-laptop-busy
description: >
  Name the programs that kept an Omarchy laptop busy over a day, week or
  month, from Worldpoint's ledger: how long each was busy, its CPU and the
  data it moved, and the ones busy for over an hour while nobody was there,
  which Worldpoint marks worth a look. Read only: it changes nothing and asks
  nothing. Use when the user asks what was using the CPU, why the fan ran or
  the battery drained, or picks "What kept my laptop busy?" in the
  Worldpoint card. Triggers: what kept my laptop busy, why was my fan on,
  what drained my battery, what used the CPU, what ran in the background,
  busy programs this week, anything running while I was away, what is worth
  a look.
---

# What kept the laptop busy

A program keeps the laptop busy in a minute it uses a set amount of CPU or
moves a set amount of data; the rule is `rule_text`. A busy program's work
is named by where it came from: an agent, an app's window, a service, or
the system.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json busy day
<plugin>/bin/worldpoint json busy week
<plugin>/bin/worldpoint json busy month
```

Each is one period, `first_day` to `last_day`: `programs`, busiest first,
each with its `name`, `busy_text` (how long it was busy), `away_text` (how
much of that nobody was at the laptop), `cpu_text`, `data_text` and
`worth_a_look`; `rule_text`; `worth_a_look_text`; and `note`.

For another period, the same command with its date after it prints it:
`json busy week 2026-11-24`. These commands only print. They are the only
ones this task runs, and only for a period the files do not hold (rule 3
of the shared rules).

## Its own rules

1. **Worth a look is Worldpoint's mark, not yours.** Name a program as worth
   a look only when its `worth_a_look` is true, and say why in
   `worth_a_look_text`'s words.
2. **Quote the times, CPU and data as printed.** Never add them up.
3. **Never tell the user to stop or remove a program.** Say what it did;
   what to do about it is theirs to decide.
4. **Say the `note` when there is one.**

## Answer

The programs worth a look first, then the busiest others, each with how
long it was busy and its CPU and data. Keep it short.
