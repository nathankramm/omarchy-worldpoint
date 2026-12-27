#!/usr/bin/env python3
"""figures.py: figures a task reads that neither engine's report holds (M79).

    figures.py hours [day|week|month|year [KEY]]
                         time by hour of the day over a period, and its
                         busiest days: the tracker's own hour totals, added
    figures.py warnings  the disk's level and warnings as the card has them
                         (the Space engine's card on stdin), and what was sent
    figures.py averages  each Time page's total beside its average and the
                         line that compares them (the Time engine's card on
                         stdin): today, this week, this month, this year
    figures.py counting  what counts as screen time and what pauses it,
                         whether Stay Awake is on and since when, and the
                         days that ran nearly round the clock or have no record
    figures.py usage     what holds the disk, as the card's Usage page has it
                         (the Space engine's card on stdin), row for row
    figures.py trend     how fast free space falls and when it reaches a
                         line, as the card's Trend page has it (the same)
    figures.py cleanups  every recorded cleanup with what it freed against
                         what was expected (the Space report on stdin)
    figures.py held      what a delete does not free at once, and how much
                         of it there is now (the same)
    figures.py room      how large a thing would still fit, keeping Omarchy's
                         update room and each warning line (the Space report
                         on stdin)
    figures.py periods [--history F --names F --as-of T]
                         every week and month recorded, each with its total
                         and every app's time: the Time engine's own report
                         of each, one after the other
    figures.py feedback  where to report a problem and what to send
    figures.py about [AI]  what Worldpoint records, where, how much space
                         that takes, what leaves; and which AI answers
    figures.py health    whether each part is recording and how fresh it is

Each prints one JSON document for `worldpoint json <topic>`. Read only: it
writes no file and runs no command. Every time and size has its text beside
it, so a task quotes and never computes.
"""

import argparse
import datetime
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import catalog
import disk_space as space
import measure
import minutes
import names as filenames
import screen_time as clock
import units

SCHEMA = 1
KINDS = ("day", "week", "month", "year")
BUSIEST = 5
NO_HOURS = "No hours are recorded for this period."
SOME_HOURS = (
    "Hours are recorded from the first whole day Worldpoint counted; "
    "{without} of this period's {days} days have a total and no hours."
)


def plain_day(iso, today):
    """ "Oct 4" for an ISO day, with its year when it is not this year's, as
    the Time card writes a day; "" for what is no day. Beside every ISO date
    a figure gives, so an answer quotes the plain one (M94)."""
    try:
        return clock.short_date(datetime.date.fromisoformat(iso), today)
    except (TypeError, ValueError):
        return ""


def hour_label(hour):
    """12 AM, 1 AM … 11 PM: the Day page's own labels."""
    return f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


def period_days(kind, key, today):
    """The days of the period holding `key` (today's when ""), or None for a
    key that is not one of its kind."""
    try:
        if kind == "year":
            year = int(key) if key else today.year
            first, last = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
        elif kind == "month":
            year, month = map(int, key.split("-")) if key else (today.year, today.month)
            first = datetime.date(year, month, 1)
            last = (first + datetime.timedelta(days=32)).replace(day=1)
            last -= datetime.timedelta(days=1)
        else:
            day = datetime.date.fromisoformat(key) if key else today
            first = last = day
            if kind == "week":
                first = day - datetime.timedelta(days=day.weekday())
                last = first + datetime.timedelta(days=6)
    except ValueError:
        return None
    return [first + datetime.timedelta(days=i) for i in range((last - first).days + 1)]


def hours(kind, key, today, history=None):
    """Time by hour of the day over the period, from each day's own 24 hour
    totals, and the period's busiest days."""
    days = period_days(kind, key, today)
    if days is None:
        return None
    hist, _ = clock.load_history(history or clock.DEFAULT_HISTORY, today)
    recorded = (hist or {}).get("days", {})
    totals, with_hours, without, by_day = [0] * 24, 0, 0, []
    for day in days:
        rec = recorded.get(clock.day_key(day))
        if not rec or rec["total"] <= 0:
            continue
        by_day.append((rec["total"], day))
        if "hours" in rec:
            with_hours += 1
            totals = [a + b for a, b in zip(totals, rec["hours"])]
        else:
            without += 1
    note = ""
    if not with_hours:
        note = NO_HOURS
    elif without:
        note = SOME_HOURS.format(without=without, days=with_hours + without)
    ranked = sorted(range(24), key=lambda h: (-totals[h], h))
    return {
        "schema": SCHEMA,
        "kind": kind,
        "first_day": clock.day_key(days[0]),
        "first_day_text": clock.short_date(days[0], today),
        "last_day": clock.day_key(days[-1]),
        "last_day_text": clock.short_date(days[-1], today),
        "days_with_hours": with_hours,
        "days_without_hours": without,
        "note": note,
        "hours": [
            {"hour": h, "label": hour_label(h), "ms": totals[h], "text": clock.fmt(totals[h])}
            for h in range(24)
        ],
        "busiest_hours": [hour_label(h) for h in ranked[:3] if totals[h] > 0],
        "busiest_days": [
            {"day": clock.day_key(day), "label": day.strftime("%a %b ") + str(day.day),
             "ms": ms, "text": clock.fmt(ms)}
            for ms, day in sorted(by_day, key=lambda p: (-p[0], p[1]))[:BUSIEST]
        ],
    }  # fmt: skip


