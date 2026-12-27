#!/usr/bin/python3
"""apps_store.py: use and space together, worked out in the background.

    apps_store.py compute    both engines asked once (the Time engine's `apps`,
                             the Space engine's `report --json`); the join,
                             stored in ~/.local/state/worldpoint/apps.json
                             (exit 0 changed · 4 unchanged)
    apps_store.py report     the join as the report's Markdown section, from
                             the stored result; never worked out here
    apps_store.py show       the stored document (JSON), for an agent
    apps_store.py app-of PAGE
                             the app a page's "Clear an app's cache ›" starts
                             the planned task with; exit 1 for none

The join answers "what can I clear that I won't miss?": each cache folder the
Space half offers, the app it belongs to, and how much that app was used.
Who an app is and how its time is known is the Time engine's (apps.py,
unused_apps.py); what a folder frees is the Space engine's. Worldpoint's own
rules, each pinned by tests/test_apps_store.py and the oracle:

  J1 owner    a cache folder is an app's when its name is, ignoring case, an
              id that app declares (apps.py: its launcher file's id or its
              window class) and no other app declares it. For ~/.cache the
              name is the folder's own; for an app's caches in ~/.config it
              is the app folder's, their parent. Anything else is unknown,
              with why: never a guess.
  J2 time     the owner's time as the Time engine gives it, unknown included.
              A folder with no owner has no time.
  J3 size     a folder's size is its own size on disk, as the Space engine
              measured that folder alone (its `own_bytes`, M132); "not
              measured" otherwise. What deleting it frees is another figure,
              kept beside it (`frees_bytes`, D99) and never shown as its
              size. Never a sum of unmeasured parts, never an estimate.
              Every size here reads in MiB under 1 GiB (units.fine_size,
              M134): never "under 0.1 GiB" for a figure that was measured.
  J4 written  apps.json is written atomically, 0600 in a 0700 folder, and
              only when its content changed.
  J6 caches   Cleanup's list of cache folders (the v1 additions' 2): each
              with its app and when that app was last opened, two facts side
              by side and no prediction. Two orders, both made here: largest
              first, and least recently opened first (never opened before
              any date; a folder whose app or whose time is unknown last, by
              path, since nothing can be said of it). CACHE_ROWS of them
              fit the card; the report has every one.
  J7 growth   what grew this week, beside how much its app was used this week
              (the v1 additions' 5): two facts in one row, never one as the
              other's cause. A folder's growth is its measured size now less
              its measured size at the last scan before this week began
              (cache-sizes.json, this store's own record of each scan's
              measured sizes, kept GROWTH_KEEP_DAYS days; a record from
              before M132 held what deleting freed, and is not read). No such scan, or
              a size not measured then or now: nothing is said of that
              folder. The app is named only by J1's exact match; its time is
              the Time engine's "this week", the same window.
  J5 pages    one page per name the Time card shows and per app Unused apps
              can offer (the v1 additions' 1): its time, its size and
              folders, its actions. What cannot be matched exactly reads
              "unknown" with one plain sentence why; an action shows only
              where it can be carried out. Every string is made here.
  J8 detail   the join says which detail the Space report had when it was
              made ("full" or "totals", D127). While the report for an AI
              is totals only, a join made with names is held back from
              `report` and `show` as not worked out (`handed`, M199): the
              tick that stored the setting started `compute` again. A join
              made under totals only lists no folder and says so.

It never removes, moves or changes anything but its own state file.
"""

import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Run as `python3 -I` the script's folder is not on sys.path (Worldpoint M11).
sys.path.insert(0, HERE)
# Never write __pycache__ into the plugin folder (docs/space-decisions.md D39).
sys.dont_write_bytecode = True

import names
import standins
import units
import unused_store

SCHEMA = 1
STORE_NAME = "apps.json"
TIMEOUT = 60
ROWS = ("app-caches", "electron-caches")
UNKNOWN = "unknown"
NOT_MEASURED = "not measured"
NO_APP = "no app declares this name"
TWO_APPS = "more than one app declares this name"
NOT_YET = "Apps: not worked out yet."
# the Space report's two details (D127), as its `detail` says them
FULL, TOTALS = "full", "totals"
TOTALS_NOTE = "The cache folders are not listed: the report is totals only."
HELD_BACK = "worked out before the report was set to totals only"
HEADING = "## Apps: use and space together"
PLUGIN = os.path.dirname(HERE)
APPS_JSON = f"{PLUGIN}/bin/worldpoint apps-json"
INTRO = (
    "Each cache folder the disk part offers, the app it belongs to, and how much "
    "that app was used. Takes is the folder's own size on disk; Frees is what "
    "moving it away gives back, where that was measured too. A folder is matched "
    "to an app only by an id the app "
    "declares (its launcher file's id or its window class); anything else is "
    f"unknown, never a guess. Exact values: `{APPS_JSON}`."
)


