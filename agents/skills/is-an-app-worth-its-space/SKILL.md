---
name: is-an-app-worth-its-space
description: >
  Put one app's use beside its space on an Omarchy machine, from
  Worldpoint's own figures: its time this week and in the last 90 days,
  when it was last opened, when it was installed, and its cache. Read only:
  it changes nothing and asks nothing. Use when the user wonders whether to
  keep an app, or picks "Is an app worth its space?" in the Worldpoint
  card. Triggers: is this app worth keeping, how much do I use this app,
  how big is this app, should I keep this app, when did I last open it,
  how much space does it take, do I still use this, app size and usage,
  is it worth the space.
---

# One app: use beside space

Worldpoint knows each app's time and which folders are certainly its own.
You put the two side by side for the app the user names. Whether it is
worth it is theirs to say.

Worldpoint's time is Active, by its one rule (rule 8 of the shared rules):

> Each minute your laptop is awake goes to exactly one thing. If you used
> the keyboard, mouse or touchpad, pauses under 5 minutes included, it goes
> to the app on screen. If not, to what was playing audio or video. Those
> two are Active. If nothing was playing, to an agent that was working, or
> else to the program keeping the laptop busy: the laptop on its own, kept
> in the Ledger. Otherwise it is Idle.

**The shared rules bind this task:** read `<plugin>/agents/RULES.md` first.
`<plugin>` is the folder this file is in, three levels up. This task only reads.

## The figures

When Worldpoint starts this task the figures are already written for you as
files, one for each of these:

```
<plugin>/bin/worldpoint json apps details
<plugin>/bin/worldpoint json unused
```

`apps details` has, under `apps`, the apps Worldpoint can tell apart, the
least used first: each one's `id`, `name`, `week_text` (its time this week),
`window_text` (the last 90 days), `last_text` (when it was last opened)
and `installed_text`; its installed size as `size_text` and its cache as
`cache_text`; `removal_text`, whether it could be removed, in a sentence;
and `folders`, the cache folders that are certainly its own, each with its
`path` and `size_text`. `count` is how many apps there are in all.

`unused` has `candidates`: an app on it was never seen open, with its
`size_text`.

A figures file whose `state` is `nothing` or `unavailable` has no figures in
it yet: Worldpoint has not worked that part out. Say so; never fill the gap.

## Its own rules

1. **Find the app first.** Match what the user said against `name`. If none
   fits, or more than one does, show the ones that could be meant and let
   the user say which.
2. **Two facts, side by side.** "80h in the last 90 days; its cache is
   1.4 GiB." Never divide one by the other, and never rank apps by a ratio.
3. **Only what Worldpoint is sure of.** A folder is an app's only when it
   is in that app's `folders`. An installed size that reads `unknown` is
   unknown.
   Say so; never guess from the app's name.
4. **The verdict is the user's.** Do not say an app should go or stay. If
   it is on `candidates`, say that Worldpoint never saw it open.
5. **Whether it can be removed safely is `removal_text`, as it is.** Where
   it says Omarchy or another package needs the app, say so plainly: that
   app should stay.
6. **Its folders are the ones listed for it.** Give each cache folder's
   `path` and `size_text`. Worldpoint does not know an app's settings
   folders: say so, and do not go looking.
7. **Removing or clearing is another task:** "Remove an app completely" or
   "Clear an app's cache". Name it; do not start it.

## Answer

The app's name. Its use: this week, the last 90 days, last opened. Its
space: installed size where known, its cache and the folders that are its
own. Whether it could be removed, as Worldpoint says it. Then, if it is on
the unused list, that it is. One line on what the user could do next.
