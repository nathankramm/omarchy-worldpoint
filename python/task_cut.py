#!/usr/bin/env python3
"""task_cut.py: a figures file holds what its task reads, and fits what an
AI reads in one go (M121).

    task_cut.py apps CUT [APP]   the stored apps (apps_store.py show) on
                                 stdin: one cut of it, never the whole store
    task_cut.py disk CUT         the Space report on stdin: one cut of it
    task_cut.py TOPIC            any other figure on stdin: its long lists
                                 kept to their first rows

An AI's file reader takes a file whole only up to a size (Claude Code: about
256 kB, and 2,000 lines unless told otherwise). The stored apps were 270 kB
on a real computer and the read failed. So nothing a task is handed is a
whole store: each cut keeps the fields its skill names and the first rows
of each list, in the order the engine or the store gave them (largest,
newest, most used first), with what was left out counted beside it as
`<list>_left_out`. Counts are counted here, once; no size or time is added
up, rounded or worded here.

The cuts of the apps (CUT):

  sizes     by installed size, largest first: `by_size`, with `count`,
            `known_count`, `unknown_count` and the names of those unknown
  installs  newest install first: `installed_lately`, with `no_day_count`
  use       least used in the last 90 days first, time unknown last: `apps`
  details   most used first, each with its sizes, whether it could be
            removed and its own cache folders: `apps`
  cached    the apps that have a cache folder of their own, largest cache
            first: `apps`; with APP, that app alone
  names     every app's id, name and last use, by name: `apps`; with APP,
            that app alone
  caches    the offered cache folders, largest first: `folders`, and the
            report's "Grown this week" lines as `grown_lines`

The cut of the disk report: `cleanable`, its cleanup rows by group with
each row's words and none of its file lists, and what is never touched.

Last, every document is held to the budget (hold): a string too long for
one line is cut short, and should a document still be too large its
longest list loses rows from its end, counted, until it fits. Anything
that is not JSON passes through unchanged. It only reads stdin.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True

import names as filenames

# an AI's reader takes this much whole, with room to spare: the tests hold
# every file under 48 KiB and 2,000 lines
MAX_BYTES = 44 * 1024
MAX_LINES = 1800
MAX_CHARS = 400
CUT_SHORT = "…"
LEFT_OUT = "_left_out"
TOO_LARGE = "This part is too large to hand over whole. The Worldpoint card has it."

APP_ROWS = 40
USE_ROWS = 80
DETAIL_ROWS = 90
CACHED_ROWS = 60
NAME_ROWS = 250
FOLDER_ROWS = 40
GROWN_LINES = 30
GROWN_STARTS = ("### Grown this week", "Growth this week:")

# the lists a figure may grow without end, and how many rows of each a task
# reads: the first ones, as the engine ordered them
PERIOD_ROWS = {"rows": 100}
ROWS = {
    **{kind: PERIOD_ROWS for kind in ("day", "week", "month", "year")},
    **{"last-" + kind: PERIOD_ROWS for kind in ("day", "week", "month", "year")},
    "keys": {"keys": 200},
    "periods": {"weeks": 12, "months": 12, "apps": 10},
    "cleanups": {"cleanups": 20, "commands": 10, "paths": 10, "what": 10},
    "unused": {"candidates": 40, "kept": 40, "waiting_tracked": 40},
    "ledger": {"ran": 100, "agents": 60},
    "busy": {"programs": 60},
    "ledger-hours": {"stretches": 150},
}
UNUSED_KEPT = ("schema", "state", "note", "as_of", "min_tracked", "candidates",
               "waiting_tracked", "kept")  # fmt: skip
# `detail`: which report the folders were worked out under (M240): "totals"
# lists none, and a task must not take that for "no app has a cache"
HEAD = ("schema", "state", "note", "as_of", "window_days", "detail")
DISK_HEAD = ("schema", "generated_text", "level", "detail")
ROW_WORDS = ("id", "label", "state", "reading", "frees", "undo", "qualifier", "note")
GROUPS = ("now", "after", "rollback", "sudo", "other")


def laid_out(doc):
    """The document as the file has it (python/lines.py)."""
    return filenames.json_text(doc, indent=1)


def first(rows, most):
    """(the first `most` rows, how many were left out)."""
    rows = list(rows or [])
    return rows[:most], max(0, len(rows) - most)


def capped(doc, key, rows, most):
    """`rows` under `key`, the first `most` of them, with the rest counted."""
    doc[key], left = first(rows, most)
    doc[key + LEFT_OUT] = left
    return doc


def dicts(value):
    return [v for v in value or [] if isinstance(v, dict)]


def pick(row, fields):
    return {k: row.get(k, "") for k in fields}


# ---- the apps ---------------------------------------------------------------------


def known_time(app):
    return app.get("time") == "known" and isinstance(app.get("window_ms"), int)


def by_name(app):
    return (str(app.get("name", "")).lower(), str(app.get("id", "")))


def least_used(apps):
    """Least time in the last 90 days first; time unknown last, by name."""
    known = sorted((a for a in apps if known_time(a)),
                   key=lambda a: (a["window_ms"], *by_name(a)))  # fmt: skip
    return known + sorted((a for a in apps if not known_time(a)), key=by_name)


def largest_cache(apps):
    """Largest measured cache first; one not measured after them, by name."""
    known = [a for a in apps if isinstance(a.get("cache_bytes"), int)]
    rest = [a for a in apps if not isinstance(a.get("cache_bytes"), int)]
    return sorted(known, key=lambda a: (-a["cache_bytes"], *by_name(a))) + sorted(
        rest, key=by_name
    )


def own_folders(app, sizes):
    """The app's own cache folders, each with its size in words."""
    return [
        {"path": p, "size_text": sizes.get(p, "")} for p in app.get("folders") or []
    ]