def store_path():
    return os.path.join(unused_store.state_dir(), STORE_NAME)


def space_engine():
    # (a test's own, under the test suite only: M230)
    return standins.named("WORLDPOINT_SPACE_ENGINE") or os.path.join(
        HERE, "disk_space.py"
    )


# ---- asking the engines -----------------------------------------------------------


def run(argv, what):
    """An engine's JSON document, or (None, why)."""
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=TIMEOUT,
                           check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return None, f"the {what} engine could not be run"
    if p.returncode != 0:
        return None, f"the {what} engine failed"
    try:
        doc = json.loads(p.stdout)
    except ValueError:
        return None, f"the {what} engine gave no document"
    if not isinstance(doc, dict):
        return None, f"the {what} engine gave no document"
    return doc, ""


def apps_of_engine():
    doc, why = run([sys.executable, "-I", unused_store.time_engine(), "apps"], "Time")
    if doc is None:
        return None, why
    if doc.get("state") != "ok" or not isinstance(doc.get("apps"), list):
        return None, (doc.get("note") or "Apps: left out.")[
            len("Apps: left out (") : -2
        ] or "no apps"
    return doc, ""


def space_rows():
    """The Space report's offered cache rows, {id: row}, with when its scan
    measured them under "measured_at"; or (None, why)."""
    doc, why = run([sys.executable, space_engine(), "report", "--json"], "Space")
    if doc is None:
        return None, why
    scan = doc.get("scan") or {}
    groups = scan.get("candidates") or {}
    rows = {c["id"]: c for g in groups.values() for c in g if c.get("id") in ROWS}
    rows["measured_at"] = scan.get("measured_at")
    # whether that report named the folders at all (D127): the join says so
    rows["detail"] = TOTALS if doc.get("detail") == TOTALS else FULL
    return rows, ""


# ---- J1-J3: the join ----------------------------------------------------------------


def owners(apps):
    """{declared name: the one app's id}; a name two apps declare is no one's."""
    seen = {}
    for app in apps:
        for name in app["folder_names"]:
            seen.setdefault(name, set()).add(app["id"])
    return {n: next(iter(ids)) for n, ids in seen.items() if len(ids) == 1}, {
        n for n, ids in seen.items() if len(ids) > 1
    }


def named_folder(row_id, path):
    """The folder whose name says whose it is: a ~/.cache folder itself; for an
    app's caches in ~/.config, the app folder that holds them."""
    return os.path.dirname(path) if row_id == "electron-caches" else path


def folder_row(row_id, item, one, two, by_id):
    path = item["path"]
    name = os.path.basename(named_folder(row_id, path)).lower()
    size = item.get("own_bytes")
    size = size if units.whole(size, 0) else None
    frees = item.get("frees_bytes")
    frees = frees if units.whole(frees, 0) else None
    out = {
        "path": path,
        "row": row_id,
        "match": "matched" if name in one else UNKNOWN,
        "why": "" if name in one else (TWO_APPS if name in two else NO_APP),
        "app": one.get(name, ""),
        "app_name": "",
        "time": "",
        "last_day": "",
        "last_text": "",
        "window_text": "",
        "week_text": "",
        "size_bytes": size,
        "size_text": units.fine_size(size) if size is not None else NOT_MEASURED,
        # what moving it away frees, where that was measured too (D99)
        "frees_bytes": frees,
        "frees_text": units.fine_size(frees) if frees is not None else NOT_MEASURED,
        "command": list(item.get("real") or []),
    }
    app = by_id.get(out["app"])
    if app:
        out.update(app_name=app["name"], time=app["time"], last_day=app["last_day"],
                   last_text=app["last_text"],
                   window_text=app["window_text"], week_text=app["week_text"])  # fmt: skip
    return out


def join(apps, rows):
    """(the apps, each with the folders it owns; every offered folder)."""
    one, two = owners(apps)
    by_id = {a["id"]: a for a in apps}
    folders = []
    for row_id in ROWS:
        for item in (rows.get(row_id) or {}).get("items") or []:
            if isinstance(item.get("path"), str) and not item.get("unusual"):
                folders.append(folder_row(row_id, item, one, two, by_id))
    owned = {}
    for f in folders:
        if f["app"]:
            owned.setdefault(f["app"], []).append(f["path"])
    return [dict(a, folders=owned.get(a["id"], [])) for a in apps], folders


