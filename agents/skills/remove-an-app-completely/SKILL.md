---
name: remove-an-app-completely
description: >
  Remove one app from an Omarchy machine, with its own cache folders, by a
  plan Worldpoint makes. It acts: it says when the app was last used, shows
  every command, and runs them only after one yes. It plans a removal for
  any app the user picks, unless Omarchy or another package needs it. Use when
  the user names an app to uninstall, or picks "Remove an app completely"
  in the Worldpoint card. Triggers: remove this app, uninstall this app,
  delete this app completely, get rid of this program, uninstall and
  clean up, remove an app and its files, wipe this app, take this app off
  my computer, remove a web app.
---

# Removing one app, whole

Worldpoint plans the removal; you ask its one question and, after a yes,
run it. It plans for any app the user picks, used or not, as long as
nothing else on the machine needs it. Where something does, it plans
nothing and says what needs the app.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task
changes something: one question, then only the plan's commands.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json apps names
<plugin>/bin/worldpoint json unused
```

`apps names` has, under `apps`, the apps Worldpoint can tell apart, by
name: each one's `id`, its `name`, and `last_text`, when it was last
opened. Where the app was picked in the card, `chosen` is its id and
`apps` holds that app alone. `unused` has
`candidates`, the apps Worldpoint never saw open, each with its `name` and
`size_text`.

## The plan

Where the app was picked in the card, your instructions name the plan's
file: it is already written. Where they say no app was chosen yet, ask
which app, then this prints its plan. It changes nothing:

```
<plugin>/bin/worldpoint plan remove-an-app-completely APP
```

`APP` is the app's `id`, exactly as `apps names` has it, as one word.

The plan's `state` is `ok` when there is something to do. Then `question`
is the one question to ask, in Worldpoint's words, and `steps` holds what
will run: each step's `text`, its `command` (the exact line to run), its
`size_text` where Worldpoint measured it, and its `undo`. A step whose
`by_user` is true asks for the password: the user runs it, not you.
`notes` is what to tell the user. `receipt` has three more commands of
Worldpoint's own. `before_command` and `after_command` note free space on
either side of the change and record it, so you never read free space or
work out what was freed; `none_command` ends the receipt when no step ran.
The steps are numbered from 1, in the plan's order.

**Any other `state` means there is nothing to run.** Say what `notes`
says and stop. Ask nothing: there is nothing to say yes to.

## Its own rules

1. **Find the app first.** Match what the user said against `name`. If none
   fits, or more than one does, show the ones that could be meant and let
   the user say which. That is finding out what is wanted, not the
   question.
2. **No plan, no removal.** When the plan's `state` is not `ok`, say what
   `notes` says and stop. Never remove the app another way: not with
   `pacman`, not with `omarchy pkg drop` typed by you, not by deleting its
   files. Worldpoint refused because Omarchy or another package needs the
   app, or because it cannot tell exactly what would be removed.
3. **Show every command first.** One short list: each step's `text`, its
   size where there is one, and its `command`. Then:
4. **Ask the plan's `question`, word for word, once.** It is the only
   question of this task. Put nothing in its place and add no question of
   your own, before or after. Nothing is changed before the yes.
5. **After the yes, only the plan's commands**, each `command` exactly as
   written, in order: `before_command`, the steps, then `after_command`
   followed by the numbers of the steps that ran, each once
   (`… --json 1 2`). A step whose `by_user` is true is the user's to run:
   give them the line and wait until they say it is done; then it ran, and
   its number is named too. If one fails, stop and say so.
6. **A step that did not run is not named.** The user may still say no
   when your tool asks them again before a command: that step did not run,
   so leave its number out. If no step ran, run `none_command` in place of
   `after_command` and say that nothing was changed. `after_command` with
   no number is refused: Worldpoint records nothing that did not happen.
7. **If you cannot stop and ask** before running a command, run none: show
   the plan's commands and let the user run them.
8. **Its settings stay.** Worldpoint does not know an app's settings
   folders and you do not go looking for them. Say what `notes` says.
9. **Say what `after_command` printed:** its `text`, as it is. Never read
   free space yourself.

## Answer

Before: the app, the steps with their commands, then the plan's question,
which says when the app was last used. After the yes: what ran, and the
receipt's line.
