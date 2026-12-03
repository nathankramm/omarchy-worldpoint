#!/usr/bin/env python3
"""trash_move.py: one file or folder to the Trash, only from where a plan may
take it (M102), and nothing else.

    trash_move.py downloads PATH        a file in the Downloads folder
    trash_move.py cache APP PATH        a cache folder the apps join gives APP
    trash_move.py scanned PATH          a cache folder the last scan offered

The second named exception to "the plugin never deletes" (AGENTS.md): it is
what Clean up my Downloads, Clear an app's cache and Free up space run,
after the user's yes, in place of a bare `gio trash -- PATH`. An allow rule for an AI holds a
command's words, never where a path really leads: `..` and a link slip past
a folder's name. So the AI may run this command with any path, and this
command checks it: a file in Downloads must be one the last scan offered,
the plan's own list, word for word (M108: Claude Code lets a read-only
`$(…)` through such a rule, so a file's name could rewrite the path), and
its real path, every link followed, must lie inside the Downloads folder; a
cache folder must be exactly one the apps join gives that app, or for Free
up space one the last scan offered from its cache rows, word for word, with
no link on the way; and none may touch a protected path. Only then is
it moved to the Trash, from where it can be restored. Never a hard delete,
never the folder itself, never the Trash emptied.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import apps_store
import categories
import disk_space as space
import userdirs

SCHEMA = 1
NOT_INSIDE = "That is not inside your Downloads folder: nothing was moved."
NOT_ITS_OWN = (
    "That is not a cache folder Worldpoint knows is this app's: nothing was moved."
)
NOT_OFFERED = "That is not a file Worldpoint offered from Downloads: nothing was moved."
NOT_SCANNED = "That is not a cache folder the last scan offered: nothing was moved."
# the scan's rows whose folders Free up space may move (run 7e, item 30)
CACHE_ROWS = ("app-caches", "electron-caches", "aur-cache")
PROTECTED = "That is a path you protected: nothing was moved."
GONE = "That is not there any more: nothing was moved."
FAILED = "The Trash did not take it: nothing was moved."
USAGE = "usage: worldpoint move-to-trash downloads PATH | cache APP PATH | scanned PATH"


def say(state, text, code=0, **more):
    print(json.dumps({"schema": SCHEMA, "state": state, "text": text, **more},
                     ensure_ascii=False))  # fmt: skip
    return code


def inside(path, folder):
    """Whether `path` lies inside `folder`, never the folder itself."""
    folder = folder.rstrip("/")
    return bool(folder) and path.startswith(folder + "/")


def offered_downloads():
    """The files the last scan offered from Downloads, each as its command
    names it: what a Clean up my Downloads plan is made of (M108)."""
    scan = space.load_state(space.state_file("scan.json")) or {}
    for c in scan.get("categories") or []:
        if isinstance(c, dict) and c.get("id") == "downloads":
            real = (c.get("commands") or {}).get("real") or []
            return {argv[-1] for argv in real if isinstance(argv, list) and argv}
    return set()


def downloads_target(path):
    """The real path to move from Downloads, or (None, why)."""
    home = os.path.expanduser("~")
    top = userdirs.resolve(home, "DOWNLOAD")
    if not top or not os.path.isabs(path) or os.path.normpath(path) != path:
        return None, NOT_INSIDE
    real = os.path.realpath(path)
    if not inside(real, os.path.realpath(top)):
        return None, NOT_INSIDE
    if path not in offered_downloads():
        return None, NOT_OFFERED
    return real, ""


def cache_target(app, path):
    """The cache folder to move for `app`, or (None, why): exactly one of
    the folders the apps join matched to that app (M56), whose real path is
    the path itself (no link anywhere on the way), in ~/.cache or
    ~/.config."""
    doc = apps_store.stored() or {}
    known = {
        f.get("path")
        for f in doc.get("folders") or []
        if isinstance(f, dict) and f.get("app") == app
    }
    home = os.path.realpath(os.path.expanduser("~"))
    tops = (os.path.join(home, ".cache"), os.path.join(home, ".config"))
    if not app or path not in known or os.path.realpath(path) != path:
        return None, NOT_ITS_OWN
    if not any(inside(path, top) for top in tops):
        return None, NOT_ITS_OWN
    return path, ""


def offered_caches():
    """The folders the last scan offered from its cache rows, each as its
    `gio trash --` command names it: what a Free up space plan moves."""
    scan = space.load_state(space.state_file("scan.json")) or {}
    out = set()
    for c in scan.get("categories") or []:
        if not isinstance(c, dict) or c.get("id") not in CACHE_ROWS:
            continue
        real = list((c.get("commands") or {}).get("real") or [])
        real += [i.get("real") for i in c.get("items") or [] if isinstance(i, dict)]
        for argv in real:
            if isinstance(argv, list) and len(argv) == 4 and argv[:3] == ["gio", "trash", "--"]:  # fmt: skip
                out.add(argv[3])
    return out


def scanned_target(path):
    """The cache folder to move for Free up space, or (None, why): one the
    last scan offered, word for word, in ~/.cache or ~/.config, whose real
    path is the path itself (no link anywhere on the way)."""
    home = os.path.realpath(os.path.expanduser("~"))
    tops = (os.path.join(home, ".cache"), os.path.join(home, ".config"))
    if not isinstance(path, str) or not os.path.isabs(path):
        return None, NOT_SCANNED
    if os.path.normpath(path) != path or os.path.realpath(path) != path:
        return None, NOT_SCANNED
    if not any(inside(path, top) for top in tops) or path not in offered_caches():
        return None, NOT_SCANNED
    return path, ""


def take(kind, words):
    if kind == "downloads" and len(words) == 1:
        target, why = downloads_target(words[0])
    elif kind == "cache" and len(words) == 2:
        target, why = cache_target(words[0], words[1])
    elif kind == "scanned" and len(words) == 1:
        target, why = scanned_target(words[0])
    else:
        print(USAGE, file=sys.stderr)
        return 2
    if target is None:
        return say("refused", why, 2)
    if categories.touches(target, space.protected_paths()):
        return say("refused", PROTECTED, 2)
    if not os.path.lexists(target):
        return say("gone", GONE, 1)
    try:
        p = subprocess.run(["gio", "trash", "--", target], capture_output=True,  # M102
                           timeout=120, check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return say("failed", FAILED, 1)
    if p.returncode != 0:
        return say("failed", FAILED, 1)
    return say("moved", "Moved to the Trash.", path=target)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    return take(argv[0], argv[1:])


if __name__ == "__main__":
    sys.exit(main())