# ---- J7: what grew this week, beside its app's use this week ------------------------

SIZES_NAME = "cache-sizes.json"
# what the record's sizes are: each folder's own size on disk (M132)
SIZES_KIND = "own"
GROWTH_KEEP_DAYS = 35
GROWN_FLOOR = units.GIB // 10  # the least a size can read as: "0.1 GiB"
GROWN = "Grown"
GROWN_TITLE = "### Grown this week"
GROWN_INTRO = (
    "Each cache folder that grew by 0.1 GiB or more since the last scan before this "
    "week began, beside how much its app was used this week. Two facts side by side: "
    "neither is given as the cause of the other."
)
NOTHING_GREW = "No cache folder grew by 0.1 GiB or more this week."
GROWTH_NOT_YET = (
    "Growth this week: not known yet. It needs a scan from before this week began."
)


def sizes_path():
    return os.path.join(unused_store.state_dir(), SIZES_NAME)


def read_sizes():
    """{scan time: {path: bytes}}: this store's record of the measured sizes of
    each scan, or {} when there is none it can read."""
    try:
        with open(sizes_path(), encoding="utf-8") as f:
            doc = json.load(f)
        scans = doc["scans"]
        if doc.get("kind") != SIZES_KIND:
            # an older record held what deleting each folder freed: another
            # figure, never compared with a size
            return {}
    except (
        OSError,
        UnicodeDecodeError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ):
        return {}
    out = {}
    for t, sizes in scans.items() if isinstance(scans, dict) else ():
        if t.isdigit() and isinstance(sizes, dict):
            out[int(t)] = {p: n for p, n in sizes.items() if units.whole(n, 0)}
    return out


def with_scan(scans, measured_at, folders):
    """`scans` with this scan's measured sizes, and every scan older than
    GROWTH_KEEP_DAYS before it dropped. A scan with no time is not recorded."""
    if not units.whole(measured_at, 1):
        return scans
    now = {f["path"]: f["size_bytes"] for f in folders if f["size_bytes"] is not None}
    oldest = measured_at - GROWTH_KEEP_DAYS * units.DAY
    kept = {t: s for t, s in scans.items() if t >= oldest and t != measured_at}
    kept[measured_at] = now
    return kept


def week_began(today):
    """The epoch second this week began: Monday 00:00, local time."""
    monday = today - datetime.timedelta(days=today.weekday())
    return int(
        datetime.datetime.combine(monday, datetime.time.min).astimezone().timestamp()
    )


def baseline(scans, measured_at, began):
    """The sizes of the last scan before this week began, or None: with none,
    nothing can be said of this week's growth. The scan now must be of this
    week: an older one says nothing of it either."""
    if not units.whole(measured_at, 1) or measured_at < began:
        return None
    before = [t for t in scans if t < began]
    return scans[max(before)] if before else None


def grown(folders, base):
    """The folders that grew by GROWN_FLOOR or more, most first: measured now
    and at the baseline, both. A folder that was not there then is not
    'growth' this store can vouch for."""
    out = []
    for f in folders:
        then = base.get(f["path"])
        if f["size_bytes"] is None or then is None:
            continue
        grew = f["size_bytes"] - then
        if grew >= GROWN_FLOOR:
            out.append(dict(f, grew_bytes=grew, grew_text="+" + units.gib(grew)))
    return sorted(out, key=lambda f: (-f["grew_bytes"], f["path"]))


def growth_lines(rows, known):
    """The report's lines for this week's growth."""
    if not known:
        return ["", GROWTH_NOT_YET]
    if not rows:
        return ["", GROWN_TITLE, "", NOTHING_GREW]
    lines = ["", GROWN_TITLE, "", GROWN_INTRO, "",
             "| Cache folder | Grew | App | That app this week |", "|---|---|---|---|"]  # fmt: skip
    for f in rows:
        who = code(f["app_name"]) if f["app"] else f"{UNKNOWN} ({f['why']})"
        lines.append("| " + " | ".join(cell(x) for x in (
            code(names.shown(f["path"])), f["grew_text"], who, f["week_text"])) + " |")  # fmt: skip
    return lines


# ---- J6: Cleanup's cache folders, with when each app was last opened ---------------

