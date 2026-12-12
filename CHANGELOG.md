# Changelog

What changes for the user, newest first: one `## <version>` entry per
release. The top entry must be `manifest.json`'s `version`, or
`tools/release.sh` refuses the release.

## 1.0.2

**Claude Code asks you itself before every command that changes something.**

- **No cleanup, removal or rename is allowed in advance any more.** Until
  now a job started Claude Code with that job's own commands allowed, so
  after your yes to the job's one question they ran with no further
  prompt from Claude Code: emptying the Trash, moving a Downloads file or
  a cache folder to the Trash, removing the plugin, putting something
  back, saving a backup, renaming or hiding an app. Only the prompt's
  words stood between the question and the command. Found in the
  marketplace review. Now none of them is allowed in advance: Claude Code
  shows its own prompt for each one, every time.
- **What still runs without a second prompt** only reads or keeps
  Worldpoint's own notes: reading the figures written for the job, a
  listing of what is there, waiting for a plan, working a plan out, and
  the record of what a cleanup freed.
- **A command you decline is not recorded as run.** The record of a
  cleanup names only the steps that ran; if you decline them all, nothing
  is recorded.
- Grok, questions that only read and the copied prompt for any other AI
  are as in 1.0.1. Nothing recorded changes, and no restart is needed.

## 1.0.1

**Worldpoint opens an AI only in a mode that asks first.**

- **An AI other than Claude Code or Grok is no longer opened for you.**
  Until now a row of the Ask page, Cleanup's Ask your AI and a warning's
  Ask started any other AI through Omarchy's own launcher, which starts
  most of them free to run commands without asking. Only the prompt's
  words held such an AI back from a cleanup or a removal you had not
  agreed to. Found in the marketplace review. Now Worldpoint writes the
  figures as before, puts the prompt on the clipboard and says "Prompt
  copied — paste it into your AI": you open your AI yourself and paste.
- **Claude Code and Grok open as before**: Claude Code in plan mode for a
  question and in its mode that asks first for a job, with only that
  job's commands allowed; Grok in its mode that asks first.
- Nothing recorded changes, and no restart is needed.

## 1.0.0

**Worldpoint 1.0: screen time and disk space in one bar icon and one card.**

Nothing on the card and nothing recorded changes from 0.9.13. 1.0 is the
first release meant for everyone, after daily use as 0.9 on one laptop.

- **Time.** Active time per app by day, week, month and year. Active is
  you and what is playing; nothing else is added to it.
- **The Ledger.** What every awake minute went to: you, a player, an
  agent, a busy program, or Idle. Agents and busy programs are the laptop
  on its own, and are shown there only.
- **Space.** Free space with its levels, forecast and notifications, what
  uses the disk, and what is safe to clean. Exact sizes on btrfs after a
  one-time setup.
- **Unused apps.** The apps you never open that still take space.
- **Ask.** 46 rows: questions and jobs for your AI, eight of them
  Worldpoint's own to do. A job changes nothing before your yes.
- **Known limits**, each in the README: Busy is seen mostly by the data a
  program moves, so a build of many short commands can read Idle; a chat
  in Claude's desktop app counts as Claude Code; an agent with no store to
  watch counts as busy, not as an agent; a day recorded by a build older
  than 1.0 can have one minute with no label.
- **Updating from 0.9.x.** Update and **restart the shell** (`omarchy
  restart shell`).
  - **From 0.9.6 or newer:** your history, names and settings stay as they
    are.
  - **From 0.9.5 or older** (0.9.4 was the last public release): Time
    starts fresh, once. Time counted the old way is moved into
    `before-ledger/` in Worldpoint's folder and is never shown again; the
    first day reads "ledger from" and the time of the update. Your disk
    history, names and settings stay.
- **Worldpoint replaces the two older plugins**, Screen Time and Disk
  Space, and can bring Disk Space's history over.

## 0.9.13

**Every past day takes the new Busy line, not only the last three.**

