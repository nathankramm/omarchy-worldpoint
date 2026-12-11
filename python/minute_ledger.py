#!/usr/bin/env python3
"""minute_ledger.py: the true ledger (M154). Every awake minute, with
everything active in it, labelled by python/minutes.py's one rule; and
history.json's days derived from it (history schema 2).

    minute_ledger.py tick              one minute's step, JSON in on stdin and
                                       out on stdout (qml/TimeService.qml)
    minute_ledger.py rebuild [--day D] write the day files as today's N and M
                                       label them (each minute's stored
                                       evidence decides busy or idle), and
                                       the history records again
    minute_ledger.py check [--days N]  the five invariants, one line each
    minute_ledger.py hours DAY         each hour's minutes by label (JSON)
    minute_ledger.py busy PERIOD KEY   the busy programs (JSON)

THE TICK is a pure step in spirit (plan §3.2): QML observes and hands over
the minute's observations and the state it was given last time; Python
decides, writes the ledger and returns the new state and the day records.
Its input:

    state        what the last tick returned (null on the shell's first)
    front        {app key: ms in front since the last tick}
    idle_edges   [[ms, is_idle], ...] the input-only idle monitor's changes
    idle_now     bool, the monitor now
    input_only   bool, whether the monitor sees input alone (else unknown)
    locked       bool, locked or the screensaver up at any time since
    open         [app key, ...] apps with a window open at any time since
                 (any workspace, shown or not; one key per app); absent from
                 a tracker before 0.9.7, which never said (M162)
    playing      {app key: since ms} players that were Playing
    clock        tests only (WORLDPOINT_TESTING=1): {wall, boot, mono,
                 boot_id, btime}

and its output: {state, today, records {day: history record}, persist,
notice, owner (this shell writes the ledger)}. `persist` is true when the ledger was written or a record's apps
changed: an idle minute writes nothing (blueprint §6). A run is written
when it closes (its label, its apps, the hour or the day change) and an open
run is checkpointed every CHECKPOINT_S, so a crash loses at most that.

A CLEAN STOP loses nothing (M174). A shell that is asked to stop (an update,
`omarchy restart shell`) leaves ledger/handover.json as its last act: the
tick input it would have sent next, with `stopped` and `at` (ms). The next
shell's first tick takes that state up instead of starting from the day
files, puts what the old shell saw after its last tick into the minute it
stopped in, and goes on as if the two were one shell. Only while the day
files are as that state last wrote them: anything written since holds it
already, and no run is ever written twice. A shell that is killed leaves
none: its minutes since the last write stay Not recorded.

THE LEDGER: ~/.config/omarchy/worldpoint/ledger/<YYYY-MM-DD>.json, 0600 in a
0700 folder: {schema 1, day, tz, rule, busy_cpu_s, busy_bytes, start, end,
runs, open, clock, capped?} (capped: the agents whose store was over
observe.STORE_FILES_CAP files that day, walked in part). Each run: {t0, t1, from, to, label, credit
{key: s}, front {key: s}, open? {key: minutes}, playing, agents, busy
[{name, cpu_s, bytes, minutes}], locked, placed, input?, evidence? (busy and idle runs: each
minute's three busiest programs), agent_io? ({agent: [both, log only, bytes
only]} minutes, tier 2's gate)}. The ledger's first day begins at its
first minute (M155): a day file from 0.9.5 may still hold `before`, the
tracker's part of that day, which nothing reads; python/fresh_start.py sets
a copy aside in before-ledger/. Never in it:
window or media titles, URLs, paths, command lines, log contents, keys.

A minute is final once nothing can change it: BRIDGE_S after it ends
(the input tail and the agent bridge look that far ahead).
"""

import argparse
import datetime
import fcntl
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ledger_shape
import minutes
import observe

SCHEMA = 1
# history.json's ledger blocks: 2 adds each app's tags and the open windows'
# reach (M162); 3 counts only by you and playing as Active, the card's time,
# and adds `own` (M164); the first tick after an update derives every older
# day again; 4 reads every day by today's N and M (M177: M tuned on real nights)
BLOCK_VERSION = 4
OBSERVED = ("by_you", "playing", "agent", "busy", "idle")
CHECKPOINT_S = 900
GAP_S = 150  # a tick later than this: the minutes between were not observed
JUMP_S = 120  # the wall clock and the boot clock apart by more: a clock change
KEEP_TIMES_S = 1800  # input spans and store changes kept this far back
# 2 adds `seen`, the day file a state last read or wrote and that file's own
# time (M176); 0.9.11's version 1 is carried over (`from_before`)
STATE_VERSION = 2
# what a state or a hand-over with a wrong value in it raises somewhere
SPOILED = (KeyError, TypeError, ValueError, AttributeError, IndexError, ArithmeticError)
HISTORY_SCHEMA = 2
PAUSED = "Screen time is paused"
ANOTHER_SHELL = "Another copy of the shell is recording: this one saves nothing."
NO_INPUT = (
    "This system cannot tell Worldpoint when you type: time at the laptop reads Idle."
)


def data_dir():
    return os.path.join(os.path.expanduser("~"), ".config", "omarchy", "worldpoint")


def ledger_dir():
    return os.path.join(data_dir(), "ledger")