CACHE_ROWS = 6
CACHES = "Caches by app"
CACHES_CAPTION = "{n} folders, each with when its app was last opened"
ONE_CACHE_CAPTION = "1 folder, with when its app was last opened"
CACHES_NOTE = (
    "A cache comes back as its app runs. One whose app you no longer open does not."
)
CACHES_MORE = "and {n} more in the report"
SORTS = [{"text": "Largest", "page": "size"}, {"text": "Least used", "page": "last"}]
NO_CACHES = "No cache folder to list yet."


def by_size(folders):
    """Largest first; a folder nobody measured after every measured one, by path."""
    known = [f for f in folders if f["size_bytes"] is not None]
    rest = [f for f in folders if f["size_bytes"] is None]
    return sorted(known, key=lambda f: (-f["size_bytes"], f["path"])) + sorted(
        rest, key=lambda f: f["path"]
    )


def by_last(folders):
    """Least recently opened first: an app never seen open, then the oldest
    last day; a folder whose app or whose time is unknown last, by path."""
    known = [f for f in folders if f["time"] == "known"]
    rest = [f for f in folders if f["time"] != "known"]
    return sorted(known, key=lambda f: (f["last_day"], f["path"])) + sorted(
        rest, key=lambda f: f["path"]
    )


def cache_row(f, home, pages):
    """One folder as the list paints it: its path from the home folder, its
    app (or unknown), when that app was last opened, its size, and the app's
    page when it has one."""
    path = f["path"]
    short = path[len(home) + 1 :] if path.startswith(home + os.sep) else path
    pid = page_id("app", f["app"]) if f["app"] else ""
    return {
        "name": names.shown(short),
        # the folder in Disktree: the card shows the link only while
        # Disktree is installed (run 7f, 24C)
        "open": open_in_disktree(path),
        "app_text": f["app_name"] if f["app"] else UNKNOWN,
        "last_text": f["last_text"] if f["app"] else "",
        "size_text": f["size_text"],
        "page": pid if pid in pages else "",
    }


def open_in_disktree(path):
    """The command that opens Disktree on a folder, as the Space card's own
    links have it (M72); [] for anything but a plain absolute path."""
    plain = (
        isinstance(path, str)
        and path.startswith("/")
        and os.path.normpath(path) == path
    )
    return ["disktree", path] if plain else []


def grown_row(f, home, pages):
    """A grown folder in the list's own shape: what it grew by where a size
    stands, and its app's time this week where the last day stands."""
    row = cache_row(f, home, pages)
    return dict(row, size_text=f["grew_text"],
                last_text=GROWN_USE.format(time=f["week_text"]) if f["app"] else "")  # fmt: skip


GROWN_USE = "{time} this week"
GROWN_NOTE = (
    "What grew this week, beside how much its app was used. Neither explains the other."
)


def caches_card(folders, home, pages, grew=None):
    """What Cleanup paints for the cache folders: its row and its page. `grew`:
    this week's grown folders (J7), or None while that cannot be known; then
    the list has no third order."""
    n = len(folders)
    more = CACHES_MORE.format(n=n - CACHE_ROWS) if n > CACHE_ROWS else ""

    def rows(order):
        return [cache_row(f, home, pages) for f in order[:CACHE_ROWS]]

    card = {
        "row": {"label": CACHES,
                "caption": ONE_CACHE_CAPTION if n == 1 else CACHES_CAPTION.format(n=n)},
        "sorts": list(SORTS),
        "size": rows(by_size(folders)),
        "last": rows(by_last(folders)),
        "more_text": more,
        "note": CACHES_NOTE if n else NO_CACHES,
        "notes": {},
        "count": n,
    }  # fmt: skip
    if grew is not None:
        card["sorts"].append({"text": GROWN, "page": "grown"})
        card["grown"] = [grown_row(f, home, pages) for f in grew[:CACHE_ROWS]]
        # this order's own words: the two facts, or that nothing grew
        card["notes"]["grown"] = GROWN_NOTE if grew else NOTHING_GREW
    return card


# ---- J5: a page per app -----------------------------------------------------------

TIME = "Time"
SPACE = "Space"
THIS_WEEK = "This week"
RAN = "Ran in all this week"  # M154: its full time, overlaps kept
# M163: the App page's period row, one period for the whole Time half; each
# the current one (the page is worked out in the background)
PERIOD_WORDS = {"today": "today", "week": "this week", "month": "this month",
                "year": "this year"}  # fmt: skip