def warnings(card):
    """The level and the warnings showing, in the card's own words, each with
    its What now steps, and when each kind of warning was last sent."""
    panels = card.get("panels") or {}
    showing = []
    for w in card.get("warnings") or []:
        panel = next(
            (
                panels[x["panel"]]
                for x in w.get("links") or []
                if x.get("panel") in panels
            ),
            None,
        )
        showing.append({
            "id": w.get("id", ""),
            "fact": w.get("fact", ""),
            "meaning": w.get("meaning", ""),
            "what_now": [s.get("text", "") for s in (panel or {}).get("steps") or []],
        })  # fmt: skip
    sent = []
    try:
        with open(space.state_file("alerts.json"), encoding="utf-8") as f:
            doc = json.load(f)
        for name, at in sorted((doc.get("sent") or {}).items()):
            if isinstance(at, int | float) and at > 0:
                sent.append({"kind": name, "at": int(at),
                             "text": units.when_text(int(at), time.time())})  # fmt: skip
    except (OSError, ValueError, AttributeError):
        sent = []
    level = card.get("level") or {}
    return {
        "schema": SCHEMA,
        "level": level.get("id", ""),
        "level_word": level.get("word", ""),
        "showing": showing,
        "sent": sent,
        "note": "" if showing else "No warning is showing.",
    }


DISKTREE = (
    "Disktree may show more than this: it counts files at full size, before "
    "compression and before copies that share space are counted once."
)
NOT_MEASURED = "Not measured yet"


def free_text(card):
    glance = card.get("glance") or {}
    if not glance.get("hero_text"):
        # no sample yet: no number, so no words around one
        return ""
    words = (glance.get(k, "") for k in ("hero_text", "hero_unit", "hero_caption"))
    return " ".join(w for w in words if w)


# every Usage row in plain words (M95): the ones people stop at
MEANS = {
    "home": "Your own files, and what your apps keep for you: settings, caches, downloads.",
    "system": "Omarchy itself and the programs installed with it.",
    "var": "Packages kept for reinstalling, logs and other data the system writes.",
    "swap": "Disk space the computer uses as extra memory and to sleep. Not your files, "
            "and not something to clear.",
    "snapshots": "Omarchy's rollback points: the system as it was before each update, so an "
                 "update can be undone. Omarchy rotates them by itself.",
    "factory": "The system as it was first installed, kept so the computer can be reset.",
    "metadata": "The file system's own record of where every file is.",
    "reserved": "Space the file system keeps back so it can always go on working.",
    "free": "What is left for you.",
}  # fmt: skip


def usage(card):
    """What holds the disk: the card's Usage page, row for row and word for
    word (M86). Nothing is worked out here: a row's size is the engine's
    text, and the folders inside it are the engine's own line."""
    used = card.get("used") or {}
    measured = used.get("state") == "ok"
    words = (used.get(k, "") for k in ("hero_text", "hero_unit", "hero_caption"))
    rows = [
        {"label": r.get("label", ""), "text": r.get("text", ""),
         "inside_gib": r.get("sub", ""), "means": MEANS.get(r.get("id"), "")}
        for r in used.get("rows") or []
    ]  # fmt: skip
    note = (card.get("exactness") or {}).get("line") or used.get("never_text", "")
    return {
        "schema": SCHEMA,
        "state": "ok" if measured else "not-measured",
        "used_text": " ".join(w for w in words if w) if measured else "",
        "free_text": free_text(card),
        "measured_text": used.get("when_text", "") if measured else "",
        "rows": rows if measured else [],
        "note": "" if measured else note or NOT_MEASURED,
        # the card's own link says whether Disktree is installed
        "disktree": {
            "installed": (used.get("footer") or {}).get("verb") == "disktree",
            "line": DISKTREE,
        },
    }


GATE = "Omarchy's updates stop below 10 GiB free."
NO_TREND = "There is no trend yet."


