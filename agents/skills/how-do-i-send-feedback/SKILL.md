---
name: how-do-i-send-feedback
description: >
  Tell the user how to report a problem with Worldpoint or send a
  suggestion: where to send it, what to say, and the short problem report
  Worldpoint writes for the purpose. Read only: it changes nothing and
  asks nothing. Use when the user wants to report a bug or give feedback,
  or picks "How do I send feedback?" in the Worldpoint card. Triggers: how
  do I report a bug, send feedback, report a problem with Worldpoint, who
  do I tell, I found a bug, suggest a feature, where do I complain, how to
  contact the author, file an issue.
---

# Sending feedback

Worldpoint sends nothing by itself, so a report is something the user
writes and sends. You help them write a good one that gives nothing
private away.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json feedback
```

`feedback` has `where`, the page to report on, and `where_note`, what to
do while there is none; `say`, the three things a good report says; `send`,
the lines of Worldpoint's own problem report; and `do_not_send`, what to
keep back.

## Its own rules

1. **Where is `where`.** If it is empty, say what `where_note` says. Never
   make up an address, a site or a name.
2. **What to say is `say`,** in order. Ask the user nothing: if they
   already told you what went wrong, put it into those three.
3. **Give `send` as it is,** in one block the user can copy. Add nothing
   to it and take nothing out. It names no file, no folder and no app,
   and you add none: no path, no user name, nothing from elsewhere.
4. **Say what to keep back,** as `do_not_send` has it.
5. **Do not send anything yourself,** and do not open a page.

## Answer

Where to send it. The three things to say. The block to paste. One line on
what not to send.