- **Older days were left out of 0.9.12's recount.** 0.9.12 said every
  recorded day would be counted again by the new Busy line. Only today and
  the two days before were: a day further back kept its old Busy and Idle
  minutes on the card. Now every recorded day is counted, whatever its
  date, and Worldpoint keeps at it until each one is saved. On the laptop
  it was measured on, two days change at this update: 21 minutes in all
  go from Busy to Idle (10 and 11). With the 25 that 0.9.12 did move, that
  is the 46 of 747 it promised. Active does not change on any day.
  **Restart the shell after this update** (`omarchy restart shell`): the
  older days are saved from the restart on.
- **`worldpoint ledger rebuild` reaches older days too.** A day more than
  two back that was rebuilt never reached the card. It does now.

## 0.9.12

**Busy is measured, and a restart or a reboot reads as what happened.**

*Corrected in 0.9.13: the recount below reached only today and the two
days before. Older days kept their old Busy minutes until 0.9.13.*

- **"Busy" now means more.** A program was busy in a minute when it moved
  64 MiB. Measured over three real nights with nobody at the laptop, a
  browser left open moved up to 334 MiB in a minute, so quiet nights
  showed a few minutes of work. The line is now 400 MiB; the processor
  line stays at 20 seconds. **Past days change at the update:** every
  recorded day is counted again once by the new number, and some Busy
  minutes become Idle: on the five days measured, 46 of 747 (about 6 %),
  between 2 and 12 a day. Your own time, Active, does not change on any
  day.
- **Recording never stops.** A damaged file from the last stop could stop
  Worldpoint recording until the next restart. Now it is set aside, those
  few minutes read Not recorded, and recording carries on.
- **A reboot no longer reads as sleep.** After a stop and a reboot, the
  minutes before the laptop went down could read "asleep or off" though
  it was in use. Now they keep what was seen, and only the time the laptop
  was really down reads asleep or off. Days already recorded stay as they
  are.
- **Nobody there, nothing counted.** After a crash or a reboot the first
  minute could count for the app in front with nobody at the laptop. It
  now counts only once there is input.

## 0.9.11

**An update or a restart no longer costs minutes.**

- **Nothing is lost when the shell restarts.** Until now a restart (an
  update restarts the shell) lost what Worldpoint had seen but not yet
  written, up to the last 20 minutes, and the Ledger showed them as Not
  recorded. Now the shell hands what it holds to the next one as it
  stops, and the Ledger carries on without a gap. A crash, a kill or a
  power cut still reads Not recorded, never a guess.
- The first restart after this update still loses those minutes, because
  the version that stops is the old one. From then on none.
- **"Agent" reads "Coding agent"**: the window Omarchy opens for your
  default coding agent now says what it is. The agent's own work stays on
  its own row (Claude Code, Codex and the others).

## 0.9.10

**One app is one row, and Delete my history and Restore are on.**

- **Every app shows once.** Chrome's window, the background service that
  keeps it busy and its player were up to three rows, "Chrome" and "Google
  Chrome" among them. Now every page shows one row per app, with all its
  time: the Day, Week, Month and Year pages, the Ledger, App pages and
  Ask's answers. Two different apps that share a name stay two rows, and
  a program that is no app keeps its own.
- **A rename names the whole app**, whichever of its names you renamed.
- **A background service is named, never shown raw**: one Claude ran
  under read as "claude\x2ddesktop", and now reads as Claude.
- **Delete my history** (Ask › Worldpoint): asks once, then moves
  everything Worldpoint recorded to the Trash, the Ledger and the time
  counted before it included. Your names, protected folders and kept apps
  stay.
- **Restore my history from a backup** (Ask › Worldpoint): pick a backup
  from your Backups folder. What Worldpoint holds now is kept beside it,
  never deleted.
- Both need the shell restarted once after this update: until then the
  card says so.

## 0.9.9

**Ask after the new rule, and a Ledger that fits.**

- **New in Ask: How much did my agents work?** For a day, week, month or
  year: each agent's worked time and the busy time of the programs it
  started, while nobody was using the laptop.
