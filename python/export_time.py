#!/usr/bin/env python3
"""export_time.py: screen time as a spreadsheet, days by apps (M80), and the
ledger's stretches as a second one (M154).

    export_time.py          the days' CSV on stdout
    export_time.py --runs   the ledger's CSV on stdout: one row per stretch of
                            minutes that went to one thing, oldest first
    export_time.py --has-runs   exit 0 when the ledger has a day, else 1

One row per recorded day, oldest first: the day, its total, then one column
per app in minutes, largest app first. A day's total can be more than its
apps together: time no app is named for (an archived day's remainder) is in
the total alone. Minutes are exact to a tenth; nothing is rounded up. The
names are the card's own (names.json): a renamed app has its label, and apps
under one label share a column. Hidden apps keep a column: this is the
user's own record. It only reads; bin/worldpoint writes the file.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import minute_ledger as ledger
import screen_time as clock

# what a stretch went to, in the Ledger page's words (python/ledger_view.py)
WHAT = {"by_you": "Active, by you", "playing": "Active, playing", "agent": "On its own, agents",
        "busy": "On its own, busy", "idle": "Idle", "paused": "Paused",
        "not_recorded": "Not recorded", "asleep": "Asleep or off"}  # fmt: skip


def minutes(ms):
    """Minutes to a tenth, cut, never rounded up: 59,999 ms is 0.9."""
    return f"{ms // 6000 / 10:.1f}"


def plain(text):
    """A cell a spreadsheet will not run: a leading = + - or @ is quoted."""
    return "'" + text if text and text[0] in "=+-@\t\r" else text


def table(days, label):
    """(header, rows) for the recorded days; `label` maps a stored key to
    the name shown."""
    totals, by_day = {}, {}
    for day, rec in sorted(days.items()):
        named = {}
        for key, ms in rec["apps"].items():
            named[label(key)] = named.get(label(key), 0) + ms
        by_day[day] = (rec["total"], named)
        for name, ms in named.items():
            totals[name] = totals.get(name, 0) + ms
    apps = sorted(totals, key=lambda n: (-totals[n], n))
    header = ["Day", "Total (min)", *(plain(f"{n} (min)") for n in apps)]
    rows = [[day, minutes(total), *(minutes(named.get(n, 0)) for n in apps)]
            for day, (total, named) in by_day.items()]  # fmt: skip
    return header, rows


def runs_table(docs, label):
    """(header, rows): each stored stretch, the day's open one included. A
    stretch's names are the apps its minutes were credited to, with their
    minutes, largest first."""
    header = ["Day", "From", "To", "Minutes", "What", "Went to"]
    rows = []
    for day, doc in docs:
        stretches = doc["runs"] + (
            [doc["open"]] if isinstance(doc.get("open"), dict) else []
        )
        for run in sorted(stretches, key=lambda r: r["t0"]):
            named = {}
            for key, secs in (run.get("credit") or {}).items():
                named[label(key)] = named.get(label(key), 0) + secs * 1000
            went = "; ".join(f"{n} {minutes(ms)}" for n, ms in sorted(named.items(), key=lambda x: (-x[1], x[0])))  # fmt: skip
            rows.append([day, ledger.clock_text(run["t0"]), ledger.clock_text(run["t1"]),
                         minutes((run["t1"] - run["t0"]) * 1000),
                         WHAT.get(run.get("label"), ""), plain(went)])  # fmt: skip
    return header, rows


def ledger_docs():
    out = []
    for day in ledger.day_files():
        doc = ledger.load_day(day)
        if doc is not None:
            out.append((day, doc))
    return out


def main(history=None, names=None, out=None, runs=False):
    hist, state = clock.load_history(history or clock.DEFAULT_HISTORY)
    if hist is None or not hist["days"]:
        print(f"export: no screen time is recorded yet ({state})", file=sys.stderr)
        return 1
    labels = clock.Names(
        *clock.load_names(names or clock.DEFAULT_NAMES), clock.stored_keys(hist)
    )
    if runs:
        header, rows = runs_table(ledger_docs(), labels.label)
    else:
        header, rows = table(hist["days"], labels.label)
    writer = csv.writer(out or sys.stdout, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--has-runs"]:
        sys.exit(0 if ledger_docs() else 1)
    sys.exit(main(runs=sys.argv[1:] == ["--runs"]))