def trend(card):
    """How fast free space falls and when it reaches a line: the card's
    Trend page, word for word, with the lines the chart draws (M86)."""
    page = card.get("trend") or {}
    level = card.get("level") or {}
    rows, label = [], ""
    for r in page.get("rows") or []:
        # the card leaves the label off a row that continues the one above
        label = r.get("label") or label
        rows.append({"label": label, "value": r.get("value", ""), "note": r.get("note", "")})  # fmt: skip
    lines = []
    for line in (card.get("chart") or {}).get("lines") or []:
        # "watch 50 GiB": the line's name, then where it is, as the chart says it
        name, _, below = str(line.get("text", "")).partition(" ")
        if name and below.removesuffix(" GiB").isdigit():
            lines.append({"name": name, "below_text": below})
    line = (page.get("line") or {}).get("text", "")
    return {
        "schema": SCHEMA,
        "level": level.get("id", ""),
        "level_word": level.get("word", ""),
        "free_text": free_text(card),
        "line": line,
        "rows": rows,
        "covers": page.get("sub_text", ""),
        "lines": lines,
        "updates": GATE,
        "note": "" if line else NO_TREND,
    }


GB = 10**9
MB = 10**6
ROOM_UNITS = (
    "Sizes on a box or a download page are usually in GB or MB, which are a little "
    "smaller than GiB and MiB. Compare a size with the figure in its own unit."
)
UPDATES = "Omarchy's updates working"


def up_to(size):
    """A size in the units people meet it in, each cut down, never rounded
    up: what fits must really fit."""
    size = max(0, size)
    tenths = size * 10 // GB
    return {
        "bytes": size,
        "gib_text": units.gib(size, floor=True),
        "gb_text": f"{tenths // 10}.{tenths % 10} GB",
        "mb_text": f"{size // MB} MB",
    }


def room(report):
    """How large a thing would still fit on the disk (M95): free space less
    what must stay free, for Omarchy's update room and for each warning
    line. Worldpoint does the subtraction, in GiB and in GB, so a task only
    puts the user's size beside a figure."""
    disk = report.get("disk") or {}
    # free space as the report read it when it was made (M255), else its
    # newest sample's, which is up to 15 minutes old
    now = disk.get("avail_now")
    avail = now if units.whole(now, 0) else disk.get("avail")
    if not units.whole(avail, 0):
        return {"schema": SCHEMA, "state": "not-measured", "free": None, "fits": [],
                "units": ROOM_UNITS, "note": "Free space has not been measured yet."}  # fmt: skip
    gate = (report.get("gate") or {}).get("line")
    lines = report.get("settings") or {}
    keeps = [(UPDATES, gate)] if units.whole(gate, 0) else []
    for name in ("critical", "low", "watch"):
        if units.whole(lines.get(name), 0):
            keeps.append((f"free space above the {name} line", lines[name] * units.GIB))
    return {
        "schema": SCHEMA,
        "state": "ok",
        "free": up_to(avail),
        "fits": [{"keeping": what, "keeps_free_text": units.gib(line, floor=True),
                  "up_to": up_to(avail - line)} for what, line in keeps],
        "units": ROOM_UNITS,
        "note": "",
    }  # fmt: skip


NO_CLEANUPS = "No cleanup is recorded yet."
BY = {"plugin": "Worldpoint's measurement", "agent": "your AI's estimate"}


def cleanups(report):
    """Every recorded cleanup, newest first as the report has them, each
    with what it freed and what was expected in words, and what they freed
    in all (M86)."""
    history = report.get("cleanups") or {}
    at = report.get("generated_at")
    rows = []
    for e in history.get("entries") or []:
        rows.append({
            "when": e.get("t_text", ""),
            # the same time in plain words, for an answer to quote (M94)
            "when_text": units.when_text(e["t"], at) if units.whole(e.get("t"), 0) and at else "",
            "what": list(e.get("categories") or []),
            "commands": list(e.get("commands") or []),
            "paths": list(e.get("paths") or []),
            "freed_bytes": e.get("freed", 0),
            "freed_text": units.reading(e.get("freed", 0)),
            "expected_bytes": e.get("expected", 0),
            "expected_text": units.reading(e.get("expected", 0)),
            "expected_is": BY.get(e.get("expected_by"), ""),
            "short_because": e.get("gap_text", ""),
        })  # fmt: skip
    total = sum(r["freed_bytes"] for r in rows)
    return {
        "schema": SCHEMA,
        "count": len(rows),
        "freed_in_all_bytes": total,
        "freed_in_all_text": units.reading(total) if rows else "",
        "cleanups": rows,
        "lines_not_read": len(history.get("skipped") or []),
        "note": "" if rows else NO_CLEANUPS,
    }


