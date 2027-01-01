# Changelog

What changes for the user, newest first: one `## <version>` entry per
release. The top entry must be `manifest.json`'s `version`, or
`tools/release.sh` refuses the release.

## 1.0.6 — 2026-12-31

- **Rescan answers where you click it.** On the Trend page, Rescan under
  "The last measurement didn't finish" started a scan, and the page stayed
  as it was. Now the link gives way at once to the scan's own line,
  "Scanning… 3:12 of about 8 min", on every page that offers Rescan or
  Scan now and in the hover. It stays until the scan ends, also when a
  scan was already running.
- **Every other click says that it was taken.** A link that opens your AI
  or another window reads "One moment…" at the card's foot, a change
  Worldpoint makes itself "Working on it…", ‹ and › "Loading…", and Keep
  "Keeping…" on its own row. Before, the page stayed as it was until the
  work was done, and a second click did nothing. A Ledger page that could
  not be loaded says so, and so does a Keep that failed.
- **A second change to a setting shows.** Made while the settings page was
  still being read after the first, it was saved and the page kept the old
  value.
- **Unused apps, app pages and Caches by app are back.** Where the session
  does not set `XDG_STATE_HOME`, as Omarchy's no longer does, the card
  looked for them in the wrong folder and left them out. The report had
  them all along.

## 1.0.5 — 2026-12-31

- **A big change no longer hides the trend.** After a snapshot cleanup or
  a large download (more than 5 GiB at once) the Trend page went back to
  "ready in 5 days" and counted down again: with one every week or two
  there was hardly a trend to see. Now one big change is left out and the
  trend goes on, at the rate free space falls by apart from it. It says
  "without big changes" beside the rate where a big fall was left out, as
  before, and waits only while there are too few samples, as on a new
  install. On a disk where nothing else changed, the hover reads "steady ·
  without big changes" after a download: "no growth in 14 days" would be
  wrong.
- **The Trend chart's note is off the line.** While the trend waits for
  samples, "the trend fills in as samples arrive" could lie on the
  free-space line, which ran through the words. It stands under the
  months now, where nothing is drawn.

## 1.0.4 — 2026-12-27

- **The report quotes the snapshots' size and asks nobody to work it
  out.** Without exact sizes, the report your AI reads listed two
  measuring commands and said the answer was one total minus the other.
  1.0.3 took that out of the cleanup rules; the report still said it.
  Now the Snapshots row and "Measure first" quote the figure Worldpoint
  measured. Where it is not measured they say so, and that "Turn on
  exact sizes" on the Ask page measures it.
- **Worldpoint no longer asks the shell for its lock and screensaver
  services.** Omarchy gives a plugin only its own, so the two lookups
  never found anything, and the plugin marketplace flagged them. A lock
  and the screensaver are noticed as before.

## 1.0.3 — 2026-12-26

**Fixes from an independent audit of 1.0.2.**

If you set up exact sizes, this update asks once for your password: the
part that measures them changed, so the Space page says "Exact sizes need
an update" until you choose **Update** there. Free space, the levels and
the trend go on meanwhile.

- **An app that is open or at work every day is no longer called "Never
  opened".** Unused apps looked only at the time an app spent in front
  while you typed. An app left open on another workspace, or one that only
  works in the background, had none, and after 30 days it was offered for
  removal. Now everything the Ledger saw open or at work counts as use,
  and an app's own page says when it was last seen the same way.
- **An app in front every day under another window name is no longer
  called "Never opened" either.** A launcher says which window name is its
  app's, and the window may carry another: a manager whose working windows
  have a name of their own, a name with a version or a suffix. Such an app
  matched nothing recorded and, after 30 days, was offered for removal
  with its command. Now a recorded window name that begins like the app's
  is a reason for doubt: the app goes under "Can't tell" and is not
  offered. A name that is certainly another app's window is no such
  reason, so an app you truly never opened is still listed.
