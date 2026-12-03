#!/usr/bin/env python3
"""import_old.py: the one-time import of the two older plugins' history (M67).

    import_old.py --dry-run     what an import would add; writes nothing
    import_old.py --apply       back up, then add it
    import_old.py --fill --dry-run | --apply
                                Worldpoint's first day alone (M75): take the
                                old Screen Time's whole record of that day in
                                place of Worldpoint's own part of it

Sources, opened read only and hashed before and after:
  Screen Time   <config>/omarchy/screen-time/history.json and names.json
  Disk Space    <state>/<its folder>/: samples.jsonl, cleanups.jsonl,
                expected.json, ledgers/

Rules:
- Only what is older than Worldpoint's own first day comes over: for Time the
  first day in Worldpoint's history.json, for Space the local day of its
  first sample. From that day on Worldpoint counted for itself.
- Nothing Worldpoint already has is changed: a day, a sample time, a cleanup
  line, a ledger file, a name it holds stays as it is, so a second run adds
  nothing.
- history.json is the tracker's and is never written here (a second writer
  corrupts it). The old days go to archive/<year>.json, the archiver's own
  format, which the Time engine reads as ordinary days.
- The Space files are written under the Space engine's own lock, each a temp
  file in the same folder and then a rename.
- Before the first write every Worldpoint file that could change, and
  history.json, is copied to import-backup-<time>/ beside it and the copy's
  sha256 checked; a failed backup writes nothing.
- The first day (--fill, M75). Worldpoint counted its first day only from
  the moment it was installed; the old Screen Time counted the whole day. The
  day is taken from one source, the old record, whole, never the two added:
  both ran that evening, and a sum would count those minutes twice. It is
  done only when the old record holds everything Worldpoint's does (its
  total, each app, each hour), so no counted time is lost. The old record
  goes into archive/<year>.json and the day into archive/preferred-days.json,
  which tells the Time engine to read that day from the archive.
  history.json is not written: Worldpoint's own part stays in it, unused.
- Not imported: the old plugins' state of the moment (alerts, the scan, the
  ledger, the helper's files, what was seen) and their saved reports.

Exit 0, 1 when a write failed or a source changed during the run, 2 on bad usage, 3 when --apply is
refused: under WORLDPOINT_TESTING=1 it never writes the real folders.
"""

import argparse
import contextlib
import hashlib
import json
import os
import pwd
import stat
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import archive_days
import changes
import cleanups
import disk_space as engine
import units

TIME_SOURCE = ("omarchy", "screen-time")
SPACE_SOURCE = "kanso-disk-space"
TIME_FILES = ("history.json", "names.json")
NAME_LISTS = ("hide", "ignore")
# the newest history format this import understands (Screen Time's, and ours)
HISTORY_SCHEMA = 1
LEFT_OUT = (
    (
        "alerts.json, scan.json, ledger.json, measure*.json, review.json, views.json:"
        " the old plugin's state of the moment; Worldpoint keeps its own"
    ),
    "report-*.md: the old plugin's saved reports",
)


# ---- folders ---------------------------------------------------------------


def config_base():
    return os.path.dirname(os.path.dirname(engine.config_dir()))


def time_source():
    return os.path.join(config_base(), *TIME_SOURCE)


def space_source():
    return os.path.join(os.path.dirname(engine.state_dir()), SPACE_SOURCE)


def refuses_real():
    """Under the test suite nothing here writes the real user's folders."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return False
    home = (
        os.environ.get("WORLDPOINT_TEST_REAL_HOME") or pwd.getpwuid(os.getuid()).pw_dir
    )
    real = os.path.realpath(os.path.join(home, ".config", "omarchy", engine.APP))
    return engine.refuses_real_state() or os.path.realpath(engine.config_dir()) == real


def short(path):
    """A path with the home folder as ~, for the screen."""
    home = os.path.expanduser("~")
    return "~" + path[len(home) :] if path.startswith(home + os.sep) else path


# ---- reading ---------------------------------------------------------------


def read_bytes(path):
    """A file's bytes, opened read only; None when it is not there."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except (FileNotFoundError, NotADirectoryError):
        return None