IN_TRASH = "A file moved to the Trash still takes its space until the Trash is emptied."
IN_ROLLBACK = (
    "Omarchy keeps rollback points of the system. What is deleted from the system stays "
    "on disk while a rollback point still holds it, and is freed as they rotate after "
    "updates."
)
NOT_AT_ONCE = (
    "The disk gives space back when it next writes its state, up to 30 seconds after a "
    "delete."
)
WHY_HELD = (IN_TRASH, IN_ROLLBACK, NOT_AT_ONCE)


def held(report):
    """What a delete does not free at once, and how much of it there is now:
    the Trash, the rollback points, and each cleanup row the report says
    frees only after updates (M86)."""
    cats = [c for g in ((report.get("scan") or {}).get("candidates") or {}).values() for c in g]  # fmt: skip

    def size(cid):
        c = next((c for c in cats if c.get("id") == cid), None)
        if c is None or c.get("state") != "ok" or c.get("reclaimable") is None:
            return {"state": "not-measured", "text": ""}
        return {"state": "ok", "text": c.get("reading", ""), "what": c.get("qualifier", "")}  # fmt: skip

    later = [
        {"label": c.get("label", ""), "text": c.get("reading", "")}
        for c in cats
        if c.get("frees") == "after updates" and c.get("state") == "ok" and c.get("reclaimable")
    ]  # fmt: skip
    entries = (report.get("cleanups") or {}).get("entries") or []
    return {
        "schema": SCHEMA,
        "why": list(WHY_HELD),
        "trash": size("trash"),
        "rollback_points": size("snapshots"),
        "frees_only_after_updates": later,
        "last_cleanup_short_because": entries[0].get("gap_text", "") if entries else "",
    }


PAGES = (
    ("day", "today"),
    ("week", "this week"),
    ("month", "this month"),
    ("year", "this year"),
)
LEARNING = "still learning: there is no average yet"


def averages(card):
    """Each Time page's total, its average and the card's own line comparing
    the two, word for word. A page with no average yet says so: the line
    then reads when the average starts, never a guess."""
    pages = []
    for kind, label in PAGES:
        page = card.get(kind) if isinstance(card.get(kind), dict) else {}
        line = page.get("line") if isinstance(page.get("line"), dict) else {}
        has = bool(line.get("average_text"))
        pages.append({
            "kind": kind,
            "label": page.get("label") or label,
            "dates": page.get("range_text") or page.get("pill") or "",
            "total_ms": page.get("total_ms", 0),
            "total_text": page.get("total_text", ""),
            "line": line.get("text", ""),
            "state": line.get("state", ""),
            "average_text": line.get("average_text", "") if has else "",
            "average_of": line.get("periods", 0) if has else 0,
            "per_day_text": page.get("mean_text", "") or "",
            "note": "" if has or kind == "year" else LEARNING,
        })  # fmt: skip
    footer = card.get("footer") if isinstance(card.get("footer"), dict) else {}
    return {
        "schema": SCHEMA,
        "state": card.get("state", ""),
        "message": card.get("message", ""),
        "pages": pages,
        "all_time_text": footer.get("text", ""),
        "how_to_read": (
            "An average is of whole past periods of the same kind (average_of says how "
            "many). Today and this week are still running, so their line compares the "
            "time so far. The year's line is its average per day."
        ),
    }


LONG_DAY_MS = 23 * 3_600_000
LONG_DAYS_LISTED = 10
# M154: the rule, Worldpoint's own words, the README's paragraph
COUNTS = minutes.RULE_TEXT
# the lock and the screensaver only keep a minute from being "by you"
# (minutes.label_minute): with something playing it is Active all the same
PAUSES = (
    'Pause stops the count. A locked screen or the screensaver is never "by you": under '
    "either, a minute counts only while something is playing. A minute with no "
    "keyboard, mouse or touchpad for 5 minutes and nothing playing is not counted: it "
    "goes to an agent working or a program keeping the laptop busy (on its own, kept "
    "in the Ledger), or else it is Idle."
)
AWAKE_ON = (
    "Stay Awake is on, since {since}. Omarchy then starts neither the screensaver nor "
    "the lock by itself. Since the ledger began that adds nothing on its own: a minute "
    "with no keyboard, mouse or touchpad for 5 minutes and nothing else going on is Idle."
)
AWAKE_OFF = (
    "Stay Awake is off: Omarchy starts the screensaver, then the lock, when the "
    "computer is left alone. Under either, a minute counts only while something is playing."
)


def stay_awake(now):
    """Whether Omarchy's Stay Awake is on, from its own indicator file, and
    since when. The file is Omarchy's: only its presence and time are read."""
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")  # fmt: skip
    path = os.path.join(base, "omarchy", "indicators", "stay-awake")
    try:
        at = int(os.stat(path).st_mtime)
    except OSError:
        return {"on": False, "since_at": None, "since_text": "", "text": AWAKE_OFF}
    since = units.when_text(at, now)
    return {"on": True, "since_at": at, "since_text": since, "text": AWAKE_ON.format(since=since)}  # fmt: skip