- **Every Ask answer about your time follows 0.9.8's rule.** Six still
  described the old one (the window in front with the screen on, time away
  from the keyboard included); now each says the one rule, word for word.
- **"What did I leave open?"** and **"What was open?"** are answered by
  What ran at the same time.
- **The Ledger never cuts an app's name to fit what it did**: a long name
  keeps its line, and its times go on the line under it.
- **The Ledger lists as many apps as the card has room for** before "and
  N more", instead of a fixed number.

## 0.9.8

**Active is the time you were at the laptop.**

- **Active counts only you**: the minutes you used the keyboard, mouse or
  touchpad, and the minutes something was playing (a film or music). An AI
  agent working or a program keeping the laptop busy while nobody was there
  no longer counts: the big figure, the hour chart, the apps' rows, the
  averages, all-time, the bar's hover and an app's page all leave it out.
- **The Ledger keeps every minute.** Its lines are now Active (by you,
  playing), **On its own** (agents, busy), Idle and the rest, adding up to
  the time the laptop was awake. An agent's time is still on its row there,
  as "worked" and "busy".
- **Earlier days are counted again** by this rule at the first start after
  the update: their Active falls to the minutes that were you. Nothing
  recorded is lost.
- **A Steam game is open whenever it has a window**, not only while in
  front, under the same name.
- **The Ledger's list is called "Every app"**: it holds every app that was
  open or at work.

## 0.9.7

**The Ledger shows every app that was open**, and the numbers add up.

- **Every app that was open or active** in a period is on the Ledger, each
  with what it did and that thing's own time: open (a window open, on any
  workspace), used (its time on the card), worked, busy and played. "In
  front" is gone from the page. The minutes with no window in front read
  Desktop. Open windows are recorded from this version on: an older day
  says so instead of showing any.
- **Every list adds up to its total.** The rows of a Day, Week, Month or
  Year page add up to the time above them, to the minute, and so do the
  Ledger's lines (Active and its parts, Idle and the rest).
- **Day · Week · Month · Year on the Ledger and on an app's page.** One
  period for the whole Time card: choosing one there changes the card
  underneath too, and Back lands on it. An app's page shows today, this
  week, this month or this year, with what the app did.
- **Every daily average starts on the same date.** The Year page's line
  now waits for the Day page's three whole days, and says the same date.
- **Is Worldpoint working?** now says when an AI keeps more history than
  Worldpoint looks at each minute, so some of its work may read Idle.
- **Antigravity's `agy`** is known by name (not yet counted as an agent).
- **A restart's last minutes read Not recorded**, never guessed; the
  README says how many (up to 20).

## 0.9.6

**Time starts fresh.** Active is counted by the rule from the day you
install or update to 0.9.6, and from then on only by the rule.

- **Time from before this version** was counted the old way (a window in
  front with the screen on). It is moved once into `before-ledger/` in
  Worldpoint's folder, with a note saying what it is, and is never shown,
  counted or averaged again. Delete my history removes it; Back up takes
  it with the rest.
- **The first day says when it began:** "ledger from 3:29 PM" on its Day
  page and its Ledger, in place of "counted before the ledger began". It
  counts only the ledger's minutes, and the all-time line counts from it.
- **Bringing your history over** brings Disk Space's history and Screen
  Time's names, no longer Screen Time's hours; `import --fill` is gone.

## 0.9.5

The number is now **Active**, and it is true: every minute your laptop is
awake goes to exactly one thing, and a minute nobody was there no longer
counts as screen time because a window happened to be in front.

- **The rule.** If you used the keyboard, mouse or touchpad in the last 5
  minutes, the minute goes to the app on screen. If not, to what was
  playing audio or video; then to an agent that was working; then to a
  program keeping the laptop busy. Otherwise it is Idle, and Idle is not
  counted. Stay Awake no longer adds time on its own.
