#!/usr/bin/env python3
"""export_time.py: screen time as one spreadsheet, days by apps (M80).

    export_time.py     the CSV on stdout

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

import screen_time as clock


def minutes(ms):
    """Minutes to a tenth, cut, never rounded up: 59,999 ms is 0.9."""
    return f"{ms // 6000 / 10:.1f}"


def plain(text):
    """A cell a spreadsheet will not run: a leading = + - or @ is quoted."""
    return "'" + text if text[:1] in "=+-@\t\r" else text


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


def main(history=None, names=None, out=None):
    hist, state = clock.load_history(history or clock.DEFAULT_HISTORY)
    if hist is None or not hist["days"]:
        print(f"export: no screen time is recorded yet ({state})", file=sys.stderr)
        return 1
    labels = clock.Names(
        *clock.load_names(names or clock.DEFAULT_NAMES), clock.stored_keys(hist)
    )
    header, rows = table(hist["days"], labels.label)
    writer = csv.writer(out or sys.stdout, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
