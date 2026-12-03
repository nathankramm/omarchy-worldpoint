---
name: which-apps-dont-i-use
description: >
  List the installed apps on an Omarchy machine that were never opened,
  from Worldpoint's own checks: each with since when, its size, and why
  Worldpoint is sure nothing else needs it. Read only: it changes nothing
  and asks nothing. Use when the user asks which apps they never use, or
  picks "Which apps don't I use?" in the Worldpoint card. Triggers: which
  apps don't I use, apps I never open, unused apps, what apps can I
  remove, which programs do I not need, apps I forgot about, what is
  installed that I never use, least used apps, apps wasting space.
---

# The apps never opened

Worldpoint calls an app unused only when it is sure: the app has a launcher,
no window of it was ever seen in front since it could have been, and
nothing else on the machine needs it. It would rather say nothing than be
wrong.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json unused
<plugin>/bin/worldpoint json apps use
```

`unused` has `candidates`, the apps Worldpoint offers: each one's `name`,
`since_text` (the day from which it was never seen open), `days` (how many days
that is), its size as `size_text` (a web app is only a `launcher`), and
`command`, what would remove it. `kept` lists apps the user said to keep,
`waiting_tracked` the ones Worldpoint has not watched for `min_tracked`
days yet.

`apps use` has the apps Worldpoint can tell apart, under `apps`, the least
used in the last 90 days first and those whose time is unknown last: each
one's `name`, `last_text` (when it was last opened), `window_text` (its
time in the last 90 days), `week_text` (this week) and `installed_text`.
`count` is how many apps there are in all.

A figures file whose `state` is `nothing` or `unavailable` has no figures in
it yet: Worldpoint has not worked that part out. Say so; never fill the gap.

## Its own rules

1. **Only `candidates` are unused.** An app that is not on the list is not
   unused, however little time it has: Worldpoint could not rule out that
   something needs it, or cannot tell its windows apart.
2. **"Never seen open" is since `since_text`**, not for ever. Say the day.
3. **Little-used is not unused.** If the user asks about apps they rarely
   open, give `last_text` and `window_text` from `apps use` side by side,
   in its order, and say these are not on the list.
4. **Show no command to run.** Removing is "Remove apps I don't use", one
   app at a time. Name it; do not start it.
5. **Never add the sizes up.**

## Answer

How many apps are on the list. Then each: its name, since when, its size.
Then anything kept or still waiting, in a sentence. End by naming "Remove
apps I don't use" for the removing.