def refuse_real_folder():
    """Under the test suite the real user's folder is never written (D38).
    WORLDPOINT_TEST_REAL_HOME stands in for the real home in the guard's own
    tests, which must never aim HOME at the real one: a broken guard would
    then write it."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return False
    real = os.environ.get("WORLDPOINT_TEST_REAL_HOME")
    try:
        import pwd

        real = real or pwd.getpwuid(os.getuid()).pw_dir
    except (KeyError, ImportError):
        return True
    return os.path.realpath(os.path.expanduser("~")) == os.path.realpath(real)


# ---- local time ----------------------------------------------------------------


def tz_name():
    tz = os.environ.get("TZ", "").lstrip(":")
    if tz:
        return tz
    try:
        target = os.readlink("/etc/localtime")
        return target.split("zoneinfo/", 1)[1] if "zoneinfo/" in target else target
    except OSError:
        return time.strftime("%Z")


def local(t):
    return datetime.datetime.fromtimestamp(t, datetime.UTC).astimezone()


def day_of(t):
    return local(t).date().isoformat()


def hour_of(t):
    return local(t).hour


def clock_text(t):
    return local(t).strftime("%H:%M")


def next_midnight(t):
    """The epoch of the local midnight after t (23, 24 or 25 hours on)."""
    d = local(t).date() + datetime.timedelta(days=1)
    return int(datetime.datetime(d.year, d.month, d.day).astimezone().timestamp())


def midnight_of(day):
    d = datetime.date.fromisoformat(day)
    return int(datetime.datetime(d.year, d.month, d.day).astimezone().timestamp())


def floor_minute(t):
    return int(t // 60) * 60


# ---- files ----------------------------------------------------------------------


def private_dir(path):
    old = os.umask(0o077)
    try:
        os.makedirs(path, exist_ok=True)
    finally:
        os.umask(old)
    if not os.path.islink(path):
        os.chmod(path, 0o700)


def write_json(path, doc):
    """Atomic and private: a temp file in the same folder, then a rename."""
    private_dir(os.path.dirname(path))
    tmp = f"{path}.tmp-{os.getpid()}"
    old = os.umask(0o077)
    try:
        with open(tmp, "w") as f:
            json.dump(doc, f, separators=(",", ":"), sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        os.umask(old)


def read_json(path):
    try:
        with open(path) as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def day_path(day):
    return os.path.join(ledger_dir(), f"{day}.json")


def day_files():
    try:
        names = os.listdir(ledger_dir())
    except OSError:
        return []
    return sorted(
        n[:-5]
        for n in names
        if len(n) == 15 and n.endswith(".json") and n[:4].isdigit()
    )


def load_day(day):
    """A day file, or None for one that cannot be worked with: no JSON,
    another schema, or a run with a value the code would stop on (M176)."""
    doc = read_json(day_path(day))
    if not doc or doc.get("schema") != SCHEMA or not ledger_shape.day_runs_ok(doc):
        return None
    return as_today(doc)


def stamp(day):
    """When a day file was last written, in its own words; None for no file
    that can be read."""
    return ((load_day(day) or {}).get("clock") or {}).get("wall")


def new_day_doc(day, start):
    return {"schema": SCHEMA, "day": day, "tz": tz_name(), "rule": minutes.RULE,
            "busy_cpu_s": minutes.BUSY_CPU_S, "busy_bytes": minutes.BUSY_BYTES,
            "start": start, "end": None, "runs": [], "open": None, "clock": None}  # fmt: skip


class Lock:
    """The ledger's one writer at a time: a tick that finds it held writes
    nothing this minute and keeps its runs for the next."""

    def __init__(self, wait=False):
        self.wait, self.fd = wait, None

    def __enter__(self):
        private_dir(ledger_dir())
        self.fd = os.open(
            os.path.join(ledger_dir(), ".lock"), os.O_RDWR | os.O_CREAT, 0o600
        )
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | (0 if self.wait else fcntl.LOCK_NB))
            return True
        except OSError:
            return False

    def __exit__(self, *exc):
        os.close(self.fd)


# ---- the shell that writes ---------------------------------------------------


def shell_pid():
    """This tick's shell: the nearest ancestor named quickshell or qs."""
    pid = os.getppid()
    for _ in range(8):
        try:
            with open(f"/proc/{pid}/stat") as f:
                comm, ppid, _, start = observe.parse_stat(f.read())
        except (OSError, ValueError, IndexError):
            break
        if comm in ("quickshell", "qs"):
            return pid, start
        pid = ppid
    return os.getppid(), 0


def alive(pid, start):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return observe.parse_stat(f.read())[3] == start
    except (OSError, ValueError, IndexError):
        return False


def may_write():
    """True for the shell that owns the ledger; a second shell never writes."""
    me = shell_pid()
    path = os.path.join(ledger_dir(), "writer.json")
    doc = read_json(path) or {}
    owner = (doc.get("pid"), doc.get("start"))
    if owner == me:
        return True
    if isinstance(owner[0], int) and alive(*owner):
        return False
    write_json(path, {"pid": me[0], "start": me[1]})
    return True


# ---- day records for history.json ------------------------------------------


def run_hour_ms(runs):
    """Active per clock hour: the card's chart, so by you and playing only."""
    hours = [0] * 24
    for run in runs:
        if run["label"] in minutes.ACTIVE:
            hours[hour_of(run["t0"])] += sum(run["credit"].values()) * 1000
    return hours


def record_of(runs, first=None):
    """A history.json day record (schema 2) from a day's runs alone: {total,
    apps, hours} are the Active credit (by you and playing, M164); `ledger`
    the day's accounting (ms), `own` the minutes on its own, and every
    app's full time with what it did. `first`: the minute the day began,
    when that is after its midnight (the ledger's first day): the day is
    partial, and says from when (M155)."""
    totals, apps, ran = minutes.summary(runs)
    hours = run_hour_ms(runs)
    block = {k: totals[k] for k in ("awake", "active", "own") + minutes.LABELS}
    block["rule"] = minutes.RULE
    block["v"] = BLOCK_VERSION
    block["ran"] = {k: {"ms": v[0], "how": v[1], "tags": dict(sorted(v[2].items()))}
                    for k, v in sorted(ran.items())}  # fmt: skip
    reach = open_reach(runs)
    if reach is not None:
        block["open_from"] = reach
    if first is not None:
        block["partial"] = True
        block["from"] = clock_text(first)
    return {"total": sum(apps.values()), "apps": dict(sorted(apps.items())),
            "hours": hours, "ledger": block}  # fmt: skip


def open_reach(runs):
    """How far a day's open windows were recorded (M162): "" for every
    observed minute, "HH:MM" from that minute on, None for none (a day
    recorded before 0.9.7). Asleep, off, Paused and Not recorded minutes
    observed nothing, so they ask nothing of it."""
    seen = sorted((r for r in runs if r["label"] in OBSERVED), key=lambda r: r["t0"])
    knows = [r for r in seen if "open" in r]
    if len(knows) == len(seen):
        return ""
    if not knows:
        return None
    return clock_text(knows[0]["t0"])


def working_runs(doc):
    """A day file's runs in working form (the open one last)."""
    runs = [stored_run(r) for r in doc.get("runs") or []]
    if isinstance(doc.get("open"), dict):
        runs.append(stored_run(doc["open"]))
    return runs


def stored_run(r):
    run = dict(r)
    run["busy"] = minutes.stored_busy(r)
    run["front"] = {k: s * 1000 for k, s in (r.get("front") or {}).items()}
    return run


def late_start(day, start):
    """The minute a day began, when that is after its midnight (the ledger's
    first day); else None."""
    if not isinstance(start, int) or isinstance(start, bool):
        return None
    try:
        return start if start > midnight_of(day) else None
    except (TypeError, ValueError):
        return None


def record_of_doc(doc):
    return record_of(working_runs(doc), late_start(doc.get("day"), doc.get("start")))


# ---- the tick -------------------------------------------------------------------


def blank_state():
    return {"v": STATE_VERSION, "last": None, "scan": 0, "counters": {},
            "input": {"since": None, "spans": []}, "changes": {}, "acc": {},
            "pending": [], "next": None, "day": None, "start": None, "open": None,
            "unwritten": [], "closing": [], "written": 0, "rebuilt": 0,
            "last_apps": None, "capped": [], "seen": None}  # fmt: skip


def acc_minute(state, m):
    key = str(m)
    if key not in state["acc"]:
        state["acc"][key] = {"m": m, "front": {}, "playing": {}, "locked": False,
                             "busy": {}, "agent_bytes": {}, "open": None}  # fmt: skip
    return state["acc"][key]


def observe_into(state, m, inp, busy, agent_bytes):
    """This tick's observations into minute m's accumulator."""
    a = acc_minute(state, m)
    for k, ms in (inp.get("front") or {}).items():
        # the tracker's own key, exactly: names.json renames by it, and every
        # place that shows it fences it (AGENTS.md, Data safety)
        if isinstance(ms, (int, float)) and ms > 0 and isinstance(k, str) and k:
            a["front"][k] = a["front"].get(k, 0) + int(ms)
    for k, since in (inp.get("playing") or {}).items():
        # a player that began after the minute ended played none of it
        if k and isinstance(since, (int, float)) and since / 1000 < m + minutes.MINUTE:
            k = observe.plain_key(k)
            a["playing"][k] = min(a["playing"].get(k, since), since)
    a["locked"] = a["locked"] or bool(inp.get("locked"))
    if isinstance(inp.get("open"), list):
        keys = {k for k in inp["open"] if isinstance(k, str) and k}
        keys |= steam_keys(inp.get("steam"), inp.get("ignored"))
        a["open"] = sorted(set(a.get("open") or []) | keys)
    for name, cpu, data in busy:
        e = a["busy"].setdefault(name, [0.0, 0])
        e[0] += cpu
        e[1] += data
    for agent, data in agent_bytes.items():
        a["agent_bytes"][agent] = a["agent_bytes"].get(agent, 0) + data


