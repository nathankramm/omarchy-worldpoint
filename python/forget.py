#!/usr/bin/env python3
"""forget.py: Delete my history, the one named exception to "the plugin
never deletes" (M81).

    forget.py list     what would go: one path per line, nothing changed
    forget.py apply    move it to the Trash

After one question in the card, Worldpoint moves its own recorded data to
the Trash with `gio trash`: never a hard delete, so it can be put back until
the Trash is emptied, and no copy is left in its two folders.

What goes: the screen time history and its archive, the time set aside
before the ledger began (before-ledger/, M155), the disk's samples,
scans, ledgers and cleanup receipts, what was worked out from them (unused
apps, the apps join, cache sizes), every report and task figure written
for an AI, and the import's backups, which are copies of the same history.
What stays: the user's own settings, names.json and protect.json, the
never-suggest list, kept.json, and Pause while it is on (M187): it is the
user's switch, and deleting the history must not start the recording
again. A pause that is over is a note of when it began and ended:
recorded, so it goes.

What it does not reach, and says (M191): the copies the user made by a
click of their own, outside the two folders (python/copies.py counts
them: this module names no path but its two folders). They are the user's
files in the user's folders, so they are never moved: the question and the
done line count them, and say they are the user's to delete.

Rules:
- Only what lies directly in Worldpoint's two own folders, by name. A link
  is moved as a link and never followed; nothing outside the two folders can
  be named.
- One writer. The tracker holds its days in memory and writes history.json
  again: unless it has let them go first, the history would come back. So
  `apply` refuses unless WORLDPOINT_TRACKER_QUIET=1 says the tracker is not
  writing; the tracker sets it on the one run it starts after letting go,
  and starts again from what is left (qml/TimeService.qml, M173). The Space
  files move under the Space engine's own lock, so no tick lands between
  them.
- Under WORLDPOINT_TESTING=1 it never touches the real folders, either of
  the two (backup.under_test_on_real_folders, M173).

Exit 0, 1 when a move failed, 3 when it refuses.
"""

import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import backup
import copies
import disk_space as space
import observe
import screen_time as clock

# the user's own settings and the never-suggest list: never moved
KEEP = ("names.json", "protect.json", "kept.json")
# the Space engine's lock file: held while its files move
LOCK = ".lock"
NOT_YET = (
    "Delete my history from the card: Worldpoint's tracker has to let go of your "
    "history first. Nothing was moved."
)
QUIET = "WORLDPOINT_TRACKER_QUIET"
DONE = "Your history is in the Trash. Empty the Trash to remove it for good."
SOME = (
    "Some of it could not be moved to the Trash. What moved is there; the rest stays."
)
# with no `gio` to start (M224), what stays first: the card's foot shows
# only a line's start
NO_TRASH = (
    "Nothing was moved: gio, the command that moves a file to the Trash, could "
    "not be started on this computer."
)
NOTHING = "There is no history to delete."
# the same two lines when a copy of the history lies outside the two
# folders (M191), what stays first: the card's foot shows only a line's start
DONE_BUT = "In the Trash. {stays}, {where}: yours to delete. Empty the Trash to remove the rest for good."
NOTHING_BUT = "There is no history to delete. {stays}, {where}: yours to delete."


def folders():
    """Worldpoint's two own folders: the Time half's and the Space half's."""
    return [clock.DATA_DIR, space.state_dir()]


def switch_on(folder):
    """Whether `folder` holds Pause, switched on: only the Time folder's
    pause.json is the switch, and only while it is on (M187)."""
    return folder == clock.DATA_DIR and observe.paused_now(
        os.path.join(folder, observe.PAUSE), time.time()
    )


def recorded(folder):
    """The recorded data directly in one folder: every entry but the kept
    ones, Pause while it is on, the lock and this run's own temp files.
    Sorted, absolute."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    keep = (*KEEP, observe.PAUSE) if switch_on(folder) else KEEP
    return [os.path.join(folder, name) for name in names
            if name not in keep and name != LOCK and not name.endswith(".tmp")]  # fmt: skip


def listing():
    return [path for folder in folders() for path in recorded(folder)]


def refuses():
    """Why apply may not run now; "" when it may."""
    if backup.under_test_on_real_folders():
        return "A test never touches the real folders. Nothing was moved."
    if os.environ.get(QUIET) != "1":
        return NOT_YET
    return ""


class NoTrash(Exception):
    """`gio` could not be started: this batch, and all after it, stayed."""


def trash(paths):
    """`gio trash` on these paths, a batch at a time. True when all moved.
    NoTrash when `gio` itself cannot be started (M224): there is none on
    this computer, or it may not be run."""
    ok = True
    for i in range(0, len(paths), 50):
        batch = paths[i : i + 50]
        try:
            done = subprocess.run(["gio", "trash", "--", *batch], check=False)  # M81
        except OSError as error:
            raise NoTrash from error
        ok = ok and done.returncode == 0
    return ok


def apply():
    time_folder, space_folder = folders()
    ok = trash(recorded(time_folder))
    with space.state_lock():
        ok = trash(recorded(space_folder)) and ok
    return ok


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["list"]:
        print("\n".join(listing()))
        return 0
    if argv != ["apply"]:
        print("usage: forget.py list | apply", file=sys.stderr)
        return 2
    why = refuses()
    if why:
        print(why)
        return 3
    before = listing()
    if not before:
        print(copies.said(NOTHING, NOTHING_BUT))
        return 0
    try:
        moved = apply()
    except NoTrash:
        # "nothing" only when nothing did: an earlier batch may have moved
        print(NO_TRASH if listing() == before else SOME)
        return 1
    if not moved:
        print(SOME)
        return 1
    print(copies.said(DONE, DONE_BUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