- **The Ledger.** Every detail page has "Ledger ›": the period's awake
  time, Active and what it went to (by you, playing, agents, busy), Idle,
  and everything that ran, with how long and what it did. An app's page
  says how long it ran in all this week beside its Active time.
- **Days before the ledger** keep the time they were counted with, are
  marked "counted before the ledger began", and are left out of every
  average. The day you update is counted the old way until the minute the
  ledger starts.
- **Pause my screen time**, a new row on Ask: the count stops until you
  resume it, and the card says it is paused.
- **Three new rows on Ask:** What was my laptop doing?, What ran at the
  same time? and What kept my laptop busy? Why is my screen time so high?,
  When am I on my computer?, How does Worldpoint work? and What does
  Worldpoint know about me? now speak of the rule and the Ledger. Is
  Worldpoint working? checks the Ledger too, and Save my time as a
  spreadsheet saves the Ledger's runs as a second sheet.
- **Privacy.** The Ledger holds what each stretch of minutes went to, the
  apps, players and agents by name, and the busiest programs by name with
  their processor time and bytes; never window titles, what was playing,
  web addresses, file paths, command lines or what is in an agent's files.
  It stays on your machine with the rest of your history. README lists
  every folder and file Worldpoint looks at.

## 0.9.4

Three small things on the card. Nothing recorded changes.

- **Usage's header reads in order.** When "Scan now · scanned yesterday
  22:42" does not fit beside the headline and moves under it, "145.7 GiB
  used" now stands at the left of that same line. Before, the scan stood
  alone at the right and the used figure alone on a line below.
- **Two lists of sizes say their unit**, once, after the first number: the
  folders under Home, System and /var (".config 15 GiB · .local 13 ·
  .cache 3 · other 6"), and what a big change on Trend was made of ("Used
  −4.3 GiB: .config −7.2 GiB · .local +2.9").
- **A terminal app is one row.** A window named after a terminal app
  reads exactly as that app does: btop is one row under its launcher's
  name, or "btop" where it has none.

## 0.9.3

Every row says what the app is. No page, card or report shows a window's
raw id any more: not a host ("mail.google.com"), not an app id
("org.omarchy.agent"), not an extension's id, not a command ("gh").
Nothing recorded changes: only the names shown do, and your own renames
in `names.json` still win.

- **Web apps take their launcher's name.** HEY, Zoom and every web app a
  current Omarchy installs read by name, and so does one started by a
  handler script, such as a Gmail made the way Omarchy makes HEY.
- **A browser extension's window takes the extension's name** ("Bitwarden"),
  read from the browser's own copy of it, without its tagline ("Honey", not
  "Honey: Automated Coupons & Rewards"); where that cannot be read, the
  browser's name.
- **A command typed in a terminal reads "Terminal"**: `gh`, `git`, `ssh`,
  `sudo`, `python3` and every other one are one row. A full-screen
  terminal app keeps its own name: Claude Code, Neovim, Vim, Lazygit,
  Yazi and the like, or the name its launcher gives it.
- **Omarchy's own windows are named as Omarchy names them**: Agent,
  Activity Monitor, About; a window of the same app family takes that
  app's name.
- **What nothing names is cleaned, never shown raw**: "Budget Now
  Login", "Nautilus". GitHub, YouTube, LinkedIn and WhatsApp keep their
  spelling, and a window named after a terminal app reads as that app
  ("Neovim"). Rename any of them from the Ask page.
- **A row still opens its app's page** when the row also holds a window
  no app owns, such as the app's extension in your browser.
- Rows that now share a name are one row: the many commands that were
  each a row are one "Terminal" row with their time together.

## 0.9.2

A new look for the card and the bar, from one rule: the easiest to read,
and you can tell what everything is. Nothing was taken away; what is
recorded and how did not change.

- **The bar says the level in a word**: "Low 27G", "Critical 13G",
  "Blocked 8G". Before, only the colour told them apart, and on a theme
  without colour nothing did.
- **Every size says its unit**: "free of 952 GiB" on Trend, "watch 50
  GiB" on its chart, ".config +4.0 GiB" in the line about what changed.
