---
name: which-apps-did-i-install-lately
description: >
  List the apps installed most recently on an Omarchy machine, newest
  first, each with its install day, its size and when it was last opened,
  from Worldpoint's own figures. Read only: it changes nothing and asks
  nothing. Use when the user asks what they installed recently, or picks
  "Which apps did I install lately?" in the Worldpoint card. Triggers:
  what did I install lately, recently installed apps, newest apps, what
  did I install this month, when did I install this app, apps I added
  recently, latest installs, what is new on my computer, install history.
---

# What was installed lately

Worldpoint knows the day each app's package was installed, where the
system's own log says so. You list them newest first.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json apps installs
```

`apps installs` has `installed_lately`: the apps whose install day is
known, newest first, each with its `name`, `installed_text` (the day), its
`size_text` and `last_text` (when it was last opened). `count` is how many
have a known install day, `no_day_count` how many do not, and
`installed_lately_left_out` how many older ones the list leaves out.

A figures file whose `state` is `nothing` or `unavailable` has no figures in
it yet: Worldpoint has not worked that part out. Say so; never fill the gap.

## Its own rules

1. **Only the apps on the list.** An app that is not on it has no known
   install day: say so if the user asks about one, never guess.
2. **The day is `installed_text`, as written.** Do not work out how long
   ago it was.
3. **The order is Worldpoint's:** newest first. Do not sort again.
4. **It lists apps, not everything.** A program with no launcher is not an
   app here; say so if the user expects one.
5. **Keep it to the newest ten** unless the user asks for more or names a
   time.

## Answer

The newest installs, one a line: name, the day, its size, last opened. If
one of them was never opened, say so in passing.
