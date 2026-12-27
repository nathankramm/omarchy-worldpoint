"""apps.py: one app, both halves. It only reads.

The bridge between Time and Space (Worldpoint's own; the v1 additions' 1 and
6): for each app, its screen time, its package and its folders, so that "what
can I clear that I won't miss?" has an answer. `screen_time.py apps --json`
calls document() with the engine itself, as it calls unused_apps.section().

AN APP is unused_apps.py's: one program, with the launchers that start it,
its ids, its package and its status. Nothing here decides that again.

EACH LINK IS EXACT OR UNKNOWN, NEVER A GUESS:
  time     the stored keys the app's certain ids name, while its status is
           `matched`. `never-used`: no time, and that is known. `uncertain`
           and `shared-id`: unknown, since the history cannot speak for it.
  package  the package that owns its launcher file (unused_apps.py). A web
           app and a hand-made launcher have none.
  folders  a folder is an app's when its name is, ignoring case, an id the
           app declares for itself: its launcher file's id or its window
           class, and when no other app declares that id too. A folder two
           apps could own is nobody's. A name that only starts the same, or
           holds it, is not a match ("code" is not "code-oss"). The command
           a launcher runs is not an id: on the test laptop the command `claude` (a
           terminal program) would have claimed ~/.config/Claude, which is
           another app's. A web app has no folder of its own: it lives in
           its browser's.

NAMES ARE DATA: every name a launcher file wrote is shown() before it leaves.
"""

import datetime

WINDOW_DAYS = 90
SCHEMA = 1
UNKNOWN = "unknown"
# an app never seen open: true only since the history began, so it says so
NOT_SINCE = "not opened since {day}"
NO_HISTORY = "no history yet"
EMPTY = {"schema": SCHEMA, "state": "unavailable", "note": "", "as_of": "",
         "window_days": WINDOW_DAYS, "apps": [], "labels": []}  # fmt: skip


def unavailable(reason):
    return dict(EMPTY, note=f"Apps: left out ({reason}).")


def program_of(app):
    return app["launchers"][0]["program"]


def folder_names(app):
    """The names a folder of this app's own may carry, lowercase: the ids it
    declares, its launcher files' ids and its window classes. Never the
    command it runs (a guess: another program may share the word). None for
    a web app (its data is its browser's) or an entry that runs no program
    of its own."""
    program = program_of(app)
    if app["kind"] == "webapp" or program.startswith(("web ", "entry ")):
        return []
    names = set()
    for la in app["launchers"]:
        names.add(la["fid"])
        if la["wm"]:
            names.add(la["wm"])
    return sorted({n.lower() for n in names if folder_name(n)})


def folder_name(name):
    """Whether `name` can be one folder's own name."""
    return bool(name) and "/" not in name and name not in (".", "..")


def owners(apps):
    """{folder name: the one app's id that has it}. A name two apps have is
    left out: nobody's, never the first one's."""
    seen = {}
    for app in apps:
        for name in app["folder_names"]:
            seen.setdefault(name, set()).add(app["id"])
    return {name: next(iter(ids)) for name, ids in seen.items() if len(ids) == 1}


def week_start(today):
    return today - datetime.timedelta(days=today.weekday())


def first_day(days, today):
    """The first day, up to today, that names any app: before it the history
    says nothing about which app was open."""
    named = [d for d, rec in days.items() if rec["apps"] and d <= today.isoformat()]
    return datetime.date.fromisoformat(min(named)) if named else None


def never_text(engine, days, today):
    first = first_day(days, today)
    if first is None:
        return NO_HISTORY
    return NOT_SINCE.format(day=engine.short_date(first, today))


def time_of(engine, app, days, today):
    """The app's time, or unknown: this week (Monday on, as the card's Week),
    the last WINDOW_DAYS days with today, and the last day it was open."""
    if app["status"] not in ("matched", "never-used"):
        return {"time": UNKNOWN, "week_ms": None, "week_text": UNKNOWN,
                "window_ms": None, "window_text": UNKNOWN, "last_day": "",
                "last_text": UNKNOWN, "ran_week_ms": None, "ran_week_text": UNKNOWN,
                "ran_how_text": "", "periods": {}}  # fmt: skip
    keys = app["sure"] if app["status"] == "matched" else set()
    return figures(engine, keys, days, today)


