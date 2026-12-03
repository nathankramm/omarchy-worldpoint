---
name: which-apps-take-the-most-space
description: >
  List the installed apps on an Omarchy machine by the space they take,
  largest first, each with how much it is used and when it was last
  opened, from Worldpoint's own figures. Read only: it changes nothing and
  asks nothing. Use when the user asks which apps are biggest, or picks
  "Which apps take the most space?" in the Worldpoint card. Triggers:
  which apps take the most space, biggest apps, largest programs, what
  app is using the most disk, apps sorted by size, heavy apps, which
  apps are huge, app sizes, big apps I barely use.
---

# The apps by size

Worldpoint knows what each app's own package takes, what its cache takes,
and how much the app is used. You list them largest first, with their use
beside them.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json apps sizes
```

`apps sizes` has `by_size`: the apps whose installed size is known, largest
first, each with its `name`, its installed size as `size_text`, its cache
as `cache_text`, `last_text` (when it was last opened) and `window_text`
(its time in the last 90 days). `count` is how many apps there are in all,
`known_count` how many have a known size and `unknown_count` how many do
not; `unknown_names` names those. `by_size_left_out` is how many smaller
apps the list leaves out.

A figures file whose `state` is `nothing` or `unavailable` has no figures in
it yet: Worldpoint has not worked that part out. Say so; never fill the gap.

## Its own rules

1. **The order is Worldpoint's.** Do not sort again, and do not rank by
   anything else.
2. **Size beside use is two facts.** "1.2 GiB; last opened Jun 2." Never
   say an app is too big for how little it is used: that is the user's to
   judge.
3. **`unknown` is unknown.** Say how many apps have no known size, as
   `unknown_count` has it: never count them yourself, and never guess a
   size from an app's name.
4. **The installed size and the cache are two sizes.** Never add them.
5. **Keep the list short:** the ten largest unless the user asks for more.
6. **Removing is another task:** "Remove an app completely". Name it; do
   not start it.

## Answer

The largest apps, one a line: name, installed size, cache where it has
one, last opened. Then how many have no known size. Then where to go to
remove one.
