<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/banner-dark@2x.png">
  <img src="screenshots/banner-light@2x.png" width="1280" alt="Worldpoint, Time &amp; Space: a light cone drawn in fine lines, future above and past below, cut by the grid of the present; an amber world line climbs the past cone to a bright point where the two meet, labelled (x, y, z, t). Beside it: &quot;Your screen time and your disk space, in one point on the bar,&quot; and Minkowski's 1908 definition of a world-point.">
</picture>

# Worldpoint: Time & Space

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/logo-dark.svg">
  <img src="screenshots/logo-light.svg" width="72" align="right" alt="Worldpoint's mark: a light cone, two triangles meeting tip to tip like an hourglass, with a dot where they meet.">
</picture>

**Screen time and disk space for Omarchy, in one bar icon and one card.** How
much time each app gets, hour by hour, and where the disk space went, what is
safe to clean and when you will run low. Plus the one thing only both can tell
you: **the apps you never open that still take space.** Everything stays on
your machine.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/venn-dark.svg">
  <img src="screenshots/venn-light.svg" width="480" alt="Two circles, Time (screen time per app) and Space (disk space and cleanup), overlapping in Unused apps.">
</picture>

## 1.0

**This is Worldpoint 1.0.** It shows four things, all in one card:

- **Time**: your Active time per app, by day, week, month and year.
- **The Ledger**: what every awake minute went to, you or the laptop on
  its own.
- **Space**: free space, what uses the disk, what is safe to clean and
  when you will run low.
- **Ask**: questions and jobs for your AI, each with Worldpoint's own
  figures.