def read_json(path):
    """(document, why not): the file as a JSON object."""
    try:
        raw = read_bytes(path)
    except OSError as e:
        return None, f"cannot be read ({e.strerror})"
    if raw is None:
        return None, "is not there"
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None, "is not valid JSON"
    if not isinstance(doc, dict):
        return None, "is not a JSON object"
    return doc, None


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def source_files():
    """Every source file: the two Time files, and all of Disk Space's folder."""
    out = [os.path.join(time_source(), name) for name in TIME_FILES]
    for top, folders, files in os.walk(space_source()):
        folders.sort()
        out += [os.path.join(top, name) for name in sorted(files)]
    return [p for p in out if os.path.isfile(p) and not os.path.islink(p)]


def hashes(paths):
    """{path: sha256, or None for a file that cannot be read}."""
    out = {}
    for path in paths:
        try:
            data = read_bytes(path)
        except OSError:
            data = None
        out[path] = sha256(data) if data is not None else None
    return out


# ---- Time: the days --------------------------------------------------------


def day_keys(days):
    return sorted(k for k in days if archive_days.is_day_key(k))


def own_archive(directory):
    """({day: record} of every year file, why not). An unreadable year file
    stops the Time part: it is never moved aside or written over here."""
    days = {}
    try:
        names = sorted(n for n in os.listdir(directory) if n[:4].isdigit())
    except FileNotFoundError:
        return days, None
    for name in names:
        if not name.endswith(".json") or len(name) != 9:
            continue
        doc, why = read_json(os.path.join(directory, name))
        if why or doc.get("schema") != archive_days.SCHEMA:
            return None, f"archive/{name} {why or 'is not a schema 1 archive'}"
        if not isinstance(doc.get("days"), dict):
            return None, f"archive/{name} has no days"
        days.update(doc["days"])
    return days, None


def plan_days(source, own, archived):
    """What the old history adds: its days before Worldpoint's first day that
    Worldpoint's archive does not hold. `source` and `own` are the two
    history documents."""
    plan = {"add": {}, "first": None, "own": 0, "held": 0, "invalid": 0, "lumps": 0}
    if source.get("schema", 0) not in range(HISTORY_SCHEMA + 1):
        return dict(plan, why="the old history is from a newer Screen Time")
    days = source.get("days") if isinstance(source.get("days"), dict) else {}
    first = day_keys(own.get("days") if isinstance(own.get("days"), dict) else {})
    if not first:
        return dict(plan, why="Worldpoint has not counted a day yet")
    plan["first"] = first[0]
    plan["lumps"] = sum(
        len(source[k]) for k in ("months", "years") if isinstance(source.get(k), dict)
    )
    for key in sorted(days):
        day = archive_days.clean_day(days[key])
        if not archive_days.is_day_key(key) or day is None:
            plan["invalid"] += 1
        elif key >= plan["first"]:
            plan["own"] += 1
        elif key in archived:
            plan["held"] += 1
        else:
            plan["add"][key] = day
    return plan


def time_plan():
    source, why = read_json(os.path.join(time_source(), "history.json"))
    if why:
        return {"add": {}, "why": f"the old history.json {why}"}
    own, why = read_json(os.path.join(engine.config_dir(), "history.json"))
    if why:
        return {"add": {}, "why": f"Worldpoint's history.json {why}"}
    archived, why = own_archive(os.path.join(engine.config_dir(), "archive"))
    if why:
        return {"add": {}, "why": f"Worldpoint's {why}"}
    return plan_days(source, own, archived)


def write_days(add):
    """The planned days into archive/<year>.json, beside the days each year
    file holds: a day already there stays as it is."""
    directory = os.path.join(engine.config_dir(), "archive")
    engine.private_dir(directory)
    by_year = {}
    for key, day in add.items():
        by_year.setdefault(key[:4], {})[key] = day
    for year in sorted(by_year):
        path = os.path.join(directory, f"{year}.json")
        doc, _ = read_json(path)
        held = doc["days"] if doc else {}
        archive_days.write_year(path, {**by_year[year], **held})


# ---- Time: the first day (M75) ---------------------------------------------


