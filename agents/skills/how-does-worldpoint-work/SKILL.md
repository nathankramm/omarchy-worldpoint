---
name: how-does-worldpoint-work
description: >
  Explain how Worldpoint works on an Omarchy machine, in its own words:
  what it counts as screen time and what pauses the count, how it watches
  the disk and when it warns, and what it keeps. Read only: it changes
  nothing and asks nothing. Use when the user asks what Worldpoint is or
  how it measures, or picks "How does Worldpoint work?" in the Worldpoint
  card. Triggers: how does Worldpoint work, what is Worldpoint, how is
  screen time counted, how does it know what I use, how does it measure
  my disk, when does it warn me, what do the colours mean, what is the
  icon on my bar, how accurate is it.
---

# How Worldpoint works

Worldpoint is one icon on the bar with two halves: screen time and disk
space. You explain how each works from what Worldpoint itself says.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json about
<plugin>/bin/worldpoint json counting
<plugin>/bin/worldpoint json trend
```

`about` has `records`, each part with `what` it is and a `detail` of what
is and is not recorded; `leaves_this_computer`; and `private`. `your_ai`
says which AI answers: its `name`, `what_it_gets` from Worldpoint, and
`how_to_change` it. `scan_why` says why a scan can take several minutes.

`counting` has `what_counts`, the rule each awake minute follows, and
`what_pauses`, what stops the count and what Idle is, in Worldpoint's own
words; and `stay_awake`, with a `text` on what Stay Awake does to the
count. The Ledger's part of `records` says what the ledger keeps.

`trend` has `lines`, the warning lines, each with its `name` and
`below_text`, the free space it is drawn at; `updates`, what Omarchy does
when space runs short; and `free_text`.

## Its own rules

1. **Say it as Worldpoint says it.** The sentences in the figures may be
   given as they are. Do not add how it works inside: no file formats, no
   program names, unless the user asks.
2. **Only what the figures say.** If the user asks something they do not
   answer, say Worldpoint's figures do not say, and stop there.
3. **The lines are the user's settings.** Give each line where `lines` has
   it; do not call any of them fixed.
4. **Which AI answers is `your_ai`.** Give its `name`, what it gets and
   how to change it, as written. Worldpoint cannot change it for the user,
   and neither can you: say where it is changed.
5. **It watches the main disk only.** Say so if the user asks about
   another drive.
6. **Keep it short.** Screen time in two or three sentences, the disk in
   two or three, then what it keeps and who answers.
7. **Why a scan is slow is `scan_why`.** If the user asks why a scan
   takes a while, or why a tool like Disktree is quicker, say it as
   written: Worldpoint is exact about what deleting frees, and that takes
   measuring. Do not call it more thorough.

## Answer

What it is, in a sentence. How screen time is counted and what pauses it.
How the disk is watched, the lines it warns at, and what happens to
updates. Then what leaves the computer, as Worldpoint says it, and which AI
answers and how to change it.
