---
name: why-is-my-disk-filling-up
description: >
  Explain why free space on an Omarchy machine's disk is falling, from
  Worldpoint's own figures: free space and the trend, the big changes it
  saw, the largest things on disk, and which cache folders grew this week.
  Read only: it changes nothing and asks nothing. Use when the user asks
  why the disk keeps filling, what grew, or picks "Why is my disk filling
  up?" in the Worldpoint card. Triggers: why is my disk filling up, disk
  keeps growing, what grew on my disk, my free space keeps dropping, what
  is eating my disk, why is my disk full, something is filling my disk,
  disk usage went up, space disappearing.
---

# Explaining where the disk is going

Worldpoint measures the disk; you explain what it measured. Its figures are
the exact ones: you never measure the disk on your own.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json trend
<plugin>/bin/worldpoint json usage
<plugin>/bin/worldpoint json disk cleanable
<plugin>/bin/worldpoint json apps caches
```

`trend` is the card's Trend page, word for word: `free_text`; `line`, the
trend in one line; `rows`, each with a `label`, a `value` and sometimes a
`note` (the trend, when the Critical line is reached, the last hour, and
the big changes with what moved in each); and `level`. A `note` at the top
says when there is no trend yet.

`usage` is what holds the disk now: `used_text`, and `rows`, each part with
its `label`, its size as `text` and `inside_gib`, the largest folders
inside it in whole GiB.

`disk cleanable` is the disk report's cleanup rows. Under `scan`,
`candidates` holds what could be cleaned, in groups (`now`, `after` updates, and so on), each row with its
`label` and its size as `reading`.

`apps caches` joins both halves: under `folders`, the largest first, each
cache folder's `path`, `size_text`, the `app_name` it belongs to and
`last_text`, when that app was last opened; and in `grown_lines` the table
"Grown this week", once a week of scans is there.

Where a figure says `not-measured`, or a size is empty, it was not measured:
say so in those words. Never fill the gap, and never measure it yourself.

## Its own rules

1. **Growth beside use is not a cause.** A folder that grew and an app that
   was used are two facts. Say them side by side. Never say one caused the
   other, even when the folder belongs to that app.
2. **The forecast is Worldpoint's, as written**, range and all; say so when
   there is too little history for one. Where the Trend row's `note` says
   "with big changes" or "without big changes", say that with the rate.
3. **What grew is what Worldpoint saw grow:** the big changes in `trend`
   and the "Grown this week" table. A large folder is not a growing one:
   do not name the biggest row as the reason.
4. **If nothing shows what grew, say that.** The trend says how fast; it
   does not always say what.
5. **If the user then wants space freed**, that is "Free up space".

## Answer

Lead with free space and the level. Then the trend in one sentence. Then
what grew, from the big changes and the week's table if they are there.
Then the two or three largest things on disk, as what is there, not as the
cause. End with what could be freed, in the report's own figures, without
doing it.