def counting(now, history=None):
    """Why a total may read high or low: what is counted, what pauses it,
    Stay Awake, the days that ran nearly round the clock and the days with
    no record at all."""
    today = units.local(now).date()
    hist, state = clock.load_history(history or clock.DEFAULT_HISTORY, today)
    recorded = (hist or {}).get("days", {})
    days = sorted(k for k in recorded if k <= clock.day_key(today))
    long_days = [k for k in days if recorded[k]["total"] >= LONG_DAY_MS]
    missing = []
    if days:
        day = clock.parse_day(days[0])
        while day < today:
            if clock.day_key(day) not in recorded:
                missing.append(clock.day_key(day))
            day += datetime.timedelta(days=1)

    def listed(keys):
        return [{"day": k, "day_text": plain_day(k, today),
                 "text": clock.fmt(recorded[k]["total"]) if k in recorded else ""}
                for k in keys[-LONG_DAYS_LISTED:]]  # fmt: skip

    # M155: the rule's first day; nothing before it is in the history read
    first_ledger = (hist or {}).get("first", "")
    return {
        "schema": SCHEMA,
        "history": state,
        "what_counts": COUNTS,
        "what_pauses": PAUSES,
        "first_ledger_day": first_ledger,
        "first_ledger_day_text": plain_day(first_ledger, today) if first_ledger else "",
        "stay_awake": stay_awake(now),
        "first_day": days[0] if days else "",
        "first_day_text": plain_day(days[0], today) if days else "",
        "days_recorded": len(days),
        "days_of_23_hours_or_more": len(long_days),
        "latest_long_days": listed(long_days),
        "days_with_no_record": len(missing),
        "latest_days_with_no_record": [d["day"] for d in listed(missing)],
        "latest_days_with_no_record_text": [d["day_text"] for d in listed(missing)],
        "no_record_means": (
            "A day with no record is a day the computer was off, or Worldpoint was not "
            "running. It is not a day of no use, and it is left out of every average."
        ),
    }


NOTHING = "No screen time recorded yet"


def nothing(message):
    """The figures of a period with nothing to report: the engine's own line
    (its first, printable, cut), and no figure at all. An engine that gave
    no line stopped on a fault, and the figures say that in the card's
    words (M250): a fault is never told as "nothing recorded yet"."""
    line = "".join(c for c in message.strip().split("\n")[0] if c.isprintable())
    return {
        "schema": SCHEMA,
        "state": "nothing",
        "message": line[:200] or clock.MESSAGES["error"],
    }