def covers(old, own):
    """Whether the old record holds everything Worldpoint's own does: its
    total, each app and each hour. Then taking it whole loses no time."""
    if old["total"] < own["total"]:
        return False
    if any(old["apps"].get(key, 0) < ms for key, ms in own["apps"].items()):
        return False
    if "hours" not in own:
        return True
    return "hours" in old and all(a >= b for a, b in zip(old["hours"], own["hours"]))


def plan_fill(source, own, archived, preferred, today):
    """Worldpoint's first day from the old history, when that is safe: the
    day, the old record and Worldpoint's own, or why not."""
    plan = {"day": None, "record": None, "own": None, "done": False, "why": ""}
    if source.get("schema", 0) not in range(HISTORY_SCHEMA + 1):
        return dict(plan, why="the old history is from a newer Screen Time")
    mine = own.get("days") if isinstance(own.get("days"), dict) else {}
    first = day_keys(mine)
    if not first:
        return dict(plan, why="Worldpoint has not counted a day yet")
    key = plan["day"] = first[0]
    plan["own"] = archive_days.clean_day(mine[key])
    days = source.get("days") if isinstance(source.get("days"), dict) else {}
    old = archive_days.clean_day(days.get(key))
    if key in preferred and key in archived:
        return dict(plan, done=True, record=archive_days.clean_day(archived[key]))
    if key >= today:
        return dict(plan, why=f"{key} is not over yet")
    if plan["own"] is None:
        return dict(plan, why=f"Worldpoint's own record of {key} is not valid")
    if old is None:
        return dict(plan, why=f"the old Screen Time has no record of {key}")
    if key in archived:
        return dict(plan, why=f"Worldpoint's archive already holds {key}")
    if not covers(old, plan["own"]):
        return dict(plan, why=(
            f"the old record of {key} does not hold everything Worldpoint counted"
            " that day, so taking it would lose time"
        ))  # fmt: skip
    if old["total"] == plan["own"]["total"]:
        return dict(plan, why=f"the two records of {key} are the same")
    return dict(plan, record=old)


def fill_plan():
    source, why = read_json(os.path.join(time_source(), "history.json"))
    if why:
        return {"day": None, "record": None, "why": f"the old history.json {why}"}
    own, why = read_json(os.path.join(engine.config_dir(), "history.json"))
    if why:
        return {"day": None, "record": None, "why": f"Worldpoint's history.json {why}"}
    directory = os.path.join(engine.config_dir(), "archive")
    archived, why = own_archive(directory)
    if why:
        return {"day": None, "record": None, "why": f"Worldpoint's {why}"}
    listed = os.path.join(directory, archive_days.PREFERRED_FILE)
    if os.path.lexists(listed) and read_json(listed)[1]:
        # a list that cannot be read is never written over
        return {"day": None, "record": None,
                "why": f"Worldpoint's archive/{archive_days.PREFERRED_FILE} cannot be read"}  # fmt: skip
    today = units.local(time.time()).strftime("%Y-%m-%d")
    return plan_fill(
        source, own, archived, archive_days.preferred_days(directory), today
    )


def apply_fill(plan, stamp):
    """Back up, then the old record into the year file and the day onto the
    preferred list, in that order: until the list names the day the engine
    still reads history.json's, so a stop between the two changes nothing."""
    directory = os.path.join(engine.config_dir(), "archive")
    target = back_up(
        engine.config_dir(), ["history.json", "names.json", *archive_names()], stamp
    )
    write_days({plan["day"]: plan["record"]})
    listed = sorted({*archive_days.preferred_days(directory), plan["day"]})
    write_file(
        os.path.join(directory, archive_days.PREFERRED_FILE),
        (json.dumps({"schema": 1, "days": listed}, indent=1) + "\n").encode(),
    )
    receipt(target, {
        "schema": 1,
        "day_filled": plan["day"],
        "own_total_ms": plan["own"]["total"],
        "filled_total_ms": plan["record"]["total"],
    })  # fmt: skip
    return [target]