def steam_key(cls, title):
    """A Steam game's key as the tracker keys it in front (M165): a numeric
    id's manifest title, else the id; a slug's window title, else the slug
    (python/resolve_app.py, then the tracker's canonical name)."""
    import resolve_app

    if resolve_app._steam_class_appid(cls) is not None:
        name = resolve_app.steam_title_for_class(cls) or cls
    else:
        name = title.strip() or cls
    return resolve_app.BROWSER_BINARY_TO_APP.get(name, name)


def steam_keys(windows, ignored):
    """The keys of a minute's Steam windows, [class, title] pairs from the
    tracker, an ignored one left out by its name as the tracker would."""
    if not isinstance(windows, list) or not windows:
        return set()
    ignored = {i for i in ignored or () if isinstance(i, str)}
    keys = set()
    for w in windows:
        if not (isinstance(w, list) and len(w) == 2):
            continue
        cls, title = w
        if not (isinstance(cls, str) and isinstance(title, str)):
            continue
        if not cls.lower().startswith("steam_app_"):
            continue
        key = steam_key(cls, title)
        if key.strip().lower() not in ignored and cls.lower() not in ignored:
            keys.add(key)
    return keys


def apply_edges(state, inp, wall):
    """The idle monitor's changes as input spans: active from the input that
    woke it to BRIDGE_S before it went idle (nothing after the last input).
    A monitor that only reads as not idle, with no change seen (a shell
    that just started, a laptop that just woke), proves no input yet
    (M179): its span begins `assumed`, and counts only once it outlasts
    the 5 minutes any monitor takes to go idle."""
    box = state["input"]
    for t_ms, idle in sorted(inp.get("idle_edges") or [], key=lambda e: e[0]):
        t = t_ms / 1000
        if not idle and box["since"] is None:
            box["since"] = t
            box["assumed"] = False
        elif idle and box["since"] is not None:
            close_span(box, t)
    if not inp.get("idle_now", True) and box["since"] is None:
        box["since"] = wall
        box["assumed"] = True
    box["spans"] = [s for s in box["spans"] if s[1] >= wall - KEEP_TIMES_S]


def close_span(box, idle_at):
    """The monitor went idle at `idle_at`: the last input was BRIDGE_S
    before. A span that began with an input holds at least that input; one
    only assumed holds nothing unless an input came after it began."""
    since, last_input = box["since"], idle_at - minutes.BRIDGE_S
    box["since"] = None
    if box.get("assumed"):
        if last_input > since:
            box["spans"].append([since, last_input])
        return
    box["spans"].append([since, max(since, last_input)])


def input_spans(state, wall):
    """Every known input span, the open one to BRIDGE_S before now."""
    spans = [list(s) for s in state["input"]["spans"]]
    since = state["input"]["since"]
    proven = wall - minutes.BRIDGE_S
    if since is not None and proven >= since:
        spans.append([since, proven])
    return spans


def close_input_at(state, t):
    """A gap (sleep, a crash) ends input where it was last proven: BRIDGE_S
    before the last tick that saw the monitor active."""
    if state["input"]["since"] is not None:
        close_span(state["input"], t)


def working_at(state, m):
    """{agent: last change} for agents working in minute m."""
    out = {}
    for agent, times in state["changes"].items():
        for start, end in minutes.bridged(times):
            if start < m + minutes.MINUTE and end >= m:
                out[agent] = max(t for t in times if t < m + minutes.MINUTE)
    return out


def raw_of(state, a, input_only, paused):
    m = a["m"]
    busy = [[n, v[0], v[1]] for n, v in a["busy"].items()]
    agent_io = {}
    logged = {
        k
        for k, times in state["changes"].items()
        if any(m <= t < m + 60 for t in times)
    }
    for agent in set(a["agent_bytes"]) | logged:
        agent_io[agent] = [agent in logged, a["agent_bytes"].get(agent, 0) > 0]
    return {"m": m, "front": a["front"], "playing": a["playing"], "locked": a["locked"],
            "busy": busy, "agent_io": agent_io, "paused": paused(m),
            "input": True if input_only else None, "open": a.get("open")}  # fmt: skip


def paused_at(pause):
    def paused(m):
        if not pause:
            return False
        return m + 60 > pause["since"] and (
            pause["until"] is None or m < pause["until"]
        )

    return paused


def finalize(state, wall, out, upto=None):
    """Label every pending minute that nothing can change any more (or, at a
    gap, every one before `upto`) and append it to its run."""
    limit = upto if upto is not None else wall - minutes.BRIDGE_S - minutes.MINUTE
    spans = input_spans(state, wall)
    keep = []
    for raw in state["pending"]:
        if raw["m"] > limit:
            keep.append(raw)
            continue
        you = raw.get("input") is not None and minutes.overlaps(spans, raw["m"])
        working = {
            k: v for k, v in working_at(state, raw["m"]).items() if k in observe.TIER1
        }
        append_minute(state, minutes.final_minute(raw, you, working), out)
    state["pending"] = keep


def append_minute(state, minute, out):
    m = minute["m"]
    day = day_of(m)
    if state["day"] is None:
        open_day(state, day, m, out)
    elif day > state["day"]:
        close_day(state, m, out)
        open_day(state, day, m, out)
    run = state["open"]
    same = run is not None and minutes.signature(minute) == run_signature(run)
    if (
        same
        and hour_of(m) == hour_of(run["t0"])
        and day_of(run["t0"]) == day_of(m)
        and run["t1"] == m
    ):
        minutes.extend_run(run, minute)
        return
    if run is not None:
        close_run(state, out)
    state["open"] = minutes.new_run(minute)


def run_signature(run):
    return (run["label"], tuple(sorted(run["credit"])), tuple(sorted(run["front"])),
            tuple(run["playing"]), tuple(run["agents"]), run["locked"], run["placed"],
            run.get("input", "seen"), minutes.told_open(run))  # fmt: skip


def close_run(state, out):
    run = state["open"]
    state["open"] = None
    if run is None:
        return
    state["unwritten"].append(minutes.shown_run(run, clock_text))


def open_day(state, day, start, out):
    state["day"], state["start"] = day, start


def close_day(state, m, out):
    """The day ends at m: its runs wait, with its end, for the next write."""
    close_run(state, out)
    state["closing"].append({"day": state["day"], "start": state["start"], "end": m,
                             "runs": state["unwritten"]})  # fmt: skip
    state["unwritten"] = []


class Stale(Exception):
    """The day files are not as a tick's state last saw them: someone wrote
    since, and what this state holds may be in them already."""


def as_seen(state):
    """Whether the day file a state last read or wrote is still as it was
    then (M176). A tick whose shell was stopped can still be running when
    the next shell takes its hand-over and writes: whichever of the two
    comes second finds the file moved on, and writes nothing."""
    seen = state.get("seen")
    if seen is None:
        return not day_files()
    return stamp(seen[0]) == seen[1]


