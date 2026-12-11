#!/usr/bin/env python3
"""forget.py: Delete my history, the one named exception to "the plugin
never deletes" (M81).

    forget.py list     what would go: one path per line, nothing changed
    forget.py apply    move it to the Trash

After one question in the card, Worldpoint moves its own recorded data to
the Trash with `gio trash`: never a hard delete, so it can be put back until
the Trash is emptied, and no copy is left behind (a backup would defeat a
privacy delete).

What goes: the screen time history and its archive, the time set aside
before the ledger began (before-ledger/, M155), the disk's samples,
scans, ledgers and cleanup receipts, what was worked out from them (unused
apps, the apps join, cache sizes), every saved report and task figure, and
the import's backups, which are copies of the same history. What stays: the
user's own settings, names.json and protect.json, and the never-suggest
list, kept.json.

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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import backup
import disk_space as space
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


def folders():
    """Worldpoint's two own folders: the Time half's and the Space half's."""
    return [clock.DATA_DIR, space.state_dir()]


def recorded(folder):
    """The recorded data directly in one folder: every entry but the kept
    ones, the lock and this run's own temp files. Sorted, absolute."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [os.path.join(folder, name) for name in names
            if name not in KEEP and name != LOCK and not name.endswith(".tmp")]  # fmt: skip


def listing():
    return [path for folder in folders() for path in recorded(folder)]


def refuses():
    """Why apply may not run now; "" when it may."""
    if backup.under_test_on_real_folders():
        return "A test never touches the real folders. Nothing was moved."
    if os.environ.get(QUIET) != "1":
        return NOT_YET
    return ""


def trash(paths):
    """`gio trash` on these paths, a batch at a time. True when all moved."""
    ok = True
    for i in range(0, len(paths), 50):
        batch = paths[i : i + 50]
        done = subprocess.run(["gio", "trash", "--", *batch], check=False)  # M81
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
    if not listing():
        print("There is no history to delete.")
        return 0
    if not apply():
        print(
            "Some of it could not be moved to the Trash. What moved is there; the rest stays."
        )
        return 1
    print("Your history is in the Trash. Empty the Trash to remove it for good.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
