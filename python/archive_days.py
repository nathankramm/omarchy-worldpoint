#!/usr/bin/env python3
"""archive_days.py: keep every day's per-app detail forever (TD20).

The tracker (qml/TimeService.qml) keeps 365 days in history.json, which it rewrites
every few seconds. Days that roll out of that window are handed to this script,
once, as ONE line of JSON on stdin:

    {"dir": "<archive dir>", "days": {"YYYY-MM-DD": {"total": ms, "apps": {...}, "hours": [24 x ms],
                                                   "ledger": {...}}}}

and merged into <dir>/<year>.json:

    {"schema": 1, "days": {"YYYY-MM-DD": {"total": ms, "apps": {...}, "hours"?, "ledger"?}}}

A day goes with its ledger block (M244): Awake, Idle, on its own and each
app's open and worked time are there and nowhere else in the record. A day
with no Active time is a day all the same when its block accounts for time:
the laptop slept through it, or only an agent worked.

Rules (the tracker removes a day from history.json only after this confirms it):
- a day is REPLACED, never added to, so running twice with the same day changes
  nothing (a crash after the archive write and before the history save is safe);
- each year file is written atomically: a temp file in the same directory,
  fsync, then a rename. A partial file never exists under the real name;
- the archive is private to the account: <dir> is made 0700 (an existing one
  loses its group and other bits), and
  each year file is 0600 from its first byte (the temp file is created 0600
  and fchmod'ed, whatever the umask);
- an unreadable or invalid year file is moved aside to <year>.json.corrupt-<epoch>,
  never overwritten, and a fresh one is started;
- the last stdout line is JSON: {"archived": [keys whose year file was written]}.
  Exit 0 when every year was written, 1 otherwise (the confirmed keys still count).

It reads nothing else and never touches history.json.
"""

import datetime
import json
import os
import re
import secrets
import stat
import sys
import time

# Run as `python3 -I` the script's folder is not on sys.path (Worldpoint M11).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Never write __pycache__ into the plugin folder (docs/space-decisions.md D39).
sys.dont_write_bytecode = True

import standins

DAY_KEY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_day_key(key):
    """A real calendar date as YYYY-MM-DD (the engine skips anything else)."""
    if not isinstance(key, str) or not DAY_KEY_RE.match(key):
        return False
    try:
        datetime.date.fromisoformat(key)
    except ValueError:
        return False
    return True


SCHEMA = 1


def clean_hours(h):
    """TD42: 24 non-negative ms totals by local hour, or None (a day without)."""
    if not isinstance(h, list) or len(h) != 24:
        return None
    if not all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in h
    ):
        return None
    return [int(v) for v in h]


def clean_ledger(block):
    """A day's ledger block, carried whole as the tick derived it: the engine
    cleans what it reads (ledger_view.clean_block), and a field a later
    version adds goes with the rest. None for what is no block: not an
    object, or one whose awake and asleep time are not whole numbers that
    account for some time."""
    if not isinstance(block, dict):
        return None
    spans = [block.get("awake"), block.get("asleep")]
    if not all(
        isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in spans
    ):
        return None
    return block if sum(spans) > 0 else None


def clean_day(rec):
    """{"total": int, "apps": {str: int}, "hours"?: [24 x int], "ledger"?} or
    None: what a tracked day can hold. Hours are kept when well-formed
    (TD42), and so is the ledger block (M244), with which a day of no
    Active time is still a day."""
    if not isinstance(rec, dict):
        return None
    apps = {}
    for k, v in (rec.get("apps") if isinstance(rec.get("apps"), dict) else {}).items():
        if isinstance(k, str) and k and isinstance(v, (int, float)) and v > 0:
            apps[k] = int(v)
    total = rec.get("total")
    total = int(total) if isinstance(total, (int, float)) and total > 0 else 0
    total = max(total, sum(apps.values()))
    ledger = clean_ledger(rec.get("ledger"))
    if total <= 0 and ledger is None:
        return None
    day = {"total": total, "apps": apps}
    hours = clean_hours(rec.get("hours"))
    if hours is not None:
        day["hours"] = hours
    if ledger is not None:
        day["ledger"] = ledger
    return day


def read_year(path):
    """The year file's days, or {} for a missing file. A file that cannot be
    read as a schema-1 archive is moved aside first (never overwritten)."""
    try:
        with open(path, "rb") as f:
            doc = json.loads(f.read().decode("utf-8"))
        if (
            isinstance(doc, dict)
            and doc.get("schema") == SCHEMA
            and isinstance(doc.get("days"), dict)
        ):
            return dict(doc["days"])
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, ValueError):
        pass
    aside = f"{path}.corrupt-{int(time.time())}"
    os.replace(path, aside)
    os.chmod(aside, 0o600)
    return {}


def write_year(path, days):
    directory = os.path.dirname(path)
    tmp = os.path.join(directory, f".archive-{secrets.token_hex(8)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, "w") as f:
            os.fchmod(f.fileno(), 0o600)
            json.dump(
                {"schema": SCHEMA, "days": dict(sorted(days.items()))},
                f,
                separators=(",", ":"),
            )
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)  # own-file: this write's temp file, never the archive
        except OSError:
            pass
        raise


def archive(directory, days):
    """{year: ok} after merging `days` into the year files; the keys written."""
    by_year = {}
    for key, rec in days.items():
        day = clean_day(rec)
        if is_day_key(key) and day is not None:
            by_year.setdefault(key[:4], {})[key] = day
    os.makedirs(directory, mode=0o700, exist_ok=True)
    try:  # an older 0755 archive/ becomes 0700; owner bits stay as they are
        mode = stat.S_IMODE(os.stat(directory).st_mode)
        if mode & 0o077:
            os.chmod(directory, mode & 0o700)
    except OSError as e:
        print(f"archive_days: {directory}: {e}", file=sys.stderr)
    written, ok = [], True
    for year in sorted(by_year):
        path = os.path.join(directory, f"{year}.json")
        try:
            merged = read_year(path)
            for key, day in by_year[year].items():
                merged[key] = day  # replace, never add: idempotent
            write_year(path, merged)
            written += sorted(by_year[year])
        except OSError as e:
            print(f"archive_days: {year}: {e}", file=sys.stderr)
            ok = False
    return written, ok


def main():
    line = sys.stdin.readline()
    try:
        req = json.loads(line)
        directory, days = req["dir"], req["days"]
        if (
            not isinstance(directory, str)
            or not directory
            or not isinstance(days, dict)
        ):
            raise ValueError("dir and days")
    except (ValueError, KeyError, TypeError) as e:
        print(f"archive_days: bad request: {e}", file=sys.stderr)
        print(json.dumps({"archived": []}))
        return 2
    # the archive is a folder of the Time half's: never the real one under
    # the test suite (M282). Nothing is confirmed, so the tracker keeps it
    if standins.refuses(
        "archive days", directory, os.path.dirname(directory.rstrip("/"))
    ):
        print(json.dumps({"archived": []}))
        return 3
    written, ok = archive(directory, days)
    print(json.dumps({"archived": written}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