def folder(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path.startswith(home + os.sep) else path  # fmt: skip


def own_size(path):
    """What a folder of Worldpoint's own takes on disk: its files' allocated
    bytes, each once. None for a folder that is not there or cannot be read."""
    seen, total = set(), 0
    try:
        for top, _, files in os.walk(path, onerror=None):
            for name in files:
                st = os.lstat(os.path.join(top, name))
                if (st.st_dev, st.st_ino) not in seen:
                    seen.add((st.st_dev, st.st_ino))
                    total += st.st_blocks * 512
    except OSError:
        return None
    return total if os.path.isdir(path) else None


HOW_TO_CHANGE_AI = "Choose another in Omarchy menu › Install › AI."
# why a scan is slow, in Worldpoint's own words for a task to quote (M104):
# exact about what deleting frees, which is not the same as thorough
SCAN_WHY = (
    "A scan can take several minutes, because Worldpoint measures what deleting "
    "each thing would really free, not just how big it is. Quicker tools like "
    "Disktree add up sizes instead."
)
# why Disktree's sizes differ, and where another drive is looked at (Ask
# build plan item 24D): where people meet it, in one wording
DISKTREE_WHY = (
    "Disktree adds up each file's size, so it often shows more than Worldpoint. "
    "Compression, copies that share space and snapshots mean deleting frees less than "
    "that: Worldpoint measures what deleting would really free. After Disktree removes "
    "something, the space it says was gained is the true figure."
)
OTHER_DRIVES = (
    "Worldpoint measures only the disk Omarchy runs from. For another drive, open "
    "Disktree and press v to choose it."
)
NO_AI = "none chosen"
# the ledger in README's privacy words (M154)
LEDGER_HOLDS = (
    "For each stretch of minutes: what it went to, the apps in front and for how long, "
    "which players were playing, which agents worked, and the busiest programs by name "
    "with their processor time and bytes. While paused, only that the minutes were paused."
)
LEDGER_NEVER = (
    "Window titles, what was playing, web addresses, file paths, command lines, what is "
    "in an agent's files, or a single key you pressed. An app is kept under its window's "
    "id or its program's name and nothing more; of a web address only a web app's site "
    "name, which its window id carries."
)
LEDGER_LOOKS = (
    "Each minute: the window in front and the screen lock; whether the keyboard, mouse "
    "or touchpad was used in the last 5 minutes; which media players say they are "
    "playing; every running program's name and processor time, and for your own the "
    "bytes read and written; and when each agent's files last changed, never what is "
    "in them."
)


# how someone deletes what was recorded: forget.py's own account of what
# goes, what stays and what it does not reach (M81, M191), under the place
# the Ask page has the row at
DELETE_HOW = (
    "In the card: {where}. It asks once, then moves everything Worldpoint recorded to the "
    "Trash, where it stays until the Trash is emptied. Your names, protected folders and "
    "kept apps stay. Backups and reports you saved yourself are your own files: it does "
    "not move them."
)
NO_DELETE_ROW = "There is no one-click delete."


def to_delete(doc):
    """How to delete what was recorded, by the catalog: a row the page
    shows is said where it is, and never as something still to come (M267)."""
    where = catalog.where(doc, catalog.DELETE)
    return DELETE_HOW.format(where=where) if where else NO_DELETE_ROW


def about(agent=""):
    """What Worldpoint records and where, how much space that takes, and
    which AI answers (`agent`: Omarchy's default AI, as its command)."""
    sizes = {p: own_size(p) for p in (clock.DATA_DIR, space.state_dir())}
    both = None if None in sizes.values() else sum(sizes.values())

    def size_text(path):
        return (
            units.task_size(sizes[path]) if sizes[path] is not None else "nothing yet"
        )

    return {
        "schema": SCHEMA,
        "your_ai": {
            "name": catalog.ai_name(agent) if agent.strip() else NO_AI,
            "what_it_gets": "Only the figures of the row you click, or the report when you "
                            "ask for it. Worldpoint itself works without any AI.",
            "how_to_change": HOW_TO_CHANGE_AI,
        },
        "space_taken_text": units.task_size(both) if both is not None else "nothing yet",
        "scan_why": SCAN_WHY,
        "disktree_why": DISKTREE_WHY,
        "other_drives": OTHER_DRIVES,
        "records": [
            {"what": "Screen time",
             "size_text": size_text(clock.DATA_DIR),
             "detail": "Each app's Active time, per day and per hour: the minutes that went to "
                       "you or to something playing. "
                       "Not what was typed, seen or opened inside an app, and no web addresses.",
             "where": folder(clock.DATA_DIR)},
            {"what": "Ledger",
             "detail": LEDGER_HOLDS,
             "never": LEDGER_NEVER,
             "looks_at": LEDGER_LOOKS,
             "where": folder(os.path.join(clock.DATA_DIR, "ledger"))},
            {"what": "Disk space",
             "size_text": size_text(space.state_dir()),
             "detail": "Free space every 15 minutes, and once a day the size of folders and of "
                       "what could be cleaned. Folder names and sizes, never a file's contents.",
             "where": folder(space.state_dir())},
            {"what": "Apps",
             "detail": "Which installed apps were never opened, and which cache folders belong "
                       "to which app.",
             "where": folder(space.state_dir())},
        ],
        "yours_to_edit": [
            folder(os.path.join(clock.DATA_DIR, "names.json")),
            folder(os.path.join(space.config_dir(), "protect.json")),
        ],
        "leaves_this_computer": (
            "Nothing, by itself. Worldpoint sends nothing anywhere. A report or a task's "
            "figures go to your AI only when you ask, and then under that AI's own terms."
        ),
        "private": "Its folders and files can be read by your account only.",
        "to_delete": to_delete(catalog.load()),
    }  # fmt: skip


def periods(today, history=None, names=None):
    """Every week and month there is a record of, newest first, each as the
    Time engine's own report of it: its label, its total and every app's
    time (M95). Nothing is added up here: each period is the engine's."""
    hist, state = clock.load_history(history or clock.DEFAULT_HISTORY, today)
    # the days with any time on them, up to today, as the engine totals them
    days = sorted(clock.daily_totals(hist, today)) if state == "ok" else []
    if not days:
        return {"schema": SCHEMA, "state": "nothing", "message": NOTHING, "weeks": [],
                "months": []}  # fmt: skip
    shown = clock.Names(
        *clock.load_names(names or clock.DEFAULT_NAMES), clock.stored_keys(hist)
    )
    first = clock.parse_day(days[0])

    def cut(kind, value):
        doc = clock.audit_for(hist, shown, today, kind, value)
        return {"key": value, "label": doc["label"], "total_ms": doc["total_ms"],
                "total_text": doc["total_text"],
                "apps": [{"name": r["name"], "ms": r["ms"], "text": r["text"]}
                         for r in doc["rows"]]}  # fmt: skip

    weeks, monday = [], first - datetime.timedelta(days=first.weekday())
    while monday <= today:
        weeks.append(cut("week", clock.day_key(monday)))
        monday += datetime.timedelta(days=7)
    months, year, month = [], first.year, first.month
    while (year, month) <= (today.year, today.month):
        months.append(cut("month", f"{year}-{month:02d}"))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return {
        "schema": SCHEMA,
        "state": "ok",
        "weeks": weeks[::-1],
        "months": months[::-1],
    }


def report_page(homepage):
    """Where a report goes: a GitHub repository's Issues page, another web
    page as the manifest gives it, or "" when there is none."""
    if not isinstance(homepage, str) or not homepage.startswith("https://"):
        return ""
    page = homepage.rstrip("/")
    if re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", page):
        return page + "/issues"
    return homepage


def feedback(now):
    """Where to report a problem with Worldpoint and what to send: the page
    its manifest names (none: it says so), and the problem report, which
    names no file, folder or app."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        with open(os.path.join(here, "manifest.json"), encoding="utf-8") as f:
            page = report_page(json.load(f).get("homepage"))
    except (OSError, ValueError, AttributeError):
        page = ""
    return {
        "schema": SCHEMA,
        "where": page,
        "where_note": "" if page else (
            "Worldpoint has no public page for reports yet: tell whoever gave it to you."),
        "say": [
            "What you did, in a sentence.",
            "What you expected to happen.",
            "What happened instead.",
        ],
        "send": health(now)["problem_report"],
        "do_not_send": (
            "A report or a task's figures name your apps and folders: send those only if "
            "you are asked for them and are happy to."
        ),
    }  # fmt: skip


def age(path, now):
    """(seconds since the file was written, said), or (None, why not)."""
    try:
        at = os.stat(path).st_mtime
    except OSError:
        return None, "not there yet"
    return int(now - at), units.when_text(int(at), now)


SAMPLE_LATE = 3600
TIME_IS = {
    "ok": "Recording.",
    "empty": "Nothing recorded yet.",
    "missing": "Nothing recorded yet.",
    "other": "The history cannot be read.",
}
DISK_IS = {
    "ok": "Recording.",
    "late": "No sample for more than an hour: usual after sleep, otherwise it is not running.",
    "none": "Nothing recorded yet.",
}


def plugin_version():
    """The version in the plugin's own manifest; "" when it cannot be read."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        with open(os.path.join(here, "manifest.json"), encoding="utf-8") as f:
            return str(json.load(f).get("version", ""))
    except (OSError, ValueError, AttributeError):
        return ""


LEDGER_IS = {
    "none": "No ledger yet: it begins the first minute this version records.",
    "ok": "The ledger holds on every day checked.",
    "bad": "The ledger does not hold on some days.",
}


def ledger_health(now):
    """The five invariants on the last 7 days of the ledger (M154): which
    hold, in the check's own words. Days and invariants only, no names."""
    import minute_ledger

    doc = minute_ledger.check_days(7)
    today = units.local(now).date()
    fails = [
        {"day": d["day"], "day_text": plain_day(d["day"], today), "invariant": n, "what": what}
        for d in doc["days"]
        for n, what in d["fails"]
    ]  # fmt: skip
    state = "none" if not doc["days"] else "ok" if doc["ok"] else "bad"
    return {
        "is": LEDGER_IS[state],
        "days_checked": len(doc["days"]),
        "invariants": doc["invariants"],
        "fails": fails,
        "notices": capped_notices(minute_ledger, [d["day"] for d in doc["days"]]),
    }


# run 8b-1 (plan §15, item 5): a store too big to look at whole each minute
STORE_CAPPED = (
    "{name} keeps more than {cap:,} files of history: Worldpoint looks at only "
    "part of them each minute, so some of its work may read Idle."
)


def capped_notices(ledger, days):
    """One sentence for each AI whose store was over the cap on a day
    checked, by its name."""
    keys = set()
    for day in days:
        doc = ledger.load_day(day) or {}
        capped = doc.get("capped")
        keys |= (
            {k for k in capped if isinstance(k, str)}
            if isinstance(capped, list)
            else set()
        )
    if not keys:
        return []
    import observe

    names = ledger.names_for(keys)
    return [{"name": names.label(k), "text": STORE_CAPPED.format(name=names.label(k), cap=observe.STORE_FILES_CAP)}
            for k in sorted(keys)]  # fmt: skip


def health(now):
    """Whether each part is recording, from its own files: when each was last
    written and what the newest record in it is."""
    history = clock.DEFAULT_HISTORY
    written, written_text = age(history, now)
    hist, state = clock.load_history(history, units.local(now).date())
    days = sorted((hist or {}).get("days", {}))
    samples = space.load_samples(space.state_file("samples.jsonl"))
    last = samples[-1]["t"] if samples else None
    scanned = None
    try:
        with open(space.state_file("ledger.json"), encoding="utf-8") as f:
            scanned = json.load(f).get("measured_at")
    except (OSError, ValueError, AttributeError):
        scanned = None
    helper = os.path.exists(measure.installed_path())
    time_is = TIME_IS.get(state, TIME_IS["other"]) if days or state != "ok" else TIME_IS["empty"]  # fmt: skip
    if not samples:
        disk_is = DISK_IS["none"]
    elif now - last > SAMPLE_LATE:
        disk_is = DISK_IS["late"]
    else:
        disk_is = DISK_IS["ok"]
    sample_text = units.when_text(last, now) if last else "none yet"
    scan_text = units.when_text(scanned, now) if scanned else "none yet"
    # what the user can send when asking for help: versions, states and
    # times; never a file, a folder, an app or a size
    ledger = ledger_health(now)
    problem_report = [
        f"Worldpoint {plugin_version()}",
        f"Screen time: {time_is} {len(days)} days recorded; last written {written_text}.",
        (f"Disk: {disk_is} {len(samples)} samples; last sample {sample_text}; last scan "
         f"{scan_text}; exact sizes {'on' if helper else 'off'}."),
        (f"Ledger: {ledger['is']} {ledger['days_checked']} days checked, "
         f"{len({f['day'] for f in ledger['fails']})} not holding"
         f"{'; ' + str(len(ledger['notices'])) + ' history read in part' if ledger['notices'] else ''}."),
    ]  # fmt: skip
    return {
        "schema": SCHEMA,
        "screen_time": {
            "is": time_is,
            "history": state,
            "first_day": days[0] if days else "",
            "first_day_text": plain_day(days[0], units.local(now).date()) if days else "",
            "days": len(days),
            "last_written_seconds": written,
            "last_written_text": written_text,
            "note": "The history is written only when something changed: a locked or idle "
                    "screen writes nothing.",
        },
        "disk": {
            "is": disk_is,
            "samples": len(samples),
            "last_sample_at": last,
            "last_sample_text": sample_text,
            "last_scan_at": scanned,
            "last_scan_text": scan_text,
            "exact_sizes": "on" if helper else "off",
            "note": "A sample is due every 15 minutes while the computer is awake, a scan "
                    "once a day.",
        },
        "ledger": ledger,
        "problem_report": problem_report,
    }  # fmt: skip


OWN = ("hours", "counting", "about", "health", "periods", "feedback")
FROM_STDIN = {"warnings": warnings, "averages": averages, "usage": usage, "trend": trend,
              "cleanups": cleanups, "held": held, "room": room}  # fmt: skip


def main(argv=None):
    words = sys.argv[1:] if argv is None else list(argv)
    if words[:1] == ["nothing"]:
        # a period the Time engine had no figures for: its one line, as figures
        print(json.dumps(nothing(words[1] if len(words) > 1 else "")))
        return 0
    ap = argparse.ArgumentParser(prog="worldpoint json")
    ap.add_argument("topic", choices=(*OWN, *FROM_STDIN))
    ap.add_argument("kind", nargs="?", default="week")
    ap.add_argument("key", nargs="?", default="")
    # periods, for the Time oracle: its own files and its own clock
    ap.add_argument("--history")
    ap.add_argument("--names")
    ap.add_argument("--as-of")
    args = ap.parse_args(argv)
    now = time.time()
    if args.topic in FROM_STDIN:
        # a re-cut of what an engine printed: its card or its report
        try:
            given = json.loads(sys.stdin.read())
        except ValueError:
            print("figures: nothing to read on stdin", file=sys.stderr)
            return 1
        doc = FROM_STDIN[args.topic](given if isinstance(given, dict) else {})
    elif args.topic == "hours":
        if args.kind not in KINDS:
            ap.error(f"hours takes one of {', '.join(KINDS)}")
        doc = hours(args.kind, args.key, units.local(now).date())
        if doc is None:
            print(f"figures: {args.key!r} is no {args.kind}", file=sys.stderr)
            return 2
    elif args.topic == "counting":
        doc = counting(now)
    elif args.topic == "about":
        # (the AI's command is the next word, when the script passes one)
        doc = about(args.kind if len(words) > 1 else "")
    elif args.topic == "periods":
        today = (
            clock.parse_now(args.as_of).date()
            if args.as_of
            else units.local(now).date()
        )
        doc = periods(today, args.history, args.names)
    elif args.topic == "feedback":
        doc = feedback(now)
    else:
        doc = health(now)
    print(filenames.json_text(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