def figures(engine, keys, days, today):
    """The time of these stored keys together: this week, the window, the last
    day any of them was seen. Seen is time in front, or a place in that
    day's ledger (open or at work with no minute in front, M184): the same
    keys unused_apps.py judges use by, so the page and the list agree."""
    monday = week_start(today).isoformat()
    first = (today - datetime.timedelta(days=WINDOW_DAYS - 1)).isoformat()
    now = today.isoformat()
    week = window = 0
    last = ""
    for day, rec in days.items():
        if day > now:
            continue
        ms = sum(engine.as_ms(rec["apps"].get(k)) for k in keys)
        if ms <= 0 and not set(keys) & set(engine.ledger_view.ran_keys(rec)):
            continue
        last = max(last, day)
        if day >= first:
            window += ms
        if day >= monday:
            week += ms
    ran, how, ledger = ran_this_week(keys, days, monday, now)
    return {
        "periods": periods_of(engine, keys, days, today),
        "time": "known",
        "ran_week_ms": ran if ledger else None,
        "ran_week_text": engine.fmt(ran) if ledger else NO_LEDGER,
        "ran_how_text": how_text(how),
        "week_ms": week,
        "week_text": engine.fmt(week),
        "window_ms": window,
        "window_text": engine.fmt(window),
        "last_day": last,
        "last_text": engine.short_date(datetime.date.fromisoformat(last), today)
        if last
        else never_text(engine, days, today),
    }


NO_LEDGER = "no ledger yet"
HOW_WORDS = {
    "front": "in front",
    "worked": "worked",
    "played": "played",
    "busy": "busy",
}
HOW_ORDER = ("worked", "played", "busy", "front")


def how_text(how):
    """What the app did, in the Ledger page's words and order (M154)."""
    return " · ".join(HOW_WORDS[h] for h in HOW_ORDER if h in how)


def period_starts(today):
    """Where each of the Time half's current periods begins: today, this
    week (Monday on), this month, this year (M163)."""
    return {"today": today, "week": week_start(today), "month": today.replace(day=1),
            "year": today.replace(month=1, day=1)}  # fmt: skip


def periods_of(engine, keys, days, today):
    """{period: its figures} for the App page's Day · Week · Month · Year
    (M163): the keys' credit ("used", the card's time), their full time in
    the ledger and its tags, each with its own minutes (M162). Only the
    current period of each: an App page is worked out in the background."""
    now = today.isoformat()
    out = {}
    for kind, start in period_starts(today).items():
        first = start.isoformat()
        used = sum(engine.as_ms(rec["apps"].get(k)) for day, rec in days.items()
                   if first <= day <= now for k in keys)  # fmt: skip
        ran, tags, ledger = ran_in_period(keys, days, first, now)
        out[kind] = {"used_ms": used, "used_text": engine.fmt(used),
                     "ran_ms": ran if ledger else None,
                     "ran_text": engine.fmt(ran) if ledger else NO_LEDGER,
                     # "used" says the page's own figure for the period
                     "tags_text": engine.ledger_view.tags_text(tags, engine.fmt, engine.fmt(used))}  # fmt: skip
    return out


def ran_in_period(keys, days, first, now):
    """(ms, {tag: ms}, whether any day of it has a ledger): the keys' full
    time from the days' ledger blocks, overlaps kept, and their tags."""
    ms, tags, ledger = 0, {}, False
    for day, rec in days.items():
        block = rec.get("ledger") if isinstance(rec, dict) else None
        if not (first <= day <= now and isinstance(block, dict)):
            continue
        ledger = True
        for k in keys:
            entry = (block.get("ran") or {}).get(k)
            if not (isinstance(entry, dict) and isinstance(entry.get("ms"), int)):
                continue
            ms += entry["ms"]
            for tag, v in (entry.get("tags") or {}).items():
                if isinstance(v, int) and v > 0:
                    tags[tag] = tags.get(tag, 0) + v
    return ms, tags, ledger


def ran_this_week(keys, days, monday, now):
    """(ms, what it did, whether any day this week has a ledger): the keys'
    full time this week from the days' ledger blocks, overlaps kept (M154):
    the App page's "ran in all" beside its card time."""
    ms, how, ledger = 0, set(), False
    for day, rec in days.items():
        block = rec.get("ledger") if isinstance(rec, dict) else None
        if not (monday <= day <= now and isinstance(block, dict)):
            continue
        ledger = True
        for k in keys:
            entry = (block.get("ran") or {}).get(k)
            if isinstance(entry, dict) and isinstance(entry.get("ms"), int):
                ms += entry["ms"]
                how |= set(entry.get("how") or ())
    return ms, how, ledger