- **Trend's chart has a scale**: two faint lines with their sizes at the
  left ("400 GiB", "800 GiB"), from 0, as the Time charts have.
- **Usage opens on what is free**: "856.7 GiB free of 951.9 GiB", with
  what is used on the line under it.
- **Each app on a Time page has its own bar**: its share of the day, week,
  month or year, under its name. The colour swatches and the one striped
  bar above the list are gone.
- **The charts say "not yet" with a dotted line.** A Time chart stands on
  a line that is solid for the hours lived, has a ringed point at now and
  is dotted for what is to come; the empty boxes are gone. Trend's
  forecast is dotted the same way, its last measurement is ringed, and
  its date no longer sits on its own line.
- **Swap and Snapshots say what they are**: "memory kept on disk",
  "earlier states to roll back to". The factory snapshot too.
- **A warning reads as a warning**: what is wrong as a title, what it
  means for you as a sentence in the normal text size.
- **Everything you can click is larger**, and looks the same everywhere:
  the tabs stand apart without dots, at one height on every page; Back is
  in one place; a link that leaves the page ends in "›", and one that
  does its work right there (Scan now, Keep, Copy) is underlined instead.
- **Ask is in two groups**: Questions, then Jobs. A row is a row: it
  lights up under the pointer instead of ending in "›".
- **A page with nothing yet says what will appear**, under Worldpoint's
  mark drawn in fine lines: before the first scan, and before any screen
  time is recorded.
- **Quiet text is easier to read on dark themes**, and the red of a
  Critical bar or line is always visible (it was faint on two themes).
- No words in capitals: "Low", "After updates", "Time".
- The bars under the rows are a little thicker and sit under their own
  name.

## 0.9.1

- After a cleanup, the rows it changed read "measuring again" until they
  are measured again: nothing is offered a second time at the size it had
  before. Free up space says how much is free right now.
- When free space rises by 1 GiB or more without Worldpoint (you emptied
  the Trash yourself, say), a scan follows in the background.
- **Clean up my Downloads** offers every file not changed for 90 days,
  whatever its size, largest first, as one list to tick. Before, only
  files over 1 GiB. A file inside a git project is never offered. The
  Cleanup row says how many old files there are and what they take.
- **Free up space** asks in one form every time: the four biggest, the
  smaller ones when you ask for them. Ticking Empty the Trash says it also
  empties what the list moves there, and everything already in it.
- A cleanup that only moved things to the Trash no longer gives a before
  and after that did not change: it says the things can come back until
  the Trash is emptied.
- Empty the trash and Clean up my Downloads say at once that Worldpoint
  is measuring first, and that it can take a few minutes.
- Bring back something I removed names only what is really gone, each
  with when, and no longer says putting a Trash item back takes space.
- "Close the Claude app first.", not "Close Claude first."
- The app picker says "not measured" only when other rows have a size.
- **Every cache folder and every Downloads file offered has its own size**,
  measured for it alone. Before, most cache folders read "not measured",
  and a Downloads file could read 0 or have no size at all. Clear an
  app's cache lists the apps by what their cache takes ("takes 1.2
  GiB"); Caches by app has a size on every row. With exact sizes set up,
  the card asks for one Update of them, with your password.
- **The Space page's top row no longer runs together.** With the last
  scan from yesterday it read "used of 951.9 Scan now › scanned yesterday
  23:36" as one line. Now "Scan now › scanned …" moves to the line under
  the figure whenever it would come too close, and the total says its
  unit: "used of 951.9 GiB". Every other row of the card keeps the same
  room between a name and its value, however long the name.
- At Low and Critical the coloured words on the Space page ("CRITICAL",
  a warning's first line, the chart's level labels) read clearly in every
  theme: in 12 of the 25 themes the theme's own red or yellow was too
  faint as text.