def from_before(state, wrote_last):
    """A state of 0.9.11's (version 1) as one of this version, so the
    update itself costs no minute: the same but for `seen`. The shell that
    is running wrote last, so its state has seen the newest day file as it
    is; a hand-over had only when it last wrote (`written`), which is what
    0.9.11 judged it by."""
    if not isinstance(state, dict) or state.get("v") != STATE_VERSION - 1:
        return state
    days = day_files()
    seen = None
    if days:
        seen = [
            days[-1],
            stamp(days[-1]) if wrote_last else state.get("written") or None,
        ]
    return dict(state, v=STATE_VERSION, seen=seen)


def flush(state, out, checkpoint=False):
    """Write what closed (and, at a checkpoint, the open run) to the day
    files, under the lock, if this shell owns the ledger. Held: it all
    waits for the next tick. A second shell drops it: the owner writes.
    Every file's content and record is worked out before any is written
    (M176): what cannot be worked out is never in a day file."""
    if not out.get("may_write"):
        state["unwritten"], state["closing"] = [], []
        return
    if not (state["unwritten"] or state["closing"] or checkpoint):
        return
    with Lock() as held:
        if not held:
            return
        if not as_seen(state):
            raise Stale
        days = [
            day_after(c["day"], c["start"], c["runs"], None, c["end"], out)
            for c in state["closing"]
        ]
        if state["day"]:
            open_run = (
                minutes.shown_run(state["open"], clock_text) if state["open"] else None
            )
            out["capped"] = state.get("capped") or []
            days.append(
                day_after(
                    state["day"],
                    state["start"],
                    state["unwritten"],
                    open_run,
                    None,
                    out,
                )
            )
        for doc, record, unreadable in days:
            write_day(doc, record, unreadable, out)
            state["seen"] = [doc["day"], out["clock"]["wall"]]
        state["closing"], state["unwritten"] = [], []
        if state["day"]:
            state["capped"] = []
        state["written"] = out["clock"]["wall"]


def day_after(day, start, runs, open_run, end, out):
    """A day file's next content and its history record, and whether a file
    that cannot be read is in its place. Nothing is written here."""
    doc = load_day(day)
    unreadable = doc is None and os.path.lexists(day_path(day))
    doc = doc or new_day_doc(day, start)
    if not ledger_shape.follows(doc, runs, open_run):
        raise ValueError("runs that are not whole, or not after the day file's")
    doc["runs"].extend(runs)
    doc["open"] = open_run
    if end is not None:
        doc["end"] = end
    if out.get("capped"):
        # the agents whose store was walked in part this day (STORE_FILES_CAP)
        doc["capped"] = sorted(set(doc.get("capped") or []) | set(out["capped"]))
    doc["clock"] = out["clock"]
    return doc, record_of_doc(doc), unreadable


def write_day(doc, record, unreadable, out):
    path = day_path(doc["day"])
    if unreadable:
        # set aside, never written over: what it holds may still be read by hand
        os.replace(path, f"{path}.unreadable-{int(out['clock']['wall'])}")
    write_json(path, doc)
    out["wrote"] = True
    out["records"][doc["day"]] = record


