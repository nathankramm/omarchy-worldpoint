#!/usr/bin/env python3
"""fresh_start.py: Time starts fresh at the ledger's first day (M155).

    fresh_start.py move     run by the tracker at its start, before it loads
                            history.json; one JSON object on stdout

Time counts by the rule (python/minutes.py) from the ledger's first day: the
date of the earliest file in ledger/, or today when there is none. What the
tracker counted before that day is never shown (the Time engine leaves it
out on its own) and, here, moved out of the way into before-ledger/ beside
history.json, which Worldpoint never reads again:

- history.json's days before the first day: copied, and the tracker drops
  them from history.json once this step confirms the copy (archive_days.py's
  pattern: the tracker holds the one writer of history.json);
- archive/<year>.json's days before it: a year file whose days all qualify
  is renamed whole; otherwise its days before it are copied and the year file
  is written again without them; archive/preferred-days.json (M75, retired)
  is renamed with them;
- the first day's old part: a copy of the ledger's `before` (0.9.5), or, for
  an update with no ledger yet, the day's record as the older tracker left
  it (in a history of its schema, M294), which the tracker then drops. The
  first day's record is made again from the ledger alone (`records`).

Every file is written whole (a temp file, fsync, a rename, fsync of the
folder), 0600 in 0700 folders, never through a link. receipt.json lists
each file with its sha256 and its days; README.txt says what the folder is.
A day already set aside, the same, is never written twice: a second start
finds nothing and changes nothing, and a start after a crash between the
copy and the drop only confirms. Anything it cannot read stops it before
the first write: it answers ok false with a notice, and the tracker drops
nothing. It writes no ledger file and nothing outside Worldpoint's Time
folder (~/.config/omarchy/worldpoint).

Output: {schema, ok, first_day, drop [days], drop_months [keys], drop_years
[days], records {day: record}, moved {history_days, archive_days,
first_day_old, files}, notice}.

Exit 0 (ok or not: the answer says), 3 when it refuses: under
WORLDPOINT_TESTING=1 it never touches the real folder.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import archive_days
import minute_ledger

SCHEMA = 1
FOLDER = "before-ledger"
RECEIPT = "receipt.json"
# receipt.json, and receipt-2.json, ... beside it: a receipt is never
# written over, and none lists another
RECEIPT_RE = re.compile(r"^receipt(-\d+)?\.json$")
README = "README.txt"
YEAR_RE = re.compile(r"^\d{4}\.json$")
# the newest history.json this step understands: a newer one is never touched
HISTORY_SCHEMA = 2
NOTICE = "Time from before this version could not be set aside; it stays hidden."
README_TEXT = """\
before-ledger: the screen time Worldpoint counted before its ledger began.

From version 0.9.6 Worldpoint counts every minute by one rule, the same for
everyone, from the day it was installed or updated. What it counted before
that day, the old way, was moved here when it started. Worldpoint never
reads this folder again: nothing in it is shown, counted or offered.

Delete my history removes it with the rest. A backup includes it.
receipt.json lists each file, its checksum and its days.
"""


class Stop(Exception):
    """Something could not be read: nothing is written, nothing dropped."""


def data_dir():
    return minute_ledger.data_dir()


def first_ledger_day(directory, today):
    """The date of the earliest file in ledger/, or today when there is
    none. Only a folder that is not there means none (M248): one that is
    there and cannot be listed stops the step, or every day before today,
    the Ledger's own among them, would be set aside for good."""
    try:
        names = os.listdir(os.path.join(directory, "ledger"))
    except FileNotFoundError:
        names = []
    except OSError as e:
        raise Stop("the ledger folder cannot be read") from e
    days = sorted(
        n[:-5] for n in names if n.endswith(".json") and archive_days.is_day_key(n[:-5])
    )
    return days[0] if days else today


def read_doc(path, missing=None):
    """A JSON object from a file; `missing` when it is not there. Anything
    else unreadable stops the step."""
    if os.path.islink(path):
        raise Stop(f"{os.path.basename(path)} is a link")
    try:
        with open(path, "rb") as f:
            doc = json.loads(f.read().decode("utf-8"))
    except FileNotFoundError:
        return missing
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise Stop(f"{os.path.basename(path)} cannot be read") from e
    if not isinstance(doc, dict):
        raise Stop(f"{os.path.basename(path)} is not a JSON object")
    return doc


def own_folder(path):
    """Make a 0700 folder of this step's own, never a link."""
    if os.path.islink(path):
        raise Stop(f"{os.path.basename(path)} is a link")
    old = os.umask(0o077)
    try:
        os.makedirs(path, mode=0o700, exist_ok=True)
    finally:
        os.umask(old)
    if not os.path.isdir(path) or os.path.islink(path):
        raise Stop(f"{os.path.basename(path)} is not a folder")
    os.chmod(path, 0o700)