- **Sizes under 1 GiB read in MiB**, not "under 0.1 GiB": "takes 41 MiB"
  where you pick an app to clear its cache, in Caches by app, on an app's
  page, in the Unused apps list and in what a cleanup lists before it
  asks. Under 1 MiB reads "under 1 MiB".
- A scan's new sizes reach the app picker, Caches by app and the app pages
  within a minute. Before, up to 6 hours later.
- Nothing is said to free more than it takes: a cache folder whose figure
  came out above its own size reads "not measured" until the next scan.
- A task's small sizes are in MiB ("8.8 MiB"), not MB. Clean up my
  Downloads says once, in its question, that a file can come back until
  the Trash is emptied, and says how to see the files past its list.
- Is an app worth its space? gets the apps you use least first. Remove
  apps I don't use gets only the Unused apps section of the report.
- While Disktree is installed, a folder opens in it from where you are
  looking: the folders under each row of Usage, each folder in Caches by
  app, and the folders on an app's page.

## 0.9.0

- A public preview, published on GitHub as a pre-release, for others to
  try and report bugs on. 1.0.0 goes to the plugin marketplace once the
  preview has settled. Restore my history and Delete my history are built
  and not switched on yet.
- First version. Worldpoint replaces Kanso Screen Time and Kanso Disk Space:
  both in one bar icon and one card.
- How do I send feedback? names the place to report a bug: the Issues page
  of github.com/nathankramm/omarchy-worldpoint.
- **Free up space** is one list to tick, in plain words: each thing with its
  size and what happens afterwards, no commands. What you tick runs with no
  further approval; a step that needs your password is yours to run; the
  record counts only what ran. Rollback snapshots are never offered: it
  says what they are and their size.
- Clear an app's cache and Remove an app completely ask which app in the
  card first, largest first with each size, so the job opens ready.
  "Another app" still lets your AI ask. An app's own page starts the same
  job.
- Empty the trash and Clean up my Downloads work on a normal install:
  their plan was refused because of the dot in ~/.local.
- Bring back something I removed offers anything still in the Trash,
  whoever put it there, Disktree included, newest first.
- A cleanup that only moved things to the Trash says so: "Moved to the
  Trash. The space comes back when you empty the Trash."
- The exact-sizes update sits at the top of the card with its link,
  "Update, with your password", and after your password the card turns to
  Usage, where the scan shows. No "helper" in the card's words.
- The README, What's using my disk? and Why didn't deleting free up space?
  say why Disktree's sizes differ, and point to Disktree for other drives.
- The files your AI reads are laid out one item per line, so it can read
  them whole without running anything.
- Each of those files now holds only what its question needs, and stays
  small enough to read in one go. On a computer with many apps the apps
  file was too large to read: Which apps take the most space? and Clear
  an app's cache could not read it. A long list gives its first rows,
  largest or newest first, and says how many more there are.
- On a disk that is not btrfs (ext4, xfs), an empty Trash reads as empty
  and is no longer offered: the Trash's size is what is in it, never its
  own folders. An empty cache folder is not listed either.
- The Ask rows come in one order on every tab: what most people come for
  first, then questions, then jobs, and anything that removes something or
  can't be undone last. Disk starts with Free up space, Apps with Which
  apps don't I use?, and Screen time asks Why is my screen time so high?
  fourth.
- Back up my history: when you name another folder, it asks once more,
  naming that folder as it really is, and writes nothing before your yes.
- The bar shows the light cone, Worldpoint's mark; from Low on, the drive
  icon and the free space sit beside it, yellow at Low and red at Critical.
- Hover: today's screen time and one quiet line about the disk. Click: one
  card with Time (Day · Week · Month · Year) and Space (Usage · Cleanup ·
  Trend). Right-click: Ask, Copy report, Save report, and Remove exact
  sizes while the helper is installed; one report with both halves.
- **Ask**, the card's third page: what you can ask for, as rows in four
  tabs (Screen time · Disk · Apps · Worldpoint), under the name of the AI
  that answers. A row starts its own job with Worldpoint's figures already
  written; "Ask something else ›" opens your AI with the whole report. Four
  rows today; a row shows only once its job works.
