---
name: back-up-my-history
description: >
  Save a backup of everything Worldpoint recorded on an Omarchy machine as
  one file, in the Backups folder in the user's home or a folder they
  name. It acts: it writes that one file, and only after one yes. Nothing
  of Worldpoint's is changed by it. Use
  when the user wants a copy of their screen time and disk history, is
  moving to a new computer, or picks "Back up my history" in the
  Worldpoint card. Triggers: back up my history, save a copy of my data,
  export everything, back up Worldpoint, I am getting a new computer, keep
  my screen time safe, make a backup, copy my history to a drive, archive
  my data.
---

# Backing up the history

One command of Worldpoint's own writes one file: what it recorded and what
the user set. It only reads Worldpoint's files.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task
changes something: one question, then only the plan's commands.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json about
```

`about` has `records`, what Worldpoint recorded, each with `what` it is
and its `size_text`, and `space_taken_text`, what all of it takes.

## The plan

The plan is already written for you too, as one more file: a backup into
the Backups folder in the user's home, which the backup makes if it is not
there. It is what this prints; it changes nothing but Worldpoint's own note
of the folder it planned:

```
<plugin>/bin/worldpoint plan back-up-my-history
```

The plan's `state` is `ok` when the backup can be written. Then `question`
is the one question to ask, in Worldpoint's words; `holds` says in one
line what the backup holds; and `steps` holds one step: its `command`, the
exact line to run. The command names the folder, and Worldpoint takes no
other: it backs up only into the folder the last plan named. `notes` is
what to tell the user.

If the user names another folder in answer, this plans it again, once.
`FOLDER` is its full path, as one word, and it must be there already:

```
<plugin>/bin/worldpoint plan back-up-my-history FOLDER
```

**Any other `state` means there is nothing to run.** Say what `notes`
says and stop. Ask nothing: there is nothing to say yes to.

## Its own rules

1. **Ask the plan's `question` first, word for word, once.** Then `holds`,
   in one line. Nothing before the question, and no question of your own,
   before or after. Nothing is changed before the yes.
2. **A folder named in answer is planned again** as above, as the user
   gave it. If its `state` is `ok`, ask that plan's `question`, word for
   word: it names the folder as Worldpoint found it. Run its command only
   after the yes to that question. If not, say its `notes` and stop. Never
   pick a folder for them, and never make one: only the backup makes the
   Backups folder.
3. **Run only the plan's command**, its `command` exactly as written, and
   only after the yes. Never copy Worldpoint's files yourself, and never
   open or read them.
4. **If you cannot stop and ask** before running a command, run none: show
   the plan's commands and let the user run them.
5. **Say what the command said:** its `text`, as it is. It names the file.
6. **Restoring is not this task.** The user restores from the card: Ask ›
   Worldpoint › Restore my history from a backup. Say so if asked, and
   never run a restore yourself.

## Answer

Before: the plan's question, then `holds`. After the yes: the line the
command printed.
