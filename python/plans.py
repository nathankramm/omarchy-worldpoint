#!/usr/bin/env python3
"""plans.py: the plan an acting task shows before it changes anything (M79).

    plans.py empty-the-trash                  (the Space report's JSON on stdin)
    plans.py clean-up-my-downloads            (the same)
    plans.py free-up-space                    (the same)
    plans.py remove-an-app-completely APP     an app's id, as apps.json has it
    plans.py clear-an-apps-cache APP          the same
    plans.py back-up-my-history FOLDER        a folder the user picked
    plans.py bring-back-something-i-removed   from the cleanups recorded
    plans.py remove-worldpoint-completely
    plans.py rename-or-hide-an-app KEY rename LABEL | hide | show | reset

Each prints one JSON plan for `worldpoint plan <id>`: the exact commands as
argv lists, what each frees in Worldpoint's own figures, and what undoing it
means. A plan changes nothing and runs nothing: the user's AI shows it, asks
once, and runs only these commands. A command is never built from a name
here but for the two Omarchy removals, whose words are the ones Unused apps
already prints; paths and keys come from Worldpoint's own stores.
"""

import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import apps_store
import backup
import categories
import disk_space as space
import measure
import names_set
import screen_time as clock
import units
import unused_store

SCHEMA = 1
PLUGIN_ID = "io.github.nathankramm.worldpoint"
PLANS = ("empty-the-trash", "clean-up-my-downloads", "remove-an-app-completely",
         "clear-an-apps-cache", "remove-worldpoint-completely", "rename-or-hide-an-app",
         "back-up-my-history", "bring-back-something-i-removed", "free-up-space")  # fmt: skip
# the plans made from the Space report, which `worldpoint plan` pipes in
FROM_REPORT = ("empty-the-trash", "clean-up-my-downloads", "free-up-space")
# the plans whose cleanup leaves a receipt (python/receipt.py, M88): the two
# commands that bracket the steps are part of the plan, so the user's AI
# runs nothing the plan did not print
RECEIPTS = ("empty-the-trash", "clean-up-my-downloads", "remove-an-app-completely",
            "clear-an-apps-cache", "free-up-space")  # fmt: skip
NAME_VERBS = ("rename", "hide", "show", "reset")
SUDO = "This command asks for the sudo password: the user runs it."
TO_TRASH = "restore it from the Trash until the Trash is emptied"
NOT_CLEARED = (
    "Worldpoint has not yet worked out whether anything needs this app, so nothing is "
    "planned: removing it could break something Worldpoint cannot see. It works that "
    "out by itself within a few hours."
)
FOLDERS_NOTE = (
    "Folders are listed only where the folder's name is exactly this app's own id. Its "
    "settings folders are not known to Worldpoint: look in ~/.config for them yourself."
)
NAMES_NOTE = (
    "A name changes how an app is shown, never what was recorded. Hidden apps fold into "
    "Other; the total does not change."
)


def plan(plan_id, state="ok", steps=(), notes=(), total=None, question=""):
    """`total`: what the whole plan frees, in bytes, where the report gives
    it; its words are beside it. `question`: the one plain question the
    user's AI asks before anything runs, word for word (M92); "" for a plan
    with nothing to run, which asks nothing."""
    return {"schema": SCHEMA, "id": plan_id, "state": state,
            "question": question if state == "ok" else "", "total_bytes": total,
            "total_text": units.fine_size(total) if total is not None else "",
            "steps": list(steps), "notes": [n for n in notes if n]}  # fmt: skip


def step(text, argv, size=None, undo="", look=(), paths=(), by_user=False):
    """`paths`: what the command clears, for the receipt; never a command.
    `command`: argv as one line a shell reads back as exactly argv.
    `by_user`: it asks for the password, so the user runs it."""
    return {"text": text, "argv": list(argv), "command": shlex.join(argv),
            "by_user": by_user, "paths": list(paths), "size_bytes": size,
            "size_text": units.fine_size(size) if size is not None else "",
            "undo": undo, "look_first": [list(a) for a in look],
            "look_first_commands": [shlex.join(a) for a in look]}  # fmt: skip


YES_OR_NO = " Yes or no?"
UNMEASURED = "Its size is not measured yet: the receipt will say what was freed."


def trash_question(size):
    if size is None:
        return "Empty the trash? Its size is not measured yet, and it can't be undone." + YES_OR_NO  # fmt: skip
    return (
        f"Empty the trash? It frees {units.fine_size(size)} and can't be undone."
        + YES_OR_NO
    )


def category(report, cid):
    for group in ((report.get("scan") or {}).get("candidates") or {}).values():
        for c in group:
            if c.get("id") == cid:
                return c
    return None


def moved(here, argv, *where):
    """A move to the Trash the report gives as `gio trash -- PATH`, as
    Worldpoint's own guarded command (M102): it checks where PATH really
    leads before it moves anything. `where`: downloads, or cache APP. Any
    other command (a tool's own cleaner) is kept as it is."""
    if len(argv) == 4 and argv[:3] == ["gio", "trash", "--"]:
        return [
            os.path.join(here, "bin", "worldpoint"),
            "move-to-trash",
            *where,
            argv[3],
        ]
    return list(argv)


def category_plan(plan_id, report, cid):
    """A plan from one cleanup category of the Space report that is one
    command (the Trash): its own commands and its size."""
    c = category(report, cid)
    if c is None or c.get("state") != "ok":
        return plan(plan_id, "not-measured",
                    notes=["The last scan did not measure this: nothing to plan."])  # fmt: skip
    # a row found with something in it whose exact size is not measured (the
    # report gives it no figure, D78) is still planned, with no size
    size = c.get("reclaimable")
    if size == 0 or (size is None and not c.get("items")):
        return plan(plan_id, "nothing", notes=["There is nothing here to clean.", c.get("note", "")])  # fmt: skip
    commands = c.get("commands") or {}
    steps = [step(c["label"], argv, size, c.get("undo", ""),
                  commands.get("dry_run") or (),
                  [i["path"] for i in c.get("items") or () if i.get("path")])
             for argv in commands.get("real") or ()]  # fmt: skip
    if not steps:
        return plan(plan_id, "nothing", notes=["The report offers no command for this.", c.get("note", "")])  # fmt: skip
    notes = [c.get("note", ""), UNMEASURED if size is None else ""]
    return plan(plan_id, "ok", steps, notes, size, trash_question(size))


# ---- Clean up my Downloads (run 7f, item 32): one tick-list, as Free up space