- The Ask page's Screen time tab is complete: How long was I in each app?,
  Am I using my computer more or less?, When am I on my computer?, How was
  my year?, Why is my screen time so high? (it says whether Stay Awake is
  on) and Rename or hide an app.
- The Ask page's Disk tab is complete: What's using my disk?, What can I
  clear without missing it?, When will I run out of space?, Why did
  Worldpoint warn me?, Why didn't deleting free up space?, What have I
  cleaned up?, Empty the trash and Clean up my Downloads.
- The Apps and Worldpoint tabs are complete: Which apps don't I use?, Is
  an app worth its space?, Remove an app completely, Clear an app's cache,
  How does Worldpoint work?, What does Worldpoint know about me?, Is
  Worldpoint working? and Remove Worldpoint completely. Delete my history is built and not
  switched on yet.
- Ten more Ask rows, 39 in all. New questions: How do two weeks compare?,
  What do Swap and Snapshots mean?, Will something fit on my disk? (it
  keeps the 10 GiB Omarchy's updates need, and gives the room in GB too),
  Which apps take the most space?, Which apps did I install lately? and How
  do I send feedback?. New jobs: Bring back something I removed (out of
  the Trash, or the command to install an app again; it says when
  something is gone for good), Back up my history (one file, in a folder
  you pick) and Turn off exact sizes.
- Bring back something I removed answers in one sentence, and no longer
  says that something sent to the Trash by an earlier cleanup "did not go to
  the Trash". It names what was cleared plainly ("uv's cache", "old package
  versions") and says what is true of each.
- Will something fit on my disk? asks how big the thing is, once, and
  answers in one sentence: "Yes, 50 GB fits easily. You'd still have about
  816 GB free." It names a warning line only when the size would cross one.
- Back up my history asks one question, offering the Backups folder in
  your home ("Yes, or name another folder"), and makes that folder if it
  is missing. Small sizes read in MB ("0.8 MB"), not "under 0.1 GiB".
- The Worldpoint tab shows one exact-sizes row, the one that fits: Turn on
  where it can be set up, Turn off where it is on, and neither where there
  is nothing to turn.
- Empty the trash and Clean up my Downloads open your AI at once, with no
  "Measuring first" pop-up: Worldpoint measures while the AI starts. A file
  in Downloads or an app's cache folder goes to the Trash only after
  Worldpoint checks it really is inside that folder, and, in Downloads,
  that it is one of the files it offered.
- While a scan runs the card says it in one line, with a line under it
  that fills: "Scanning… 3:12 of about 8 min", counting from when the scan
  really started, against how long the last one took; "Scanning… 0:45"
  before any scan was timed; "Scanning… 9:05, longer than last time" once
  past it. The last figures stay on the page, greyed, until the new ones
  land.
- A scan measures up to four parts of the disk at once (fewer on a
  computer with fewer cores), with the same results as one at a time. On a
  spinning hard disk it measures one part at a time, which is faster
  there. The exact-sizes helper changes for this, so the card asks once
  for its Update, with your password.
- The README, and your AI when asked, say why a scan takes longer than
  other disk tools: Worldpoint measures what deleting each thing would
  really free. Neither names a fixed time, since a scan's length depends on
  the disk.
- How long was I in each app? now covers every app in any week or month,
  not one app. Is an app worth its space? adds the app's folders and
  whether it could be removed safely. How does Worldpoint work? says which
  AI answers and where to change it. What does Worldpoint know about me?
  says how much space its data takes.
- After a cleanup Worldpoint reads free space itself and records what was
  freed against what it expected. Your AI no longer measures or writes it.
- A job that changes something now asks one plain question and nothing
  else ("Empty the trash? It frees 1.0 GiB and can't be undone. Yes or
  no?"). Claude starts in a mode that asks first, allowed to run only the
  commands of that job's plan; Grok starts in its own ask-first mode.
- Answers give dates in plain words ("Oct 4"), not as "2026-10-04".
- Remove an app completely works for any app you pick, used or not, and
  says when you last opened it. It still refuses an app Omarchy or another
  package needs, and says what needs it.
- Empty the trash and Clean up my Downloads look at what is there now, not
  at the last daily scan. After a cleanup the card's rows for what was
  cleaned are measured again by themselves.
- `worldpoint receipt` answers a person in one plain sentence, with free
  space to one decimal ("807.4 to 808.4 GiB").
- Cleanup and Usage have "Scan now ›" beside the time of the last scan,
  and a thin line that fills toward the last scan's length while one runs.
- Four Ask rows Worldpoint does itself, with no AI: Save my time as a
  spreadsheet (a CSV in Documents), Never suggest removing an app (and
  "Suggest again", its undo), Change Worldpoint's settings (the seven
  settings, in the card) and Turn on exact sizes. One that changes
  something asks its one question right in the row.
- The Ask page names your AI ("Your AI: Claude Code"), and the Space half
  says "Ask your AI ›" where it said "Ask agent ›".
- "Where did my time go? ›" answers for the day, week, month or year the
  page shows, not only this week.
- The card is one height: Usage's line about what changed no longer makes
  it taller.
- `worldpoint import --fill` takes Worldpoint's first day, a part-day, from
  Screen Time's whole record of it.
- Unused apps, on Cleanup: apps you haven't opened in 30 days of use that
  still take space, each with its size and a Keep button. "Remove apps I
  don't use ›" goes through them with your AI, one app at a time, only
  after your yes.
- Screen time is counted exactly as the plugin it replaces counted it, and its
  history file is written only when something changed.
- Disk trouble is said in words: a read-only disk, a nearly full /boot or a
  plugin that has stopped updating shows the drive icon beside the mark and
  one line on the hover card, at any level.
- Unused apps opens before the exact-sizes setup, from the Space half's Trend.
- Usage opens Disktree, Omarchy's disk explorer, when it is installed.
- The report's app names are fenced as data, like its file names.
- `worldpoint import` brings over the history of the two older plugins: the
  days Screen Time counted, your names, and Disk Space's free-space samples,
  cleanups and scan ledgers. `--dry-run` shows what would come over and
  writes nothing; `--apply` backs up first. The old plugins' files are only
  read.
- Usage says what changed since you last looked ("Used +22.1 GiB since Mon ·
  Downloads +8.0"); when a folder grew, the line opens Disktree on that
  folder.
- Trend's Last hour says "no change" when free space did not move, where it
  said "0.0 GiB free".
- Space opens on the disk (free space and its trend), never on the setup
  screen. Exact sizes are one optional line below, in plain words: set up
  once, with your password.
- A link in the card that opens your agent no longer closes the card under
  the pointer; on one machine that click took the icon off the bar. Where no
  agent can start, the card says so.
- Jobs for your AI, one click away where their data is: **Where did my
  time go? ›** on Time, **Why is my disk filling up? ›** on Trend while free
  space is falling, **Free up space ›** on Cleanup when space is low. The
  first two only read; the others show a plan and wait for your yes.
- The daily disk scan no longer starts at login: it waits for a moment you
  are away (locked or the screensaver), runs 10 minutes after login when one
  is already due, and never waits more than 2 hours, or at all when space is
  low.
- Cleanup lists each cache folder with the app it belongs to and when that app
  was last opened, by size or by least used; and, once a week of scans is
  there, what grew this week beside how much its app was used.
- A page per app: click an app's name to see its time, its size, its cache
  and settings folders, and what can be done about it.
- One report: it starts with each cache folder beside the app it belongs to
  and when that app was last opened, then disk space, then screen time. If
  one half cannot be made, the other still is.
- A protect list (`protect.json`) keeps a folder or file out of every cleanup
  offer. If it cannot be read, nothing is offered and the card says so.
- Exact folder sizes need a one-time setup on btrfs. Until then Space shows
  free space and its trend; "Not now" keeps the card open, and the setup stays
  one link away.
