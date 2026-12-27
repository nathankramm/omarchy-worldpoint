#!/usr/bin/env python3
"""fit.py: whether something of a size the user names fits on the disk (M99).

    fit.py [SIZE ...]    the Space report's JSON on stdin; SIZE as people say
                         it: "50 GB", "50GB", "50 gigs", "1.5 TB", "700 MB"

It prints one JSON document for `worldpoint fit`: the verdict as one plain
sentence to quote, what would be left free in whole GB, and the first
warning line it would cross. With no size it prints the one question the
task asks, with the most that fits. Worldpoint does the subtraction, so the
user's AI only quotes. Read only: it writes no file and runs no command.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

SCHEMA = 1
GB = 10**9
# every way of saying a unit this reads, and what it is in bytes; a box or
# a download page says GB (10^9), a few programs say GiB (2^30)
UNITS = {
    "b": ("bytes", 1), "byte": ("bytes", 1), "bytes": ("bytes", 1),
    "k": ("KB", 10**3), "kb": ("KB", 10**3), "kilobytes": ("KB", 10**3),
    "m": ("MB", 10**6), "mb": ("MB", 10**6), "meg": ("MB", 10**6),
    "megs": ("MB", 10**6), "megabyte": ("MB", 10**6), "megabytes": ("MB", 10**6),
    "g": ("GB", GB), "gb": ("GB", GB), "gig": ("GB", GB), "gigs": ("GB", GB),
    "gigabyte": ("GB", GB), "gigabytes": ("GB", GB),
    "t": ("TB", 10**12), "tb": ("TB", 10**12), "terabyte": ("TB", 10**12),
    "terabytes": ("TB", 10**12),
    "kib": ("KiB", 2**10), "mib": ("MiB", 2**20), "gib": ("GiB", 2**30),
    "tib": ("TiB", 2**40),
}  # fmt: skip
SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*([a-z]*)")
# the lines below which Worldpoint warns, most serious first: the setting
# that holds each, and its name on the card
LINES = (("critical", "Critical"), ("low", "Low"), ("watch", "Watch"))
SOON_DAYS = 30
ASK = (
    "How big is it? Download pages usually show the size in GB. You have room for "
    "up to {room}."
)
NO_SIZE = "Worldpoint could not read a size in that. Say it like 50 GB or 700 MB."
NOT_MEASURED = "Free space has not been measured yet, so Worldpoint cannot tell."
TOO_BIG = "No. You can add up to {room} and keep room for Omarchy's updates."
NO_ROOM = "No. There is no room to add anything and keep room for Omarchy's updates."
UNDER_LINE = (
    "It fits, but it leaves {left} free, under Worldpoint's {line} line. Free up "
    "space first, or expect a warning."
)
EASILY = "Yes, {size} fits easily. You'd still have about {left} free."
FITS = "Yes, {size} fits. You'd still have about {left} free."
SOON = (
    "At the rate space is being used, that would reach Worldpoint's {line} line in "
    "about {days}."
)


def parse_size(words):
    """(bytes, the size as the answer says it) from the user's words, or
    None. A number with no unit is taken as GB, the unit a download page
    uses; the answer then says "GB", so the user sees what was read."""
    text = " ".join(words).strip().lower().replace(",", "")
    found = SIZE.findall(text)
    if len(found) != 1:
        return None
    number, unit = found[0]
    named, scale = UNITS.get(unit or "gb", (None, 0))
    if named is None:
        return None
    size = int(float(number) * scale)
    if size <= 0:
        return None
    shown = number.rstrip("0").rstrip(".") if "." in number else number
    return size, f"{shown} {named}"


def whole_gb(size):
    """Whole GB, cut down: what is said to be left must really be left."""
    return f"{max(0, size) // GB} GB"


def days_text(days):
    return "1 day" if days == 1 else f"{days} days"


def keeps(report):
    """[(what stays free in bytes, its name)]: Omarchy's update room, then
    each warning line, as the report has them."""
    gate = (report.get("gate") or {}).get("line")
    out = [(gate, "updates")] if whole(gate) else []
    settings = report.get("settings") or {}
    for key, name in LINES:
        if whole(settings.get(key)):
            out.append((settings[key] * 2**30, name))
    return out


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def soon(report, avail, left, lines):
    """The sentence for a line the size would bring within a month at the
    rate free space is falling, else "": the nearest line still below what
    would be left. A line that comes within a month anyway is not the
    size's doing, and is not said here."""
    forecast = report.get("forecast") or {}
    per_day = forecast.get("per_day")
    if forecast.get("state") != "falling" or not isinstance(per_day, (int, float)):
        return ""
    if per_day >= 0:
        return ""
    under = [(line, name) for line, name in lines if line < left and name != "updates"]
    if not under:
        return ""
    line, name = max(under)
    days = int((left - line) / -per_day)
    if days > SOON_DAYS or (avail - line) / -per_day <= SOON_DAYS:
        return ""
    return SOON.format(line=name, days=days_text(max(1, days)))


def free_now(report):
    """Free space to answer for: what the engine read as it made the
    report (M255), else its newest sample's. The sample is up to 15
    minutes old, and a download running since then is not in it."""
    disk = report.get("disk") or {}
    now = disk.get("avail_now")
    return now if whole(now) else disk.get("avail")


def fit(report, words):
    avail = free_now(report)
    out = {"schema": SCHEMA, "state": "ok", "size_text": "", "fits": None,
           "left_free_text": "", "crosses": "", "answer": "", "soon": "",
           "question": ""}  # fmt: skip
    if not whole(avail):
        return dict(out, state="not-measured", answer=NOT_MEASURED)
    lines = keeps(report)
    gate = next((line for line, name in lines if name == "updates"), 0)
    room = whole_gb(avail - gate)
    if not words:
        return dict(out, state="no-size", question=ASK.format(room=room))
    parsed = parse_size(words)
    if parsed is None:
        return dict(
            out, state="no-size", answer=NO_SIZE, question=ASK.format(room=room)
        )
    size, size_text = parsed
    left = avail - size
    out.update(size_text=size_text, left_free_text=whole_gb(left))
    if left < gate:
        no = TOO_BIG.format(room=room) if avail - gate >= GB else NO_ROOM
        return dict(out, fits=False, crosses="updates", answer=no)
    # a line it would take free space below, which it is above now; the
    # most serious of them is the one named
    crossed = [
        name for line, name in lines if name != "updates" and left < line <= avail
    ]
    if crossed:
        return dict(out, fits=True, crosses=crossed[0],
                    answer=UNDER_LINE.format(left=whole_gb(left), line=crossed[0]))  # fmt: skip
    below = any(avail < line for line, name in lines if name != "updates")
    said = (FITS if below else EASILY).format(size=size_text, left=whole_gb(left))
    return dict(out, fits=True, answer=said, soon=soon(report, avail, left, lines))


def main(argv=None):
    words = sys.argv[1:] if argv is None else list(argv)
    try:
        report = json.loads(sys.stdin.read())
    except ValueError:
        print("fit: no Space report on stdin", file=sys.stderr)
        return 1
    print(json.dumps(fit(report if isinstance(report, dict) else {}, words)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