# one page of a tick box: Claude Code's holds four choices
SHOWN = 4
# what the Trash means is said once, here, never on every line (M133)
DOWNLOADS_QUESTION = (
    "Which of these should I move to the Trash? You can bring them back until the "
    "Trash is emptied. Leave all unticked to move nothing."
)
DOWNLOAD_SAID = "Last changed {when}."
UNDATED = "Not changed for 90 days or more."
# the next ones are in the plan too, to be asked for. Every one of them is
# measured for its own size on disk (M132); one whose size could not be
# measured has a line with no size, never a guess
DOWNLOADS_MOST = categories.OWN_MOST["downloads"]
MORE_DOWNLOADS = (
    "{count} more old {files} left out to keep the list short: ask for them."
)
# how to see more, true with nothing moved too: a new start lists the same
# files until some of them are in the Trash (M133)
MORE_FILES = (
    "{count} more old {files} in Downloads {are} not in this plan, each smaller than "
    "the ones in it. Clean up my Downloads lists the next ones once some of these "
    "are in the Trash. To see them all now, open Downloads in your file manager and "
    "sort by date."
)
NO_OLD_FILES = "No file in Downloads has gone untouched for 90 days: nothing to clean."
NAME_MOST = 60


def year_day(t):
    """ "Mar 4, 2025": a day that may be years back."""
    return f"{units.date_text(t)}, {units.local(t).year}"


def file_name(path, folder):
    """A file as its tick-list line names it: its path below the Downloads
    folder, the middle left out of a very long one. Still only a name: the
    step's command holds the path itself."""
    top = folder.rstrip("/") + "/"
    name = (
        path[len(top) :] if folder and path.startswith(top) else os.path.basename(path)
    )
    if len(name) > NAME_MOST:
        half = (NAME_MOST - 1) // 2
        name = name[:half] + "…" + name[-half:]
    return name


def downloads_plan(report, here=""):
    """The files in Downloads untouched for 90 days, whatever their size, as
    one tick-list (run 7f, item 32): the four biggest, each with its own
    size on disk as Worldpoint measured it for that file alone (M132) and
    when it was last changed, each a step by the guarded move (M102). The
    next eight are `more_choices`, for the user who asks, in the same form.
    A size is what the file takes, never a promise of what is freed: a
    step carries no figure to expect. The rest are counted, never listed:
    this task measures again each time it starts, and then they move up."""
    pid = "clean-up-my-downloads"
    c = category(report, "downloads")
    if c is None or c.get("state") != "ok":
        doc = plan(pid, "not-measured",
                   notes=["The last scan did not measure this: nothing to plan."])  # fmt: skip
        return dict(doc, choices=[], more_choices=[])
    # the report gives the row's commands in one list, one per file: a
    # file's command is the one whose last word is exactly its path, and a
    # file with none (an unusual name, D114) is not planned
    own = {
        argv[-1]: argv for argv in (c.get("commands") or {}).get("real") or () if argv
    }
    offered = [i for i in c.get("items") or () if i.get("path") in own]
    if not offered:
        return dict(plan(pid, "nothing", notes=[NO_OLD_FILES]), choices=[],
                    more_choices=[])  # fmt: skip
    steps, choices = [], []
    for n, item in enumerate(offered[:DOWNLOADS_MOST], 1):
        path, size = item["path"], item.get("own_bytes")
        size = size if units.whole(size, 0) else None
        one = dict(step(path, moved(here, own[path], "downloads"), None, TO_TRASH,
                        paths=[path]), row="downloads")  # fmt: skip
        steps.append(one)
        name = file_name(path, c.get("folder") or "")
        when = item.get("modified")
        choices.append({
            "label": f"{name} ({units.task_size(size)})" if size is not None else name,
            "size_bytes": size,
            "size_text": units.task_size(size) if size is not None else "",
            "description": DOWNLOAD_SAID.format(when=year_day(when))
            if units.whole(when, 0) else UNDATED,
            "commands": [one["command"]], "parts": [str(n)], "by_user": False})  # fmt: skip
    held = len(choices) - SHOWN
    more = len(offered) - len(steps) + (c.get("more_files") or 0)
    notes = [
        MORE_DOWNLOADS.format(count=held, files="file is" if held == 1 else "files are")
        if held > 0 else "",
        MORE_FILES.format(count=more, files="file" if more == 1 else "files",
                          are="is" if more == 1 else "are") if more else "",
    ]  # fmt: skip
    doc = plan(pid, "ok", steps, notes, question=DOWNLOADS_QUESTION)
    return dict(doc, choices=choices[:SHOWN], more_choices=choices[SHOWN:])


# ---- Free up space (run 7e, item 30): one tick-list, planned before the AI opens


FREE_QUESTION = "Which of these should I clean? Leave all unticked to clean nothing."
# the plan holds twelve; four are shown, so the tick box is one page (run
# 7f, item 34), and the next ones only when the user asks for them
FREE_MOST = 12
TRASH_LATER = "Goes to the Trash: the space comes back when you empty the Trash."
AFTER_UPDATES = "Frees its space only after the next updates."
BY_YOU = "You run this one yourself: it asks for your password."
# never offered, only said: Omarchy's undo for updates (the addendum to item 30)
SNAPSHOTS_SAID = (
    "Rollback snapshots take {size}. They are Omarchy's undo for updates, and it "
    "removes old ones itself: Worldpoint never offers to delete them."
)
DOWNLOADS_SAID = (
    "Old files in Downloads come to {size}: Clean up my Downloads goes through them "
    "one by one."
)
UNSIZED_SAID = (
    "{count} more cache folders have no measured size, so they are not listed: Clear "
    "an app's cache takes them one app at a time."
)
MORE_SAID = "{count} smaller {ones} left out to keep the list short: ask for them."
STILL_MORE = (
    "{count} smaller still {are} not in this plan: Free up space lists them once "
    "some of these are cleaned."
)
# the Trash's own line (run 7f, item 34): ticking it with other choices
# makes their moves final too
TRASH_SAID = (
    "Empties everything already in the Trash, and whatever you tick here that goes "
    "to the Trash. It can't be undone."
)
NOTHING_TO_FREE = "The last scan found nothing Worldpoint can offer to clean."
NOT_SCANNED = "The disk has not been scanned yet, so there is nothing to plan."


def cache_name(path):
    """A scanned cache folder as a person names it: "restic's cache" for
    ~/.cache/restic, whosever home it is in; else as plain_name says."""
    parent, name = os.path.split(path.rstrip("/"))
    if os.path.basename(parent) == ".cache" and name:
        return f"{name}'s cache"
    return plain_name(path)