def fill_lines(plan, verb):
    out = ["Time: Worldpoint's first day"]
    if plan.get("why"):
        return [*out, f"  Nothing: {plan['why']}."]
    key, own, old = plan["day"], plan["own"], plan["record"]
    if plan["done"]:
        done = f"  Nothing to do: {key} is already read from the old record"
        return [*out, f"{done} ({duration(old['total'])})."]
    folder = short(os.path.join(engine.config_dir(), "archive"))
    return [
        *out,
        (
            f"  {key}, Worldpoint's own record: {duration(own['total'])},"
            f" {len(own['apps'])} apps (counted from when it was installed)."
        ),
        (
            f"  {key}, the old Screen Time's record: {duration(old['total'])},"
            f" {len(old['apps'])} apps. It holds everything Worldpoint's does."
        ),
        (
            f"  {verb} the old record whole, in place of Worldpoint's own: one source"
            " for the day, never a sum."
        ),
        (
            f"  Into {folder}/{key[:4]}.json and {archive_days.PREFERRED_FILE}."
            " history.json is not written; Worldpoint's own record stays in it,"
            " unused."
        ),
    ]


# ---- Time: the names -------------------------------------------------------


def strings(value):
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def plan_names(source, own):
    """The renames, hidden and ignored apps the old names.json holds and
    Worldpoint's does not. A key Worldpoint already names keeps its label."""
    rename = source.get("rename") if isinstance(source.get("rename"), dict) else {}
    mine = own.get("rename") if isinstance(own.get("rename"), dict) else {}
    plan = {
        "rename": {
            k: v
            for k, v in rename.items()
            if isinstance(v, str) and v and k not in mine
        },
        "kept": sorted(k for k in rename if k in mine),
    }
    for name in NAME_LISTS:
        have = set(strings(own.get(name)))
        plan[name] = [k for k in strings(source.get(name)) if k not in have]
    return plan


def names_plan():
    empty = {"rename": {}, "kept": [], "hide": [], "ignore": []}
    source, why = read_json(os.path.join(time_source(), "names.json"))
    if why:
        return dict(empty, why=f"the old names.json {why}")
    path = os.path.join(engine.config_dir(), "names.json")
    own, why = read_json(path)
    if why and read_bytes(path) is not None:
        return dict(empty, why=f"Worldpoint's names.json {why}: left as it is")
    return plan_names(source, own or {})


def names_changes(plan):
    return len(plan["rename"]) + sum(len(plan[name]) for name in NAME_LISTS)


def write_names(plan):
    path = os.path.join(engine.config_dir(), "names.json")
    own, _ = read_json(path)
    doc = dict(own or {})
    doc["rename"] = {**plan["rename"], **(doc.get("rename") or {})}
    for name in NAME_LISTS:
        doc[name] = strings(doc.get(name)) + plan[name]
    write_file(path, (json.dumps(doc, indent=2) + "\n").encode())


# ---- Space -----------------------------------------------------------------


def lines_of(data):
    return (data or b"").decode("utf-8", errors="replace").splitlines()


def sample_of(line):
    """A sample line's time, or None for a line the engine would skip."""
    try:
        doc = json.loads(line)
    except ValueError:
        return None
    return int(doc["t"]) if engine.valid_sample(doc) else None


def plan_samples(source, own):
    """The old samples from before the local day of Worldpoint's first
    sample, each time once. {add: [(t, line)], first: date, cutoff}."""
    plan = {"add": [], "first": None, "own": 0, "held": 0, "invalid": 0}
    have = {t for t in map(sample_of, own) if t is not None}
    if not have:
        return dict(plan, why="Worldpoint has not taken a sample yet")
    first = units.local(min(have)).date()
    plan["first"], plan["cutoff"] = first.isoformat(), units.midnight(first)
    seen = set(have)
    for line in source:
        t = sample_of(line)
        if t is None:
            plan["invalid"] += bool(line.strip())
        elif t >= plan["cutoff"]:
            plan["own"] += 1
        elif t in seen:
            plan["held"] += 1
        else:
            seen.add(t)
            plan["add"].append((t, line.strip()))
    plan["add"].sort(key=lambda pair: pair[0])
    return plan


def merge_samples(add, own):
    """The file's new text: every line it had, as it was and in its order,
    and each added sample before the first line that is later than it."""
    out, waiting = [], list(add)
    for line in own:
        t = sample_of(line)
        while waiting and t is not None and waiting[0][0] < t:
            out.append(waiting.pop(0)[1])
        out.append(line)
    out += [line for _, line in waiting]
    return "".join(line + "\n" for line in out)


