# Changelog

What changes for the user, newest first: one `## <version>` entry per
release. The top entry must be `manifest.json`'s `version`, or
`tools/release.sh` refuses the release.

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