PERIODS = ("today", "week", "month", "year")
WINDOW = "Last 90 days"
LAST = "Last opened"
SIZE = "Installed size"
CACHE = "Cache"
SETTINGS = "Settings"
NO_CACHE = "none found"
MORE = "and {n} more in the report"
CLEAR = "Clear an app's cache ›"
KEEP = "Keep"
REMOVE = "Remove apps I don't use ›"
# the folders a page lists; the report has every one
PAGE_FOLDERS = 2
TIME_UNKNOWN = "Its time can't be told apart from another app's, so none is shown."
NO_APP_NOTE = (
    "No installed app matches this name exactly, so its size and folders are unknown."
)
NO_PACKAGE = "It was not installed as a package, so it has no installed size."
WEB_APP = "A web app: it lives inside its browser and has no folders of its own."


def page_id(kind, name):
    return f"{kind}:{name}"


def time_part(t):
    known = t.get("time") == "known"
    return {
        "title": TIME,
        "rows": [
            {"label": THIS_WEEK, "value": t["week_text"]},
            {
                "label": RAN,
                "value": t.get("ran_week_text", UNKNOWN),
                "sub": t.get("ran_how_text", ""),
            },
            {"label": WINDOW, "value": t["window_text"]},
            {"label": LAST, "value": t["last_text"]},
        ],
        "note": "" if known else TIME_UNKNOWN,
    }


def times_part(t):
    """{period: the time part for it} (M163): the app's time in the period,
    its full time with what it did (its tags, M162), the last 90 days and
    when last opened. None of it is known while the app's time is not."""
    known = t.get("time") == "known"
    out = {}
    for kind in PERIODS:
        p = (t.get("periods") or {}).get(kind) if known else None
        words = PERIOD_WORDS[kind]
        out[kind] = {
            "title": TIME,
            "rows": [
                {"label": words[0].upper() + words[1:], "value": p["used_text"] if p else UNKNOWN},
                {"label": "Ran in all " + words, "value": p["ran_text"] if p else UNKNOWN,
                 "sub": p["tags_text"] if p else ""},
                {"label": WINDOW, "value": t["window_text"]},
                {"label": LAST, "value": t["last_text"]},
            ],
            "note": "" if known else TIME_UNKNOWN,
        }  # fmt: skip
    return out


def size_row(app, sizes):
    """The app's installed size: its one package's own files, exact, or why
    there is none."""
    packages = app["packages"]
    if app["kind"] != "package" or len(packages) != 1:
        return {"label": SIZE, "value": UNKNOWN, "sub": ""}
    size = sizes(packages[0])
    return {"label": SIZE, "sub": f"package {packages[0]}",
            "value": units.fine_size(size) if size is not None else UNKNOWN}  # fmt: skip


def settings_folders(apps, config):
    """{app id: [its settings folders]}: the folders directly in ~/.config whose
    name is an id exactly one app declares (J1's rule). Listed, never sized:
    the Space half measures no settings folder, and nothing offers to clear one."""
    one, _ = owners(apps)
    try:
        found = sorted(os.listdir(config))
    except OSError:
        return {}
    out = {}
    for name in found:
        path = os.path.join(config, name)
        if name.lower() in one and os.path.isdir(path) and not os.path.islink(path):
            out.setdefault(one[name.lower()], []).append(path)
    return out


def space_part(app, folders, sizes, settings=None):
    """The Space half of a page: for a matched app, its package's size and the
    cache folders it owns; with no app, unknown and why."""
    if app is None:
        return {"title": SPACE, "rows": [{"label": SIZE, "value": UNKNOWN, "sub": ""},
                                         {"label": CACHE, "value": UNKNOWN, "sub": ""}],
                "note": NO_APP_NOTE}  # fmt: skip
    rows = [size_row(app, sizes)]
    mine = [f for f in folders if f["app"] == app["id"]]
    for f in mine[:PAGE_FOLDERS]:
        rows.append(
            {"label": CACHE, "value": f["size_text"], "sub": names.shown(f["path"]),
             "open": open_in_disktree(f["path"])}
        )  # fmt: skip
    if not mine:
        rows.append({"label": CACHE, "value": NO_CACHE, "sub": ""})
    for path in ((settings or {}).get(app["id"]) or [])[:1]:
        rows.append(
            {"label": SETTINGS, "value": NOT_MEASURED, "sub": names.shown(path),
             "open": open_in_disktree(path)}
        )  # fmt: skip
    note = ""
    if len(mine) > PAGE_FOLDERS:
        note = MORE.format(n=len(mine) - PAGE_FOLDERS)
    elif app["kind"] == "webapp":
        note = WEB_APP
    elif app["kind"] != "package":
        note = NO_PACKAGE
    return {"title": SPACE, "rows": rows, "note": note}


