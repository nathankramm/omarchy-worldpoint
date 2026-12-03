---
name: why-did-worldpoint-warn-me
description: >
  Explain a warning Worldpoint showed about an Omarchy machine's disk: what
  it says, the line that was crossed, what it means for updates, and what
  Worldpoint suggests. Read only: it changes nothing and asks nothing. Use
  when the user asks about a disk notification or a coloured number on the
  bar, or picks "Why did Worldpoint warn me?" in the Worldpoint card.
  Triggers: why did I get a disk warning, what does disk space low mean,
  why is the disk icon yellow, what does critical mean, updates blocked,
  is this warning serious, why is there a number on my bar, disk
  notification, what should I do about this warning.
---

# What the warning means

Worldpoint warns when free space falls below a line, and says so on the bar
and in a notification. You explain the warning that is showing now.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json warnings
<plugin>/bin/worldpoint json trend
```

`warnings` has the `level` the disk is at and, under `showing`, each
warning on the card now: its `fact`, its `meaning`, and `what_now`, the
steps Worldpoint gives. `sent` lists when each kind of notification last
went out. A `note` says so when no warning is showing.

`trend` has `free_text`, the `lines` (each line's `name` and `below_text`,
the free space it is drawn at), `updates`, and the trend's own `line`.

## Its own rules

1. **Say the warning in Worldpoint's words:** its `fact`, then its
   `meaning`. The steps in `what_now` may be given as they are.
2. **Name the line that was crossed** and where it is, from `lines`, beside
   free space now. Do not work out how far below it the disk is.
3. **No warning showing is an answer.** Say the `note`, and where the disk
   stands. Do not guess at a warning from the past: `sent` says only when
   one went out, never why.
4. **Do not frighten and do not wave it away.** Low means clean up soon;
   Critical means now; below the line in `updates`, Omarchy stops updating.
   Nothing is lost at any of them.
5. **Offer the next task, do not start it:** "Free up space" to act on it,
   "What can I clear without missing it?" to look first.

## Answer

The warning's fact and meaning. Then free space and the line it is under.
Then what Worldpoint suggests, as its steps. Then how fast space is
falling, from the trend's line, if it is falling.
