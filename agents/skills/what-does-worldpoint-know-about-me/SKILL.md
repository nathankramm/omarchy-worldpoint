---
name: what-does-worldpoint-know-about-me
description: >
  Say what Worldpoint records about the user on an Omarchy machine, where
  it keeps it, who can read it and what leaves the computer, in
  Worldpoint's own words. Read only: it changes nothing and asks nothing.
  Use when the user asks about privacy or their data, or picks "What does
  Worldpoint know about me?" in the Worldpoint card. Triggers: what does
  Worldpoint know about me, what data does it collect, is my data private,
  does it send anything, where is my data stored, does it record what I
  type, does it see my browsing, who can see my screen time, can I delete
  my data.
---

# What Worldpoint keeps

Worldpoint keeps what it needs to show its two halves, on this computer
only. You say exactly what, from Worldpoint's own account of itself.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json about
```

`about` has `records`, one for each part: `what` it is, a `detail` of what
is recorded and what is not, `where` it is kept and, where it has a folder
of its own, how much that takes as `size_text`. The Ledger's part also
has `never`, what it never holds, and `looks_at`, what Worldpoint looks at
each minute to record it. `space_taken_text` is what
all of Worldpoint's own data takes. `yours_to_edit` lists
the files that are the user's own to change. `leaves_this_computer` says
what is sent anywhere; `private` says who can read the files; `to_delete`
says how the user can delete what was recorded.

## Its own rules

1. **Say it as Worldpoint says it.** Every sentence in `about` may be given
   as it is. What is not recorded matters as much as what is: say both.
2. **Promise nothing the figures do not.** Do not say the data is
   encrypted, backed up or anonymous. If the user asks something `about`
   does not answer, say that it does not say.
3. **Your own part is not Worldpoint's.** `leaves_this_computer` says a
   report or a task's figures reach the user's AI only when they ask. Say
   so plainly, this answer included: what you were given for it is the
   file named above, nothing more.
4. **Do not open the folders.** Name `where` if the user asks; do not read,
   list or summarise what is in them.
5. **Deleting is as `to_delete` says.** Do not offer to delete anything
   yourself.

## Answer

What is recorded, part by part, each with what is not; for the Ledger,
what it never holds and what Worldpoint looks at to record it. Then where it is
kept, how much space it takes and who can read it. Then what leaves the computer. Then how to
delete it.