def free_step(here, c, argv, size, paths, text):
    """One command of a choice: a move to the Trash by Worldpoint's guarded
    move for a scanned cache folder (it checks the path against the last
    scan's list, M102), any other cleaner as the scan gave it."""
    words = list(argv)
    by_user = words[:1] == ["sudo"]
    if len(words) == 4 and words[:3] == ["gio", "trash", "--"]:
        words = [os.path.join(here, "bin", "worldpoint"), "move-to-trash", "scanned", words[3]]  # fmt: skip
    doc = step(text, words, size, c.get("undo", ""), paths=paths, by_user=by_user)
    return dict(doc, row=c["id"])


def free_choice(label, size, said, commands):
    """One line of the tick-list, in plain words: what it is and its one
    size; what happens; and the commands, for when the user asks."""
    shown = f"{label} ({units.fine_size(size)})" if size is not None else label
    return {"label": shown, "size_bytes": size,
            "size_text": units.fine_size(size) if size is not None else "", "description": said,
            "commands": [s["command"] for s in commands], "steps": commands}  # fmt: skip


def said_of(c, undo, trashed, by_user):
    """What happens, in the scan's own words: who runs it, when the space
    comes back, and what undoing it means."""
    undo = undo or ""
    parts = []
    if by_user:
        parts.append(BY_YOU)
    if trashed:
        parts.append(TRASH_LATER)
    elif c.get("frees") == "after updates":
        parts.append(AFTER_UPDATES)
    if undo.startswith("none"):
        parts.append("It can't be undone.")
    elif undo:
        parts.append(f"Afterwards: {undo}.")
    return " ".join(parts)


def cache_choices(here, c):
    """~/.cache: one choice per folder the scan measured alone and gives a
    command; ~/.config's app caches: one per app, all of its folders. A
    folder with no measured size is left out and counted."""
    by_app, choices, unsized = {}, [], 0
    for item in c.get("items") or []:
        argv, size = item.get("real"), item.get("frees_bytes")
        if not argv or item.get("unusual") or not units.whole(size, 0):
            unsized += 1 if argv and not item.get("unusual") else 0
            continue
        path = item["path"]
        if c["id"] == "electron-caches":
            by_app.setdefault(item.get("app") or os.path.basename(os.path.dirname(path)), []).append(item)  # fmt: skip
            continue
        one = free_step(here, c, argv, size, [path], cache_name(path))
        trashed = one["argv"][1:2] == ["move-to-trash"]
        choices.append(free_choice(cache_name(path), size,
                                   said_of(c, item.get("undo") or c.get("undo"), trashed, False),
                                   [one]))  # fmt: skip
    for app, items in by_app.items():
        steps = [free_step(here, c, i["real"], i["frees_bytes"], [i["path"]], plain_name(i["path"]))
                 for i in items]  # fmt: skip
        size = sum(i["frees_bytes"] for i in items)
        said = close_first(app) + " " + said_of(c, c.get("undo"), True, False)
        choices.append(free_choice(f"{possessive(app)} app caches", size, said, steps))
    return choices, unsized


def row_choice(here, c):
    """A row cleaned whole: its own commands, as the scan gave them."""
    size = c.get("reclaimable") if c.get("exact") is not False else None
    paths = [i["path"] for i in c.get("items") or () if i.get("path")]
    steps = [free_step(here, c, argv, size if n == 0 else None, paths if n == 0 else [], c["label"])
             for n, argv in enumerate((c.get("commands") or {}).get("real") or [])]  # fmt: skip
    if not steps:
        return None
    by_user = any(s["by_user"] for s in steps)
    if c["id"] == "trash":
        return free_choice("Empty the Trash", size, TRASH_SAID, steps)
    return free_choice(
        c["label"], size, said_of(c, c.get("undo"), False, by_user), steps
    )


def close_first(app):
    """ "Close the Claude app first.": the app as the user knows it, never a
    bare name that could be the AI asking (run 7f, item 34)."""
    return f"Close the {app} app first."


def free_now_text(report):
    """How much is free, read now (M124): the report's own figure is the
    last 15-minute sample, which a cleanup a minute ago is not in. Under the
    test suite only the stand-in disk is read, never the machine's (M123):
    with none named, the report's figure."""
    fake = space.fake_avail()
    testing = os.environ.get("WORLDPOINT_TESTING") == "1"
    if fake is None and testing and not os.environ.get("WORLDPOINT_TEST_STATVFS"):
        return (report.get("disk") or {}).get("avail_text") or ""
    if fake is None:
        fs = space.read_statvfs()
        fake = fs["bavail"] * fs["frsize"]
    return units.reading(fake, floor=True)


def free_up_space(report, here=""):
    """Every cleanup the last scan offers, as one tick-list in plain words
    (run 7e, item 30): each choice with its one size, what happens, and the
    commands behind it, numbered as steps for the receipt. Largest first:
    the four biggest are `choices`, one page of a tick box, and the next
    eight `more_choices`, shown only when the user asks (run 7f, item 34).
    Never the rollback snapshots, which are only said; the files in
    Downloads have their own task. `situation` is free space read now."""
    pid = "free-up-space"
    cands = (report.get("scan") or {}).get("candidates") or {}
    if not cands:
        return dict(plan(pid, "not-measured", notes=[NOT_SCANNED]), choices=[],
                    more_choices=[], situation="")  # fmt: skip
    choices, notes, unsized = [], [], 0
    for c in (c for group in cands.values() for c in group):
        if c.get("state") != "ok" or not c.get("reclaimable"):
            continue
        if c["id"] == "snapshots":
            notes.append(SNAPSHOTS_SAID.format(size=units.reading(c["reclaimable"])))
        elif c["id"] == "downloads":
            notes.append(DOWNLOADS_SAID.format(size=units.reading(c["reclaimable"])))
        elif c["id"] in ("app-caches", "electron-caches"):
            more, unsized_here = cache_choices(here, c)
            choices += more
            unsized += unsized_here
        else:
            one = row_choice(here, c)
            choices += [one] if one else []
    if not choices:
        return dict(plan(pid, "nothing", notes=[NOTHING_TO_FREE, *notes]), choices=[],
                    more_choices=[], situation="")  # fmt: skip
    choices.sort(key=lambda ch: (-(ch["size_bytes"] or 0), ch["label"]))
    beyond = len(choices) - FREE_MOST
    choices = choices[:FREE_MOST]
    asked = len(choices) - SHOWN
    if asked > 0:
        notes.append(MORE_SAID.format(count=asked, ones="one is" if asked == 1 else "ones are"))  # fmt: skip
    if beyond > 0:
        notes.append(
            STILL_MORE.format(count=beyond, are="is" if beyond == 1 else "are")
        )
    if unsized:
        notes.append(UNSIZED_SAID.format(count=unsized))
    # the steps are run in their numbers' order, and the Trash is emptied
    # last: whatever this plan moved there frees its space too
    steps = []
    for ch in sorted(choices, key=lambda ch: ch["steps"][0]["row"] == "trash"):
        first = len(steps) + 1
        steps += ch.pop("steps")
        ch["parts"] = [str(n) for n in range(first, len(steps) + 1)]
        ch["by_user"] = all(s["by_user"] for s in steps[first - 1 :])
    free = free_now_text(report)
    situation = f"{free} is free." if free else ""
    doc = plan(pid, "ok", steps, notes, question=FREE_QUESTION)
    return dict(doc, choices=choices[:SHOWN], more_choices=choices[SHOWN:],
                situation=situation)  # fmt: skip


