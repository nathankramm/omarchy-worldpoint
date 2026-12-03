---
name: will-something-fit-on-my-disk
description: >
  Say whether something of a size the user names would fit on an Omarchy
  machine's disk, in one sentence of Worldpoint's own: yes, yes but under
  a warning line, or no and how much would fit. Read only: it changes
  nothing, and asks only for the size. Use when the user asks before a big
  download or install, or picks "Will something fit on my disk?" in the
  Worldpoint card. Triggers: will this fit, do I have room for a 50 GB
  game, can I download this, is there enough space, how much can I still
  add, do I have space for this, will my disk be full after this, room for
  a big file, can I install this.
---

# Will it fit

Worldpoint does the subtraction and says the answer. You ask for the size,
pass it on, and quote what comes back.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
a file, what this prints:

```
<plugin>/bin/worldpoint json fit
```

Its `question` is the one question this task asks: how big the thing is,
with the most that fits. `answer` says so when free space has not been
measured yet.

## The size

Once the user names a size, run this one command with their words for it,
as they said them:

```
<plugin>/bin/worldpoint fit <size>
```

It only reads. Its `answer` is the whole answer, in one or two sentences.
`soon` is a second sentence when space is falling fast enough to matter
within a month; it is empty otherwise. Its `state` is `no-size` when it
could not read a size: then say its `answer` and stop.

## Its own rules

1. **Ask the `question`, word for word, once,** unless the user already
   named a size: then skip it and run the command. Ask nothing else.
2. **Quote `answer`, then `soon` if it has words.** Nothing more: no list
   of warning lines, no forecast, no second unit. Never subtract or
   convert yourself.
3. **Run only `worldpoint fit`, and only with the size the user said.**
4. **If the answer is no, or says a warning is coming,** you may add one
   line: the card's Ask page has "Free up space".

## Answer

The question, if no size was named. Then `answer`, and `soon` when it has
words. That is all.