def synth(state, start, end, asleep_s, out, off_until=None, awake_until=None):
    """Minutes nothing observed, [start, end): asleep or off by the boot clock
    and the boot time; the rest awake but not recorded, placed at the gap's
    start (plan §2.5) and marked placed when sleep shares the gap. Before a
    boot (`off_until`), the laptop was awake for as long as the ledger was
    still being written (`awake_until`, M178): those minutes are Not
    recorded, never asleep, and only from there to the boot is it off."""
    if end <= start:
        return
    total = (end - start) // 60
    seen = off = 0
    if off_until is not None:
        if awake_until is not None:
            seen = max(0, min(total, (floor_minute(awake_until) - start) // 60))
        off = max(0, min(total, (floor_minute(off_until) - start) // 60) - seen)
    asleep = min(total - seen - off, max(0, round(asleep_s / 60)))
    awake = total - seen - off - asleep
    placed = awake > 0 and asleep > 0
    m = start
    for label, count, mark in (
        ("not_recorded", seen, False),
        ("asleep", off, False),
        ("not_recorded", awake, placed),
        ("asleep", asleep, False),
    ):
        for _ in range(count):
            append_minute(state, minutes.blank_minute(m, label, mark), out)
            m += 60


def recover(state, now, out, rest=None):
    """The shell's first tick: carry on from the last write, or begin. The
    ledger's first day begins at its first minute: nothing counted before
    it is part of it (M155). `rest`: a hand-over the day files have moved
    on from, with what it takes to label its minutes (M178)."""
    days = day_files()
    home = floor_minute(now["wall"]) - 60
    if not days:
        state["next"] = home
        today = day_of(home)
        state["day"], state["start"] = today, home
        out["first"] = True
        return
    doc = load_day(days[-1])
    state["seen"] = [days[-1], ((doc or {}).get("clock") or {}).get("wall")]
    if doc is None:
        state["next"] = home
        return
    runs = doc["runs"] + ([doc["open"]] if isinstance(doc.get("open"), dict) else [])
    last_end = runs[-1]["t1"] if runs else doc.get("start") or home
    if doc.get("end"):
        last_end = max(last_end, doc["end"])
    state["day"], state["start"] = doc["day"], doc.get("start")
    if isinstance(doc.get("open"), dict) and not doc.get("end"):
        state["open"] = stored_run(doc["open"])
    elif doc.get("end"):
        state["day"] = None
    clock = doc.get("clock") or {}
    state["next"] = last_end
    if rest is not None:
        take_rest(state, rest, home, now["wall"], out)
    gap(state, clock, now, state["next"], home, out)


def take_rest(state, rest, home, wall, out):
    """What a stopped shell saw that no day file holds (M178). Its
    hand-over is not taken up whole once the day files have moved on (a
    later shell wrote, then was killed with no hand-over of its own: a
    reboot signals the shell), but the minutes it observed after the day
    files' last one were seen, and are in no file: they get their labels,
    never Not recorded or asleep. Only minutes in a row from where the day
    files end, and none the stopped shell did not see."""
    left, input_only, pause = rest
    old = json.loads(json.dumps(left["state"]))
    take_left(old, left)
    close_input_at(old, old["last"]["wall"])
    take_acc(old, None, input_only, pause)
    kept, m = [], state["next"]
    for raw in old["pending"]:
        if raw["m"] == m and m < home:
            kept.append(raw)
            m += minutes.MINUTE
    if not kept:
        return
    state["input"]["spans"], state["changes"] = old["input"]["spans"], old["changes"]
    state["pending"] = kept
    finalize(state, wall, out, upto=math.inf)
    state["next"] = m


def gap(state, last, now, start, end, out):
    """The minutes [start, end) no tick observed, from the clocks."""
    if end <= start:
        return
    if last.get("boot_id") and last.get("boot_id") == now.get("boot_id"):
        asleep = max(0.0, (now["boot"] - last["boot"]) - (now["mono"] - last["mono"]))
        synth(state, start, end, asleep, out)
    else:
        since_boot = max(0.0, now.get("boot", 0) - now.get("mono", 0))
        synth(state, start, end, since_boot, out, off_until=now.get("btime") or None,
              awake_until=last.get("wall"))  # fmt: skip


def scan_stores(state, now, procs):
    since = state["scan"] or now["wall"] - minutes.MINUTE
    found, capped = observe.store_changes(os.path.expanduser("~"), procs, since)
    if capped:
        # kept until the day file is next written (flush), which says so
        state["capped"] = sorted(set(state.get("capped") or []) | capped)
    for agent, times in found.items():
        mine = state["changes"].setdefault(agent, [])
        for t in times:
            # one change a minute is enough to tell a minute worked: the first and last
            per = [x for x in mine if floor_minute(x) == floor_minute(t)]
            if len(per) < 2:
                mine.append(t)
            elif t > max(per):
                # the minute's later change moves up: keep its first and this
                last = max(per)
                mine[:] = [x for x in mine if x != last] + [t]
        mine.sort()
    for agent in list(state["changes"]):
        state["changes"][agent] = [
            t for t in state["changes"][agent] if t >= now["wall"] - KEEP_TIMES_S
        ]
        if not state["changes"][agent]:
            del state["changes"][agent]
    state["scan"] = now["wall"]


def handover_path():
    return os.path.join(ledger_dir(), "handover.json")


def handed_over(may_write):
    """What a shell that stopped cleanly left (M174), or None: for the shell
    that owns the ledger, a state of this version with every value of its
    kind (M176). Whether it is taken up whole is `as_seen`'s to say."""
    if not may_write:
        return None
    left = read_json(handover_path())
    if isinstance(left, dict):
        left["state"] = from_before(left.get("state"), False)
    return left if ledger_shape.left_ok(left, STATE_VERSION) else None


def take_left(state, left):
    """What the stopped shell saw after its last tick: its monitor's changes,
    and the rest into the minute it stopped in (the minute before, for a
    tick it had sent that never answered)."""
    at = left.get("at")
    if isinstance(at, bool) or not isinstance(at, (int, float)):
        return
    stopped = at / 1000
    if not 0 <= stopped - state["last"]["wall"] <= GAP_S:
        return
    apply_edges(state, left, stopped)
    m = floor_minute(stopped) - (0 if left.get("stopped") is True else minutes.MINUTE)
    if m >= (state["next"] or 0):
        observe_into(state, m, left, [], {})


def tick(inp):
    """One minute's step. It never stops on what it was handed (M176): a
    hand-over it cannot use is left, and a state it cannot use is dropped,
    and the ledger carries on from the day files as after a crash."""
    if refuse_real_folder():
        return {
            "state": inp.get("state"),
            "error": "refused: the real folder under WORLDPOINT_TESTING=1",
        }
    state = from_before(inp.get("state"), True)
    if isinstance(state, dict) and state.get("v") == STATE_VERSION:
        try:
            return step(inp, state, None)
        except Stale:
            return start_over(inp)
        except SPOILED:
            return step(inp, None, None)
    left = handed_over(may_write())
    if left is not None:
        try:
            # whole, only while the day files are as its state last saw
            # them: a tick that wrote since has its runs, and taking them
            # up again would write them twice. Else only what it saw that
            # the day files do not hold (M178)
            if as_seen(left["state"]):
                return step(inp, None, left)
            return step(inp, None, None, rest=left)
        except (Stale, *SPOILED):
            pass
    return step(inp, None, None)


def start_over(inp):
    """A tick whose day files moved on under it: it writes nothing, and its
    answer holds no state, so the next tick begins from the day files as a
    new shell does. Its runs are either in them already or Not recorded."""
    now = observe.clocks(inp.get("clock"))
    return {"state": {"v": 0}, "today": day_of(floor_minute(now["wall"]) - 60),
            "records": {}, "persist": False, "notice": "", "wrote": False,
            "owner": may_write()}  # fmt: skip


def step(inp, state, left, rest=None):
    now = observe.clocks(inp.get("clock"))
    wall = now["wall"]
    out = {"records": {}, "clock": {k: now.get(k) for k in ("wall", "boot", "mono", "boot_id")},
           "may_write": False, "notice": ""}  # fmt: skip
    out["may_write"] = may_write()
    if not out["may_write"]:
        out["notice"] = ANOTHER_SHELL
    pause = observe.pause(os.path.join(data_dir(), "pause.json"))
    if (
        pause
        and pause["since"] <= wall
        and (pause["until"] is None or pause["until"] > wall)
    ):
        out["notice"] = PAUSED
    input_only = bool(inp.get("input_only")) and observe.input_only()
    if not input_only:
        out["notice"] = out["notice"] or NO_INPUT
    home = floor_minute(wall) - 60
    first = state is None
    if first and left is not None:
        # M174: the shell before this one stopped cleanly: one shell in two
        state, first = left["state"], False
        take_left(state, left)
    elif first:
        state = blank_state()
        recover(state, now, out, rest and (rest, input_only, pause))
    procs = observe.processes()
    last = state["last"] or now
    busy, agent_bytes = [], {}
    if not first:
        awake_s = now.get("mono", 0) - last.get("mono", 0)
        busy, agent_bytes = observe.busy_programs(
            procs, state["counters"], observe.windows(), awake_s
        )
    state["counters"] = observe.counters(procs)
    if not first:
        moved = abs((wall - last["wall"]) - (now["boot"] - last["boot"])) > JUMP_S
        late = now["boot"] - last["boot"] > GAP_S or last.get("boot_id") != now.get(
            "boot_id"
        )
        if moved or late:
            # what was observed before the gap is all there will be
            close_input_at(state, last["wall"])
            take_acc(state, None, input_only, pause)
            finalize(state, wall, out, upto=math.inf)
            if home > state["next"]:
                gap(state, last, now, state["next"], home, out)
                state["next"] = home
    # after a gap: the monitor's edges are stamped after waking, so input
    # before the gap ended at its last proof (close_input_at) and they
    # tell only what came after
    apply_edges(state, inp, wall)
    scan_stores(state, now, procs)
    if home >= state["next"]:
        observe_into(state, home, inp, busy, agent_bytes)
    take_acc(state, home, input_only, pause)
    finalize(state, wall, out)
    rebuilt(state, out)
    upgrade_blocks(state, out)
    due = state["open"] is not None and wall - (state["written"] or 0) >= CHECKPOINT_S
    flush(state, out, checkpoint=due or out.get("first", False))
    state["last"] = out["clock"]
    today = state["day"] or day_of(home)
    record = today_record(state)
    out["records"][today] = record
    persist = out.get("wrote", False) or record.get("apps") != state.get("last_apps")
    state["last_apps"] = record.get("apps")
    return {"state": state, "today": today, "records": out["records"],
            "persist": persist, "notice": out["notice"], "wrote": out.get("wrote", False),
            "owner": out["may_write"]}  # fmt: skip


def take_acc(state, home, input_only, pause):
    """Accumulated minutes before `home` (all, for None) are observed whole:
    they join the minutes waiting to be labelled."""
    for key in sorted(state["acc"], key=int):
        a = state["acc"][key]
        if home is None or a["m"] < home:
            del state["acc"][key]
            state["pending"].append(raw_of(state, a, input_only, paused_at(pause)))
            state["next"] = max(state["next"] or 0, a["m"] + 60)
    state["pending"].sort(key=lambda r: r["m"])


def rebuilt(state, out):
    """After `rebuild`, the days it wrote go back to history.json once."""
    path = os.path.join(ledger_dir(), "rebuilt.json")
    try:
        mtime = os.stat(path).st_mtime
    except OSError:
        return
    if mtime <= state["rebuilt"]:
        return
    state["rebuilt"] = mtime
    for day in (read_json(path) or {}).get("days") or []:
        doc = load_day(day) if isinstance(day, str) else None
        if doc and day != state["day"]:
            out["records"][day] = record_of_doc(doc)
    out["wrote"] = True


def upgrade_blocks(state, out):
    """After an update to a newer block (BLOCK_VERSION): every earlier
    day's record derived again from its file, so its block says what this
    version says (each app's tags; that no window was recorded, M162; Active
    as by you and playing, M164; busy and idle by today's N and M, M177).
    Nothing in a day file changes. `blocks.json` says it was done only once
    history.json is seen to hold every such day at this version (M180):
    until then the days it does not hold are handed back again each tick,
    since a tracker may drop a record (0.9.12's kept only three days)."""
    if not out.get("may_write") or not os.path.isdir(ledger_dir()):
        return
    path = os.path.join(ledger_dir(), "blocks.json")
    done = read_json(path) or {}
    if done.get("v") == BLOCK_VERSION and done.get("held") is True:
        return
    first = done.get("v") != BLOCK_VERSION
    days = [d for d in day_files() if d != state["day"]]
    behind = days if first else blocks_behind(days)
    for day in behind:
        doc = load_day(day)
        if doc:
            out["records"][day] = record_of_doc(doc)
            out["wrote"] = True
    if first or not behind:
        write_json(path, {"v": BLOCK_VERSION, "held": not first, "at": time.time()})


def blocks_behind(days):
    """The days of these whose block in history.json is another version's.
    A day history.json does not hold, or holds with no block, is not the
    ledger's to put back: it may have gone to the archive."""
    hist = history_days()
    behind = []
    for day in days:
        block = hist[day].get("ledger") if isinstance(hist.get(day), dict) else None
        if isinstance(block, dict) and block.get("v") != BLOCK_VERSION:
            behind.append(day)
    return behind


def today_record(state):
    """Today's record: the day file as written, the closed runs not yet
    written, and the open run."""
    if not state["day"]:
        return record_of([])
    doc = load_day(state["day"]) or {"runs": [], "start": state["start"]}
    runs = [stored_run(r) for r in doc.get("runs") or []]
    runs += [stored_run(r) for r in state["unwritten"]]
    if state["open"] is not None:
        runs.append(state["open"])
    return record_of(runs, late_start(state["day"], doc.get("start")))


# ---- rebuild: today's N and M over the stored evidence ---------------------------


def spread(total, lengths):
    """A whole number split over pieces by their lengths, in whole numbers
    that add up to it (largest remainder, the earlier piece first)."""
    whole = sum(lengths)
    exact = [total * n / whole for n in lengths]
    out = [int(x) for x in exact]
    order = sorted(range(len(lengths)), key=lambda i: (-(exact[i] - out[i]), i))
    for i in order[: total - sum(out)]:
        out[i] += 1
    return out


def hot_minutes(name, evidence, cpu_s, data):
    """The minutes of these a program was over N or M in."""
    return sum(
        any(e[0] == name and minutes.over(e, cpu_s, data) for e in busy)
        for busy in evidence
    )


def relabel(run, cpu_s, data):
    """A stored busy or idle run labelled again by another N and M, from
    its minutes' evidence; any other run, and one whose evidence does not
    reach its end, as it is. Nothing the run holds is lost (M177): where
    every minute keeps its label the run stays one run, only its programs'
    busy minutes counted again; where some change it is cut there, and
    what it holds for the whole run (the seconds in front, the minutes each
    window was open, the agents' bytes) is shared out over the pieces by
    their lengths, adding up to what it was."""
    evidence = run.get("evidence")
    count = (run["t1"] - run["t0"]) // 60
    if run["label"] not in ("busy", "idle") or not isinstance(evidence, list):
        return [run]
    if len(evidence) < count:
        return [run]
    evidence = evidence[:count]
    names = [minutes.busiest(busy, cpu_s, data) for busy in evidence]
    cuts = [i for i in range(1, count) if names[i] != names[i - 1]] + [count]
    pieces, start = [], 0
    for end in cuts:
        pieces.append((start, end, names[start]))
        start = end
    lengths = [end - start for start, end, _ in pieces]
    shared = {
        key: {k: spread(v, lengths) for k, v in (run.get(key) or {}).items()}
        for key in ("front", "open")
    }
    io = {a: [spread(c, lengths) for c in counts]
          for a, counts in (run.get("agent_io") or {}).items()}  # fmt: skip
    out = []
    for n, (start, end, name) in enumerate(pieces):
        piece = dict(run)
        piece["t0"], piece["t1"] = run["t0"] + start * 60, run["t0"] + end * 60
        piece["from"], piece["to"] = clock_text(piece["t0"]), clock_text(piece["t1"])
        piece["label"] = "busy" if name else "idle"
        piece["credit"] = {name: (end - start) * 60} if name else {}
        piece["evidence"] = evidence[start:end]
        for key, parts in shared.items():
            if key in run:
                piece[key] = {
                    k: v[n] for k, v in parts.items() if v[n] or len(pieces) == 1
                }
        if "agent_io" in run:
            piece["agent_io"] = {a: [c[n] for c in counts] for a, counts in io.items()}
        piece["busy"] = piece_busy(
            run, evidence[start:end], len(pieces) == 1, cpu_s, data
        )
        out.append(piece)
    return out


def piece_busy(run, evidence, whole, cpu_s, data):
    """A relabelled piece's busy programs. The whole run: the ones it had,
    their totals as recorded, their busy minutes counted again. A part of
    it: what its own minutes' evidence holds."""
    if whole:
        return [dict(b, minutes=hot_minutes(b["name"], evidence, cpu_s, data))
                for b in run.get("busy") or []]  # fmt: skip
    totals = {}
    for busy in evidence:
        for name, cpu, moved in busy:
            t = totals.setdefault(name, [0.0, 0, 0])
            t[0] += cpu
            t[1] += moved
            t[2] += minutes.over([name, cpu, moved], cpu_s, data)
    return minutes.shown_run({"busy": totals, "front": {}, "t0": 0, "t1": 0},
                             lambda _: "")["busy"]  # fmt: skip


def relabelled(doc, cpu_s, data):
    """A day file's content labelled by this N and M (nothing is written)."""
    out = dict(doc)
    out["runs"] = [piece for r in doc["runs"] for piece in relabel(r, cpu_s, data)]
    if isinstance(doc.get("open"), dict):
        *closed, out["open"] = relabel(doc["open"], cpu_s, data)
        out["runs"] += closed
    out["busy_cpu_s"], out["busy_bytes"], out["rule"] = cpu_s, data, minutes.RULE
    return out


def as_today(doc):
    """A day as today's N and M read it (M177). A day file says which
    numbers labelled its busy and idle minutes; one labelled by others is
    labelled again here, in memory, from the evidence it holds, so every
    reader (the records, the Ledger, Ask, check) sees one rule. The file
    itself changes only when it is next written: today's, or by `rebuild`."""
    numbers = (minutes.BUSY_CPU_S, minutes.BUSY_BYTES)
    if (doc.get("busy_cpu_s"), doc.get("busy_bytes")) == numbers:
        return doc
    return relabelled(doc, *numbers)


def rebuild_day(day, cpu_s=None, data=None):
    cpu_s = minutes.BUSY_CPU_S if cpu_s is None else cpu_s
    data = minutes.BUSY_BYTES if data is None else data
    doc = load_day(day)
    if doc is None:
        return None
    return relabelled(doc, cpu_s, data)


def rebuild(days):
    if refuse_real_folder():
        print("refused: the real folder under WORLDPOINT_TESTING=1", file=sys.stderr)
        return 3
    done = []
    with Lock(wait=True):
        for day in days:
            doc = rebuild_day(day)
            if doc is not None:
                write_json(day_path(day), doc)
                done.append(day)
        write_json(
            os.path.join(ledger_dir(), "rebuilt.json"),
            {"days": done, "at": time.time()},
        )
    print(
        f"Rebuilt {len(done)} day{'s' if len(done) != 1 else ''}; history follows at the next minute."
    )
    return 0


# ---- check: the five invariants (plan §3.4) ----------------------------------------


INVARIANTS = (
    "the day's runs cover it exactly, no gap or overlap",
    "each run's credit is its length; Active is the credit by you and playing",
    "Active, on its own, Idle, Paused and Not recorded make Awake; Awake and asleep make the day",
    "no app's time is more than its time ran in all",
    "history.json's day equals the ledger's, once the day has closed",
)


def check_doc(doc, history_day=None, first=False):
    """[(invariant number, what fails)] for one day file; [] when it holds.
    `first`: the ledger's first day, which begins at its first minute."""
    fails = []
    runs = sorted(working_runs(doc), key=lambda r: r["t0"])
    start = doc.get("start")
    end = doc.get("end")
    complete = end is not None
    t = start
    for r in runs:
        if r["t0"] != t:
            fails.append(
                (1, f"{clock_text(t)}: a {'gap' if r['t0'] > t else 'overlap'}")
            )
        t = r["t1"]
    if complete and t != end:
        fails.append(
            (1, f"the runs end at {clock_text(t)}, the day at {clock_text(end)}")
        )
    if complete and not first:
        if start != midnight_of(doc["day"]):
            fails.append((1, "the day does not start at midnight"))
        elif end != next_midnight(start) and doc.get("tz") == tz_name():
            fails.append((1, f"the day is {(end - start) // 60} minutes long"))
    for r in runs:
        credit = sum(r["credit"].values())
        want = r["t1"] - r["t0"] if r["label"] in minutes.CREDITED else 0
        if credit != want:
            fails.append(
                (
                    2,
                    f"{r.get('from', clock_text(r['t0']))}: credit {credit} s of {want}",
                )
            )
    record = record_of_doc(doc)
    block = record["ledger"]
    if record["total"] != block["active"]:
        fails.append((2, "the card's time is not by you and playing"))
    if (
        block["active"]
        + block["own"]
        + block["idle"]
        + block["paused"]
        + block["not_recorded"]
        != block["awake"]
    ):
        fails.append((3, "the labels do not add up to Awake"))
    if complete and block["awake"] + block["asleep"] != (end - start) * 1000:
        fails.append((3, "Awake and asleep do not add up to the day"))
    credit_apps = record_of(runs)["apps"]
    for k, ms in credit_apps.items():
        if ms > block["ran"].get(k, {}).get("ms", 0):
            fails.append(
                (
                    4,
                    f"an app's time is more than its time ran in all ({observe.plain_key(k, 40)!r})",
                )
            )
    # today's record in history.json is ahead of the day file between
    # checkpoints (the tick hands over runs not yet written): a closed day only
    if history_day is not None and complete:
        for field in ("total", "apps", "hours"):
            if history_day.get(field) != record.get(field):
                fails.append((5, f"history.json's {field} differs"))
        mine = {k: v for k, v in (history_day.get("ledger") or {}).items()}
        if mine != block:
            fails.append((5, "history.json's ledger block differs"))
    return fails


def history_days():
    doc = read_json(os.path.join(data_dir(), "history.json")) or {}
    days = doc.get("days")
    return days if isinstance(days, dict) else {}


def check_days(last_days=7):
    """The five invariants on the last `last_days` days (0: every day)."""
    every = day_files()
    days = every[-last_days:] if last_days else every
    hist = history_days()
    results = []
    for day in days:
        doc = load_day(day)
        if doc is None:
            results.append(
                {"day": day, "ok": False, "fails": [[0, "the day file cannot be read"]]}
            )
            continue
        fails = check_doc(doc, hist.get(day), first=day == every[0])
        results.append({"day": day, "ok": not fails, "fails": [list(f) for f in fails]})
    return {"schema": 1, "invariants": list(INVARIANTS), "days": results,
            "ok": all(r["ok"] for r in results)}  # fmt: skip


def check(last_days=7, as_json=False):
    doc = check_days(last_days)
    results = doc["days"]
    if as_json:
        print(json.dumps(doc))
    else:
        if not results:
            print("No ledger yet.")
        for r in results:
            line = "holds" if r["ok"] else "; ".join(f"{n}: {w}" for n, w in r["fails"])
            print(f"{r['day']}: {line}")
    return 0 if doc["ok"] else 1


# ---- figures: a day's hours, the busy programs ---------------------------------------


HOW_LABELS = {"by_you": "by you", "playing": "playing", "agent": "agents", "busy": "busy",
              "idle": "Idle", "paused": "Paused", "not_recorded": "Not recorded",
              "asleep": "asleep or off"}  # fmt: skip


def engine():
    """The Time engine, for its names and its time format (one of each)."""
    import screen_time

    return screen_time


def names_for(keys):
    st = engine()
    path = os.path.join(data_dir(), "names.json")
    return st.Names(*st.load_names(path), set(keys))


def hours_doc(day):
    """`worldpoint json ledger-hours`: each clock hour's minutes by label,
    every one with its text (M154)."""
    doc = load_day(day)
    if doc is None:
        return {
            "schema": 1,
            "day": day,
            "state": "none",
            "note": NO_LEDGER_DAY,
            "hours": [],
        }
    st = engine()
    minutes_at = [dict.fromkeys(minutes.LABELS, 0) for _ in range(24)]
    for r in working_runs(doc):
        minutes_at[hour_of(r["t0"])][r["label"]] += (r["t1"] - r["t0"]) // 60
    hours = []
    for h, by in enumerate(minutes_at):
        parts = [
            {"name": HOW_LABELS[label], "text": st.fmt(n * 60_000)}
            for label, n in by.items()
            if n
        ]
        active = sum(by[label] for label in minutes.ACTIVE)
        own = sum(by[label] for label in minutes.ON_ITS_OWN)
        hours.append({"hour": h, "label": st.hour_name(h), "active_text": st.fmt(active * 60_000),
                      "own_text": st.fmt(own * 60_000), "parts": parts})  # fmt: skip
    return {"schema": 1, "day": day, "state": "ok", "note": "", "hours": hours,
            "stretches": stretches(working_runs(doc), st)}  # fmt: skip


def clock_words(t):
    """A time of day as people say it: "1 AM", "4:22 AM", "12 PM"."""
    at = local(t)
    h = f"{(at.hour + 11) % 12 + 1}"
    m = f":{at.minute:02d}" if at.minute else ""
    return f"{h}{m} {'AM' if at.hour < 12 else 'PM'}"


def stretches(runs, st):
    """The day as stretches: runs one after another that went to the same
    thing and the same apps, as one, across the hours (a run never crosses
    an hour). Each with its times, its words, who, and how long: what a
    task quotes for a span ("From 1 AM to 4:22 AM, Claude Code worked")."""
    merged = []
    for r in sorted(runs, key=lambda r: r["t0"]):
        who = tuple(sorted(r["credit"]))
        last = merged[-1] if merged else None
        if (
            last
            and last["label"] == r["label"]
            and last["who"] == who
            and last["t1"] == r["t0"]
        ):
            last["t1"] = r["t1"]
            for k, sec in r["credit"].items():
                last["credit"][k] = last["credit"].get(k, 0) + sec
            continue
        merged.append({"label": r["label"], "who": who, "t0": r["t0"], "t1": r["t1"],
                       "credit": dict(r["credit"])})  # fmt: skip
    names = names_for({k for m in merged for k in m["who"]})
    out = []
    for m in merged:
        apps = sorted(by_app(m["credit"], names), key=lambda kv: (-kv[1], kv[0]))
        out.append({"from": clock_words(m["t0"]), "to": clock_words(m["t1"]),
                    "what": HOW_LABELS[m["label"]], "text": st.fmt((m["t1"] - m["t0"]) * 1000),
                    "who": [{"name": n, "text": st.fmt(sec * 1000)} for n, sec in apps]})  # fmt: skip
    return out


def by_app(credit, names):
    """[(name, seconds)]: one entry per app, whichever of its keys; two apps
    that share a name stay two (M172)."""
    apps = {}
    for key, sec in credit.items():
        app = names.group(key)
        apps[app] = apps.get(app, 0) + sec
    return [
        (names.label(app_key(names, app, credit)), sec) for app, sec in apps.items()
    ]


def app_key(names, app, credit):
    """The smallest of an app's keys among these: its name is the app's."""
    return min(k for k in credit if names.group(k) == app)


NO_LEDGER_DAY = (
    "No ledger for this day: it was before the ledger began, or the laptop was off."
)
WORTH_A_LOOK_MIN = 60  # busy this long while nobody was there


def busy_doc(days):
    """`worldpoint json busy`: every program that was over N or M in a minute,
    by its name, with its CPU and data, and the ones busy over an hour while
    nobody was there marked worth a look (M154). The engine marks; an AI
    only quotes."""
    programs = {}
    for day in days:
        doc = load_day(day)
        for r in working_runs(doc) if doc else []:
            away = r["label"] != "by_you"
            for name, (cpu, data, hot) in minutes.stored_busy(r).items():
                p = programs.setdefault(name, [0.0, 0, 0, 0])
                p[0] += cpu
                p[1] += data
                p[2] += hot
                p[3] += hot if away else 0
    st = engine()
    names = names_for(programs)
    apps = {}
    for key, figures in programs.items():
        # one row per app, whichever of its keys was busy (M172)
        a = apps.setdefault(names.group(key), [[], [0.0, 0, 0, 0]])
        a[0].append(key)
        a[1] = [x + y for x, y in zip(a[1], figures)]
    rows = []
    for keys, (cpu, data, hot, away) in apps.values():
        if not hot:
            continue
        key = min(keys)
        rows.append({
            "name": names.label(key), "key": key, "keys": sorted(keys),
            "busy_text": st.fmt(hot * 60_000), "away_text": st.fmt(away * 60_000),
            "cpu_text": f"{round(cpu):,} CPU-seconds", "data_text": units_size(data),
            "worth_a_look": away > WORTH_A_LOOK_MIN, "busy_minutes": hot,
        })  # fmt: skip
    rows.sort(key=lambda p: (-p["busy_minutes"], p["name"]))
    return {"schema": 1, "first_day": days[0] if days else "", "last_day": days[-1] if days else "",
            "rule_text": BUSY_RULE.format(cpu=minutes.BUSY_CPU_S, data=units_size(minutes.BUSY_BYTES)),
            "worth_a_look_text": WORTH_A_LOOK, "programs": rows,
            "note": "" if any(load_day(d) for d in days) else NO_LEDGER_PERIOD}  # fmt: skip


BUSY_RULE = "A program keeps the laptop busy in a minute it uses {cpu:g} CPU-seconds or moves {data}."
WORTH_A_LOOK = "Busy for over an hour while nobody was at the laptop."
NO_LEDGER_PERIOD = "No ledger for this period yet."


def units_size(n):
    import units

    return units.fine_size(n)


def period_days(kind, key):
    if kind == "day":
        return [key]
    d = datetime.date.fromisoformat(
        key + ("-01" if kind == "month" else "-01-01" if kind == "year" else "")
    )
    if kind == "week":
        d -= datetime.timedelta(days=d.weekday())
        return [(d + datetime.timedelta(days=i)).isoformat() for i in range(7)]
    have = day_files()
    prefix = key + "-"
    return [day for day in have if day.startswith(prefix)]


# ---- Pause (M154): the one switch a user flips ------------------------------------

PAUSED_NOW = "Paused. Ask again to start recording."
RESUMED = "Recording again."


def pause_toggle(minutes_=None):
    """Pause screen time (until resumed, or for `minutes_`), or resume it if
    it is paused. pause.json is this verb's alone; the tick only reads it."""
    if refuse_real_folder():
        print("refused: the real folder under WORLDPOINT_TESTING=1", file=sys.stderr)
        return 3
    path = os.path.join(data_dir(), "pause.json")
    now = time.time()
    held = observe.pause(path)
    on = (
        held is not None
        and held["since"] <= now
        and (held["until"] is None or held["until"] > now)
    )
    if on:
        write_json(path, {"since": held["since"], "until": now})
        print(RESUMED)
        return 0
    until = now + minutes_ * 60 if minutes_ else None
    write_json(path, {"since": now, "until": until})
    print(PAUSED_NOW)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minute_ledger.py")
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("tick")
    sub.add_parser("ticks")
    pz = sub.add_parser("pause")
    pz.add_argument("--minutes", type=int)
    r = sub.add_parser("rebuild")
    r.add_argument("--day", action="append")
    c = sub.add_parser("check")
    c.add_argument("--days", type=int, default=7)
    c.add_argument("--json", action="store_true")
    h = sub.add_parser("hours")
    h.add_argument("day")
    b = sub.add_parser("busy")
    b.add_argument("kind", choices=("day", "week", "month", "year"))
    b.add_argument("key")
    args = ap.parse_args(argv)
    if args.verb == "tick":
        try:
            inp = json.loads(
                sys.stdin.readline() or "{}"
            )  # one line, as archive_days.py
        except ValueError:
            inp = {}
        print(
            json.dumps(
                tick(inp if isinstance(inp, dict) else {}), separators=(",", ":")
            )
        )
        return 0
    if args.verb == "ticks":
        # the tests' made-up laptop: a whole stream in one process, a tick a
        # line; never the real folder (tick refuses it under testing)
        if not observe.TESTING:
            print("ticks: only under the tests", file=sys.stderr)
            return 2
        for line in sys.stdin:
            out = tick(json.loads(line))
            print(json.dumps(out, separators=(",", ":")), flush=True)
        return 0
    if args.verb == "pause":
        return pause_toggle(args.minutes)
    if args.verb == "rebuild":
        return rebuild(args.day or day_files())
    if args.verb == "check":
        return check(args.days, args.json)
    if args.verb == "hours":
        print(json.dumps(hours_doc(args.day)))
        return 0
    print(json.dumps(busy_doc(period_days(args.kind, args.key))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