def unused_key(app):
    """The key Unused apps would offer this app under (unused_store.py): its
    package, or a web app's launcher name. "" when it could never be offered
    as one thing (no package, or more than one)."""
    if app["kind"] == "webapp":
        return "webapp:" + app["remove_name"]
    if app["kind"] == "package" and len(app["packages"]) == 1:
        return "package:" + app["packages"][0]
    return ""


def row_app(apps, keys):
    """The one app a Time row is (M150), or None: exactly one matched app
    has keys of its own under the row, and no other app has, or may have, any
    key there. A key no app claims (an extension's window, a second window
    of the app's that shares its name) takes nothing away: the row is still
    that app's. A matched app shares no key with another (that is
    "shared-id"), so a row that linked when all its keys had to be one
    app's still links, to the same app."""
    own = [a for a in apps if a["status"] == "matched" and keys & a["sure"]]
    if len(own) != 1:
        return None
    others = [a for a in apps if a is not own[0] and keys & a["claims"]]
    return None if others else own[0]


def labels(engine, module, names, apps, days, today):
    """One row per name the Time card shows (the page per app's way in from a
    Day, Week, Month or Year row): every stored key under that name, their
    time together, and the one app the row is (row_app); else "", which the
    page says as unknown. The name is the card's own, unescaped: it is
    looked up, never printed from here."""
    groups = {}
    for rec in days.values():
        for key in rec["apps"]:
            # one app is one row, whichever of its keys (M172)
            groups.setdefault(names.group(key), set()).add(key)
    out = []
    named = sorted((names.label(min(keys)), sorted(keys)) for keys in groups.values())
    for label, keys in named:
        app = row_app(apps, set(keys))
        out.append({
            "name": label,
            "keys": sorted(keys),
            "app": module.shown(program_of(app)) if app else "",
            **figures(engine, keys, days, today),
        })  # fmt: skip
    return out


def installed(engine, app, today):
    """When the app was installed: the day of its one package's last
    "installed" line in pacman's log (unused_apps.py), or unknown. Exact or
    unknown, never a guess."""
    day = app.get("installed")
    return {
        "installed_day": day.isoformat() if day else "",
        "installed_text": engine.short_date(day, today) if day else UNKNOWN,
    }


def removal(module, app):
    """Whether the app's one command could remove it, however much it is
    used (M93): unused_apps.py's own checks, the ones that do not depend on
    use. `removal_blockers` names each reason; the names beside them are
    what Omarchy's part is, which packages need it, and which other apps
    come in the same package and would go with it."""
    shown = module.shown
    return {
        "removable": bool(unused_key(app)) and not app["removal"],
        "removal_blockers": list(app["removal"]),
        "needed": [shown(n) for n in app["needed"]],
        "required_by": [shown(n) for n in app["required_by"]],
        "shares_package": [shown(n) for n in app["shares_package"]],
    }


def row(engine, module, app, days, today):
    shown = module.shown
    return {
        "id": shown(program_of(app)),
        "name": shown(app["names"][0]),
        "names": [shown(n) for n in app["names"]],
        "kind": app["kind"],
        "packages": [shown(p) for p in app["packages"]],
        "visible": app["visible"],
        "status": app["status"],
        "keys": [shown(k) for k in sorted(app["sure"])] if app["status"] == "matched" else [],
        "folder_names": folder_names(app),
        "unused_key": unused_key(app),
        **removal(module, app),
        **installed(engine, app, today),
        **time_of(engine, app, days, today),
    }  # fmt: skip


def document(engine, module, days, today, ignored, names=None):
    """The apps document. It never raises: whatever is missing, one line says
    why this part is not there. `module`: unused_apps.py, loaded by the
    engine; `ignored`: names.json's ignore list, or None when it is unreadable;
    `names`: the engine's Names, for the card's own name of each stored key."""
    if module is None:
        return unavailable("a file of the plugin is missing")
    if ignored is None:
        return unavailable("names.json could not be read")
    try:
        apps = module.table(engine, days, today, ignored)
        rows = [row(engine, module, a, days, today) for a in apps]
        named = labels(engine, module, names, apps, days, today) if names else []
    except module.Unavailable as err:
        return unavailable(str(err))
    except module.FAILURES:
        return unavailable("it could not be worked out on this computer")
    return dict(EMPTY, state="ok", as_of=today.isoformat(), apps=rows, labels=named)