def largest_folders(folders):
    """Largest first; a folder nobody measured after every measured one, by path."""
    known = [f for f in folders if isinstance(f.get("size_bytes"), int)]
    rest = [f for f in folders if not isinstance(f.get("size_bytes"), int)]
    return sorted(known, key=lambda f: (-f["size_bytes"], str(f.get("path")))) + sorted(
        rest, key=lambda f: str(f.get("path"))
    )


def grown_lines(report_lines):
    """The report's lines on what grew this week, from its heading on."""
    lines = [x for x in report_lines or [] if isinstance(x, str)]
    for i, line in enumerate(lines):
        if line.startswith(GROWN_STARTS):
            return [x for x in lines[i:] if x]
    return []


def cut_sizes(doc, apps, out):
    rows = dicts(doc.get("by_size"))
    known = [r for r in rows if r.get("size_bytes") is not None]
    unknown = [r for r in rows if r.get("size_bytes") is None]
    out.update(count=len(rows), known_count=len(known), unknown_count=len(unknown))
    capped(out, "by_size", known, APP_ROWS)
    return capped(out, "unknown_names", [r.get("name", "") for r in unknown], APP_ROWS)


def cut_installs(doc, apps, out):
    rows = dicts(doc.get("installed_lately"))
    out.update(count=len(rows),
               no_day_count=sum(1 for a in apps if not a.get("installed_day")))  # fmt: skip
    return capped(out, "installed_lately", rows, APP_ROWS)


def cut_use(doc, apps, out):
    fields = ("name", "last_text", "window_text", "week_text", "installed_text")
    out["count"] = len(apps)
    return capped(out, "apps", [pick(a, fields) for a in least_used(apps)], USE_ROWS)


def cut_details(doc, apps, out):
    fields = ("id", "name", "week_text", "window_text", "last_text", "installed_text",
              "size_text", "cache_text", "removal_text")  # fmt: skip
    sizes = {f.get("path"): f.get("size_text", "") for f in dicts(doc.get("folders"))}
    rows = [
        dict(pick(a, fields), folders=own_folders(a, sizes)) for a in least_used(apps)
    ]
    out["count"] = len(apps)
    return capped(out, "apps", rows, DETAIL_ROWS)


def cut_cached(doc, apps, out):
    fields = ("id", "name", "last_text", "cache_text")
    sizes = {f.get("path"): f.get("size_text", "") for f in dicts(doc.get("folders"))}
    rows = [dict(pick(a, fields), folders=own_folders(a, sizes))
            for a in largest_cache(apps) if a.get("folders") or out.get("chosen")]  # fmt: skip
    out["count"] = len(rows)
    return capped(out, "apps", rows, CACHED_ROWS)


def cut_names(doc, apps, out):
    rows = [pick(a, ("id", "name", "last_text")) for a in sorted(apps, key=by_name)]
    out["count"] = len(rows)
    return capped(out, "apps", rows, NAME_ROWS)


def cut_caches(doc, apps, out):
    fields = ("path", "size_text", "app_name", "why", "last_text", "window_text",
              "week_text")  # fmt: skip
    folders = dicts(doc.get("folders"))
    out["count"] = len(folders)
    capped(out, "folders", [pick(f, fields) for f in largest_folders(folders)],
           FOLDER_ROWS)  # fmt: skip
    return capped(out, "grown_lines", grown_lines(doc.get("report_lines")), GROWN_LINES)


APPS = {"sizes": cut_sizes, "installs": cut_installs, "use": cut_use,
        "details": cut_details, "cached": cut_cached, "names": cut_names,
        "caches": cut_caches}  # fmt: skip
# the cuts that take one app, where the card already said which
ONE_APP = ("cached", "names")


