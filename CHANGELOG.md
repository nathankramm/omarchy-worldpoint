# Changelog

What changes for the user, newest first: one `## <version>` entry per
release. The top entry must be `manifest.json`'s `version`, or
`tools/release.sh` refuses the release.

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
