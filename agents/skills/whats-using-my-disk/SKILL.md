---
name: whats-using-my-disk
description: >
  Say what is taking the space on an Omarchy machine's disk, from
  Worldpoint's own measurement: how much is used and free, and each part of
  the disk with its size and the largest folders inside it. Read only: it
  changes nothing and asks nothing. Use when the user asks where the space
  went or what the biggest things are, or picks "What's using my disk?" in
  the Worldpoint card. Triggers: what is using my disk, what is taking up
  space, where did my space go, biggest folders, largest things on my disk,
  how full is my disk, how much space is left, what is in my home folder,
  disk usage.
---

# What is on the disk

Worldpoint measured the disk; you say what it measured. Its sizes are what
each part really takes on the disk, each piece counted once.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json usage
<plugin>/bin/worldpoint json about
```

`usage` is the card's Usage page, word for word: `used_text` and
`free_text`; `measured_text`, when it was measured; and `rows`, each part of
the disk with its `label`, its size as `text`, and `inside_gib`, the largest
folders inside it in whole GiB, as Worldpoint lists them. `disktree` says
whether Disktree is `installed`, and has one `line` about it.

`about` has `scan_why`: why Worldpoint's scan takes longer than Disktree,
which finishes in seconds; `disktree_why`: why Disktree's sizes are often
larger; and `other_drives`: that Worldpoint looks only at the disk Omarchy
runs from, and how to look at another drive with Disktree. The rest of
`about` is for another task.

Where a figure says `not-measured`, or a size is empty, it was not measured:
say so in those words. Never fill the gap, and never measure it yourself.

## Its own rules

1. **A row's size is its `text`, as written.** Never add rows together and
   never work out a share or a percentage.
2. **The folders in `inside_gib` are whole GiB**, rounded by Worldpoint. Give
   them as they stand ("`.local` 13"), and do not split "other" further:
   Worldpoint does not list what is in it.
3. **Say what a row is when its name does not.** Swap is memory written to
   disk; Snapshots are Omarchy's rollback points; Metadata and Reserved are
   the file system's own. None of them is the user's files.
4. **Do not say what to delete.** What can be cleared is another task:
   "What can I clear without missing it?".

## Answer

Lead with how much is used and how much is free, and when it was measured.
Then the rows, largest first, with the folders inside the largest one or
two. End by offering Disktree for a look folder by folder: if it is
installed, say the card's Usage page opens it; then give its `line` as it
is, so a larger figure there is no surprise. If the user asks why
Worldpoint's scan is slower than Disktree's, give `scan_why` as it is; if
they ask why Disktree's sizes differ, `disktree_why`; and if they ask about
another drive, `other_drives`.