- **No window title is stored, and no line a program writes over its own
  name.** The Privacy section said the history never holds either. Two
  corners did: a window whose id is `steam_app_` and a word (a program run
  through Steam's compatibility layer from outside your Steam library) was
  stored under its window's title, a document's name as soon as a game's;
  and a terminal program that wrote a line over its own name, arguments
  and all, was stored under that line. Now the first is one row under its
  window's id, the second is the program's name (without the colon a
  server puts after it: `nginx`, not `nginx:`), and Worldpoint keeps and
  uses no window's title at all. Rows already stored that way stay in
  your history,
  reports and backups. **Rename or hide an app** folds one into Other on
  the card (the report for your AI still lists it, marked hidden), and
  now takes a row the Ledger alone holds, which it answered with "no
  recorded app has this exact key". **Delete my history** removes
  everything. Games of your Steam library are named from Steam's own
  files, as before.
- **"Report for your AI: totals only" holds from the moment you turn it
  on.** The report's first part, the cache folders by app, was worked out
  only after a scan or every six hours: until then a report made with the
  setting on still listed every cache folder with its app, under a header
  that said it named none. Now that part is left out until it has been
  worked out again, which the setting itself starts, and the same goes for
  the figures a row of the Ask page hands over. And the row for apps that
  must be closed first said which apps ("close Signal and Obsidian
  first"): in a totals-only report it says how many.
- **A file that arrived in Downloads lately is no longer listed as
  "untouched for 90 days".** A file's age was the date it carries, and a
  file unpacked from an archive, copied or moved in, or saved with the
  date its server gave keeps an old one: it was offered the day after it
  arrived, "Last changed" years ago. Now a file is old only when nothing
  about it changed on this disk for 90 days, and the date a list shows is
  that day.
- **A protected path is protected however it is written or reached.** The
  protect list compared text, so a path written with `//` or `..`, with a
  space at its end, or through a link (a Downloads folder kept on another
  disk) protected nothing and said nothing. Now a path is the folder it
  leads to, a list that writes `"paths"` twice protects everything until
  it is fixed, and protecting Docker's data folder takes the Docker row
  out.
- **The Ollama row names the right models and says what their age is.** A
  model from someone's namespace or from another registry was named like
  the library's model of that name, so the offered `ollama rm` could have
  removed the wrong model, or failed. Models are now named as Ollama names
  them, and one whose files are no name to Ollama is listed and never
  removed. The row said "unused for 60 days" of what is only "pulled over
  60 days ago": Ollama does not note when a model is run. Free up space
  now names the models on the line you tick, and no longer says a pull
  brings any model back: one you made yourself is gone.
- **A disk that fills up completely is still warned about.** At 0 bytes
  free Worldpoint could not save its own notes, and that stopped it: no
  drive on the bar, no "Updates blocked" notification, and a card that
  read "0.0 GiB free" beside nothing at all, for as long as the disk
  stayed full. A game, a copied disk image or a build can fill a disk
  inside one 15-minute look, which is past every earlier warning. Now the
  level and the notification come from what was just measured, saved or
  not: the bar shows Blocked, the notification goes out once (or waits
  for its day, if "Updates blocked" was already said in the last 24
  hours), and the card says "The disk is full".
- **A disk that fills in big steps gets a forecast that counts them.** A
  change of more than 5 GiB at once was left out of the forecast: right
  for one download or one cleanup, wrong for a disk that fills that way
  every week. With half a GiB a day and a 20 GiB download each week the
  card said Critical was more than four months away where it was three
  weeks, and with a big download every day it never got past "trend ready
  in 5 days". Big changes that keep coming are now part of the rate, and
  the Trend page says so beside it: "with big changes". Where a single
  big fall was left out it says "without big changes", so the rate is
  never shown as the whole of it. The same words reach your AI.
- **Set up no longer upgrades Python or btrfs-progs on their own.** It
  asked pacman for `compsize`, `btrfs-progs` and `python` with `--needed`,
  which skips a package that is up to date but upgrades one your package
  lists hold a newer version of. After an `omarchy update` cancelled at
  the download, Set up would have upgraded Python alone, as root and
  without asking: a partial upgrade, which Arch does not support. Set up
  now asks pacman only for the packages that are missing, never names
  Python, and runs no pacman at all when nothing is missing.
- **One oddly named file no longer stops the Disk tab.** A file or folder
  whose name is not valid UTF-8 (from an old zip, a USB stick) in your
  cache folder or in Downloads made Free up space, Clean up my Downloads,
  Empty the Trash, Will something fit and the disk figures all answer that
  the plan could not be worked out, every time, until the file was
  renamed. They work again; such a file is still listed and never offered.
- **Characters nobody can see no longer reach your AI as themselves.** A
  website can name a download, and an app its window, with characters in
  the name that have no shape: zero-width marks, the "tag" characters,
  and others. They are a known way to show an AI a sentence you cannot
  see. Only the right-to-left marks were caught before. Now each is
  written as its code wherever Worldpoint prints a name: the report, the
  figures and plans your AI is handed, and the `keys`, `log` and `report`
  commands, which also printed a name's terminal codes as they were. A
  file or folder so named is listed and never offered for cleaning; that
  includes a name with some emoji, or with text that joins letters with a
  zero-width mark.
- **A clock set ahead and put right no longer stops recording.** A date
  set a day ahead by mistake and corrected three minutes later left a day
  of "Not recorded" minutes nobody had lived, and nothing was recorded
  until the clock had caught up with them, a day later, without a word.
  Now, once the clock has read the earlier time three minutes in a row
  and is back where it stood before the step, those minutes are taken
  back and Worldpoint records from the present minute; the file that held
  them is kept beside the new one. The minutes a clock set ahead skips
  read asleep or off, not awake.
- **A clock that reads behind is waited for, and the card says until
  when.** When the clock reads earlier than minutes Worldpoint has
  recorded (a date typed wrong, a start before the network has set the
  clock, a hardware clock that ran ahead), it records nothing until the
  clock has reached them, and the card says "The clock was set back:
  recording starts again at 10:15.", with the day when that is not
  today. Nothing it saw is taken back for that: a clock that is behind
  for a moment costs the minutes it is behind and no recorded day. Until
  now this wait was silent.
- **The last prompt before a backup or a rename shows what it will do.**
  For Back up my history and Rename or hide an app, the command your AI
  asked you about read only "--planned": it did whatever the last plan
  said, and a plan can be made again after your yes. Now the command
  names the folder, or the app and its new name, and Worldpoint refuses
  it unless that is exactly what the last plan named.
- **Less work in the background.** The tracker looked at the window in
  front every 2 seconds and for the screensaver's window every 10, each
  on a clock of its own: both now ride on its one 5-second clock. A
  third clock went off every minute only to do again what that one had
  just done: it is gone. The 5-second clock no longer turns the whole
  history to text twelve times a minute
  to find it unchanged. A `names.json` that is not there was looked for
  every 5 seconds: now once a minute, and the file is seen the moment it
  appears. While a
  disk scan runs, the card's one-second clock runs only while a card is
  open. And after an update, one day file that cannot be read no longer
  keeps Worldpoint reading the whole history every minute for good.
- **A terminal left in front no longer starts a program every 5
  seconds.** To see which program runs in a terminal, Worldpoint asks
  every 5 seconds while a terminal is the window in front. It went on
  asking with nobody there: with no input for five minutes, under the
  lock and under the screensaver. Now it asks only while you are at the
  laptop, and once more the moment you come back.
- **Worldpoint knows the lock at once, and asks far less often.** On an
  ordinary install it asked two commands every 10 seconds whether the
  screen was locked, for as long as the shell ran, and so noticed a lock
  up to 10 seconds late. The bar now tells it of the shell's own lock
  the moment it goes up or down. The question still asked, for another
  locker such as hyprlock, goes out once a minute, and every 10 seconds
  only while the screen is locked: such a locker's lock is noticed up to
  a minute late, where it was 10 seconds.
- **Undoing a rename brings back the name you had.** A plan to rename an
  app gave "take every name off" as its undo, which loses a name you had
  given it before. It now gives the rename back to that name.
- **Your AI says the lock as the rule has it.** It was told the lock
  screen stops the count; a locked minute with something playing still
  counts, as the README says. It was also told your screen time record
  holds agents' and busy programs' minutes; it holds Active time only.
- **Smaller corrections to the README.** Will something fit answers in
  GB, not in two units; the scan after freed space follows an hour or
  more after the last one; the agent table names OpenCode's second
  database and MiniMax Code's other commands; and a program with a
  launcher that never shows a window can be listed as unused.
- **README's Uninstall lists everything that stays.** It named the saved
  reports and `compsize` only. It now also names the two spreadsheets in
  Documents, the backups in `~/Backups`, and the other package Set up
  asks for, with the command that lists what still needs it on your
  computer. "Save my time as a spreadsheet" is said as the two files it
  writes.
- **Your AI says where Delete my history and Restore are.** Asked how
  to delete what Worldpoint recorded, or whether a backup can be
  restored, it answered that neither was switched on yet. Both have been
  on the card since 1.0.2; it now names the place: Ask › Worldpoint ›
  Delete my history, and Restore my history from a backup beside it.
- **Trend's "Last hour" says what changed, and over how long.** After a
  wake it showed half an hour's change doubled: 20 GiB written in 30
  minutes read "Last hour −40.0 GiB free". It now shows the change
  itself, and reads "Last 30 min" until there is an hour to show.
- **A laptop awake an hour a day gets a trend.** The trend needed a
  full day awake inside two weeks, so a laptop used an hour a day never
  got one, nor a forecast, and the card read "trend ready in 1 day" for
  good. Ten days with ten hours awake are now enough, and while they are
  short the card says which is missing: "ready in 3 days" or "needs more
  hours awake".
- **A forecast warning set past 21 days works as set.** With "Warn when
  Critical is this many days away" at 30, nothing came at 29 days, and
  from 21 days down the notification went out again each time the
  forecast moved by a day. It now comes once, when Critical is nearer
  than the days you set, and again only after the forecast has been
  well clear of them.
- **A level's notification comes once a day at most.** With free space
  near a line, a build that writes and clears a few GiB sent "Updates
  blocked" (or "Disk space low") again on every run. Each level now
  notifies once in 24 hours, as Critical always did. What it costs: a
  disk that fills, is cleaned and fills again the same day says nothing
  at first the second time. That notification waits. It is sent when
  the day has passed, if the disk is still at that level, and if the
  disk gets worse before then, the worse level is announced at once.
  The bar and the card show the level at once either way.
- **Trying out a level no longer silences the real one.** A level shown
  with a made-up free space (the developer's test value) was remembered
  as said, so the real "Disk space low" or "Updates blocked" stayed
  silent for the next day. A test now leaves no trace.
- **A developer's setting left in the environment starts nothing.** The
  names the tests use to point Worldpoint's commands at a test copy of
  its own programs were honoured on a live install too. They now count
  only while the tests run.
- **"Blocked" is said only while updates are blocked.** After free space
  had dipped under 10 GiB, the bar kept "Blocked" and the card "Updates
  are blocked" until 12 GiB was free again, though `omarchy update` runs
  from 10. From 10 GiB up they now say Critical. The notification is
  still sent once, not each time free space crosses the line.
- **A cleanup of a folder with an unusual character in its name keeps its
  record.** A name may hold a line separator, a character nobody can see
  (U+2028 or U+2029). The cleanup's line was written with it as it is,
  and read back as several broken lines: the cleanup was missing from
  the history, and every later report listed the pieces under "Skipped
  lines". The line is now one line, and a line already written is read
  whole. The one-time import of Disk Space's history reads such a line
  whole too.
- **A cleaned row no longer reads "measuring again" for good after the
  clock was wrong.** A cleanup is noted with the clock's time, and the
  row is held back until a scan newer than that has measured it. If the
  clock ran ahead during a cleanup and was set right afterwards, no
  scan was ever newer, and the row stayed "measuring again". A full
  scan now settles every such note.
- **A Rust toolchain is no longer called "unpinned" on a search that
  stops four folders down.** Cleanup looks for a project's
  `rust-toolchain` file up to four folders below your home, on this
  disk. A project deeper down was not seen, and the toolchain it pins
  was listed as "unpinned" beside the command that uninstalls it. The
  row now says "with no pin found", and the report says how far the
  search went and that a project deeper down, or on another drive, may
  still pin one.
- **A disk too slow to measure in time is said to be, and gets its
  lighter second try.** Exact sizes are measured by a part that runs as
  root, under an 11-minute limit. Worldpoint could not stop that part at
  the limit, waited for it however long it took, and then called the
  scan failed: "The last measurement didn't finish", every day. It now
  moves on at the limit. The next scan asks for the essentials only, and
  if that is too slow as well the card says "The disk is too slow to
  measure in time". The measuring part now stops itself at that limit
  too, where it used to run on beside the second try.
- **A folder kept on another drive is no longer offered for cleaning.**
  Worldpoint's free space is that of the disk Omarchy runs from. Downloads
  on a second drive, a home on its own partition, Ollama's models, or
  Docker's data where a disk is mounted at `/var/lib/docker`: each was
  measured, called exact and
  offered, and a cleanup's record then read "freed 0" of what was
  expected. Such a row is now left out of Cleanup and of every plan, and
  the report says it is on another disk.
- **"Will something fit on my disk?" answers for the disk as it is when
  you ask.** It went by Worldpoint's last reading of free space, up to 15
  minutes old: with a big download running the answer could be "fits
  easily" for room that was already gone, and right after a cleanup it
  could be "no" for room you had just made.
- **The screensaver is seen.** Worldpoint looks for the screensaver's own
  window to know it is up, and read the list of windows in a form the
  shell does not hand it: on a real session the answer was always no. A
  minute under the screensaver is now never "by you", as the rule says,
  and the daily disk scan can take the screensaver for a moment you are
  away.
- **The Time card says when it has stopped updating.** If Worldpoint's
  own counting failed after a good start, the hover and the pages went on
  showing the last figures as if they were live, for hours and past
  midnight. After three failed minutes the card now says "Screen time
  isn't updating" under them, and "Not saving history right now" when
  your history cannot be written to disk. Either line goes away by itself
  once it works again.
- **A disk check that hangs no longer leaves "Disk space is starting" for
  good.** Every run of the disk check now has a time limit: two minutes,
  and two hours for a scan. One that never answers is ended, and the card
  says disk space isn't available instead of waiting.
- **A window with a dot in its name is no longer counted as Terminal.**
  A Windows program under Wine (`Launcher.exe`), a versioned window or a
  game with a dot in its title had its time added into the Terminal row
  when no launcher named it. It now has a row of its own, its name cleaned
  into words ("Launcher Exe"). Terminal is still what a script or a
  program run by its file name reads (`deploy.sh`, `a.out`).
- **An app's time written as text no longer garbles that app's day.**
  After a hand edit that left an app's time in quotes, every second after
  it was joined onto the text instead of added, and that app took, then
  lost, the other apps' minutes for the rest of the day. Such a value is
  now written back as a number. An app whose window calls itself
  `constructor` or `toString` is counted like any other.
- **A number no day can hold is no longer shown as time.** A damaged or
  hand-edited history with one impossible number in it showed a figure
  hundreds of digits long, or stopped every report while the card said
  "Screen time could not be computed". A number above three days for one
  day is now left out like any other value that is no time, and the rest
  is shown. And when Worldpoint cannot work a period out, your AI is told
  so: until now it was told "No screen time recorded yet". The same kind
  of number in one of the Ledger's own files stopped the recording
  altogether, and in the disk's stored readings it stopped the disk half
  and its warnings: the file is now set aside, and the reading skipped,
  like any other damaged one.
- **A restart no longer leaves a minute out of the day, or counts time
  away as yours.** When the shell was restarted (an update) just after
  Worldpoint had missed a minute, that minute was in no row and "Is
  Worldpoint working?" called the day broken; if you had just walked
  away, the minutes since read as by you. The minute now reads Not
  recorded and the time away is not counted.
- **A Ledger folder that cannot be read no longer hides your history.**
  If the folder could not be listed as the shell started (an error of
  the disk, a lost permission), Worldpoint took it for a first start and
  set every earlier day aside, for good. It now sets nothing aside and
  says so.
- **An update right after a crash no longer costs a minute.** A shell
  that had just started again after being killed, and was restarted
  within its first minute, lost the minute it had seen: it read Not
  recorded.
- **Pause keeps nothing, from the first moment.** Switching Pause off
  and on again within two minutes recorded the apps of the first paused
  minute. A shell restarted while paused left the paused minutes' apps
  in the note it writes for the next shell, where they stayed. And after
  Pause was switched off and the lid closed within the same minute, the
  app in front while paused was recorded under the first minute after
  waking. A paused minute is now blank from the moment Worldpoint looks
  at it, in that note too, and the first minute after such a sleep reads
  Paused.
- **One wrong value in a Ledger file no longer stops the recording.**
  A day's file with a damaged value beside its minutes (its clock, its
  start or its end) made every minute's step fail until the file was
  repaired by hand. Such a file is now set aside whole, as any file that
  cannot be read is, and recording goes on.
- **A day with no Active time is kept for good like any other, and an
  older day keeps its Ledger.** After a year a day moves out of the
  history into the yearly archive. A day the laptop slept through, or one
  on which only an agent worked, was skipped and tried again every day;
  a day that did move kept its Active time and lost the rest of its
  Ledger (awake, idle, on its own, what was open). Both now move whole.
- **After a change of time zone, "Is Worldpoint working?" no longer calls
  sound days broken.** For a week after the zone changed (a flight, a
  move) its check said of every earlier day that it "does not start at
  midnight" and that its hours differ, though nothing was wrong: it read
  each day in the zone the laptop is in now. A day is now read in the
  zone it was recorded in, and its hour chart stays that zone's hours
  whenever it is worked out again.
- **Minutes at the laptop before a shutdown no longer read "asleep or
  off".** Worldpoint cannot tell when the laptop went down, only when it
  last wrote, at most 15 minutes before. Those 15 minutes read asleep or
  off with the time it was down, your last minutes of use among them. They
  now read Not recorded, never past the next start, and only what lies
  beyond is asleep or off. The cost: Not recorded is part of the
  Ledger's Awake, so after a shutdown a day's Awake can be up to 15
  minutes more than the laptop was on. Active is not touched. Days
  already recorded keep their labels.
- **The rule's sentence now says what is counted.** It said a minute is
  yours "if you used the keyboard, mouse or touchpad in the last 5
  minutes". Worldpoint has always counted less: a minute you touched the
  laptop in, or a pause of under 5 minutes between two touches, and
  nothing after the last one. No number changes. The README also says
  what that costs when the lid closes: up to 4 minutes each time.
- **With "Report for your AI: totals only" on, a cleanup says that is why
  it has nothing.** Clean up my Downloads answered "No file in Downloads
  has gone untouched for 90 days" with old files there, and Clear an
  app's cache that it knew no cache folder. Both now say the setting is
  on and how to turn it off; Free up space and Remove an app completely
  say what they leave out because of it. For the first moments after
  you turn it on, a plan could still name a cache folder: no longer.
- **Another account's programs are no longer taken for yours.** On a
  computer with more than one account, the Ledger counted another
  account's background program under its own name, and another account's
  AI as yours at work. Both now count under System. The README said a
  minute looks at "each of your own processes"; it looks at every running
  program's name and processor time, which any program can read, and now
  says so.
- **What Worldpoint writes for your AI no longer piles up.** Every question
  left its figures or its report in Worldpoint's state folder for good.
  Now each Ask first removes the ones written more than a day ago. They
  were private all along, and Delete my history still takes them along.
- "How do two weeks compare?" no longer says there is no record of a week
  or month older than the newest twelve: the figures your AI is handed
  hold the newest ones and say how many they leave out, and it can ask
  for an older one. "How long was I in each app?" says the same.
- Questions that only read: the rules, the prompt and the instructions now
  agree on the one command your AI may run, the one that prints the same
  figures for another day, week, month or year. Your AI still asks you
  before it runs.
- Ask about disk space: the cleanup instructions your AI follows now stand
  under the same rules as every other task, and the prompt names them.
  They had the AI check free space with a command of its own and put a
  Trash command together for a file; now it runs only the commands the
  report prints, word for word.
- The report for your AI: a running app's name, what a cleanup was filed
  under and a tool's own error message are now marked as data, like every
  other name in it. A folder in `~/.config` named to read like an
  instruction could stand in the report's own sentence.
- Rename or hide an app: the question no longer carries an app's stored
  id as it is. An id of several lines gets no question at all, and any
  other is said on one line, at most 64 characters of it, with what
  nobody can see shown as an escape.
- **A greeting your shell prints at login no longer breaks Ask.** With
  a line printed by `~/.bash_profile` (or any file a login shell reads),
  the Ask page said it was not available and every link to your AI was
  refused with that line as the reason.
- **Warning lines set out of order can be put right on Worldpoint's
  own settings page.** Set so in Omarchy's settings for the widget
  (Critical above Low, say), the page showed no − and no + and no word.
  It now says the defaults are in use and offers every step that leads
  back. Low starts at 12 GiB and Watch at 13: the smallest that can hold.
- If Worldpoint's folder in `~/.config`, its archive or its history is
  a link you made, a start no longer changes the permissions of what
  the link leads to or of anything inside it, or writes an empty
  history there. The same holds for its folder in `~/.local/state`,
  which every reading of free space used to set private through the
  link.
- One damaged copy among the figures Worldpoint keeps from each scan
  no longer stops the disk half: it is skipped, and what changed is
  counted from the others.
- A clock that ran ahead for a while no longer hides the free-space
  samples taken after it was set right: Trend and the forecast read
  them, and leave out the few written under the wrong time.
- One line with an impossible figure in Worldpoint's record of free
  space no longer makes the disk half work without end. More free space
  than the disk holds is skipped as a damaged line is, and so is a line
  dated before 1970, which left the card saying it could not be worked
  out until the next reading.
- **A damaged file of Worldpoint's own no longer stops the disk half.**
  One of its saved files edited by hand or cut short ended every
  measurement in an error, and a low-disk warning decided then was
  never shown. What cannot be read is now left out until the next scan
  writes it again.
- **Fewer commands can run without your AI asking first.** Four
  read-only listings were on the list of what a plan may show unasked,
  though no plan used them; the list now holds the two that are used.
- **Delete my history says why when the Trash cannot be used.** On a
  computer with no `gio` command it ended with "That could not be done."
  and no reason; nothing was moved then either.
- **Worldpoint's own folder is private from the first moment.** On a
  fresh install a task started before the first measurement made the
  folder open for other accounts to list, until the next measurement.
- **Two tasks started in the same second no longer share their
  files.** The later one's plan was written over the earlier one's.
- **An app's cache in ~/.config is not cleared while the app is
  running.** The plan said to close the app first, but nothing held it
  to that. For an app that keeps its cache in ~/.config, the move now
  takes nothing until the app is closed, and says so. A folder in
  ~/.cache is moved as before: nothing there says whose it is.
- **A home or state folder with `(`, `)`, `,` or `*` in its name no
  longer reaches Claude Code's allow-list.** Such a path was written
  into a rule as it stood. Now no rule is made for it, and Claude Code
  asks before it reads or runs there.
- **Clean up my Downloads never follows a link.** If a file the scan
  offered has since been replaced by a link to another file in
  Downloads, nothing is moved; before, the other file went to the Trash.
- **A folder's link in the card only ever opens Disktree.** The link's
  command is read from a stored file; the card now runs it only when it
  is Disktree on that one folder, whatever the file holds.
- **A double click on a row can no longer answer its question.** The
  second click landed where "Delete", "Restore" or "Save" had just
  appeared. A question now takes its answer only once it has stood for
  a moment.
- **Delete my history and Restore can no longer be undone by a late
  save.** A save of your history still on its way when you asked could
  land after the files were moved, and bring the old history back. The
  tracker now waits for it. If the delete or the restore itself never
  finishes, it is stopped after five minutes and tracking starts again
  (and if the tracker cannot let go within two minutes, nothing is run
  and tracking goes on);
  and after deleting a history written by a newer Worldpoint, tracking
  starts again at once instead of at the next restart.
- **Two name changes at once are both kept.** Hiding or renaming several
  apps in one go could lose one of the changes while each said it was
  done; the same for two Keeps. A change now waits for the one before
  it.
- **An app you keep stays kept.** A Keep clicked while Worldpoint was
  working the unused apps out in the background (every six hours) was
  written over when that work ended: the app you had just kept was
  offered again until the next round. The list you kept was right all
  along; only the card and the report showed it wrongly.
- **Two apps with the same name no longer share a page.** A click on
  either's row opened one page, and "Clear an app's cache" there could
  start for the other app. A name two rows carry is now no link; each
  app still has its own page from Cleanup's cache list.
- **An app is not offered for removal when that would take another app
  with it, however far down.** Worldpoint looked only at what an app
  needs directly; removing a package also removes what only it needed,
  and what only those needed. Worldpoint now asks pacman for the whole
  list (pacman only prints it) and offers nothing it cannot get a list
  for.
- **Remove apps I don't use can always write its record.** The report it
  reads did not hold the word the record needs for each app, so your AI
  had to ask for one more command first. The report now gives it.
- **Remove an app completely works in a fresh install's first minutes.**
  Until Unused apps had been worked out once, asking to remove a package
  ended in a failure and no plan.
- **Docker's figure is what its cleanup really frees.** The row added up
  Docker's volumes and stopped containers too, which its two commands
  never remove: "35 GiB" where they free 6. And it now says that an
  image built on this computer does not come back.
- **The report no longer promises that every cache folder comes back.**
  Every folder in `~/.cache` that Worldpoint does not know was offered,
  in the report and on the line you tick in Free up space, with
  "regenerates as the apps run". It now says "its app normally rebuilds
  it", and four more folders say what clearing them loses: rclone (files
  not yet uploaded), cliphist (the clipboard history), Poetry (every
  project's environment) and Hugging Face (its login, beside its models).
- **A cache folder's "frees" figure is no longer lost to the smallest
  move of the disk.** What deleting a folder frees is measured in two
  passes, and a folder nothing else shares frees exactly what it takes.
  If anything at all left the disk between the passes, the figure came
  out a little above the size and was dropped as "not measured": on a
  disk in use, about as often as not. It now stands unless it is above
  the size by more than the last place the size is read to.
- **Your AI no longer works out the snapshots' size itself.** The
  cleanup rules had it run two measuring commands and subtract one
  total from the other, against the rule that every figure is
  Worldpoint's. It now quotes the report's Snapshots row, and where
  that is not measured it says so and names "Turn on exact sizes".
- **A totals-only report says again that a cleanup removed an app.**
  Under "Report for your AI: totals only" the cleanup history left out
  the word an app's removal is filed under, and its heading ended in a
  dot with nothing after it.
- **Bring back something I removed no longer stops at a file whose
  name is not UTF-8.** One such file in the Trash, and the plan ended
  with an error: nothing could be brought back. Its path was also read
  with those bytes replaced, so a cleanup's own file of such a name
  was said to be gone for good while it was still in the Trash.
- **With "Report for your AI: totals only" on, Bring back something I
  removed names nothing from the Trash.** Every other cleanup already
  named no file under that setting; this one handed your AI the path of
  everything in the Trash. It now says the setting is why, and still
  offers to install a removed app again.
- **One wrong value in a day's record no longer stops the card and the
  report.** A day in a damaged or hand-edited history whose start time
  was a number, or with a list where a word belongs, left the Time card
  on its fault line and every report with none. The value is now left
  out and the rest of the day stands.
- **Starting again before the first minutes are recorded no longer
  drops today's time.** On a day with nothing in the minute-by-minute
  record yet, a start took today's count so far for time from before
  that record began: it was moved to `before-ledger` and left the
  card. That happened at every start on a computer where the record
  never gets going. Only time counted by a version from before that
  record is set aside now.
- **A damaged history set aside twice in one second keeps both
  copies.** The copy is named by the second, and a second one made in
  that second replaced the first, which was the only copy of that
  history. It now takes a name of its own.
- **A clock that jumps ahead no longer costs the disk's history.** One
  reading of free space taken while the clock stood four months ahead
  left that reading alone in the history: Trend and the forecast began
  again from nothing. A reading is now dropped as older than 120 days
  only once the clock has read so for a day.
- **A cache folder with a disk mounted inside it is never offered.** It
  was listed like any other, and moving it to the Trash would have taken
  the disk along. It is now listed as "holds a mounted disk, not
  offered", and Worldpoint's own move refuses it. That holds when
  `~/.cache` or `~/.config` is a link to another folder too, and for
  Cargo's registry cache, which is left out whole while a disk is
  mounted in it.
- **Every name in a command the report prints is quoted.** A Rust
  toolchain whose name had the form `<…>` was printed bare, and a shell
  would have read it as more than a name.
- **Free up space no longer lists what it cannot clean.** With Rust's
  Cargo installed, the list offered "Cargo registry cache", a step
  Worldpoint's own move always refused, and the cleanup stopped there.
  The same happened to every cache folder when `~/.cache` is a link to
  another disk. Both are now left off the list, and said when you ask.
  Clear an app's cache and Remove an app completely do the same: with
  the app's cache behind a link, removing the app used to stop after the
  package was gone.
- **Emptying the Trash says what else it empties.** The command behind
  "Empty the trash", and behind the Trash's line in Free up space, empties
  the Trash of every other drive that is plugged in too, while the
  question gave the home Trash's size alone. It now names each of those
  drives with what its Trash holds ("It also empties the Trash on
  "/run/media/you/STICK" (40.0 GiB), which frees nothing on this disk.");
  with "Report for your AI: totals only" on it says how many and how
  much. The size it frees and the cleanup's record count the home Trash
  alone, as before. A connected network drive is said and not looked
  into, and the report's Trash row says the same to an AI that cleans
  from the report.
- **A cleanup's record names the files that were really moved.** If what
  could be cleaned changed while your AI waited for your yes, the record
  could name another file than the one that went to the Trash. And a
  second cleanup started before the first had finished took its place:
  the first was never recorded. Now a record is started only for the
  plan you were shown, by the command that plan gives, and each task
  keeps its own.
- **Restore brings back your history and leaves your settings alone.**
  Your names for apps, your protected folders and your kept apps now
  stay as they are (before, an older backup's lists replaced them, so a
  folder protected since could be offered for cleaning again). The
  cleanup lists of the backup's day are no longer brought back; the next
  scan makes them, at once (it could wait a day after a restore). The
  disk levels and the settings stored with them stay as they are now
  too: for up to 15 minutes after a restore, a report for your AI could
  name folders again though Totals only was on. A restore that cannot
  finish, on a full disk for
  one, puts everything back as it was, and so does one stopped at its
  five minutes (it could leave your screen time from the backup beside
  the disk history of today). And a backup made after a restore no
  longer carries the set-aside copies.
- **A damaged history file is kept, not written over.** A history file
  cut short by a crash or a sync tool, or with one bad byte in it, was
  read as empty at the next start and a history holding only today was
  saved over it: every earlier day gone from Day, Week, Month and Year.
  Now the file is set aside whole, as `history.json.corrupt-<time>` beside
  the new one, before anything is saved.
- **An idle laptop no longer rewrites its history every minute.** With
  nobody at the laptop, or with the screen locked, the history file was
  written again about once a minute for as long as the laptop was awake:
  some 480 times in a night left on. Now it is written when there is
  something to keep: your own time the minute it is known, the rest (idle
  time, what the laptop did on its own) at a checkpoint, about four times
  an hour. The card shows what it showed before. A report, which is made
  from the file, can be up to 15 minutes behind on that rest.
- **Every minute has a label again.** When two of Worldpoint's looks came
  a little over a minute apart (the laptop asleep for about a minute, a
  look that got no answer, the clock set a minute ahead), the minute
  between was in no line of the day and in no total, and "Is Worldpoint
  working?" said the ledger did not hold. It now reads Asleep or off, or
  Not recorded, and the minutes around it read as they did. A day
  recorded before 1.0.3 keeps its gap.
- **Time away is not counted as yours when the look that would have said
  so is missed.** You walk away; five minutes later the laptop notes
  that nobody is typing. When the one look that carried that note got no
  answer, every minute after it read as by you, for as long as a window
  stayed in front: until you had come back and left again. Now the next
  look sees that the note is missing, and your time ends where it was
  last certain.
- **"How much did my agents work?" no longer counts a minute twice.** It
  gave each agent every minute it had worked: also the ones you were at the
  laptop for, which are yours, and the ones two agents shared, which it
  gave to both. Two agents busy through the same hour read as two hours,
  and the list added up to more than the Ledger's own "agents" line. Now
  each agent gets the minutes the one rule gave it, the list adds up to
  that line, and an agent that worked only while you were there is named
  with no time (never one whose work lies on a day the list leaves out:
  what it did there is not known). The days already recorded are worked
  out again once, from
  the Ledger's own record of each; the Ledger page itself has not changed.
- **A command you decline is no longer recorded as run, for three more
  jobs.** Since 1.0.2 you can say no to a command at Claude Code's own
  prompt after your yes to the question. Empty the Trash, Clear an app's
  cache and Remove an app completely still ended their record in a form
  that counted every step, so a declined one was written down as run:
  "the Trash was emptied, 0 freed of 3 GiB expected". Every job's record
  now takes the numbers of the steps that ran, and one that names none is
  refused, as Free up space and Clean up my Downloads already did.
- **Saying no to one model no longer records the whole row.** A row that
  runs a command for each thing (one `ollama rm` for each old model, one
  uninstall for each Rust toolchain) has one size for all of them. With
  only the first run, Free up space wrote "Worldpoint expected 40.0 GiB"
  for one model of three; with only a later one, it recorded the wrong
  folder. Now the row's size is expected only when every command ran,
  and the record names what the ones that ran removed.
- **Delete my history says which copies it leaves.** It moves what is in
  Worldpoint's own folders to the Trash, and it said "your whole history".
  A backup made with Back up my history is a whole copy of it, and it
  stayed in your Backups folder, one click from being restored; so did
  every report and spreadsheet saved in Documents. They are your files, so
  Worldpoint still does not move them. Now the question says so before
  your yes ("To the Trash? 2 backups, 3 saved files stay"), and the line
  after it counts them again and says where they are.
- **Delete my history no longer switches Pause off.** Pausing and then
  deleting the history started the recording again from the next minute,
  with nothing said. Pause now stays on through a delete. A backup no
  longer holds Pause, and a restore leaves it as it is: before, restoring
  a backup made while paused stopped the recording, and restoring over a
  paused Worldpoint started it.
- **A Cleanup row no longer reads more than its folders hold.** What a
  row frees is measured as the whole disk minus a later pass without the
  row. Anything removed elsewhere in between (a big download deleted
  while the scan ran) was counted as the row's: a Trash holding 100 MiB
  could read 1.1 GiB, called exact. The scan now also measures what each
  row's folders hold, and a row that reads above that by more than the
  card can show, or at more than twice what they hold, is "not measured"
  until the next scan, never a guess. The part that measures exact sizes
  changed for this: the Space page says "Exact sizes need an update"
  once, and Update there asks for your password.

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
