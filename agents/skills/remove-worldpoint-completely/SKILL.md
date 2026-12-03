---
name: remove-worldpoint-completely
description: >
  Remove Worldpoint from an Omarchy machine by the plan it makes itself:
  first the exact-sizes helper and its sudo rule, by Worldpoint's own
  removal, then the plugin. It acts: it shows every command first and runs
  them only after one yes. What was recorded stays unless the user asks.
  Use when the user wants Worldpoint gone, or picks "Remove Worldpoint
  completely" in the Worldpoint card. Triggers: remove Worldpoint,
  uninstall Worldpoint, delete this plugin, get rid of the screen time
  widget, take Worldpoint off my bar, uninstall the disk widget, remove
  the plugin and its helper, how do I uninstall this, I do not want
  Worldpoint any more.
---

# Removing Worldpoint

Worldpoint has two parts to remove, in one order: a small helper that
measures exact sizes with the system's permission, and the plugin. The
plugin's own script is what removes the helper, so the helper goes first.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task
changes something: one question, then only the plan's commands.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json about
```

`about` has `records`, what Worldpoint recorded, each with `what` it is and
`where` it is kept, and `to_delete`, how the user can delete it.

## The plan

The plan is already written for you too, as one more file. It is what this
prints, and it changes nothing:

```
<plugin>/bin/worldpoint plan remove-worldpoint-completely
```

The plan's `state` is `ok` when there is something to do. Then `question`
is the one question to ask, in Worldpoint's words, and `steps` holds what
will run: each step's `text`, its `command` (the exact line to run), its
`size_text` where Worldpoint measured it, and its `undo`. A step whose
`by_user` is true asks for the password: the user runs it, not you.
`notes` is what to tell the user. Where the helper is not installed there is one step,
the plugin's. `notes` says the order, what stays, and what the plan does
not touch.

## Its own rules

1. **The plan's order is the order.** The helper and its sudo rule first,
   through Worldpoint's own removal; the plugin last. Never the other way
   round, and never remove the helper or its rule by hand.
2. **Show every command first.** Each step's `text`, its `undo` and its
   `command`; then what `notes` says stays. Then:
3. **Ask the plan's `question`, word for word, once.** It is the only
   question of this task. Put nothing in its place and add no question of
   your own, before or after. Nothing is changed before the yes.
4. **After the yes, only the plan's commands**, each `command` exactly as
   written, in order. A step whose `by_user` is true is the user's to run:
   give them the line and wait until they say it is done before the next.
   If one fails, stop and say so: do not go on to the next.
5. **If you cannot stop and ask** before running a command, run none: show
   the plan's commands and let the user run them.
6. **What was recorded stays.** Do not delete, move or empty Worldpoint's
   folders. If the user asks for the data to go too, say what `to_delete`
   says, and that it has to happen before the plugin is removed. Never
   delete it yourself.
7. **Nothing else is touched.** Not the bar's other widgets, not Omarchy's
   settings, and not the two older plugins Worldpoint replaced or what they
   recorded: they are not Worldpoint's. If the user wants those gone too,
   that is a separate thing to ask for.
8. **No receipt.** This removal frees almost nothing and its command goes
   with the plugin: say what ran, and no figure.

## Answer

Before: the steps in order with their commands, what stays, and what is
not touched; then the plan's question. After the yes: what ran, and that
the icon leaves the bar when the shell next restarts.