def actions(pid, app, folders, offered):
    """What can be done from the page, each only where it can be carried out:
    its cache cleared through the agent when it owns a folder; Keep and Remove
    when Unused apps offers it."""
    out = []
    if app and any(f["app"] == app["id"] for f in folders):
        out.append({"text": CLEAR, "verb": "ask-app", "arg": pid})
    if app and app.get("unused_key") in offered:
        out.append({"text": KEEP, "verb": "keep", "arg": app["unused_key"]})
        out.append({"text": REMOVE, "verb": "ask-unused", "arg": ""})
    return out


def page(pid, title, time, app, folders, sizes, offered, settings=None):
    return {"id": pid, "title": title, "time": time_part(time), "times": times_part(time),
            "space": space_part(app, folders, sizes, settings),
            "actions": actions(pid, app, folders, offered)}  # fmt: skip


def rows_named(labels, name):
    """The Time rows that carry a name. More than one (two programs whose
    launchers say the same) and the name is no one's page: a click on it
    could not say which row was meant (M214)."""
    return [r for r in labels if isinstance(r, dict) and r.get("name") == name]


def pages_of(apps, labels, folders, sizes, offered, settings=None):
    """({page id: page}, {"names": {a Time row's name: page id}, "unused":
    {an Unused apps key: page id}}). A name's page is its own keys' time with
    the app those keys certainly are, where one row carries the name; an app
    Unused apps can offer has a page of its own, since it has no time row to
    come from."""
    by_id = {a["id"]: a for a in apps}
    pages, by_name, by_unused = {}, {}, {}
    for row in labels:
        if len(rows_named(labels, row["name"])) != 1:
            continue
        pid = page_id("name", row["name"])
        pages[pid] = page(pid, row["name"], row, by_id.get(row["app"]), folders, sizes,
                          offered, settings)  # fmt: skip
        by_name[row["name"]] = pid
    shared = {}
    for a in apps:
        if a.get("unused_key"):
            shared.setdefault(a["unused_key"], []).append(a)
    for key, members in shared.items():
        if len(members) != 1:
            continue  # a package of several apps is not one app's page
        a = members[0]
        pid = page_id("app", a["id"])
        pages[pid] = page(pid, a["name"], a, a, folders, sizes, offered, settings)
        by_unused[key] = pid
    # an app that owns a cache folder has a page too: the cache list's way in
    for a in apps:
        pid = page_id("app", a["id"])
        if pid not in pages and any(f["app"] == a["id"] for f in folders):
            pages[pid] = page(pid, a["name"], a, a, folders, sizes, offered, settings)
    return pages, {"names": by_name, "unused": by_unused}


def offered_keys():
    """The keys Unused apps offers now (its stored result), for Keep and Remove."""
    try:
        with open(unused_store.store_path(), encoding="utf-8") as f:
            rows = (json.load(f).get("card") or {}).get("rows") or []
    except (OSError, UnicodeDecodeError, ValueError, AttributeError):
        return set()
    return {r.get("key") for r in rows if isinstance(r, dict)}


def app_of(pid):
    """The app id a page's "Clear an app's cache ›" is for, or None when
    that page has no folder to clear. The page then starts the planned task
    with that app (run 7e, item 26): its plan is written before the AI
    opens, and its moves are on the AI's exact list."""
    doc = stored() or {}
    one = (doc.get("pages") or {}).get(pid)
    if not one or not any(a["verb"] == "ask-app" for a in one["actions"]):
        return None
    app_id = next((a["id"] for a in doc.get("apps", [])
                   if pid in (page_id("app", a["id"]),)), None)  # fmt: skip
    if app_id is None:
        # a name's page is one row's: a store from before M214 may still
        # hold one that two rows shared
        name = pid.partition(":")[2] if pid.startswith("name:") else None
        rows = rows_named(doc.get("labels") or [], name)
        app_id = rows[0].get("app") if len(rows) == 1 else None
    if not app_id or not any(f["app"] == app_id for f in doc.get("folders", [])):
        return None
    return app_id


# ---- the report's section ---------------------------------------------------------


def code(text):
    return unused_store.code(text)


def cell(text):
    return text.replace("|", "\\|")


