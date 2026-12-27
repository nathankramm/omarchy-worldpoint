"""copies.py: the copies of the history that lie outside Worldpoint's two
folders, counted (M191). It reads names, and nothing else: no file is
opened, moved or changed here.

Delete my history reaches only the two folders (python/forget.py, M81). A
backup in ~/Backups is the whole history, and a report saved from the menu
and the two spreadsheets in ~/Documents hold its figures. They are the
user's files, made by a click of their own, in the user's folders: they
stay. The delete's question and its done line say so, in the words here.
"""

import os
import re

import backup

# a report saved from the menu and the two spreadsheets, as bin/worldpoint
# names them in ~/Documents
SAVED_NAME = re.compile(
    r"worldpoint-\d{4}-\d{2}-\d{2}\.md|worldpoint-(?:time|ledger)-\d{4}-\d{2}-\d{2}\.csv"
)
WHERE = {
    (True, True): "in Backups and Documents",
    (True, False): "in your Backups folder",
    (False, True): "in Documents",
}


def saved():
    """The files Worldpoint saved in ~/Documents at the user's click, by
    their own names. A link or a folder so named is none."""
    folder = os.path.join(os.path.expanduser("~"), "Documents")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    paths = [os.path.join(folder, n) for n in names if SAVED_NAME.fullmatch(n)]
    return [p for p in paths if os.path.isfile(p) and not os.path.islink(p)]


def found():
    """(backups, saved files): how many of each there are. The backups are
    the ones Restore offers."""
    return len(backup.backups()), len(saved())


def counted(n, one, many):
    return f"{n} {one if n == 1 else many}"


def stays(backups, saved_files):
    """What a delete leaves, in words: "2 backups, 3 saved files stay";
    "" when it leaves no copy."""
    parts = [counted(backups, "backup", "backups")] if backups else []
    parts += [counted(saved_files, "saved file", "saved files")] if saved_files else []
    if not parts:
        return ""
    return f"{', '.join(parts)} {'stays' if backups + saved_files == 1 else 'stay'}"


def said(plain, but):
    """One of the delete's own lines: the plain one while no copy stays,
    else the one that counts them and says where they are."""
    backups, saved_files = found()
    left = stays(backups, saved_files)
    if not left:
        return plain
    return but.format(stays=left, where=WHERE[(backups > 0, saved_files > 0)])