def cleanup_of(line):
    """A cleanup line's time (epoch seconds), or None for one the engine skips."""
    try:
        entry, _ = cleanups.check(json.loads(line))
    except ValueError:
        return None
    return entry["t"] if entry else None


def plan_cleanups(source, own, cutoff):
    """The old cleanup lines from before the cutoff that the file lacks."""
    have = {t for t in map(cleanup_of, own) if t is not None}
    add = []
    for line in source:
        t = cleanup_of(line)
        if t is not None and t < cutoff and t not in have:
            have.add(t)
            add.append((t, line.strip()))
    return add


def plan_expected(source, own, cutoff):
    """expected.json's figures for cleanups before the cutoff that ours lacks."""
    by_t = source.get("by_t") if isinstance(source.get("by_t"), dict) else {}
    mine = own.get("by_t") if isinstance(own.get("by_t"), dict) else {}
    return {
        k: v
        for k, v in by_t.items()
        if k.isdigit() and int(k) < cutoff and k not in mine
    }


def valid_ledger(data):
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    return (
        isinstance(doc, dict)
        and doc.get("schema") == 1
        and isinstance(doc.get("rows"), list)
        and isinstance(doc.get("measured_at"), (int, float))
    )


def plan_ledgers(source_dir, own_dir, first):
    """{name: bytes}: the old daily ledgers of days before `first` whose file
    name Worldpoint's ledgers/ does not hold."""
    try:
        names = sorted(os.listdir(source_dir))
    except OSError:
        return {}
    out = {}
    for name in names:
        if not name.endswith(".json") or not archive_days.is_day_key(name[:10]):
            continue
        if name[:10] >= first or os.path.lexists(os.path.join(own_dir, name)):
            continue
        data = read_bytes(os.path.join(source_dir, name))
        if data is not None and valid_ledger(data):
            out[name] = data
    return out


def space_plan():
    source = space_source()
    plan = plan_samples(
        lines_of(read_bytes(os.path.join(source, "samples.jsonl"))),
        lines_of(read_bytes(engine.state_file("samples.jsonl"))),
    )
    plan.update(cleanups=[], expected={}, ledgers={})
    if not os.path.isdir(source):
        plan["why"] = "the old Disk Space folder is not there"
    if plan.get("why"):
        return dict(plan, add=[])
    plan["cleanups"] = plan_cleanups(
        lines_of(read_bytes(os.path.join(source, "cleanups.jsonl"))),
        lines_of(read_bytes(engine.state_file("cleanups.jsonl"))),
        plan["cutoff"],
    )
    old, _ = read_json(os.path.join(source, "expected.json"))
    own, _ = read_json(engine.state_file("expected.json"))
    plan["expected"] = plan_expected(old or {}, own or {}, plan["cutoff"])
    plan["ledgers"] = plan_ledgers(
        os.path.join(source, changes.FOLDER),
        os.path.join(engine.state_dir(), changes.FOLDER),
        plan["first"],
    )
    return plan


def space_changes(plan):
    return sum(len(plan[k]) for k in ("add", "cleanups", "expected", "ledgers"))


def write_space(plan):
    """Under the engine's lock, from the files as they are now: a tick that
    ran since the plan was made loses nothing."""
    if plan["add"]:
        path = engine.state_file("samples.jsonl")
        own = lines_of(read_bytes(path))
        have = {t for t in map(sample_of, own) if t is not None}
        add = [pair for pair in plan["add"] if pair[0] not in have]
        write_file(path, merge_samples(add, own).encode())
    if plan["cleanups"]:
        path = engine.state_file("cleanups.jsonl")
        old = read_bytes(path) or b""
        if old and not old.endswith(b"\n"):
            old += b"\n"
        new = "".join(line + "\n" for _, line in plan["cleanups"]).encode()
        write_file(path, new + old)
    if plan["expected"]:
        path = engine.state_file("expected.json")
        doc, _ = read_json(path)
        doc = doc or {"schema": 1, "by_t": {}}
        doc["by_t"] = {**plan["expected"], **(doc.get("by_t") or {})}
        engine.write_json(path, doc)
    folder = os.path.join(engine.state_dir(), changes.FOLDER)
    for name, data in plan["ledgers"].items():
        engine.private_dir(folder)
        if not os.path.lexists(os.path.join(folder, name)):
            write_file(os.path.join(folder, name), data)


