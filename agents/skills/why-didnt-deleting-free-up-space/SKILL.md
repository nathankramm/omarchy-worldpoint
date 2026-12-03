---
name: why-didnt-deleting-free-up-space
description: >
  Explain why deleting files on an Omarchy machine did not give the space
  back, from Worldpoint's own figures: what is waiting in the Trash, what
  Omarchy's rollback points hold, which cleanups free space only after
  updates, and what the last cleanup freed against what was expected. Read
  only: it changes nothing and asks nothing. Use when free space did not
  rise after a delete or a cleanup, or the user picks "Why didn't deleting
  free up space?" in the Worldpoint card. Triggers: I deleted files but
  space did not change, free space did not go up, where is my space, the
  cleanup freed less than it said, is it still in the trash, do snapshots
  hold my deleted files, space not freed, deleted but still full.
---

# Where deleted space goes

On Omarchy a delete often does not free space at once. There are three
places it can wait, and Worldpoint measures two of them.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json held
<plugin>/bin/worldpoint json cleanups
<plugin>/bin/worldpoint json about
```

`held` has `why`, the reasons in Worldpoint's own words; `trash` and
`rollback_points`, each with its size as `text` and `what` it is;
`frees_only_after_updates`, the cleanup rows whose space comes back only
later, each with its `label` and `text`; and `last_cleanup_short_because`,
Worldpoint's own reason the last cleanup freed less than expected, empty
when it freed what it should.

`cleanups` lists every recorded cleanup, newest first: `when_text`, `what` was
cleaned, `freed_text`, `expected_text`, whose figure the expected one was
(`expected_is`), and `short_because`.

`about` has `scan_why`: why a scan, which is what shows the change on the
card, can take several minutes; and `disktree_why`: why Disktree's sizes are
often larger than what deleting frees. The rest of `about` is for another
task.

Where a figure says `not-measured`, or a size is empty, it was not measured:
say so in those words. Never fill the gap, and never measure it yourself.

## Its own rules

1. **Give the reasons as Worldpoint words them.** The sentences in `why`
   may be said as they are.
2. **Say which reason the figures support.** A full Trash supports the
   first; a row under `frees_only_after_updates`, or a cleanup whose
   `short_because` names rollback points, supports the second. If the
   figures support none, say the reasons and say Worldpoint cannot tell
   which applies to what the user deleted: it does not watch deletes.
3. **Never subtract.** "Freed 11.2 GiB, expected 12.4 GiB" is two figures
   side by side; the gap is `short_because`, in Worldpoint's words.
4. **A rollback point is not waste.** It is what lets an update be undone,
   and Omarchy rotates them itself. Do not suggest deleting one.
5. **Emptying the Trash is another task:** "Empty the trash".
6. **If the card has not caught up yet,** say its sizes change at the next
   scan, and if the user asks why a scan takes a while, give `scan_why` as
   it is.
7. **If the user deleted with Disktree,** or compares its sizes with
   Worldpoint's, give `disktree_why` as it is.

## Answer

The reason the figures support, first, with its figure. Then the other
reasons in a sentence each. Then the last cleanup: freed against expected,
and why it was short, if it was.