def apps_cut(doc, cut, app_id=""):
    """One cut of the stored apps; a store with nothing in it yet says so
    and nothing more."""
    out = {k: doc[k] for k in HEAD if k in doc}
    apps = dicts(doc.get("apps"))
    if doc.get("state") != "ok":
        return out
    if app_id and cut in ONE_APP:
        apps = [a for a in apps if a.get("id") == app_id]
        out["chosen"] = app_id
    return APPS[cut](doc, apps, out)


# ---- the disk report --------------------------------------------------------------


def disk_cut(doc, cut):
    """The cleanup rows by group, each with its words and none of its file
    lists, and what is never offered."""
    out = {k: doc[k] for k in DISK_HEAD if k in doc}
    scan = doc.get("scan") if isinstance(doc.get("scan"), dict) else {}
    groups = scan.get("candidates") if isinstance(scan.get("candidates"), dict) else {}
    out["scan"] = {"candidates": {g: [pick(r, ROW_WORDS) for r in dicts(groups.get(g))]
                                  for g in GROUPS}}  # fmt: skip
    never = doc.get("never_touch") if isinstance(doc.get("never_touch"), dict) else {}
    kept = dict(never)
    for key in ("builtin", "protected"):
        capped(kept, key, never.get(key) if isinstance(never.get(key), list) else [],
               FOLDER_ROWS)  # fmt: skip
    out["never_touch"] = kept
    return out


DISK = {"cleanable": disk_cut}

# ---- every other figure -----------------------------------------------------------


def rows_cut(doc, caps):
    """Every list under one of `caps`' names, wherever it stands, kept to
    its first rows with the rest counted beside it."""
    if isinstance(doc, list):
        return [rows_cut(v, caps) for v in doc]
    if not isinstance(doc, dict):
        return doc
    out = {}
    for key, value in doc.items():
        if isinstance(value, list) and key in caps:
            capped(out, key, value, caps[key])
            out[key] = rows_cut(out[key], caps)
        else:
            out[key] = rows_cut(value, caps)
    return out


def topic_cut(doc, topic):
    if topic == "unused" and isinstance(doc, dict) and "candidates" in doc:
        doc = {k: doc[k] for k in UNUSED_KEPT if k in doc}
    return rows_cut(doc, ROWS[topic]) if topic in ROWS else doc


# ---- the budget -------------------------------------------------------------------


def short(text):
    return text if len(text) <= MAX_CHARS else text[:MAX_CHARS] + CUT_SHORT


def clipped(doc):
    """Every string short enough for one line of a reader: a name is data,
    and one of thousands of characters is cut, marked, never dropped."""
    if isinstance(doc, str):
        return short(doc)
    if isinstance(doc, list):
        return [clipped(v) for v in doc]
    if isinstance(doc, dict):
        return {short(str(k)): clipped(v) for k, v in doc.items()}
    return doc


def lists_in(doc, found):
    """Every (holder, key) whose value is a list of more than one item."""
    if isinstance(doc, dict):
        for key, value in doc.items():
            if isinstance(value, list) and len(value) > 1:
                found.append((doc, key))
            lists_in(value, found)
    elif isinstance(doc, list):
        for value in doc:
            lists_in(value, found)
    return found


def fits(doc):
    text = laid_out(doc)
    return len(text.encode()) <= MAX_BYTES and text.count("\n") < MAX_LINES


def hold(doc):
    """The document within the budget: long strings cut short, then the
    longest list shortened from its end, counted, until all of it fits."""
    doc = clipped(doc)
    while not fits(doc):
        found = lists_in(doc, [])
        if not found:
            return {"schema": 1, "state": "unavailable", "note": TOO_LARGE}
        holder, key = max(found, key=lambda at: len(laid_out(at[0][at[1]])))
        drop = max(1, len(holder[key]) // 4)
        holder[key] = holder[key][:-drop]
        left = holder.get(key + LEFT_OUT)
        holder[key + LEFT_OUT] = (left if isinstance(left, int) else 0) + drop
    return doc


def usage():
    print("usage: worldpoint json apps " + "|".join(APPS) + " [app] · json disk "
          + "|".join(DISK), file=sys.stderr)  # fmt: skip
    return 2


def main(argv=None):
    words = list(sys.argv[1:] if argv is None else argv)
    topic, cut = (words + ["", ""])[:2]
    # a cut that does not exist is refused before anything is read: the
    # whole store is never the answer
    if (topic == "apps" and cut not in APPS) or (topic == "disk" and cut not in DISK):
        return usage()
    text = sys.stdin.read()
    try:
        doc = json.loads(text)
    except ValueError:
        sys.stdout.write(text)
        return 0
    if isinstance(doc, dict) and topic == "apps":
        doc = apps_cut(doc, cut, words[2] if len(words) > 2 else "")
    elif isinstance(doc, dict) and topic == "disk":
        doc = DISK[cut](doc, cut)
    else:
        doc = topic_cut(doc, topic)
    print(filenames.json_text(hold(doc)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