# ---- writing ---------------------------------------------------------------


def write_file(path, data):
    """A temp file in the same folder, then a rename; the mode the file had,
    0600 for a new one."""
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = 0o600
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), mode)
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


def back_up(folder, names, stamp):
    """Copies of `names` (paths under `folder`) in folder/import-backup-<stamp>/,
    each checked against the bytes it was made from. The backup folder."""
    target = os.path.join(folder, f"import-backup-{stamp}")
    engine.private_dir(target)
    for name in names:
        data = read_bytes(os.path.join(folder, name))
        if data is None:
            continue
        copy = os.path.join(target, name)
        os.makedirs(os.path.dirname(copy), mode=0o700, exist_ok=True)
        write_file(copy, data)
        if sha256(read_bytes(copy)) != sha256(data):
            raise OSError(f"the backup of {name} does not match")
    return target


def archive_names():
    directory = os.path.join(engine.config_dir(), "archive")
    try:
        return sorted(
            os.path.join("archive", n)
            for n in os.listdir(directory)
            if n.endswith(".json")
        )
    except OSError:
        return []


def receipt(target, doc):
    write_file(
        os.path.join(target, "receipt.json"),
        (json.dumps(doc, indent=1) + "\n").encode(),
    )


def apply(plans, stamp):
    """Back up everything that could change, then write. The backup folders,
    for the report. The engine's lock is held from the Space backup to the
    last Space write, so no tick lands between them."""
    days, names, space = plans
    time_part = bool(days["add"]) or names_changes(names) > 0
    out = []
    with engine.state_lock() if space_changes(space) else contextlib.nullcontext():
        if time_part:
            out.append(back_up(
                engine.config_dir(), ["history.json", "names.json", *archive_names()],
                stamp,
            ))  # fmt: skip
        if space_changes(space):
            out.append(back_up(
                engine.state_dir(), ["samples.jsonl", "cleanups.jsonl", "expected.json"],
                stamp,
            ))  # fmt: skip
        if days["add"]:
            write_days(days["add"])
        if names_changes(names):
            write_names(names)
        if time_part:
            receipt(out[0], {
                "schema": 1,
                "days_added": sorted(days["add"]),
                "names_added": {k: names[k] for k in ("rename", *NAME_LISTS)},
            })  # fmt: skip
        if space_changes(space):
            write_space(space)
            receipt(out[-1], {
                "schema": 1,
                "samples_added": [t for t, _ in space["add"]],
                "cleanups_added": [t for t, _ in space["cleanups"]],
                "expected_added": sorted(space["expected"]),
                "ledgers_added": sorted(space["ledgers"]),
            })  # fmt: skip
    return out


# ---- the report ------------------------------------------------------------


def duration(ms):
    minutes = ms // 60000
    return f"{minutes // 60} h {minutes % 60:02d} min"


def clock(t):
    return units.local(t).strftime("%Y-%m-%d %H:%M")


def fenced(text):
    """A name as data: quoted, every unseen character as its code point."""
    return json.dumps(text, ensure_ascii=True)


def time_lines(plan, verb):
    out = ["Time: the days Screen Time counted"]
    if plan.get("why"):
        return [*out, f"  Nothing: {plan['why']}."]
    add = plan["add"]
    out.append(f"  Worldpoint's first day: {plan['first']}")
    if add:
        keys = sorted(add)
        total = sum(day["total"] for day in add.values())
        out.append(
            f"  {verb} {len(add)} days, {keys[0]} to {keys[-1]}: {duration(total)}"
        )
        out += [
            f"    {key}  {duration(add[key]['total']):>12}  {len(add[key]['apps'])} apps"
            for key in keys
        ]
        out.append(
            f"  Into {short(os.path.join(engine.config_dir(), 'archive'))}/<year>.json."
            " history.json is not written."
        )
    else:
        out.append("  Nothing to add.")
    out.append(
        f"  Left alone: {plan['own']} days from {plan['first']} on (Worldpoint counted"
        f" them itself), {plan['held']} Worldpoint already has, {plan['invalid']} not"
        " valid."
    )
    if plan["lumps"]:
        out.append(
            f"  Not imported: {plan['lumps']} month or year totals without days."
        )
    return out