def cleared_keys():
    """The keys of the apps Unused apps' own checks cleared: never seen
    open, nothing else needs them, not Omarchy's (unused.json's candidates,
    and the kept ones, which passed the same checks)."""
    try:
        with open(unused_store.store_path(), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return set()
    rows = (doc.get("candidates") or []) + (doc.get("kept") or [])
    return {r.get("key"): r.get("size_bytes") for r in rows if isinstance(r, dict)}


def remove_question(app, first):
    """ "Remove Chromium? You last opened it Oct 22. It frees 0.4 GiB. Yes or
    no?": when it was last used in the apps join's own words, and the size
    where Worldpoint has one."""
    last = app.get("last_text") or "unknown"
    used = {"never": "You have never opened it.",
            "unknown": "Worldpoint cannot tell when you last opened it."}.get(
                last, f"You last opened it {last}.")  # fmt: skip
    frees = f" It frees {first['size_text']}." if first.get("size_text") else ""
    return f"Remove {app.get('name') or app.get('id')}? {used}{frees}{YES_OR_NO}"


NOT_REMOVED = "So nothing is planned, and it should not be removed another way."


def installed_size(doc, app_id):
    """The app's installed size in the words its page has ("0.4 GiB"), or ""
    where the page does not know it."""
    page = ((doc.get("pages") or {}).get(f"app:{app_id}") or {}).get("space") or {}
    for row in page.get("rows") or []:
        if (
            row.get("label") == apps_store.SIZE
            and row.get("value") != apps_store.UNKNOWN
        ):
            return row.get("value", "")
    return ""


def remove_app(app_id, here=""):
    """One app, whole: its removal command, then the cache folders that are
    certainly its own. Any app the user picks, used or not (M93), as long as
    the apps join says its one command could remove it: nothing Omarchy or
    another package needs, one package or one web app, and no other app
    taken with it. Where the join is from before it said so, only an app
    Unused apps' checks cleared. Settings folders are not known to
    Worldpoint."""
    pid = "remove-an-app-completely"
    doc = apps_store.stored()
    apps = (doc or {}).get("apps") or []
    app = next((a for a in apps if a.get("id") == app_id), None)
    if app is None:
        return plan(pid, "unknown-app", notes=[
            "No installed app has this id. The ids are in `worldpoint json apps names`, under apps."])  # fmt: skip
    key = app.get("unused_key", "")
    cleared = cleared_keys()
    if "removable" in app:
        if not app["removable"] or not key:
            return plan(
                pid, "not-offered", notes=[apps_store.why_not(app), NOT_REMOVED]
            )
    elif not (key.startswith("webapp:") or key in cleared):
        return plan(pid, "not-offered", notes=[NOT_CLEARED])
    steps = []
    if key.startswith("webapp:"):
        steps.append(step(f"Remove the web app {key[7:]}", ["omarchy-webapp-remove", key[7:]],
                          undo="add the web app again"))  # fmt: skip
    else:
        # its size in bytes is the Unused apps store's own figure where it
        # has one; else the words its page has, and no bytes to expect
        first = step(f"Remove the package {key[8:]}", ["omarchy", "pkg", "drop", key[8:]],
                     cleared.get(key), "install it again", [["pacman", "-Qi", "--", key[8:]]],
                     by_user=True)  # fmt: skip
        first["size_text"] = first["size_text"] or installed_size(doc, app_id)
        steps.append(first)
    # the app's folders are the store's own list for it: exact matches only
    sizes = {f["path"]: f for f in (doc.get("folders") or [])}
    for path in app.get("folders") or []:
        f = sizes.get(path)
        if f and f.get("command"):
            steps.append(step(f"Its cache folder {path}", moved(here, f["command"], "cache", app_id),
                              f.get("frees_bytes"), TO_TRASH, paths=[path]))  # fmt: skip
    others = ", ".join(app.get("shares_package") or [])
    notes = [SUDO if key.startswith("package:") else "", FOLDERS_NOTE,
             f"The same package also holds {others}: it goes with this one." if others else ""]  # fmt: skip
    return plan(pid, "ok", steps, notes, question=remove_question(app, steps[0]))


def possessive(name):
    """ "Chromium's", and "the Files app's" for a name that already ends in
    an s (item 29: never "Files's")."""
    return f"the {name} app's" if name.lower().endswith("s") else f"{name}'s"


NO_CACHE = "Worldpoint knows no cache folder that is certainly this app's own."
CACHE_NOTE = (
    "Close the app first: it writes its cache while it runs. The folder goes to the "
    "Trash, and its space comes back when the Trash is emptied, and the app builds "
    "it again as it is used."
)


def clear_cache(app_id, here=""):
    """One app's cache folders, each to the Trash by the command the scan
    gave for that folder. Only folders the store matched to this app
    exactly (M56); an app with none plans nothing."""
    pid = "clear-an-apps-cache"
    doc = apps_store.stored()
    app = next(
        (a for a in (doc or {}).get("apps") or [] if a.get("id") == app_id), None
    )
    if app is None:
        return plan(pid, "unknown-app", notes=[
            "No installed app has this id. The ids are in `worldpoint json apps names`, under apps."])  # fmt: skip
    sizes = {f["path"]: f for f in (doc.get("folders") or [])}
    steps, total, takes = [], 0, 0
    for path in app.get("folders") or []:
        f = sizes.get(path)
        if f and f.get("command") and f.get("app") == app_id:
            argv = moved(here, f["command"], "cache", app_id)
            # a step's figure is what it frees, where that was measured; the
            # folder's size is said as a size, in the question (M132)
            steps.append(step(path, argv, f.get("frees_bytes"), TO_TRASH, paths=[path]))  # fmt: skip
            total = None if total is None or f.get("frees_bytes") is None else total + f["frees_bytes"]  # fmt: skip
            # a store written before M132 has no `frees_bytes`, and its
            # size was another figure: it is not said as a size
            own = f.get("size_bytes") if "frees_bytes" in f else None
            takes = None if takes is None or own is None else takes + own
    if not steps:
        return plan(pid, "nothing", notes=[NO_CACHE])
    name = app.get("name") or app_id
    if total is not None:
        frees = f"It frees {units.fine_size(total)}"
    elif takes is not None:
        frees = f"It takes {units.fine_size(takes)}. Its space comes back"
    else:
        frees = "Its space comes back"
    question = (f"Clear {possessive(name)} cache? {frees} once the Trash is emptied, and "
                f"the app builds it again as you use it.{YES_OR_NO}")  # fmt: skip
    # the one line said before the question (item 29): the question already
    # says when the space comes back and that the app builds it again
    doc = plan(pid, "ok", steps, [CACHE_NOTE], total, question)
    return dict(doc, before=close_first(name))


def remove_worldpoint(here):
    """The helper and its sudo rule first, while the script that removes them
    is still there; then the plugin. The recorded data stays unless asked."""
    steps = []
    if os.path.exists(measure.installed_path()):
        steps.append(step("Remove exact sizes: the measuring tool and its sudo rule",
                          [os.path.join(here, "bin", "worldpoint-space"), "remove"],
                          undo="set exact sizes up again", by_user=True))  # fmt: skip
    steps.append(step("Remove the plugin", ["omarchy", "plugin", "remove", PLUGIN_ID],
                      undo="add the plugin again"))  # fmt: skip
    stays = (
        f"The recorded data stays in {clock.DATA_DIR} and {space.state_dir()}. Remove it only "
        "if the user asks, with Delete my history first, while the plugin is still there."
    )
    order = (
        "Run the steps in this order: Worldpoint's own script is what removes the "
        "measuring tool."
    )
    older = (
        "The two older plugins Worldpoint replaced, and what they recorded, are not "
        "Worldpoint's: this plan does not touch them."
    )
    question = "Remove Worldpoint? What it recorded stays on this computer." + YES_OR_NO
    return plan("remove-worldpoint-completely", "ok", steps, [order, stays, older],
                question=question)  # fmt: skip


def names_plan(here, key, verb, label):
    """One names.json change, by the command that writes it."""
    pid = "rename-or-hide-an-app"
    if verb not in NAME_VERBS or (verb == "rename") != bool(label):
        return plan(pid, "bad-request", notes=[
            "Give a stored key, then: rename LABEL, hide, show or reset."])  # fmt: skip
    hist, _ = clock.load_history(clock.DEFAULT_HISTORY)
    known = {k for rec in (hist or {}).get("days", {}).values() for k in rec["apps"]}
    if key not in known:
        return plan(pid, "unknown-key", notes=[
            "No recorded app has this exact key. The keys are in `worldpoint json keys`."])  # fmt: skip
    # the plan keeps the change, and the command names none of it (M110)
    names_set.note_plan(verb, key, label, int(space.parse_now(None)))
    argv = [os.path.join(here, "bin", "worldpoint"), "names", "--planned"]
    undo = {"rename": "names reset", "hide": "names show", "show": "names hide",
            "reset": "names rename, with the label it had"}[verb]  # fmt: skip
    # the app by the stored key the user was shown beside its name: a key
    # is one word, and the question must not carry a name's own words
    shown = key
    question = {
        "rename": f'Show "{shown}" as "{label}"? Nothing recorded changes.',
        "hide": f'Fold "{shown}" into Other? The total stays the same.',
        "show": f'Show "{shown}" as its own row again?',
        "reset": f'Take your own name off "{shown}"?',
    }[verb] + YES_OR_NO
    return plan(
        pid,
        "ok",
        [step(f"{verb} {key}", argv, undo=f"worldpoint {undo} {key}")],
        [NAMES_NOTE],
        question=question,
    )


BACKUP_HOLDS = (
    "It holds your screen time, your names for apps, and the names and sizes of "
    "folders: keep it somewhere private."
)
BACKUP_NOTE = "The backup is one file. Nothing of Worldpoint's is changed by making it."
NOTHING_TO_BACK_UP = "Worldpoint has recorded nothing yet: there is nothing to back up."


def backup_plan(here, dest):
    """One command of Worldpoint's own: the archive (M96), in ~/Backups
    unless the user names a folder (M100). The default folder is made by
    the backup if it is missing; a folder the user names must be there.
    Nothing is planned for a folder that cannot be written to or is
    Worldpoint's own. The question comes first and carries the size; what
    the backup holds is one line beside it (`holds`). A named folder is
    asked about as it really is, links followed, and the plan keeps it: the
    command names no folder, so nothing typed after the yes can steer it
    (M110)."""
    pid = "back-up-my-history"
    named = bool(dest)
    if named and os.path.isabs(dest):
        dest = os.path.realpath(dest)
    dest = dest or backup.default_folder()
    why = backup.refuse_folder(dest)
    if why:
        return dict(plan(pid, "bad-folder", notes=[why]), holds="")
    size = backup.data_size()
    if size is None:
        return dict(plan(pid, "nothing", notes=[NOTHING_TO_BACK_UP]), holds="")
    backup.note_plan(dest, space.parse_now(None))
    argv = [os.path.join(here, "bin", "worldpoint"), "backup", "--planned", "--json"]
    history = f"your Worldpoint history ({units.task_size(size)})"
    question = (f"Back up {history} to {dest}?{YES_OR_NO}" if named else
                f"Back up {history} to the Backups folder in your home? Yes, or name "
                "another folder.")  # fmt: skip
    doc = plan(pid, "ok", [step(f"Save a backup in {dest}", argv,
                                undo="delete the backup file yourself")],
               [BACKUP_NOTE], question=question)  # fmt: skip
    return dict(doc, holds=BACKUP_HOLDS)


GONE = "gone for good"
EMPTIED_STARTS = "The Trash was emptied "
EMPTIED = EMPTIED_STARTS + "{when}: what was in it then is {gone}."
NOT_IN_TRASH = "{name} went to the Trash {when} and is no longer there: it is {gone}."
TRASH_NOT_READ = (
    "The Trash could not be looked into, so Worldpoint cannot tell whether {name} is "
    "still in it: look there yourself."
)
OTHER_TRASH = (
    "{name} is on another drive, whose Trash Worldpoint does not look into: look there "
    "yourself."
)
BACK_ALREADY = "{name} is there again already."
CANT_TELL = (
    "Worldpoint can't tell whether what `{command}` cleared {when} can be put back."
)
HERE_AGAIN = "{name} is installed again already."
PACKAGE_NAME = re.compile(r"[a-z0-9@_+][a-z0-9@._+-]*")
WEB_APP_GONE = (
    "The web app {name} was removed {when}: add it again from Omarchy menu › Install › "
    "Web App."
)
AUR_NOTE = (
    "If the app came from the AUR, `omarchy pkg add` will not find it: use `omarchy pkg "
    "aur add` with the same name."
)
NOTHING_REMOVED = (
    "No cleanup is recorded and the Trash is empty, so there is nothing to bring back."
)
NO_RECORD_UNREAD = "No cleanup is recorded, and the Trash could not be looked into: look there yourself."
# the most things from the Trash a plan lists (newest first), and the note
# for the rest: a Disktree clean-up can put hundreds there
TRASH_MOST = 10
MORE_IN_TRASH = "{count} more things are in the Trash: open the Trash in the Files app to see them all."
# The commands Worldpoint itself offers that clear without the Trash, by
# their first words: what each cleared, by its plain name, and what is true
# of that kind of thing afterwards. Only these are said not to come back
# from the Trash; any other command is one Worldpoint cannot vouch for.
NOT_VIA_TRASH = (
    (("uv", "cache", "clean"), "cache", "uv's cache"),
    (("mise", "cache", "clear"), "cache", "mise's cache"),
    (("pip", "cache", "purge"), "cache", "pip's cache"),
    (("go", "clean", "-cache"), "cache", "Go's build cache"),
    (("mise", "prune"), "tools", "Old mise versions"),
    (("paccache",), "packages", "Old package versions"),
    (("journalctl",), "logs", "Old system logs"),
    (("docker", "builder", "prune"), "downloads", "Docker's build cache"),
    (("docker", "image", "prune"), "downloads", "Unused Docker images"),
    (("ollama", "rm"), "downloads", "Unused Ollama models"),
)
# what is true of each kind afterwards: in a note about one thing, and in
# the one sentence about all of them
KIND_NOTE = {
    "cache": "{name}, cleared {when}, builds itself again as it is used.",
    "tools": "{name}, cleared {when}, are installed again if a project asks for them.",
    "packages": "{name}, cleared {when}, can be downloaded again if needed.",
    "logs": "{name}, cleared {when}, are gone; new ones keep being written.",
    "downloads": "{name}, cleared {when}, can be downloaded again.",
}
NOTHING_BACK = "There's nothing to bring back."
NOTHING_CERTAIN = "There's nothing Worldpoint can bring back."
LOOK_YOURSELF = "Some of it may still be in a Trash Worldpoint could not look into."
CANT_TELL_REST = "Worldpoint can't tell whether the rest can be put back."
# the things gone for good the one sentence names, newest first; the rest
# are counted (run 7f, item 34: only what is really gone, each with when)
GONE_MOST = 3
MORE_GONE = "{count} more {things} that went to the Trash {are} gone for good too."


def trash_listing():
    """{original path: its place in the Trash} for the Trash in the home
    folder, read from the Trash's own notes (info/<name>.trashinfo, each
    with the path the thing came from); None where they cannot be read.
    It only reads: nothing is run and nothing in the Trash is touched."""
    entries = trash_entries()
    return None if entries is None else {e["path"]: e["uri"] for e in entries}


def trash_entries():
    """What the home Trash holds, by its own notes: each thing's original
    `path`, its `uri` for `gio trash --restore`, and `deleted`, when it went
    there (seconds, or None for a note with no date). Whoever put it there:
    Worldpoint, Disktree or the Files app all write the same notes. None
    where the notes cannot be read."""
    data = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")  # fmt: skip
    info = os.path.join(data, "Trash", "info")
    if not os.path.isdir(info):
        # no Trash folder yet: nothing was ever put in it here
        return {} if not os.path.lexists(os.path.dirname(info)) else None
    try:
        names = sorted(os.listdir(info))
    except OSError:
        return None
    held = []
    for name in names:
        if not name.endswith(".trashinfo"):
            continue
        try:
            with open(
                os.path.join(info, name), encoding="utf-8", errors="replace"
            ) as f:
                lines = f.read(8192).splitlines()
        except OSError:
            continue
        came_from = next((x[5:] for x in lines if x.startswith("Path=")), "")
        path = urllib.parse.unquote(came_from)
        if path.startswith("/"):
            uri = "trash:///" + urllib.parse.quote(name[: -len(".trashinfo")])
            when = next((x[13:] for x in lines if x.startswith("DeletionDate=")), "")
            held.append({"path": path, "uri": uri, "deleted": deletion_time(when)})
    return held


def deletion_time(text):
    """A .trashinfo DeletionDate (local time, no zone) as seconds; None for
    one that is no date."""
    try:
        return datetime.datetime.fromisoformat(text.strip()).timestamp()
    except ValueError:
        return None


def under_home(path):
    home = os.path.realpath(os.path.expanduser("~")).rstrip("/") + "/"
    return os.path.normpath(path).startswith(home)


def installed(package):
    """Whether pacman has the package now. It only asks."""
    try:
        p = subprocess.run(["pacman", "-Qq", "--", package], capture_output=True,
                           timeout=30, check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return False
    return p.returncode == 0


def plain_name(path):
    """A path as a person names it: "uv's cache" for a folder directly in
    ~/.cache, else the path with ~ for the home folder."""
    home = os.path.expanduser("~").rstrip("/")
    parent, name = os.path.split(path.rstrip("/"))
    if parent == os.path.join(home, ".cache") and name:
        return f"{name}'s cache"
    if path == home or path.startswith(home + "/"):
        return "~" + path[len(home) :]
    return path


def when_said(t, now):
    """When, for a sentence: "today 14:01" for a time from today."""
    said = units.when_text(t, now)
    return f"today {said}" if units.day_text(t, now) == "today" else said


def trashed_paths(words):
    """The paths a `gio trash` command moved to the Trash, with or without
    the `--` that ends its options (the older plugins' receipts have none),
    one or more; None for any other form, which is never guessed at."""
    if words[:2] != ["gio", "trash"]:
        return None
    rest = words[2:]
    if rest[:1] == ["--"]:
        rest = rest[1:]
    elif any(w.startswith("-") for w in rest):
        return None
    if not rest or not all(w.startswith("/") for w in rest):
        return None
    return rest


def command_words(command):
    """A recorded command as its words, `sudo` left off; [] for one a shell
    could not read."""
    try:
        words = shlex.split(command)
    except ValueError:
        return []
    return words[1:] if words[:1] == ["sudo"] else words


def emptying(words):
    return words[:2] == ["gio", "trash"] and "--empty" in words


def not_via_trash(words):
    """(kind, plain name) of a command Worldpoint knows clears without the
    Trash, else None."""
    for first, kind, name in NOT_VIA_TRASH:
        if tuple(words[: len(first)]) == first:
            if first == ("journalctl",) and not any(
                w.startswith("--vacuum") for w in words
            ):
                return None
            return kind, name
    return None


class Gone:
    """What cannot come back: a note for each thing, for when the user
    asks, and the one sentence, which names only what is really gone for
    good, each with when (run 7f, item 34). What builds itself again or can
    be downloaded again is in the notes alone: it is not gone, and a list
    of kinds above an offer to bring something back read as if it were."""

    def __init__(self):
        self.notes, self.kinds, self.lost = [], set(), []

    def add(self, kind, note):
        self.kinds.add(kind)
        self.notes.append(note)
        if kind == "trash" and note not in self.lost:
            self.lost.append(note)

    def sentence(self, nothing):
        parts = self.lost[:GONE_MOST]
        more = len(self.lost) - len(parts)
        if more:
            parts.append(MORE_GONE.format(count=more, things="thing" if more == 1 else "things",
                                          are="is" if more == 1 else "are"))  # fmt: skip
        if nothing and not self.lost:
            # with nothing to offer, when the Trash was emptied says why
            parts += [n for n in self.notes if n.startswith(EMPTIED_STARTS)][:1]
        for kind, words in (("look", LOOK_YOURSELF), ("other", CANT_TELL_REST)):
            if kind in self.kinds:
                parts.append(words)
        if nothing:
            certain = not self.kinds & {"look", "other"}
            parts.insert(0, NOTHING_BACK if certain else NOTHING_CERTAIN)
        return " ".join(parts)


def bring_back(now):
    """What can be brought back of what the recorded cleanups removed (M97):
    a thing still in the Trash, by the Trash's own restore; a removed
    package, by the command that installs it again (the user's to run).
    Everything else is named as what it is in `notes`: gone for good,
    something that comes back by itself, or, for a command Worldpoint does
    not know, something it cannot vouch for. `summary` names only what is
    really gone for good, each thing with when. Newest cleanup first; a
    thing is planned once."""
    pid = "bring-back-something-i-removed"
    entries, _ = space.read_cleanups()
    in_trash = trash_entries()
    held = None if in_trash is None else {e["path"]: e["uri"] for e in in_trash}
    steps, gone, seen = [], Gone(), set()
    for e in sorted(entries, key=lambda e: -e["t"]):
        when = when_said(e["t"], now)
        said = [command_words(c) for c in e["commands"]]
        for command, words in zip(e["commands"], said):
            trashed = trashed_paths(words)
            known = not_via_trash(words)
            if emptying(words):
                # the newest emptying says it for every one before it
                if "emptied" not in gone.kinds:
                    gone.add("emptied", EMPTIED.format(when=when, gone=GONE))
            elif trashed is not None:
                for path in trashed:
                    if path in seen:
                        continue
                    seen.add(path)
                    cache = a_cache(path, e.get("categories") or ())
                    trashed_one(path, when, held, steps, gone, cache)
            elif (
                words[:3] == ["omarchy", "pkg", "drop"]
                and words[3:]
                and all(PACKAGE_NAME.fullmatch(w) for w in words[3:])
            ):
                for name in words[3:]:
                    if ("package", name) in seen:
                        continue
                    seen.add(("package", name))
                    if installed(name):
                        gone.add("back", HERE_AGAIN.format(name=name))
                        continue
                    steps.append(step(f"Install {name} again", ["omarchy", "pkg", "add", name],
                                      undo="remove it again", by_user=True))  # fmt: skip
            elif words[:1] == ["omarchy-webapp-remove"] and len(words) == 2:
                gone.add("webapp", WEB_APP_GONE.format(name=words[1], when=when))
            elif known is not None:
                gone.add(known[0], KIND_NOTE[known[0]].format(name=known[1], when=when))
            else:
                gone.add("other", CANT_TELL.format(command=command, when=when))
    more = still_in_trash(in_trash, seen, steps, now)
    notes = list(dict.fromkeys(gone.notes))
    if more:
        notes.append(MORE_IN_TRASH.format(count=more))
    if not entries and not steps:
        said = NOTHING_REMOVED if in_trash is not None else NO_RECORD_UNREAD
        return dict(plan(pid, "nothing", notes=[said]), summary=said)
    summary = gone.sentence(nothing=not steps)
    if not steps:
        return dict(plan(pid, "nothing", notes=notes), summary=summary)
    back = sum(1 for s in steps if not s["by_user"])
    again = len(steps) - back
    parts = []
    if back:
        parts.append(f"put {back} thing{'s' if back != 1 else ''} back from the Trash")
    if again:
        parts.append(f"install {again} app{'s' if again != 1 else ''} again")
    asked = " and ".join(parts) + "?"
    question = asked[0].upper() + asked[1:] + YES_OR_NO
    doc = plan(pid, "ok", steps, [*notes, *([AUR_NOTE] if again else [])], question=question)  # fmt: skip
    return dict(doc, summary=summary)


def still_in_trash(in_trash, seen, steps, now):
    """Run 7e, item 24A: anything else the home Trash holds, whoever put it
    there (a Disktree clean-up, the Files app), newest first: a step that
    puts it back by the Trash's own restore. At most TRASH_MOST; returns
    how many more there are."""
    rest = [e for e in in_trash or [] if e["path"] not in seen]
    rest.sort(key=lambda e: (-(e["deleted"] or 0), e["path"]))
    for e in rest[:TRASH_MOST]:
        seen.add(e["path"])
        when = when_said(e["deleted"], now) if e["deleted"] is not None else ""
        text = f"Put {e['path']} back: it is in the Trash" + (f" since {when}" if when else "")  # fmt: skip
        steps.append(step(text, ["gio", "trash", "--restore", e["uri"]],
                          undo="move it to the Trash again", paths=[e["path"]]))  # fmt: skip
    return max(len(rest) - TRASH_MOST, 0)


# the scan's rows that hold nothing but caches
CACHE_ROWS = ("app-caches", "electron-caches", "aur-cache")


def a_cache(path, rows):
    """Whether what a cleanup moved was a cache: a folder in ~/.cache, or
    anything from a cleanup of cache rows alone. A cache gone from the Trash
    builds itself again: it has its note, and is not named as a loss."""
    home = os.path.expanduser("~").rstrip("/")
    inside = path.startswith(os.path.join(home, ".cache") + "/")
    return inside or (bool(rows) and all(r in CACHE_ROWS for r in rows))


def trashed_one(path, when, held, steps, gone, cache=False):
    """One path a cleanup moved to the Trash: a step that puts it back, or a
    note saying where it is or that it is gone."""
    name = plain_name(path)
    if held is None:
        gone.add("look", TRASH_NOT_READ.format(name=name))
    elif path in held:
        steps.append(step(f"Put {path} back: it went to the Trash {when}",
                          ["gio", "trash", "--restore", held[path]],
                          undo="move it to the Trash again", paths=[path]))  # fmt: skip
    elif os.path.lexists(path):
        gone.add("back", BACK_ALREADY.format(name=name))
    elif not under_home(path):
        gone.add("look", OTHER_TRASH.format(name=name))
    else:
        kind = "trash-cache" if cache else "trash"
        gone.add(kind, NOT_IN_TRASH.format(name=name, when=when, gone=GONE))


# What a hand-off may let Claude Code run with no prompt of its own (M183,
# the marketplace review's second finding on #18011): a command that only
# reads or waits, or Worldpoint's receipt, which writes only its own
# bookkeeping. Whatever moves, removes or changes the user's files, apps or
# settings is on no list, a plan's own steps too: each meets Claude Code's
# own prompt, every time, so the yes is never only the prompt's wording.
# A listing is allowed only in a form named here (None: one argument, any
# value); one not named is asked about, which is the safe way to fail.
LOOKS = (
    ("du", "-sh", "--", None),
    ("ls", "-l", "--", None),
    ("gio", "list", "trash://"),
    ("pacman", "-Qi", "--", None),
    ("paccache", "-dk1"),
    ("journalctl", "--disk-usage"),
)
# The two tasks that measure first (M102): the AI opens while the plan is
# worked out, so what it may run unasked is fixed before the plan exists.
MEASURED_FIRST = {"empty-the-trash": "trash", "clean-up-my-downloads": "downloads"}


def only_looks(argv):
    """Whether argv is, word for word, one of the listings named in LOOKS."""
    return any(
        len(argv) == len(form) and all(f is None or f == a for f, a in zip(form, argv))
        for form in LOOKS
    )


def bash_rules(commands):
    """Each command as a rule that holds it exactly. One a rule could not
    hold exactly is left out: it then meets the AI's own approval."""
    lines = [shlex.join(c) for c in commands]
    return [f"Bash({c})" for c in lines if not set(c) & set("(),*\n\r")]


def receipt_rules(tool, pid, app=()):
    """The receipt's two commands (the second also with the steps that
    ran, or `none`): Worldpoint's own, writing only its own record."""
    receipt = [tool, "receipt", pid]
    rules = bash_rules([[*receipt, "start", *app, "--json"], [*receipt, "--json"]])
    return [*rules, f"Bash({shlex.join([*receipt, '--json'])} *)"]


def fixed_rules(pid, here):
    """Claude Code allow rules fixed before a task's plan exists, for a
    task that measures first: the Trash's listing and the receipt's two.
    Never the command that empties or moves (M183)."""
    if pid not in MEASURED_FIRST:
        return []
    looks = [["gio", "list", "trash://"]] if pid == "empty-the-trash" else []
    tool = os.path.join(here, "bin", "worldpoint")
    return [*bash_rules(looks), *receipt_rules(tool, pid)]


def allow_rules(doc, here):
    """What of a plan Claude Code may run with no prompt of its own, as its
    allow rules (M92, M183): each step's look-first listing in a form LOOKS
    names, and the receipt's two where the plan's receipt is Worldpoint's
    own command for this task. Never a step: a step changes something."""
    looks = []
    for s in doc.get("steps") or []:
        looks += [a for a in s.get("look_first") or [] if only_looks(a)]
    rules = bash_rules(looks)
    tool, pid = os.path.join(here, "bin", "worldpoint"), doc.get("id")
    before = (doc.get("receipt") or {}).get("before") or []
    start = [tool, "receipt", pid, "start"]
    own = pid in RECEIPTS and before[:4] == start and before[-1:] == ["--json"]
    if own and len(before) <= 6:
        rules += receipt_rules(tool, pid, before[4:-1])
    return list(dict.fromkeys(rules))


def print_rules(rules):
    """One rule a line, and no line for none: an empty line would reach
    Claude Code as a rule of its own."""
    if rules:
        print("\n".join(rules))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if argv[:1] == ["fixed"] and len(argv) == 2:
        print_rules(fixed_rules(argv[1], here))
        return 0
    if argv == ["allow"]:
        # a plan on stdin: its allow rules, one a line
        try:
            doc = json.loads(sys.stdin.read())
        except ValueError:
            return 1
        if isinstance(doc, dict) and doc.get("state") == "ok":
            print_rules(allow_rules(doc, here))
        return 0
    if not argv or argv[0] not in PLANS:
        print("usage: worldpoint plan " + "|".join(PLANS) + " [...]", file=sys.stderr)
        return 2
    pid, rest = argv[0], argv[1:]
    if pid in FROM_REPORT:
        try:
            report = json.loads(sys.stdin.read())
        except ValueError:
            print("plans: no Space report on stdin", file=sys.stderr)
            return 1
        report = report if isinstance(report, dict) else {}
        if pid == "free-up-space":
            doc = free_up_space(report, here)
        elif pid == "clean-up-my-downloads":
            doc = downloads_plan(report, here)
        else:
            doc = category_plan(pid, report, "trash")
    elif pid == "remove-an-app-completely":
        doc = remove_app(rest[0] if rest else "", here)
    elif pid == "clear-an-apps-cache":
        doc = clear_cache(rest[0] if rest else "", here)
    elif pid == "remove-worldpoint-completely":
        doc = remove_worldpoint(here)
    elif pid == "back-up-my-history":
        doc = backup_plan(here, rest[0] if rest else "")
    elif pid == "bring-back-something-i-removed":
        doc = bring_back(space.parse_now(None))
    else:
        key, verb, label = (rest + ["", "", ""])[:3]
        doc = names_plan(here, key, verb, label)
    if pid in RECEIPTS and doc["state"] == "ok":
        tool = [os.path.join(here, "bin", "worldpoint"), "receipt", pid]
        before, after = [*tool, "start", *rest[:1], "--json"], [*tool, "--json"]
        # `none`: what ends a receipt when nothing ran (a step the user
        # declined at their AI's own prompt did not run, M183)
        doc["receipt"] = {"before": before, "after": after,
                          "before_command": shlex.join(before),
                          "after_command": shlex.join(after),
                          "none_command": shlex.join([*after, "none"])}  # fmt: skip
    print(json.dumps(doc, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
