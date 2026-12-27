---
name: remove-apps-i-dont-use
description: >
  Go through the apps a Worldpoint report lists as unused on an Omarchy
  machine and remove the ones the user agrees to, with the report's own
  commands. It acts: one app at a time, each only after one yes to that
  app. Use when the user asks to remove apps they never open, or picks
  "Remove apps I don't use" in the Worldpoint card. Triggers: remove apps I
  don't use, uninstall unused apps, apps I never open, clean up my apps,
  get rid of old apps, remove bloat, uninstall what I never use, too many
  apps installed, delete unused programs.
---

# Removing apps the user never opens

Worldpoint lists an app as unused only when it has a launcher, was never
seen open since it could have been, and nothing else on the machine needs
it. It computed the list and every command, and removed nothing.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task
changes things, one app at a time.

## The list

Read the report you were given: it is the "Unused apps" section of
Worldpoint's report, and nothing else. Or run this and read what it prints:

```
<plugin>/bin/worldpoint json unused
```

`candidates` is the list: each app's `name`, `since_text` when it has not been
opened, its size where known (`size_text`), its `key`, and `command`, the
one command that removes it.

## Its own rules

1. **Only candidates.** Never remove an app under "Can't tell", one that is
   waiting, kept or protected, or one that is not on the list at all. An
   app Omarchy or another package needs is never on it: do not go looking
   for more.
2. **One app, one yes.** Take the candidates one at a time: say what the app
   is, show its size and its command exactly as printed, and ask one
   question: remove it, yes or no. Run that one command only after the yes
   to that one app. Never run more than one removal per approval, and
   never batch them.
3. **Only the report's command**, word for word: `omarchy pkg drop <package>`
   or `omarchy-webapp-remove "<Name>"`. Never `omarchy-remove-preinstalls`,
   never `pacman` directly, never a command you build from a name.
4. **If you cannot stop and ask** before running a command, run none: show
   the commands and let the user run the ones they agree with.
5. **The sudo password is the user's.** `omarchy pkg drop` asks for it; hand
   that command to the user to run, and wait for them to say it is done.
6. **Worldpoint keeps the receipt.** Before the first removal run
   `<plugin>/bin/worldpoint receipt remove-apps-i-dont-use start --json`.
   After the last, run
   `<plugin>/bin/worldpoint receipt remove-apps-i-dont-use --json KEY ...`
   once, with the key of each app that was removed: the report's Sizes
   table gives it under Key (`package:<package>` or `webapp:<Name>`), each
   as one word, quoted where it holds a space. Say the `text` it prints, as
   it is. Never read free space or work out what was freed yourself. A
   removal the user declined, at your question or when your harness asked
   again, did not run: leave its key out. If the receipt was started and
   no app was removed, end it with
   `<plugin>/bin/worldpoint receipt remove-apps-i-dont-use --json none`
   and say that nothing was changed. If it was never started, run neither.
7. **Keep is the user's too.** If they want an app kept for good, tell them
   to click Keep on its row in the Worldpoint card; do not edit Worldpoint's
   files.

## Answer

Say how many candidates there are, then start with the first. After each
yes or no, move to the next. At the end, list what was removed and what was
kept, give the receipt's line, and say that the list refreshes on its own
within a few hours.