Active is you and what is playing. An agent's work and a busy program's
are the laptop on its own: they are on the Ledger page only. It was used
every day on one Omarchy laptop before 1.0; other computers will show what
that one could not, so the known limits are [listed plainly](#limitations).

- **What works:** screen time per app, hour by hour; free space with its
  levels, forecast and notifications; exact sizes and safe cleanup on btrfs
  (after a one-time setup with your password); Unused apps; and the Ask
  page's 46 rows, each a question or a job for your AI. A job that changes
  something asks one question first and changes nothing before your yes.
- **Found a bug?** Open an issue at
  [github.com/nathankramm/omarchy-worldpoint/issues](https://github.com/nathankramm/omarchy-worldpoint/issues):
  what you did, what you expected and what happened. In the card, **Ask ›
  Worldpoint › How do I send feedback?** writes a problem report to paste
  there; it names no file, folder or app of yours.

## Install

```
omarchy plugin add https://github.com/nathankramm/omarchy-worldpoint --enable
```

`--enable` puts the icon on the bar. Worldpoint can run beside the two older
plugins it replaces; it never writes their files, and their history can come
over later (see [Bringing your history over](#bringing-your-history-over)).
Exact sizes on btrfs are optional: the card offers them under Space.

## Update

```
omarchy plugin update io.github.nathankramm.worldpoint --yes
omarchy restart shell
```

Restart the shell after every update. Without it the bar shows the new
card over the old recorder until the next login. The recorder hands what
it holds to the next one, so a restart loses no minute but in the two
rare cases named under What counts. Back up first if you like: **Ask ›
Worldpoint › Back up my history**.

What an update keeps depends on where you come from:

- **From 0.9.6 or newer:** your history, names and settings stay as they
  are.
- **From 0.9.5 or older** (0.9.4 was the last public release): Time starts
  fresh, once. Time counted the old way is moved into `before-ledger/` in
  Worldpoint's folder and is never shown again; the first day reads
  "ledger from" and the time of the update. Your disk history, names and
  settings stay.

**Updating from 1.0.2 or older with exact sizes set up.** The small helper
that measures them changed, so the Space page says "Exact sizes need an update"
once. Choose **Update** there and give your password; exact sizes pause
until then, and free space, the levels and the trend go on as before.

## Uninstall

1. If you set up exact sizes: right-click the bar icon → **Remove exact sizes**
   (removes the read-only helper and its sudo rule; asks for your password).
2. `omarchy plugin remove io.github.nathankramm.worldpoint`
3. Its own files, if you want them gone too: the history and your settings in
   `~/.config/omarchy/worldpoint/`, the disk state and the files written for
   your AI in `~/.local/state/worldpoint/`:

   ```
   rm -rf ~/.config/omarchy/worldpoint/ ~/.local/state/worldpoint/
   ```

Removed the plugin first? Remove the helper and its rule with
`sudo rm /etc/sudoers.d/worldpoint-measure /usr/local/libexec/worldpoint-measure`.

Set up asked pacman for `compsize` and `btrfs-progs`, and installed only
the ones that were missing. Both stay installed.
`sudo pacman -Rs compsize` if nothing else uses it; leave `btrfs-progs`
unless you know nothing else needs it: `pacman -Qi btrfs-progs` lists,
under "Required By", the packages on your computer that do.

What you saved yourself stays where you saved it: reports and spreadsheets
in `~/Documents` (`worldpoint-*.md`, `worldpoint-*.csv`) and backups in
`~/Backups` (`worldpoint-backup-*.tar.gz`). Each holds figures from your
history, a backup all of it: delete them too if you want nothing left.

## The name

A *world-point* (Minkowski's *Weltpunkt*) is a point of space at a point of
time: the two read as one. Worldpoint shows how this machine's time and its
space are used, side by side.

## What it shows

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/time-day-dark.png">
  <img src="screenshots/time-day-light.png" width="300" alt="The card's Time page, Day: today's active time and the daily average, a link to the day's ledger, the day hour by hour with a point at now and a dotted line for the hours to come, and the apps with their times, each over a bar of its share of the day.">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/space-usage-dark.png">
  <img src="screenshots/space-usage-light.png" width="300" alt="The card's Space page, Usage: what is free of the whole disk and what is used, then Home, System, /var, Swap and Snapshots, each with a bar and what it is or its largest folders, and Free.">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/ask-disk-dark.png">
  <img src="screenshots/ask-disk-light.png" width="300" alt="The card's Ask page on its Disk tab: under Questions what you can ask about the disk, under Jobs what Worldpoint or your AI can do, Free up space first, and Ask something else last.">
</picture>

- **The bar**: the light cone, Worldpoint's mark, always. When the disk runs
  low a drive icon appears beside it with the level in a word and the free
  space ("Low 27G", "Critical 13G", "Blocked 8G"), yellow at Low and red
  from Critical.
- **Hover**: today's screen time (the total and the top three apps, each
  with a bar of its share) and one quiet line about the disk ("856 GiB
  free · steady").
- **Click**: the card, with **Time · Space · Ask** at its foot. Time has
  **Day · Week · Month · Year**; Space has **Usage · Cleanup · Trend**; Ask
  lists what you can ask for. The card never scrolls.
- **Right-click**: **Ask · Copy report · Save report**, and **Remove
  exact sizes** while the helper is installed. Ask opens the card on its Ask
  page. One report, with a Time section
  and a Space section; the Time section names the command that prints its
  exact values.

### Time

Per-app screen time, recorded in the background on your own computer. The
big figure is **Active**: the minutes you were at the laptop, using it or
watching and listening to something on it. What the laptop did on its own,
an agent working or a program keeping it busy, is kept in the Ledger and
never added to it. A focused terminal counts as the command running inside it
(`claude`, not `foot`); Chromium web apps count by host; a game from your
Steam library by its name.

#### What counts

Each minute your laptop is awake goes to exactly one thing. If you used the
keyboard, mouse or touchpad, pauses under 5 minutes included, it goes to the
app on screen. If not, to what was playing audio or video. Those two are
Active. If nothing was playing, to an agent that was working, or else to the
program keeping the laptop busy: the laptop on its own, kept in the Ledger.
Otherwise it is Idle.

The rule is the same for everyone, with two fixed numbers: the 5 minutes, and
what "busy" means (a program using 20 seconds of processor time in a minute,
a third of one core, or moving 400 MiB). The second was 64 MiB until 0.9.12
and was raised after measuring real nights: a browser left open with nobody
there moved up to 334 MiB in a minute. Days already recorded are counted
again by the new number at the update. The same rule can still give
different days on a heavier machine: more programs working in the
background cross the line more often.

Every awake minute goes into the **Ledger** (Ledger › on every Day, Week,
Month and Year page), under one of these:

| Line | What the minute went to |
| --- | --- |
| **Active**, by you | you used the keyboard, mouse or touchpad in the minute, or it falls in a pause of under 5 minutes between two uses; the app in front gets it |
| **Active**, playing | nobody typing, but audio or video was playing (a film or music alike); the player gets it |
| **On its own**, agents | nobody typing, nothing playing, and an AI agent was working (see below); the agent gets it |
| **On its own**, busy | none of those, and a program was keeping the laptop busy; the program gets it, by where it came from (an app's window, an agent, a terminal, or System) |
| **Idle** | the laptop was awake and nothing of the above happened |
| **Paused** | you paused screen time (Ask › Pause my screen time); nothing else about the minute is kept |
| **Not recorded** | the laptop was awake but Worldpoint was not running, or could not see the minute; also the last minutes before a shutdown, when nobody can tell |
| **Asleep or off** | suspended or shut down |

Only Active is the card's: the big figure, the hour chart, the apps' rows,
the averages, all-time, the bar's hover and an app's own page. Active, On
its own, Idle, Paused and Not recorded add up to the time the laptop was
awake. Under them the Ledger lists **every app** that was open or at work
in the period, each with what it did and that thing's own time: **open**
(it had a window open, on any workspace, shown or not), **used** (its time
on the card), **worked**, **busy** and **played**. They add up to more than
the lines above because things overlap. The minutes with no window in front read
Desktop. An app's own page says the same for today, this week, this month
or this year, whichever the Time card is on.

Open windows are recorded from 0.9.7 on: a day before it has none, and the
Ledger says from when they were recorded rather than make any up. A
program with no window appears only when it did something (worked, played
or kept the laptop busy). A Steam game is open whenever it has a window,
named as it is in front (its name from Steam's own files) from 0.9.8 on.
Worldpoint never sees what is inside an app, only that its window was open;
asleep or off, nothing is open.

Every list of times on the Time pages and the Ledger adds up to the total
shown above it, to the minute.

A locked screen or the screensaver is never "by you". A program that keeps
the screen awake (Stay awake, a caffeine app, a video call) does not hide
that nobody is typing: it only makes Idle larger.

What the rule cannot see, and so reads Idle:

- a long build or download you watch without touching anything, if it uses
  less than the busy line;
- one page read for more than 5 minutes without scrolling;
- the minutes after your last touch: a minute is yours up to the last key
  press or pointer move, never for the 5 minutes after it;
- the last minutes before the laptop goes to sleep, and the minute it wakes
  in: when the lid closes, Worldpoint knows only that you were there at
  some point in the 5 minutes before, so up to 4 of them read Idle each
  time;
- listening with a screen reader, or playing an instrument into the laptop;
- an audio-only call that uses little processor time;
- mpv without its MPRIS plugin (it does not say it is playing);
- an agent's waiting at its prompt.

When the shell is asked to stop and starts again (an update, a restart),
nothing is lost: it hands what it holds to the next one. Two rare
exceptions read Not recorded: a minute Worldpoint failed to look at just
before the stop, and a minute the stop cut off in the half second before
its look. When the shell is killed or crashes, or the laptop loses power,
the minutes Worldpoint had seen but not yet written read Not recorded: up
to the last 20 minutes, since it writes what it has settled at least every
15 minutes and a minute settles 5 minutes after it ends. They are never
guessed. A shutdown or a reboot ends the shell the same way, and then
Worldpoint cannot tell when the laptop went down, only when it last wrote.
The minutes up to that write read Not recorded, and so do the 15 after it,
which it may still have been running; only what lies beyond reads asleep
or off. So a minute you were at the laptop never reads asleep, and up to
15 minutes it was already off can read Not recorded.

When the clock is set ahead (a hardware clock that was behind, a dead
clock battery), the minutes it skipped read asleep or off: no laptop was
awake in them. When the clock reads earlier than minutes Worldpoint has
already recorded, it waits for the clock to reach them and records
nothing meanwhile. The card says "The clock was set back: recording
starts again at 10:15.", with the day when that is not today. A clock
that ran ahead and one that is behind for a moment (a date typed wrong, a
start before the network has set the clock) look the same, so no minute
Worldpoint saw is taken back on one reading of the clock. Two things are
taken back, and only once the clock has read behind three minutes in a
row. One is minutes nobody saw, written for a time that has not come.
The other is everything written after the clock was set ahead, when the
clock is back where it stood before: that the laptop's own running time
proves (a date set ahead by mistake and put right). Then Worldpoint
records from the present minute on. The minutes it was running but
cannot place read Not recorded, and a day's file that loses minutes this
way is kept as it was beside the new one, never deleted. A laptop that
starts with its hardware clock ahead, and records a minute before the
network corrects it, waits that long: nothing tells it which clock was
wrong. Until 1.0.3 a clock set back stopped all recording without a word.

Days recorded before 0.9.8 counted an agent's and a busy program's minutes
as Active too. Every minute kept its label, so the first start after the
update counts those days again by this rule: their Active falls to the
minutes that were you, and the Ledger still shows every minute.

Time counts by this rule from the day Worldpoint is installed, or updated
to 0.9.6. The time counted before that, the old way (a window in front with
the screen on), is moved once into `before-ledger/` in Worldpoint's folder,
with a note saying what it is. It is never shown or counted again, and
Delete my history removes it with the rest. The first day is a part-day:
its page says when the ledger began ("ledger from 3:29 PM"), and averages
start the day after it.

#### Agents Worldpoint can see

An agent counts as working in a minute when a file in its own store changed
(two changes under 5 minutes apart are one stretch; nothing after the last).
Worldpoint reads only the files' modification times, never what is in them,
in the same places Omarchy's own agents panel looks:

| Agent | Where |
| --- | --- |
| Claude Code | `$CLAUDE_CONFIG_DIR/projects`, else `~/.claude/projects` |
| Codex (the CLI, its IDE extension and the desktop app) | `$CODEX_HOME/sessions` and `archived_sessions`, else `~/.codex/…` |
| OpenCode | its database and the database's `-wal` file: `$OPENCODE_DB`, else `opencode.db` or `opencode-v2.db` in `~/.local/share/opencode/` |
| Pi | `$PI_CODING_AGENT_DIR/sessions` or `$PI_CODING_AGENT_SESSION_DIR`, else `~/.pi/agent/sessions` |
| Oh My Pi | `~/.omp/agent/sessions` |
| Gemini CLI | `~/.gemini/tmp` |
| Kimchi | `$KIMCHI_CODING_AGENT_DIR/sessions`, else `~/.config/kimchi/harness/sessions` |
| DeepSeek Harness | `$DSH_HOME/sessions`, else `~/.dsh/sessions` |
| MiniMax Code (also run as `mcode` or `mavis`) | `$MINIMAX_DATA_DIR/v2/sessions` or `$MAVIS_DATA_DIR/v2/sessions`, else `~/.minimax/v2/sessions` |

While an agent runs, Worldpoint reads that one variable from the agent's own
environment, so a store moved in `.bashrc` is still found. Anything else that
writes one of these stores counts as that agent (Claude desktop chats, if
they are kept there, count as Claude Code). Every other agent (Copilot,
Crush, Grok, Antigravity, Ori, Kimi Code, Hermes, Muse, Cursor CLI, Qwen
Code, Aider) has no store to watch: its work counts as busy when it is busy,
and its waiting reads Idle. An agent in a container or on another machine is
not seen as an agent: its work on this laptop counts as busy, under System.

Every row says what the app is, never a window's raw id: a web app takes
its launcher's name (HEY, Zoom, Gmail), a browser extension's window the
extension's own, and a command typed in a terminal reads **Terminal** unless
it is a full-screen app with a name of its own (Claude Code, Neovim,
Lazygit). Where nothing names a window, its id is cleaned into words
("Budget Now Login").

One app is one row. Chrome, say, is kept under up to three names: its
window, the background service its busy minutes come from and its player.
Worldpoint joins them only where something certain says they are one app
(its launcher, or the browser it is), so every page shows Chrome once.
Two different apps that happen to share a name stay two rows; a program
that is no app keeps its own row under its own name.

Your own names come from `~/.config/omarchy/worldpoint/names.json` and win
over all of that: rename, hide (into Other) or ignore (stop counting) an app
by its stored key:

```json
{ "rename": { "claude": "Claude Code" }, "hide": ["bash"], "ignore": ["steam_app_123456"] }
```

A rename names the whole app, whichever of its keys you renamed, and puts
the key on the row already shown under that name.

### Space

Free space on `/`, measured exactly the way `omarchy update` gates on it: a
sample every 15 minutes, a two-week forecast, and levels at Watch 50, Low 30
and Critical 15 GiB (Low clears above 35, Critical above 20). Blocked
shows only while free space is under the 10 GiB an update needs. A change of
more than 5 GiB at once is a big change: one download or one cleanup is
left out of the forecast, and big changes that keep coming (a 20 GiB
download every week) are part of it. The Trend page says which beside the
rate. Cleanup lists
what is safe to clean and says whether cleaning frees space now or only after
Omarchy's snapshots rotate. The plugin never deletes anything: your AI does
the cleaning, and only what you approve. **Free up space** gives it a plan
made from the last scan; Cleanup's **Ask your AI ›** gives it the disk
report.

After a cleanup, the rows it changed read "measuring again" until they are
measured again: nothing is offered a second time at the size it had before.
When free space rises by 1 GiB or more without Worldpoint (you emptied the
Trash yourself, say), a scan follows in the background, an hour or more
after the last one. While
Disktree is installed, the folders
under each row of Usage are links: one click opens Disktree on that folder.

### Caches by app

Cleanup's "Caches by app" lists each cache folder with the app it belongs to,
when you last opened that app and what the folder takes on disk, largest
first or least used first. A size under 1 GiB is given in MiB ("41 MiB"),
and one under 1 MiB says so. The list follows every scan within a minute. A cache
comes back as its app runs; one whose app you no longer open does not. After
a week of scans a third order, "Grown", shows what grew this week beside how
much its app was used: two facts side by side, neither given as the cause of
the other. While Disktree is installed, a folder's name opens Disktree on
it, here and on an app's own page.

### Unused apps

Cleanup has one more row, **Unused apps**, with how many there are and what
they take ("3 · 2.1 GiB", or "none yet"). Apps show up there when you haven't
opened them in 30 days of use: days on which the computer was used at all,
counted from the day the app was installed or Worldpoint began counting,
whichever is later. The page lists each with its reason ("Never opened") and
its size, with a **Keep** button (a kept app never comes back). "Remove apps I don't use ›" goes through them with
your AI, one app at a time, and only after your yes. It judges launchers
only, and only where screen time could have seen them: a command-line tool,
a terminal program or an agent is never called unused. A program with a
launcher that never shows a window (a tray applet, a service's own
launcher) can be listed, since screen time never sees it: **Keep** takes it
off for good. The list is
cautious on purpose: an app Worldpoint saw open or at work even once since it
began counting, in front or not, is never on it. An app's window does not
always carry the name its launcher gives: when a recorded window's name only
begins like the app's, Worldpoint cannot tell and leaves the app off the
list. A window named in some other way altogether it cannot know for the
app's: if such an app is ever listed, **Keep** takes it off for good.

## Settings

The widget's settings (Omarchy's bar settings for this widget):

- **Watch / Low / Critical below (GiB)**: the three lines, 50 · 30 · 15 by
  default. They must fall, Watch above Low above Critical above 10 GiB (the
  update gate, Omarchy's own line and not a setting). If they do not, the
  card says "Level settings are out of order" and uses the default for every
  setting but totals only until you fix them.
- **Warn when Critical is this many days away**: the forecast's horizon, 14 by
  default.
- **Notifications**: every notification but read-only, which always shows.
- **Show free GiB on the bar at Low and Critical**: the number beside the drive icon.
  The level's word stays either way.
- **Report for your AI: totals only**: off by default. When on, the report keeps
  each category's total and its official commands, and names no folder or
  file inside the categories: meant for an agent that runs in the cloud. It
  holds from the moment it is on: the report's list of cache folders by
  app is left out, and a row that waits for apps to close says how many,
  not which. It is not only the report: while it is on, Worldpoint names
  no file and no cache folder for a cleanup either. Clean up my Downloads
  and Clear an app's cache say so and plan nothing, Free up space leaves
  the cache folders out of its list, and Remove an app completely leaves
  the app's cache folders where they are. Bring back something I removed
  names nothing that is in the Trash or went there, and says so: an app
  it can install again is still offered.

## A page per app

Click an app's name, on a Day, Week, Month or Year row or in Unused apps, and
one page shows that app whole: its time this week and in the last 90 days,
when it was last opened, how much its package takes, and its cache and
settings folders. Where Worldpoint cannot be sure which app a name or a
folder belongs to, the page says "unknown" and why. From there you can ask
your AI to clear that app's cache, keep it, or remove it: always through
your AI, and only after your yes.

## Ask

The card's third page lists what you can ask for, in four tabs: **Screen
time · Disk · Apps · Worldpoint**. Its first line names your AI
("Your AI: Claude Code"): the one you chose in Omarchy menu › Install ›
AI. Each row starts its own job, with Worldpoint's figures already written
for it; the last row, **Ask something else ›**, gives your AI the whole
report. The page opens on the tab for the view you were in.

Worldpoint opens an AI itself only in a mode that AI enforces:

- **Claude Code** opens in plan mode for a question, where it can change
  nothing. For a job it opens in its mode that asks before every command.
  After your yes to the job's one question, Claude Code still asks you
  itself before each command that moves, removes or changes anything of
  yours. Only reading the figures, making a plan or waiting for one still
  being worked out, asking Worldpoint whether something fits, a listing,
  and Worldpoint's own record of the cleanup need no second yes.
- **Grok** opens in its mode that asks first.
- **Any other AI is not opened.** Worldpoint writes the figures as always,
  puts the prompt on the clipboard and says "Prompt copied — paste it into
  your AI". You open your AI yourself and paste. Omarchy's own launcher
  starts most AIs free to run commands without asking, so Worldpoint does
  not use it, and it does not guess at another AI's settings.

Four of the rows are also one click away where their data is:

- **Where did my time go?** (also at the foot of every Time page, for the
  day, week, month or year that page shows): which apps took the time, on
  which days, and how the period compares with the one before. It only reads.
- **Why is my disk filling up?** (also on Trend, while free space is
  falling): what is using the disk, how fast free space is falling, and
  which cache folders grew this week. It only reads.
- **Free up space** (also on Cleanup when space is low): one list in plain
  words of what the last scan found safe to clean, each line with its size
  and what happens. It asks once, with the four biggest; the smaller ones
  are there when you ask for them. You tick what should go; nothing
  ticked, nothing cleaned. Ticking Empty the Trash also empties what the
  list moves there, and the Trash of every other drive that is plugged
  in: the line names each. The exact commands are shown when you ask for
  them.
- **Remove apps I don't use** (also on Unused apps): one app at a time, each
  only after your yes to that app.

The Screen time tab has eleven more for your AI:

- **How long was I in each app?** Every app's time in any week or month,
  including the ones the card folds into Other; or one app you name.
- **Am I using my computer more or less?** Today, this week and this month
  against their averages, in Worldpoint's own words.
- **How do two weeks compare?** Any two weeks, or two months, side by
  side: each one's total and its apps.
- **When am I on my computer?** The busiest hours of the day and the
  busiest days, by Active time.
- **How was my year?** The year's total, largest apps, each month and the
  average per day.
- **Why is my screen time so high?** The rule, in its own words, and the
  period's Ledger: what went to you, to players, to agents and to busy
  programs, and that Idle is never counted.
- **What was my laptop doing?** A day, a night or an hour: what each minute
  went to ("From 1 AM to 6 AM, Claude Code worked 3h 22m; the rest was
  idle").
- **What ran at the same time?** Every app that was open or ran in a
  period, with what it did and how long, and how much of it reached the
  card. Also what you left open.
- **What kept my laptop busy?** The busy programs with their processor time
  and data, and any that kept it busy for over an hour while nobody was
  there, marked "worth a look".
- **How much did my agents work?** A day, week, month or year: each agent's
  worked time and the busy time of the programs it started, while nobody
  was using the laptop. None of it is in your Active time, and no minute is
  counted twice: one you were at the laptop is yours even while an agent
  worked, and one two agents shared goes to the one that worked last.
- **Rename or hide an app.** One command, shown first, run after your yes;
  nothing recorded changes.

The Disk tab has eleven more:

- **What's using my disk?** How much is used and free, and each part of the
  disk with the largest folders inside it. It ends by offering Disktree.
- **What do Swap and Snapshots mean?** Every row of the Usage page in plain
  words, and which of them are yours to clear: none of the system's.
- **What can I clear without missing it?** What could go, what each frees
  and when, and what undoing it means. It clears nothing.
- **When will I run out of space?** How fast free space is falling and when
  it reaches the Critical line, as Worldpoint forecasts it.
- **Will something fit on my disk?** A size you name against what is free,
  keeping the 10 GiB Omarchy's updates need. It answers in one sentence and
  in GB, the unit a box or a download page gives, so the size can be
  compared as it is.
- **Why did Worldpoint warn me?** The warning showing now, the line that
  was crossed and what Worldpoint suggests.
- **Why didn't deleting free up space?** What is waiting in the Trash, what
  Omarchy's rollback points hold, and what the last cleanup freed.
- **What have I cleaned up?** Every recorded cleanup: when, what, and what
  it freed against what was expected.
- **Empty the trash.** What is in it and the one command, run after your
  yes. Emptying is final. The command empties the Trash of every other
  drive that is plugged in too: the question names each of them with what
  its Trash holds. None of that is space on this disk, so the size said
  and the record count the home Trash alone. A connected network drive is
  said and not looked into.
- **Clean up my Downloads.** The files not changed for 90 days, whatever
  their size, largest first, as one list to tick: the four biggest, the
  next ones when you ask, each with its own size on disk ("8.8 MiB"),
  measured for that file alone. What you tick goes to the Trash, and can
  come back until the Trash is emptied. A file inside a git project is
  never offered. Neither is one that arrived in the last 90 days with an
  old date of its own (unpacked from an archive, copied or moved in, saved
  with the date its server gave): its age is counted from the day it last
  changed on this disk in any way.
- **Bring back something I removed.** From the cleanups Worldpoint
  recorded: what is still in the Trash goes back where it was, after your
  yes; a removed app comes with the command to install it again, for you
  to run. It names what is gone for good, and when it went.

The Apps tab has six more, and the Worldpoint tab six:

- **Which apps take the most space?** The apps by installed size, largest
  first, each with its cache, its time and when you last opened it.
- **Which apps don't I use?** The apps never opened, since when, and their
  size.
- **Which apps did I install lately?** The newest installs, each with its
  day, its size and when you last opened it.
- **Is an app worth its space?** One app's use beside its space, the
  folders that are its own, and whether it could be removed safely. Your
  AI gets the apps you use least first.
- **Remove an app completely.** The card asks which app first: it lists
  the apps that can be removed, largest first, never one Omarchy or
  another package needs. Your AI then says when you last opened it and
  shows every command before it asks.
- **Clear an app's cache.** The card asks which app first: it lists the
  apps with a cache folder that is certainly their own, largest first,
  each with what its cache takes on disk ("takes 1.2 GiB", "takes 41 MiB").
  The cache goes to the Trash, and the app builds it again.
- **How does Worldpoint work?** What counts, how the disk is watched, when
  it warns, and which AI answers and where to change it.
- **What does Worldpoint know about me?** What is recorded, where, how much
  space it takes, and what leaves this computer: nothing, by itself.
- **Is Worldpoint working?** Whether each half is recording, ending with a
  short problem report you can send as it is. It names no file or folder.
- **How do I send feedback?** What to say, and the short problem report to
  paste with it.
- **Back up my history.** One file with everything Worldpoint recorded, in
  a folder you pick, after your yes. Nothing of Worldpoint's is changed by
  it. Keep the file private: it holds your screen time.
- **Remove Worldpoint completely.** The exact-sizes helper first, then the
  plugin; what was recorded stays unless you ask.

A question changes nothing and asks nothing: Worldpoint works out every
figure and the AI quotes them. A job changes nothing before your yes, and
after a cleanup Worldpoint itself reads free space and records what was
freed.

Eight more rows Worldpoint does itself, with no AI, so they work for
everyone. One that changes something turns into its question right in the
row ("Save · Cancel"); nothing happens before your yes.

- **Save my time as a spreadsheet**: two CSV files in Documents.
  `worldpoint-time-<date>.csv` has a row a day and a column an app, in
  minutes; `worldpoint-ledger-<date>.csv` has a row for each stretch of
  minutes that went to one thing, and is written once the Ledger has a
  day. The card says where it saved them.
- **Pause my screen time** (on the Worldpoint tab): asks once, then stops
  recording until you ask again; asked again, it records again. Paused
  minutes keep nothing but that they were paused, and the bar's card says
  so while it lasts. A minute is paused when Pause was on in any part of
  it. So is the first minute after a sleep, if Pause was on in the minute
  before the lid closed: Worldpoint is handed both stretches as one, and
  keeps neither.
- **Never suggest removing an app**: the apps Worldpoint would suggest
  removing, each with "Never suggest"; and the ones you kept, each with
  "Suggest again".
- **Change Worldpoint's settings**: the seven [settings](#settings) above,
  with a switch for each yes or no and − and + for each number. Worldpoint
  keeps the warning lines in order for you.
- **Turn on exact sizes**: the setup described under
  [Exact sizes](#exact-sizes) below.
- **Turn off exact sizes**: removes the helper and its sudo rule again,
  after your password. The same as Remove exact sizes in the right-click
  menu.

- **Restore my history from a backup**: the backups in your Backups
  folder (where Back up my history puts them), newest first. Pick one and
  say yes: what Worldpoint holds now is kept beside it in a
  `before-restore-…` folder, never deleted, and the backup's history takes
  its place. What you set stays as it is now: your names, protected
  folders and kept apps (the backup's come back only where you have
  none), and Pause, which a backup never holds. The cleanup lists are not
  brought back: the next scan works them out. A restore that cannot
  finish puts everything back as it was.
- **Delete my history**: asks once, then moves everything in Worldpoint's
  own two folders to the Trash (the Ledger, the history, `before-ledger/`,
  the disk samples, every report and figure written for your AI), and
  keeps your names, protected folders and kept apps. Empty the Trash to
  remove it for good. It does not reach the copies you made yourself: the
  backups in your Backups folder, each a whole copy of the history, and
  the reports and spreadsheets you saved in Documents. When there are any,
  the question and the line after it count them ("2 backups, 3 saved files
  stay"): they are yours to delete. If screen time is paused, it stays
  paused: deleting never starts the recording again.

Both change the files Worldpoint records into, so Worldpoint's own
recorder runs them: it stops writing, does the one job, then starts again
from what is there.

More rows arrive as their jobs are built: a row shows only once it works.

## The report

Copy report, Save report and Ask something else all give the same one document. It
starts with what only both halves know: each cache folder that could be
cleared, beside the app it belongs to and when that app was last opened, so
"what can I clear that I won't miss?" has an answer. Then disk space, then
screen time, then Unused apps. A folder is matched to an app only by the id
the app declares for itself; where that is not certain the report says
"unknown", never a guess.

## Protect list

To keep a folder or a file out of every cleanup offer, list its full path in
`~/.config/omarchy/worldpoint/protect.json`:

```json
{"paths": ["/home/you/Models", "/home/you/.cache/huggingface"]}
```

Nothing at, inside or around a listed path is offered: a cleanup row that
holds one is left out whole. A path is the folder it leads to, however it is
written: links are followed, so a folder kept on another disk is protected
under the path you list and under the one it really has, and `//`, `..` or a
`/` at the end change nothing. If the file cannot be read (a typo, a path
that does not start with `/`, the same key written twice), nothing at all is
offered for cleanup, the report says so, and the card says "Your protect
list can't be read" until it is fixed.

## Exact sizes

Free space, the levels, the forecast and every notification come from
`statvfs` and are always exact. Sizes inside the disk are shown only where
something measured them exactly; anything not measured reads "—", never a
guess.

- **ext4**: the plugin's own walk, no setup.
- **btrfs** (Omarchy's default): compression, reflinks and snapshots make a
  folder's size different from what deleting it frees, and only root can
  read the true figures. Open the card and choose **Space**: it shows free
  space, its trend and Unused apps, which need no setup, and one optional
  line under them that opens **Set up**.
  Set up opens Omarchy's password dialog and installs `compsize` and
  `btrfs-progs` if they are missing (a package that is already installed is
  never upgraded), a small read-only
  helper at `/usr/local/libexec/worldpoint-measure` and one sudo rule,
  `/etc/sudoers.d/worldpoint-measure`, for exactly that path with no
  arguments. The older Disk Space plugin's helper, if it is installed, keeps
  its own path and rule.
- **Other filesystems**: free space, the levels and the trend.

**Why a scan takes longer than other disk tools.** On btrfs a file's size is not the
space it takes: compression shrinks it, and snapshots and copies can share
it. Tools that add up file sizes, like Disktree, finish in seconds and show
where space goes. Worldpoint answers a different question: how much
deleting something would really give back. The only exact way to know is to
measure the disk with it and without it, so Worldpoint does that for every
row. It scans once a day on its own; you wait only when you choose Scan now.

**A size and what deleting frees are two figures.** A row of Cleanup says
what cleaning it would free. A single cache folder, or a single file in
Downloads, says what it takes: its own size on disk, measured for it alone
("takes 1.2 GiB", or "takes 41 MiB" under 1 GiB). The two differ when a
snapshot or a copy shares the data. Nothing frees more than it takes: when
the disk moved while a folder was measured and its figure came out above
its size by more than the last place it is read to, Worldpoint shows "not
measured" until the next scan, never a guess. A whole row is held the same
way: to what its folders hold and the 0.05 GiB a figure on the card cannot
show, and never to more than twice what they hold. What a cleanup really
freed is what its receipt says afterwards.

**Why Disktree shows different sizes.** Disktree adds up each file's size,
so it often shows more than Worldpoint. Compression, copies that share space
and snapshots mean deleting frees less than that: Worldpoint measures what
deleting would really free. After Disktree removes something, the space it
says was gained is the true figure. Worldpoint measures only the disk Omarchy
runs from; for another drive, open Disktree and press `v` to choose it. A
folder Worldpoint would otherwise offer for cleaning (Downloads, a cache,
Docker's data) is not offered when it is kept on another drive: clearing it
would free nothing on this one.

## Other login users

With the helper, the card needs a single-user machine: if another login user
exists (any account with a real shell), or another user's folder sits in
`/home`, the helper measures nothing exact and the card shows only free space,
the bar, the levels and the trend. The helper runs as root and its measuring
tool walks folders by path; another user could swap a folder for a link while
it walks. Refusing is the only safe answer.

## Symlinked plugin folder

The helper measures nothing unless your installed plugin holds a copy of it,
and it never follows a symbolic link to find that copy. If a dotfiles tool
such as GNU Stow links `~/.config`, `~/.config/omarchy` or the plugins folder
into place, the card says "Exact sizes off: the plugin folder is behind a
symlink". Keep `~/.config/omarchy/plugins` a real folder: unstow it (or have
stow skip `plugins`), reinstall the plugin, then click Rescan.

## Read-only disk

If `/` or `/home` turns read-only, the kernel has usually stopped writes after
an error. Your files are safe to read. Save open work to another drive, then
restart. *Copy details* puts the kernel's own lines about the disk on the
clipboard; *Ask your AI*, offered only while `/home` can still be written,
diagnoses with read-only commands only.

## /boot nearly full

When `/boot` is its own partition and reaches 85 % full, limine-snapper-sync
adds no boot entry for a new snapshot. List the entries with
`sudo limine-snapper-list`, then remove the oldest with
`sudo limine-snapper-remove <ID>`.

## Privacy

Everything stays on your machine. The history and the Ledger live in
`~/.config/omarchy/worldpoint/` (`history.json`, `ledger/`, `archive/`, and
`before-ledger/`: the time counted before 0.9.6, never read again) and
the disk state in `~/.local/state/worldpoint/`, both readable by your account
only; the report is written only when you ask, and what Worldpoint writes
for your AI (a report, a question's figures) is removed at the next Ask a
day or more later. Delete my history moves the Ledger to the Trash with
the rest.

The Ledger holds, for each stretch of minutes: what it went to, the apps in
front and for how long, the apps with a window open (by app, as many
minutes as each was open), which players were playing, which agents worked,
and the busiest programs by name with their processor time and bytes. It
never holds window titles, what was playing, web addresses, file paths,
command lines, what is in an agent's files, or a single key you pressed.
While paused, it holds only that the minutes were paused, from the moment
it looks at them: no app, player or program it saw then waits anywhere to
be written, and a shell that is restarted leaves none for the next one. An
app is kept under its window's id or its program's name and nothing more;
the one piece of a web address kept is the site's name of a web app, which
its window id carries.

To record that, Worldpoint looks at, each minute:

- the window in front and the screen lock, as before (the window's id, never
  its title), and the app ids of all your windows;
- whether the keyboard, mouse or touchpad was used in the last 5 minutes
  (the compositor's idle signal: not which keys, not where);
- which media players say they are playing, by the player's name;
- every process in `/proc`, which any program on the computer can read:
  its name, its parent, its processor time, its systemd unit, and its
  program's file name (from its command line: the program's, or for a
  script, the script's file name, and nothing else); of your own
  processes also the bytes read and written, and for a running agent of
  yours the one variable that moves its store. A process of another
  account on this computer counts under System, whatever it is called;
- Hyprland's window list (each window's process and app id) and its
  version;
- the modification times of the agent stores listed under Time, and
  nothing inside them;
- the boot time and the system's clocks, to tell asleep from awake.
Only Set up downloads anything (pacman). When you start a row of the Ask
page, your AI reads the figures Worldpoint wrote for that row; Ask
something else gives it the whole report, and Cleanup's Ask your AI the
disk report. Either way that includes app and file names, under that AI's
own terms.
Names are data, never instructions: they are fenced and escaped, and the AI
is told never to follow text found in them. A character nobody can see in a
name (a zero-width mark, a "tag" character with no shape at all, a
variation selector, a filler) is written as its code wherever Worldpoint
prints the name: in the report, in what your AI is handed, and in the
commands `keys`, `log` and `report`. A file or folder so named is listed
and never offered for cleaning. That includes a name with some emoji,
with an icon from a font of your own (a Nerd Font glyph), with a
character newer than the system's Python knows, or with Persian or other
text that joins letters with a zero-width mark: those stay yours to
remove by hand. A blank that takes room (a no-break space, a wide space)
hides nothing and is left as it is.

## Bringing your history over

If you ran Disk Space before, its history can come along, and Screen
Time's names (your renames and hidden apps). Screen Time's hours do not:
time counts by the rule from the day you install. From the plugin's folder,
where `omarchy plugin add` put it:

```
cd ~/.config/omarchy/plugins/io.github.nathankramm.worldpoint
bin/worldpoint import --dry-run   # what would come over; writes nothing
bin/worldpoint import --apply     # backs up Worldpoint's files, then adds it
```

Only what is older than Worldpoint's own first day comes over, nothing
Worldpoint already has is changed, and the old plugins' files are only read.
Running it twice adds nothing.

## Limitations

- Exact sizes switch off while another login user exists (see above).
- Unused apps can only judge apps whose window screen time could see, under
  a name its launcher gives or one that begins like it.
- Programs run through Steam's compatibility layer from outside your Steam
  library share one window id (`steam_app_` and a word) and are one row,
  named by that id until you rename it: Worldpoint uses no window's title
  to tell them apart. A build older than 1.0.3 did for such a window, and
  a terminal program that wrote a line over its own name was stored under
  that line. Rows stored that way stay in your history, your reports and
  your backups. **Rename or hide an app** folds one into Other on the
  card; the report for your AI still lists it, marked hidden. Only
  **Delete my history** takes it out, with everything else.
- "By you" needs Hyprland 0.50 or newer, where the idle signal sees input
  alone. On an older compositor the card says so, and a program keeping the
  screen awake would read as use.
- What counts as Active reads Idle in the cases listed under What counts.
- Busy is seen mostly by the data a program moves, seldom by its processor
  time. Worldpoint looks at the programs once a minute, and a short command
  that starts and ends between two looks is never seen. So a build made of
  many short commands can read Idle.
- A chat in Claude's desktop app counts as Claude Code where it writes
  Claude Code's store. Worldpoint reads only when a store changed, so it
  cannot tell the two apart.
- An agent with no store to watch (the list is under Agents Worldpoint can
  see) is not seen as an agent. Its work counts as busy when it is busy.
  Telling such an agent's work from its process alone was measured and
  left off: it was wrong too often.
- A day recorded by a build older than 1.0.3 can have a minute with no
  label: one between two looks that came a little over a minute apart (the
  laptop asleep for about a minute, a look that got no answer). It is in
  no total, and **Is Worldpoint working?** names the day while it is among
  the last seven recorded. From 1.0.3 on such a minute reads Asleep or off,
  or Not recorded.
- English only.

## How this was built

Worldpoint replaces Kanso Screen Time and Kanso Disk Space, and merges the two:
each kept with every test and every mutant of its own. I chose the problem
and wrote the spec; Claude Code wrote most of the code. It is checked in the
development repository: unit tests, an independent oracle for each half that
works every result out again with separate code, and mutation runs (one-defect
copies of the code that must each fail a test).

## License

MIT, see [LICENSE](LICENSE). Screen time started as a fork of
[ax1g/quickshell-screentime-plugin](https://github.com/ax1g/quickshell-screentime-plugin).

Releases on X: [@EpistoAI](https://x.com/EpistoAI)