def names_lines(plan, verb):
    out = ["Names: names.json"]
    if plan.get("why"):
        return [*out, f"  Nothing: {plan['why']}."]
    if not names_changes(plan):
        out.append("  Nothing to add.")
    for key, label in sorted(plan["rename"].items()):
        out.append(f"  {verb} the name {fenced(key)} shown as {fenced(label)}")
    for name in NAME_LISTS:
        out += [f"  {verb} to {name}: {fenced(key)}" for key in plan[name]]
    if plan["kept"]:
        out.append(f"  Left alone: {len(plan['kept'])} names Worldpoint already has.")
    return out


def space_lines(plan, verb):
    out = ["Space: what Disk Space recorded"]
    if plan.get("why"):
        return [*out, f"  Nothing: {plan['why']}."]
    out.append(f"  Worldpoint's first day: {plan['first']}")
    add = plan["add"]
    if add:
        out.append(
            f"  {verb} {len(add)} free-space samples, {clock(add[0][0])} to"
            f" {clock(add[-1][0])}"
        )
    for t, _ in plan["cleanups"]:
        out.append(f"  {verb} the cleanup of {clock(t)}")
    if plan["expected"]:
        out.append(
            f"  {verb} what {len(plan['expected'])} of those cleanups were expected to free"
        )
    if plan["ledgers"]:
        names = sorted(plan["ledgers"])
        out.append(
            f"  {verb} {len(names)} scan ledgers (what changed, on Trend),"
            f" {names[0][:10]} to {names[-1][:10]}"
        )
    if not space_changes(plan):
        out.append("  Nothing to add.")
    out.append(
        f"  Left alone: {plan['own']} samples from {plan['first']} on,"
        f" {plan['held']} Worldpoint already has, {plan['invalid']} not valid."
    )
    return [*out, *(f"  Not imported: {line}." for line in LEFT_OUT)]


def source_lines(before, after):
    out = ["Sources, read only: sha256 before and after"]
    for path in sorted(set(before) | set(after)):
        was, now = before.get(path), after.get(path)
        if was is not None and was == now:
            out.append(f"  unchanged  {was}  {short(path)}")
        else:
            out.append(
                f"  CHANGED    {was} -> {now}  {short(path)}"
                " (its own plugin wrote it during the run; the import opens it"
                " read only)"
            )
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="worldpoint import")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    ap.add_argument("--fill", action="store_true",
                    help="Worldpoint's first day alone, from the old Screen Time")  # fmt: skip
    args = ap.parse_args(argv)
    if args.apply and refuses_real():
        print("import: refused: a test never writes the real folders", file=sys.stderr)
        return 3
    paths = source_files()
    before = hashes(paths)
    fill = fill_plan() if args.fill else None
    plans = None if args.fill else (time_plan(), names_plan(), space_plan())
    verb, backups, failed = "Would take" if args.fill else "Would add", [], ""
    if args.apply:
        verb = "Took" if args.fill else "Added"
        stamp = units.local(time.time()).strftime("%Y%m%d-%H%M%S")
        try:
            if plans:
                backups = apply(plans, stamp)
            elif fill.get("record") and not fill.get("done"):
                backups = apply_fill(fill, stamp)
        except OSError as e:
            failed = f"Stopped: {e}. What was written before this is listed above."
    after = hashes(paths)
    head = "applied" if args.apply else "dry run, nothing was written"
    lines = [f"Worldpoint import: {head}.", ""]
    if plans:
        lines += [*time_lines(plans[0], verb), ""]
        lines += [*names_lines(plans[1], verb), ""]
        lines += [*space_lines(plans[2], verb), ""]
    else:
        lines += [*fill_lines(fill, verb), ""]
    lines += source_lines(before, after)
    if backups:
        lines += ["", "Backups, made before the first write:"]
        lines += [f"  {short(path)}" for path in backups]
    if failed:
        lines += ["", failed]
    print("\n".join(lines))
    unchanged = before == after and None not in before.values()
    return 0 if unchanged and not failed else 1


if __name__ == "__main__":
    sys.exit(main())