def report_lines(folders, detail=FULL):
    if detail == TOTALS:
        # the disk part named no folder: neither does this one, and it
        # points at no command that would (M199)
        return [HEADING, "", TOTALS_NOTE]
    lines = [HEADING, "", INTRO, ""]
    if not folders:
        return [*lines, "No cache folder is offered by the disk part right now."]
    lines += ["| Cache folder | Takes | Frees | App | Last opened | Last 90 days | This week |",
              "|---|---|---|---|---|---|---|"]  # fmt: skip
    for f in folders:
        who = code(f["app_name"]) if f["app"] else f"{UNKNOWN} ({f['why']})"
        lines.append("| " + " | ".join(cell(x) for x in (
            code(names.shown(f["path"])), f["size_text"], f["frees_text"], who,
            f["last_text"],
            f["window_text"], f["week_text"])) + " |")  # fmt: skip
    return lines


# ---- the stored document ----------------------------------------------------------


def unavailable(why, today):
    note = f"Apps: left out ({why})."
    return {"schema": SCHEMA, "state": "unavailable", "note": note,
            "as_of": today.isoformat(), "window_days": 0, "apps": [], "labels": [],
            "by_size": [], "installed_lately": [],
            "folders": [], "pages": {}, "links": {"names": {}, "unused": {}},
            "caches": None, "report_lines": []}  # fmt: skip


WHY_NOT = {
    "omarchy-required": "Omarchy needs it{needed}.",
    "required-by-package": "Another package on this computer needs it{required_by}.",
    "no-removal-command": "It was not installed as a package or a web app, so no one "
                          "command removes it.",
    "several-packages": "It comes from more than one package.",
    "several-launchers": "It has more than one launcher.",
    "unusual-name": "Its name has characters a command cannot carry safely.",
    "package-unknown": "Worldpoint could not look its package up.",
    "removes-another-app": "Removing it would also remove another app that came with it.",
}  # fmt: skip
CAN_GO = "Nothing else on this computer needs it: it could be removed."
CANNOT_TELL = "Worldpoint cannot tell exactly what would be removed."


def why_not(app):
    """Why an app's one command could not remove it, in plain sentences: one
    for each reason the Time half gives (M93)."""
    named = {
        "needed": "".join(f" ({n})" for n in (app.get("needed") or [])[:1]),
        "required_by": " (" + ", ".join((app.get("required_by") or [])[:3]) + ")"
        if app.get("required_by") else "",
    }  # fmt: skip
    reasons = [WHY_NOT[r].format(**named) for r in app.get("removal_blockers") or []
               if r in WHY_NOT]  # fmt: skip
    return " ".join(reasons or [CANNOT_TELL])


def removal_text(app):
    """Whether the app could be removed, in a sentence ("" where the Time
    half did not say: an engine from before it could)."""
    if "removable" not in app:
        return ""
    return CAN_GO if app["removable"] else why_not(app)


def sized(apps, folders, sizes):
    """Each app with what it takes (M95): its one package's installed size,
    exact or unknown, and its own cache folders' sizes together, in bytes
    and in words; and whether it could be removed, in a sentence."""
    by_path = {f["path"]: f["size_bytes"] for f in folders}
    out = []
    for a in apps:
        one = a["kind"] == "package" and len(a["packages"]) == 1
        size = sizes(a["packages"][0]) if one else None
        caches = [by_path.get(p) for p in a.get("folders") or []]
        cache = sum(caches) if caches and None not in caches else None
        out.append(dict(
            a, size_bytes=size, size_text=units.fine_size(size) if size is not None else UNKNOWN,
            cache_bytes=cache,
            cache_text=units.fine_size(cache) if cache is not None
            else (NOT_MEASURED if caches else "none found"),
            removal_text=removal_text(a)))  # fmt: skip
    return out


def apps_by_size(apps):
    """The apps by installed size, largest first, each with its use beside
    it; the ones whose size is unknown after them, by name."""

    def row(a):
        return {"id": a["id"], "name": a["name"], "size_bytes": a["size_bytes"],
                "size_text": a["size_text"], "cache_text": a["cache_text"],
                "last_text": a["last_text"], "window_text": a["window_text"]}  # fmt: skip

    known = sorted((a for a in apps if a["size_bytes"] is not None),
                   key=lambda a: (-a["size_bytes"], a["name"].lower(), a["id"]))  # fmt: skip
    rest = sorted((a for a in apps if a["size_bytes"] is None),
                  key=lambda a: (a["name"].lower(), a["id"]))  # fmt: skip
    return [row(a) for a in known + rest]


def installed_lately(apps):
    """The apps whose install day is known, newest first, each with its
    size and last use beside it."""
    dated = sorted((a for a in apps if a.get("installed_day")),
                   key=lambda a: (a["installed_day"], a["name"].lower(), a["id"]))  # fmt: skip
    return [{"id": a["id"], "name": a["name"], "installed_day": a["installed_day"],
             "installed_text": a["installed_text"], "size_text": a["size_text"],
             "last_text": a["last_text"]} for a in dated[::-1]]  # fmt: skip


