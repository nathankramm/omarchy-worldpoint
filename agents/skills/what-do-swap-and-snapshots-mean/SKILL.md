---
name: what-do-swap-and-snapshots-mean
description: >
  Explain in plain words what each part of an Omarchy machine's disk is, as
  Worldpoint's Usage page lists them: Home, System, /var, Swap, Snapshots,
  Factory snapshot, Metadata, Reserved and Free, each with its size. Read
  only: it changes nothing and asks nothing. Use when the user asks what a
  row on the disk page means, or picks "What do Swap and Snapshots mean?"
  in the Worldpoint card. Triggers: what is swap, what are snapshots, what
  does metadata mean, what is reserved space, what is the factory
  snapshot, what is /var, can I delete swap, why are snapshots so big,
  what do these disk rows mean.
---

# What the rows are

Some of the rows on the Usage page are not the user's files at all, and
their names say little. Worldpoint has a plain sentence for each.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json usage
```

`usage` has `rows`, each part of the disk as the Usage page lists it: its
`label`, its size as `text`, and `means`, what it is in Worldpoint's own
words. `free_text` is what is free.

Where a figure says `not-measured`, or a size is empty, it was not measured:
say so in those words. Never fill the gap, and never measure it yourself.

## Its own rules

1. **Say what a row is as Worldpoint says it:** its `means`, as it is. You
   may put it more simply; never add a fact it does not hold.
2. **Give the size beside it**, the row's `text`, where it was measured.
3. **Swap, Snapshots, Factory snapshot, Metadata and Reserved are not for
   the user to clear.** Say so plainly if they ask. A snapshot is what
   lets an update be undone, and Omarchy rotates them by itself.
4. **If the user asked about one row, answer that one** and stop. If they
   asked about all, take them in the page's order.
5. **What could be cleared is another task:** "What can I clear without
   missing it?". Name it; do not start it.

## Answer

Each row asked about: its name, its size, what it is. One line on which of
them are the user's own files, and which are the system's.