def sync_folder(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_whole(path, data):
    """A temp file, fsync, a rename, fsync of the folder; 0600."""
    folder = os.path.dirname(path)
    tmp = os.path.join(folder, f".fresh-{secrets.token_hex(8)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)  # own-file: this write's temp file
        except OSError:
            pass
        raise
    sync_folder(folder)


def as_bytes(doc):
    return (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode()


def same_file(a, b):
    """Whether b is there, a plain file, byte for byte a."""
    if os.path.islink(b) or not os.path.isfile(b):
        return False
    try:
        with open(a, "rb") as fa, open(b, "rb") as fb:
            return fa.read() == fb.read()
    except OSError as e:
        raise Stop(f"{os.path.basename(b)} cannot be read") from e


def free_name(folder, stem):
    """stem.json, else stem-2.json, ...: never over a file that is there."""
    for n in range(1, 10000):
        name = f"{stem}.json" if n == 1 else f"{stem}-{n}.json"
        if not os.path.lexists(os.path.join(folder, name)):
            return os.path.join(folder, name)
    raise Stop("before-ledger is full")


# ---- what is already set aside -------------------------------------------------


def stored_none():
    return {"history": {}, "months": {}, "years": {}, "archive": {}, "first": {}}


def stored(target):
    """{kind: {key: [values]}} of everything in before-ledger/ already:
    "history" days and their "months" and "years" totals, "archive" days,
    and "first" (the first day's old part)."""
    out = stored_none()
    if not os.path.isdir(target):
        return out
    for sub, kind in (("", None), ("archive", "archive")):
        folder = os.path.join(target, sub) if sub else target
        try:
            names = sorted(os.listdir(folder))
        except FileNotFoundError:
            continue
        except OSError as e:
            raise Stop("before-ledger cannot be read") from e
        for name in names:
            path = os.path.join(folder, name)
            if not name.endswith(".json") or name == RECEIPT or os.path.isdir(path):
                continue
            doc = read_doc(path, {})
            put(out, kind, name, doc)
    return out


def put(out, kind, name, doc):
    if name.startswith("first-day"):
        day = doc.get("day")
        if isinstance(day, str):
            out["first"].setdefault(day, []).append(doc.get("record"))
        return
    if name.startswith("preferred-days"):
        return
    days = doc.get("days")
    for key, rec in (days if isinstance(days, dict) else {}).items():
        out[kind or "history"].setdefault(key, []).append(rec)
    if kind:
        return
    months = doc.get("months")
    for key, ms in (months if isinstance(months, dict) else {}).items():
        out["months"].setdefault(key, []).append(ms)
    for key, ms in flat_years(doc.get("years")).items():
        out["years"].setdefault(key, []).append(ms)


def flat_years(years):
    """history.json's `years` ({year: {day: ms}}) as {day: ms}."""
    out = {}
    for entries in (years if isinstance(years, dict) else {}).values():
        for k, ms in (entries if isinstance(entries, dict) else {}).items():
            if isinstance(k, str):
                out[k] = ms
    return out


def held(have, key, rec):
    return rec in have.get(key, [])


# ---- the plan ------------------------------------------------------------------


def plan(directory, today):
    """What moves, from reading only."""
    first = first_ledger_day(directory, today)
    hist = read_doc(os.path.join(directory, "history.json"), {})
    schema = hist.get("schema", 0)
    if not isinstance(schema, int) or schema > HISTORY_SCHEMA:
        raise Stop("history.json is from a newer Worldpoint")
    days = hist.get("days") if isinstance(hist.get("days"), dict) else {}
    out = {"first": first, "days": {}, "months": {}, "years": {}, "old": None,
           "old_from": "", "record": None, "archive": [], "preferred": False}  # fmt: skip
    out["days"] = {
        k: v for k, v in days.items() if archive_days.is_day_key(k) and k < first
    }
    months = hist.get("months") if isinstance(hist.get("months"), dict) else {}
    out["months"] = {k: v for k, v in months.items() if f"{k}-01" < first}
    out["years"] = {k: v for k, v in flat_years(hist.get("years")).items() if k < first}
    ledger_path = os.path.join(directory, "ledger", f"{first}.json")
    doc = read_doc(ledger_path, None)
    rec = days.get(first)
    if doc is not None and isinstance(doc.get("before"), dict) and doc["before"]:
        out["old"], out["old_from"] = doc["before"], "ledger"
    elif doc is None and older_tracker_s(schema, rec):
        out["old"], out["old_from"] = rec, "history.json"
    if doc is not None and mixed(rec):
        out["record"] = minute_ledger.record_of_doc(doc)
    out["archive"] = archive_plan(os.path.join(directory, "archive"), first)
    out["preferred"] = os.path.lexists(
        os.path.join(directory, "archive", "preferred-days.json")
    )
    return out


def older_tracker_s(schema, rec):
    """Whether the first day's record is what a tracker from before the
    ledger left (M294): one with no ledger block, in a history that
    tracker wrote last. The ledger and schema 2 came together, and a
    tracker with the ledger keeps its own count of today in the file, with
    no block yet, until the ledger's first answer: that count is no older
    tracker's, however often it starts before the ledger writes a file."""
    if not isinstance(rec, dict) or "ledger" in rec:
        return False
    return schema < HISTORY_SCHEMA


def mixed(rec):
    """Whether a day record holds more than its ledger's minutes: the old
    part of the ledger's first day, added in by 0.9.5 (its total is more
    than its Active). The same test as the Time engine's."""
    if not isinstance(rec, dict) or not isinstance(rec.get("ledger"), dict):
        return False
    return rec.get("total") != rec["ledger"].get("active")


def archive_plan(folder, first):
    """[(year file, days before the first day, whole?)] for each year file."""
    try:
        names = sorted(n for n in os.listdir(folder) if YEAR_RE.match(n))
    except FileNotFoundError:
        return []
    except OSError as e:
        raise Stop("archive cannot be read") from e
    out = []
    for name in names:
        doc = read_doc(os.path.join(folder, name), {})
        days = doc.get("days")
        if doc.get("schema") != archive_days.SCHEMA or not isinstance(days, dict):
            raise Stop(f"archive/{name} is not an archive")
        old = {k: v for k, v in days.items() if isinstance(k, str) and k < first}
        if old:
            out.append((name, old, len(old) == len(days)))
    return out


# ---- the move ------------------------------------------------------------------


def set_aside(directory, today):
    """Set aside what plan() found; the answer for the tracker."""
    p = plan(directory, today)
    target = os.path.join(directory, FOLDER)
    if os.path.islink(target):
        raise Stop("before-ledger is a link")
    have = stored(target)
    wrote = []
    new = {kind: {k: v for k, v in p[kind].items() if not held(have[field], k, v)}
           for kind, field in (("days", "history"), ("months", "months"), ("years", "years"))}  # fmt: skip
    if any(new.values()):
        own_folder(target)
        doc = {"schema": SCHEMA, "from": "history.json", "first_day": p["first"],
               "days": new["days"], "months": new["months"],
               "years": by_year(new["years"])}  # fmt: skip
        path = free_name(target, "history")
        write_whole(path, as_bytes(doc))
        wrote.append(path)
    if p["old"] is not None and not held(have["first"], p["first"], p["old"]):
        own_folder(target)
        doc = {"schema": SCHEMA, "day": p["first"], "from": p["old_from"],
               "record": p["old"]}  # fmt: skip
        path = free_name(target, "first-day")
        write_whole(path, as_bytes(doc))
        wrote.append(path)
    wrote += move_archive(directory, target, p, have)
    if wrote:
        write_readme(target)
        write_receipt(target, p["first"])
    return answer(directory, p, wrote)


def by_year(days):
    out = {}
    for k, ms in days.items():
        out.setdefault(k[:4], {})[k] = ms
    return out


def move_archive(directory, target, p, have):
    folder = os.path.join(directory, "archive")
    into = os.path.join(target, "archive")
    wrote = []
    for name, old, whole in p["archive"]:
        own_folder(target)
        own_folder(into)
        source = os.path.join(folder, name)
        if whole and same_file(source, os.path.join(into, name)):
            # set aside already, byte for byte (a step that ran once before
            # and the file brought back): nothing to do, nothing removed
            continue
        if whole:
            path = free_name(into, name[:-5])
            os.rename(source, path)
            os.chmod(path, 0o600)
            sync_folder(into)
            sync_folder(folder)
            wrote.append(path)
            continue
        fresh = {k: v for k, v in old.items() if not held(have["archive"], k, v)}
        if fresh:
            path = free_name(into, f"{name[:-5]}-part")
            write_whole(path, as_bytes({"schema": archive_days.SCHEMA, "days": fresh}))
            wrote.append(path)
        have_now = stored(target)
        if any(not held(have_now["archive"], k, v) for k, v in old.items()):
            raise Stop(f"archive/{name}: its days were not set aside whole")
        rest = read_doc(source, {}).get("days") or {}
        archive_days.write_year(source, {k: v for k, v in rest.items() if k not in old})
        sync_folder(folder)
    preferred = os.path.join(folder, "preferred-days.json")
    if (
        p["preferred"]
        and not os.path.islink(preferred)
        and not same_file(preferred, os.path.join(into, "preferred-days.json"))
    ):
        own_folder(target)
        own_folder(into)
        path = free_name(into, "preferred-days")
        os.rename(preferred, path)
        os.chmod(path, 0o600)
        sync_folder(into)
        sync_folder(folder)
        wrote.append(path)
    return wrote


def answer(directory, p, wrote):
    """What the tracker may drop: only days the folder now holds, the same."""
    have = stored(os.path.join(directory, FOLDER))
    drop = sorted(k for k, v in p["days"].items() if held(have["history"], k, v))
    months = sorted(k for k, v in p["months"].items() if held(have["months"], k, v))
    years = sorted(k for k, v in p["years"].items() if held(have["years"], k, v))
    ok = (len(drop), len(months), len(years)) == tuple(
        len(p[kind]) for kind in ("days", "months", "years")
    )
    if p["old"] is not None and not held(have["first"], p["first"], p["old"]):
        ok = False
    if p["old_from"] == "history.json" and ok:
        drop.append(p["first"])
    records = {p["first"]: p["record"]} if p["record"] is not None else {}
    if not ok:
        drop, months, years, records = [], [], [], {}
    return {
        "schema": SCHEMA,
        "ok": ok,
        "first_day": p["first"],
        "drop": drop,
        "drop_months": months,
        "drop_years": years,
        "records": records,
        "moved": {
            "history_days": len(drop),
            "archive_days": sum(len(old) for _, old, _ in p["archive"]),
            "first_day_old": p["old"] is not None,
            "files": [os.path.relpath(w, directory) for w in wrote],
        },
        "notice": "" if ok else NOTICE,
    }


def write_readme(target):
    path = os.path.join(target, README)
    if not os.path.lexists(path):
        write_whole(path, README_TEXT.encode())


def day_count(doc):
    """The days a set-aside file holds: its days, or its one first day."""
    if "record" in doc:
        return 1
    days = doc.get("days")
    return len(days) if isinstance(days, dict) else 0


def write_receipt(target, first):
    """Each file in the folder with its sha256 and its days, written whole."""
    files = []
    for top, dirs, names in os.walk(target):
        dirs.sort()
        for name in sorted(names):
            path = os.path.join(top, name)
            rel = os.path.relpath(path, target)
            if RECEIPT_RE.match(name) or name.endswith(".tmp") or os.path.islink(path):
                continue
            with open(path, "rb") as f:
                data = f.read()
            entry = {"name": rel, "bytes": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()}  # fmt: skip
            if name.endswith(".json"):
                try:
                    entry["days"] = day_count(json.loads(data.decode("utf-8")))
                except (UnicodeDecodeError, ValueError, AttributeError):
                    entry["days"] = 0
            files.append(entry)
    doc = {"schema": SCHEMA, "first_ledger_day": first, "files": files,
           "days": sum(f.get("days", 0) for f in files)}  # fmt: skip
    data = as_bytes(doc)
    path = os.path.join(target, RECEIPT)
    if os.path.lexists(path):
        try:
            with open(path, "rb") as f:
                if f.read() == data:
                    return
        except OSError:
            pass
        path = free_name(target, "receipt")
    write_whole(path, data)


def failed(why, first):
    return {"schema": SCHEMA, "ok": False, "first_day": first, "drop": [],
            "drop_months": [], "drop_years": [], "records": {},
            "moved": {"history_days": 0, "archive_days": 0, "first_day_old": False, "files": []},
            "notice": NOTICE, "why": why}  # fmt: skip


def known_first_day(directory, today):
    """The first day for an answer that failed: none when that is what
    could not be read."""
    try:
        return first_ledger_day(directory, today)
    except Stop:
        return ""


def today_key(given):
    if given and os.environ.get("WORLDPOINT_TESTING") == "1":
        return given
    return minute_ledger.day_of(time.time())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fresh_start.py")
    ap.add_argument("verb", choices=["move"])
    ap.add_argument("--today", help="tests only: the day it is")
    args = ap.parse_args(argv)
    if minute_ledger.refuse_real_folder():
        print("refused: the real folder under WORLDPOINT_TESTING=1", file=sys.stderr)
        return 3
    directory = data_dir()
    today = today_key(args.today)
    try:
        doc = set_aside(directory, today)
    except Stop as e:
        doc = failed(str(e), known_first_day(directory, today))
    except OSError as e:
        doc = failed(
            f"a write failed ({e.strerror})", known_first_day(directory, today)
        )
    print(json.dumps(doc, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
