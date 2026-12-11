---
name: is-worldpoint-working
description: >
  Check whether Worldpoint is recording on an Omarchy machine, from its own
  account: whether screen time and the disk are each being recorded and
  how fresh each record is. Read only: it changes nothing and asks nothing.
  It ends with a short problem report the user can send as it is. Use when
  the numbers look stuck or wrong, or the user picks "Is Worldpoint
  working?" in the Worldpoint card. Triggers: is Worldpoint working, my
  screen time is not updating, the numbers look stuck, the disk number is
  old, nothing is being recorded, the card is empty, is it broken, why is
  there no data, how do I report a problem.
---

# Is it recording

Worldpoint says for each half whether it is recording and when it last
wrote. You read that out, and end with the report the user can send.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json health
```

`health` has `screen_time` and `disk`. Each has `is`, Worldpoint's own
verdict in a sentence, and a `note` on how often it writes. `screen_time`
has `days`, how many days are recorded, `first_day_text` and
`last_written_text`. `disk` has `samples`, `last_sample_text`,
`last_scan_text` and `exact_sizes`. `ledger` is the ledger's own check of
its last days: `is`, its verdict in a sentence; `days_checked`; the five
`invariants` it checks, in words; and `fails`, each with `day_text`, the
`invariant` number and `what` failed; and `notices`, sentences to say word
for word (an AI whose history is too big to look at whole each minute). `problem_report` is a few lines made
to be sent to whoever helps: versions, verdicts and times.

## Its own rules

1. **The verdict is Worldpoint's.** Give each half's `is` as it is, and
   the ledger's. Do not decide from the times yourself whether something
   is late. A ledger day that does not hold: its `day_text` and `what`,
   word for word.
2. **Quiet is not broken.** Say each `note`: screen time is written only
   when something changed, and a sample is due only while the computer is
   awake.
3. **Do not repair.** Run nothing, restart nothing, and do not tell the
   user to edit or delete a file. If a half is not recording, say so, and
   say that restarting the shell from the Omarchy menu is the first thing
   to try.
4. **End with the problem report, as it is:** the lines of
   `problem_report`, in order, in one block the user can copy. Add nothing
   to it and take nothing out. It names no file, no folder and no app, and
   you add none: no path, no user name, nothing from any other figures.
5. **Say what the report holds** in one line above it, so the user knows
   what they would be sending.

## Answer

Each half: its verdict, then how fresh it is. Then the ledger's verdict,
any day it does not hold, and each of its `notices`. Then what to try, if a half is not recording. Then the problem report in one block.