def build(apps_doc, rows, today, scans=None):
    apps, folders = join(apps_doc["apps"], rows)
    # a package's size is asked for once, here and for its page
    known = {}

    def sizes(package):
        if package not in known:
            known[package] = unused_store.package_size(package)
        return known[package]

    apps = sized(apps, folders, sizes)
    measured_at = rows.get("measured_at")
    base = baseline(scans or {}, measured_at, week_began(today))
    grew = grown(folders, base) if base is not None else None
    labels = apps_doc.get("labels") or []
    detail = TOTALS if rows.get("detail") == TOTALS else FULL
    config = os.path.join(os.path.expanduser("~"), ".config")
    pages, links = pages_of(apps, labels, folders, sizes, offered_keys(),
                            settings_folders(apps, config))  # fmt: skip
    return {
        "schema": SCHEMA,
        "state": "ok",
        "note": "",
        "as_of": today.isoformat(),
        "window_days": apps_doc.get("window_days", 0),
        "apps": apps,
        "by_size": apps_by_size(apps),
        "installed_lately": installed_lately(apps),
        "labels": labels,
        "folders": folders,
        "pages": pages,
        "links": links,
        "caches": caches_card(folders, os.path.expanduser("~"), pages, grew),
        # the report's detail it was joined under (D127): a reader holds a
        # join with names back while the report is totals only (M199)
        "detail": detail,
        "report_lines": report_lines(folders, detail)
        + (growth_lines(grew or [], grew is not None) if detail == FULL else []),
    }


def compute():
    """Work it out and store it; True when apps.json changed."""
    today = datetime.datetime.now().astimezone().date()
    apps_doc, why = apps_of_engine()
    rows, why_rows = (None, "") if apps_doc is None else space_rows()
    if apps_doc is None or rows is None:
        doc = unavailable(why or why_rows, today)
    else:
        # this scan's measured sizes join the record first: next week's baseline
        _, folders = join(apps_doc["apps"], rows)
        scans = with_scan(read_sizes(), rows.get("measured_at"), folders)
        unused_store.write_private(
            sizes_path(),
            json.dumps({"schema": SCHEMA, "kind": SIZES_KIND,
                        "scans": {str(t): scans[t] for t in sorted(scans)}},
                       indent=1, ensure_ascii=False) + "\n",
        )  # fmt: skip
        doc = build(apps_doc, rows, today, scans)
    return unused_store.write_private(
        store_path(), json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )


def stored():
    """The stored document, or None."""
    try:
        with open(store_path(), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def detail_now():
    """TOTALS while the report for an AI names no folder (D127), else FULL:
    by the setting the last tick stored, read as the Space report reads it."""
    import disk_space

    return TOTALS if disk_space.stored_settings()["totals_only"] else FULL


def handed(doc, detail):
    """The stored join as it may be printed now (M199). One worked out with
    names is held back whole while the report is totals only, as not worked
    out: the tick that stored the setting started the join again, and until
    that has run no print of it names a folder the report would not. Every
    other document is as stored."""
    if not isinstance(doc, dict) or detail != TOTALS:
        return doc
    if doc.get("state") != "ok" or doc.get("detail") == TOTALS:
        return doc
    return unavailable(HELD_BACK, datetime.datetime.now().astimezone().date())


def main(argv):
    verb = argv[1] if len(argv) > 1 else ""
    if verb == "compute":
        if standins.refuses("work out which app each folder belongs to"):
            return 3
        return 0 if compute() else 4
    if verb == "report":
        doc = handed(stored(), detail_now())
        lines = (doc or {}).get("report_lines") or [
            HEADING,
            "",
            (doc or {}).get("note") or NOT_YET,
        ]
        print("\n".join(lines))
        return 0
    if verb == "show":
        doc = handed(stored(), detail_now())
        doc = doc or {"schema": SCHEMA, "state": "unavailable", "note": NOT_YET}
        # a Time row's name is kept as it is, to be looked up: printed, what
        # nobody can see in it is an escape (M190)
        print(names.json_text(doc))
        return 0
    if verb == "app-of" and len(argv) == 3:
        app_id = app_of(argv[2])
        if app_id is None:
            return 1
        print(app_id)
        return 0
    print("usage: apps_store.py compute | report | show | app-of PAGE", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
