---
name: what-can-i-clear-without-missing-it
description: >
  List what could be cleared from an Omarchy machine's disk without losing
  anything the user made, from Worldpoint's own scan: each cleanup row with
  its size, whether it frees space now, and what undoing it means; each
  cache folder with when its app was last opened; and the apps never
  opened. Read only: it changes
  nothing and asks nothing. Use when the user asks what is safe to delete,
  or picks "What can I clear without missing it?" in the Worldpoint card.
  Triggers: what can I delete, what is safe to remove, what can I clear,
  which caches can go, is it safe to delete this, how much could I free,
  what is taking space that I do not need, junk files, old downloads.
---

# What could go

Worldpoint scanned the disk for things that come back by themselves or that
were already thrown away. You list them; you clear nothing.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json disk cleanable
<plugin>/bin/worldpoint json apps caches
<plugin>/bin/worldpoint json unused
```

`disk cleanable` is the disk report's cleanup rows. Under `scan`,
`candidates` holds them in groups: `now` (clearing frees the space at
once), `after` (the space
comes back only after updates), `rollback` (Omarchy's rollback points),
`sudo` (not measured without the password) and `other` (nothing to clear,
or not offered). Each row has its `label`, its size as `reading`, `frees`,
`undo`, a `qualifier` (how many things) and a `note`. A row whose `reading`
is empty was not measured: its `state` says why. `never_touch` lists what is
never offered.

`apps caches` joins the cache folders to the apps they belong to: under
`folders`, the largest first, each folder's `path`, its `size_text`, the
`app_name` it belongs to (empty when Worldpoint cannot tell) and
`last_text`, when that app was last opened. `count` is how many cache
folders there are in all.

`unused` has the apps never seen open, as `candidates`: each one's `name`,
`since_text` (the day from which it was never seen open) and its size as
`size_text`; a web app is only a `launcher`. A file whose `state` is
`nothing` means Worldpoint has not worked the apps out yet: say so.

Where a figure says `not-measured`, or a size is empty, it was not measured:
say so in those words. Never fill the gap, and never measure it yourself.

## Its own rules

1. **Only what the scan lists.** A folder or file that is not in
   `candidates` is not offered, whatever its name suggests.
2. **Say `undo` as it is written** for every row you name. "Normally rebuilds" and
   "none: emptying is final" are not the same promise.
3. **Lead with the group `now`.** Say plainly that a row under `after` gives
   its space back only after updates, and that a rollback point is what
   lets an update be undone.
4. **A cache beside its app's use is two facts.** "1.4 GiB, Chromium, last
   opened Oct 22" may be said. Do not say a cache is safe because its app
   is unused, or needed because it is used: say each row's own `undo` line.
5. **Never add sizes up.** Give each row's `reading`. There is no total
   unless a figure gives one.
6. **An unused app is listed, never removed here.** Give its name, since
   when it was never seen open, and its size. Removing is "Remove apps I
   don't use", one app at a time: name it; do not start it.
7. **Do not clear anything and do not give commands to run.** If the user
   wants it done, that is "Free up space".

## Answer

The rows under `now`, largest first: what it is, its size, what undoing it
means. Then what frees only later, in a sentence. Then, if the user asked
about caches, the two or three largest cache folders with their apps and
when each was last opened. Then the apps never opened, with "Remove apps I
don't use" for the removing. Then anything not measured, named as such.
