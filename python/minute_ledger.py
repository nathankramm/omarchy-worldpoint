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
none: its minutes since the last write stay Not recorded, before a boot
too, where nothing says how long it ran (M242: a checkpoint's length).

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

THE CLOCK SET BACK (M201). A ledger can come to stand ahead of the clock:
the date set ahead by mistake and put right, a hardware clock that runs
ahead until the network corrects it. Minutes nobody observed that stand
ahead of the clock are taken back, with all that follows them, and the
tick records again from the present minute. Minutes a tick did observe
are waited for, for up to an hour (WAIT_S) and never past the end of the
stretch being recorded; the notice says when recording starts again. A
day file that loses a minute is kept as it was beside itself
(<day>.json.ahead-<time>): renamed or linked, never deleted.
"""

import argparse
import contextlib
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
# day again; 4 reads every day by today's N and M (M177: M tuned on real nights);
# 5 adds each app's `own`: the agent and busy minutes the rule gave it (M195);
# 6 holds nothing new: a day is read in the zone it was recorded in (M243),
# which arrived after 5 and changes what a day's record is, so a day a tree
# in between derived is derived once more (M288)
BLOCK_VERSION = 6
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
# minutes no tick observed: a gap's own (synth). Every other label was seen
SYNTHETIC = ("not_recorded", "asleep")
# the ledger may stand this far past the minute a tick observes with no
# clock set back: a hand-over's own minute, taken up within that minute
AHEAD_S = 2 * minutes.MINUTE
# minutes seen under a clock that is proven to have run ahead are waited
# for this long, the ones in the stretch a tick was recording
WAIT_S = 3600
# M276: the ticks in a row that must find the clock behind the ledger
# before anything is taken back. One reading of a clock proves nothing
BEHIND = 3
AHEAD = "ahead"  # a day file set aside: <day>.json.ahead-<time>
CLOCK_BACK = "The clock was set back: recording starts again at {at}."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")  # fmt: skip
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


# M243: the zone a day is being read in: its own, the one its file names.
# None: the laptop's zone now, which is every minute as it is recorded
ZONE = None


def zone_named(name):
    """The zone a day file names, or None for the laptop's own: when that is
    the one named, and when the system knows no zone by the name (a laptop
    with no /etc/localtime link names its days by an abbreviation)."""
    if not isinstance(name, str) or not name or name == tz_name():
        return None
    import zoneinfo

    try:
        return zoneinfo.ZoneInfo(name)
    except (KeyError, ValueError, OSError):
        return None


@contextlib.contextmanager
def in_zone(name):
    """Read a day in the zone it was recorded in (M243): its hours, its
    midnight and its clock times are that zone's, wherever the laptop is
    when the day is derived or checked again."""
    global ZONE
    before, ZONE = ZONE, zone_named(name)
    try:
        yield
    finally:
        ZONE = before


def local(t):
    return datetime.datetime.fromtimestamp(t, datetime.UTC).astimezone(ZONE)


def midnight_at(date):
    """The epoch of the midnight a date begins at, in the zone in force."""
    at = datetime.datetime(date.year, date.month, date.day, tzinfo=ZONE)
    return int((at if ZONE else at.astimezone()).timestamp())


def day_of(t):
    return local(t).date().isoformat()


def hour_of(t):
    return local(t).hour


def clock_text(t):
    return local(t).strftime("%H:%M")


def when_text(t, now):
    """A time to come as the card says it: the hour and minute, and the
    day when that is not today's (M276: a wait can last past midnight)."""
    at = local(t)
    if at.date() == local(now).date():
        return clock_text(t)
    return f"{clock_text(t)} on {MONTHS[at.month - 1]} {at.day}"


def next_midnight(t):
    """The epoch of the local midnight after t (23, 24 or 25 hours on)."""
    return midnight_at(local(t).date() + datetime.timedelta(days=1))


def midnight_of(day):
    return midnight_at(datetime.date.fromisoformat(day))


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
    another schema, or a run with a value the code would stop on (M176),
    or such a value beside the runs (M245: its day, start, end or clock)."""
    doc = read_json(day_path(day))
    if not doc or doc.get("schema") != SCHEMA or not ledger_shape.day_ok(doc, day):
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
    app's full time with what it did, and under its own `own` the agent
    and busy minutes the rule gave it (M195). `first`: the minute the day
    began, when that is after its midnight (the ledger's first day): the
    day is partial, and says from when (M155)."""
    totals, apps, ran, given = minutes.summary(runs)
    hours = run_hour_ms(runs)
    block = {k: totals[k] for k in ("awake", "active", "own") + minutes.LABELS}
    block["rule"] = minutes.RULE
    block["v"] = BLOCK_VERSION
    block["ran"] = {k: {"ms": v[0], "how": v[1], "tags": dict(sorted(v[2].items()))}
                    for k, v in sorted(ran.items())}  # fmt: skip
    for k, mine in given.items():
        block["ran"][k]["own"] = dict(sorted(mine.items()))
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
    """A day file's record, in the day's own zone (M243): the same record
    wherever the laptop is when it is derived."""
    with in_zone(doc.get("tz")):
        return record_of(
            working_runs(doc), late_start(doc.get("day"), doc.get("start"))
        )


# ---- the tick -------------------------------------------------------------------


def blank_state():
    return {"v": STATE_VERSION, "last": None, "scan": 0, "counters": {},
            "input": {"since": None, "spans": []}, "changes": {}, "acc": {},
            "pending": [], "next": None, "day": None, "start": None, "open": None,
            "unwritten": [], "closing": [], "written": 0, "rebuilt": 0,
            "last_apps": None, "capped": [], "seen": None, "wait": None,
            "jump": None}  # fmt: skip


def blank_acc(m):
    return {"m": m, "front": {}, "playing": {}, "locked": False,
            "busy": {}, "agent_bytes": {}, "open": None}  # fmt: skip


def acc_minute(state, m):
    key = str(m)
    if key not in state["acc"]:
        state["acc"][key] = blank_acc(m)
    return state["acc"][key]


def observe_into(state, m, inp, busy, agent_bytes, paused=False):
    """This tick's observations into minute m's accumulator. A paused
    minute keeps none of them, from here on and whatever pause.json says
    later (M246): the state waits a tick or more for the label, and a clean
    stop writes it to disk."""
    a = acc_minute(state, m)
    if paused or a.get("paused") is True:
        told = a.get("open") is not None or isinstance(inp.get("open"), list)
        state["acc"][str(m)] = dict(
            blank_acc(m), paused=True, open=[] if told else None
        )
        return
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


def steam_key(cls):
    """A Steam window's key as the tracker keys it in front (M165): a
    library game's name from its manifest, else the id
    (python/resolve_app.py, then the tracker's canonical name). Never the
    window's title (M198)."""
    import resolve_app

    name = cls
    if resolve_app._steam_class_appid(cls) is not None:
        name = resolve_app.steam_title_for_class(cls) or cls
    return resolve_app.BROWSER_BINARY_TO_APP.get(name, name)


def steam_keys(windows, ignored):
    """The keys of a minute's Steam windows, [class, ""] pairs from the
    tracker, an ignored one left out by its name as the tracker would. A
    Service started before 1.0.3 still hands a title in the second place:
    it is never used (M198)."""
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
        key = steam_key(cls)
        if key.strip().lower() not in ignored and cls.lower() not in ignored:
            keys.add(key)
    return keys


def apply_edges(state, inp, wall, proven):
    """The idle monitor's changes as input spans: active from the input that
    woke it to BRIDGE_S before it went idle (nothing after the last input).
    A monitor that only reads as not idle, with no change seen (a shell
    that just started, a laptop that just woke), proves no input yet
    (M179): its span begins `assumed`, and counts only once it outlasts
    the 5 minutes any monitor takes to go idle. A going idle that never
    arrived (M277: it went with a tick that gave no answer) shows in what
    did: the monitor active again, or idle now, with a span still open.
    That span ends where it was last proven: at `proven`, the last tick
    that answered and saw the monitor active."""
    box = state["input"]
    for t_ms, idle in sorted(inp.get("idle_edges") or [], key=lambda e: e[0]):
        t = t_ms / 1000
        if idle and box["since"] is not None:
            close_span(box, t)
        elif not idle:
            if box["since"] is not None:
                close_span(box, min(proven, t))
            box["since"] = t
            box["assumed"] = False
    if inp.get("idle_now") is True and box["since"] is not None:
        close_span(box, min(proven, wall))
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
    if a.get("paused") is True or paused(m):
        # M246: while Paused only that is kept, in the minutes waiting for
        # their label too (whether its windows were told stays: a run's
        # minutes all were, or none, M162)
        return {"m": m, "front": {}, "playing": {}, "locked": False, "busy": [],
                "agent_io": {}, "paused": True, "input": True if input_only else None,
                "open": None if a.get("open") is None else []}  # fmt: skip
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
            "busy": busy, "agent_io": agent_io, "paused": False,
            "input": True if input_only else None, "open": a.get("open")}  # fmt: skip


def keep_paused_blank(state):
    """M246: a paused minute waiting for its label holds nothing, in a
    state a tick before 1.0.3 returned too: that one kept what was seen
    until the label was given, up to six minutes on."""
    for raw in state["pending"]:
        if raw.get("paused") is True:
            raw.update(front={}, playing={}, locked=False, busy=[], agent_io={},
                       open=None if raw.get("open") is None else [])  # fmt: skip


def pause_touches(pause, start, end):
    """Whether Pause was on at any moment of [start, end)."""
    if not pause:
        return False
    return pause["since"] < end and (pause["until"] is None or pause["until"] > start)


def paused_at(pause):
    return lambda m: pause_touches(pause, m, m + minutes.MINUTE)


def seen_paused(pause, since, m):
    """Whether what a tick observes into minute m is a paused stretch's
    (M246): Pause covers part of the minute, or part of what the tracker
    had seen before it. The tracker hands over all it saw since the tick
    before (`since`), and after a sleep or a tick with no answer that is
    more than the minute: an app in front while paused would be kept under
    a minute Pause never covered."""
    return pause_touches(pause, min(since, m), m + minutes.MINUTE)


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
        if raw.get("blank"):
            # M277: a minute nobody saw, waiting in its place
            mark = raw.get("placed") is True
            append_minute(
                state, minutes.blank_minute(raw["m"], raw["blank"], mark), out
            )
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


def synth(state, start, end, asleep_s, out, off_until=None, awake_until=None, still=0):
    """Minutes nothing observed, [start, end): asleep or off by the boot clock
    and the boot time; the rest awake but not recorded, placed at the gap's
    start (plan §2.5) and marked placed when sleep shares the gap. Before a
    boot (`off_until`), the laptop was awake for as long as the ledger was
    still being written (`awake_until`, M178): those minutes are Not
    recorded, never asleep. A shell that was killed may have run on for
    `still` seconds after that write with nothing to show for it (M242):
    nobody knows, so those minutes read Not recorded too, never past the
    boot, and only from there to the boot is it off."""
    blanks = unseen(start, end, asleep_s, off_until, awake_until, still)
    for m, label, mark in blanks:
        append_minute(state, minutes.blank_minute(m, label, mark), out)


def unseen(start, end, asleep_s, off_until=None, awake_until=None, still=0):
    """The minutes of [start, end) as `synth` labels them: (minute, label,
    whether it was placed), in order."""
    if end <= start:
        return []
    total = (end - start) // 60
    seen = off = 0
    if off_until is not None:
        before_boot = max(0, min(total, (floor_minute(off_until) - start) // 60))
        if awake_until is not None:
            written = (floor_minute(awake_until) - start) // 60
            seen = max(0, min(total, written), min(before_boot, written + still // 60))
        off = max(0, before_boot - seen)
    asleep = min(total - seen - off, max(0, round(asleep_s / 60)))
    awake = total - seen - off - asleep
    placed = awake > 0 and asleep > 0
    out, m = [], start
    for label, count, mark in (
        ("not_recorded", seen, False),
        ("asleep", off, False),
        ("not_recorded", awake, placed),
        ("asleep", asleep, False),
    ):
        for _ in range(count):
            out.append((m, label, mark))
            m += 60
    return out


def wait_unseen(state, upto, asleep_s, input_only, pause):
    """M188, M277: the minutes before `upto` that nobody observed, between
    two ticks no gap apart (a tick with no answer, a lid shut for a
    minute, a small step of the clock, a shell that stopped a minute on).
    They wait for their labels in their place, like the minutes around
    them: asleep by the boot clock, else Not recorded, and nobody's
    either way. Nothing before them is labelled early: the keyboard is
    not taken to have stopped, and only the monitor says that it did."""
    take_acc(state, None, input_only, pause)
    for m, label, mark in unseen(state["next"], upto, asleep_s):
        state["pending"].append(
            {"m": m, "blank": label, "placed": mark, "front": {}, "playing": {},
             "locked": False, "busy": [], "agent_io": {}, "paused": False,
             "input": None, "open": None}
        )  # fmt: skip
    state["next"] = max(state["next"], upto)


def recover(state, now, out, rest=None):
    """The shell's first tick: carry on from the last write, or begin. The
    ledger's first day begins at its first minute: nothing counted before
    it is part of it (M155). `rest`: a hand-over the day files have moved
    on from, with what it takes to label its minutes (M178)."""
    home = floor_minute(now["wall"]) - 60
    days = day_files()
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
    if state["next"] - home > AHEAD_S:
        # M276: the day files stand ahead of the clock. A first tick takes
        # nothing back: the clock it reads may be the wrong one (a start
        # before the network has set it). The time since the last write is
        # filled when the clock has come round, as it would be here
        state["wait"] = {"since": clock, "still": CHECKPOINT_S, "ticks": 0}
    if home <= state["next"]:
        return
    # M242: the shell that wrote this file left no word of its end. It
    # writes at least every CHECKPOINT_S, so it ran no longer than that
    gap(state, clock, now, state["next"], home, out, still=CHECKPOINT_S)
    # the minutes up to here are filled in, and the next one goes after
    # them, as after a gap in a running shell: a state that says otherwise
    # is refused when it comes back as a hand-over (M247)
    state["next"] = home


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
    take_left(old, left, pause)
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


def away_s(last, now):
    """The seconds between two readings of one boot's clocks in which the
    laptop was not awake: asleep (the boot clock ran, the awake one did
    not), or never lived at all, the wall clock having been set ahead
    (M201: a hardware clock that was behind, a dead clock battery). A
    wall clock set back takes nothing off."""
    lived = now["boot"] - last["boot"]
    asleep = lived - (now["mono"] - last["mono"])
    wall = last.get("wall")
    skipped = now["wall"] - wall - lived if isinstance(wall, (int, float)) else 0.0
    return max(0.0, asleep) + max(0.0, skipped)


def gap(state, last, now, start, end, out, still=0):
    """The minutes [start, end) no tick observed, from the clocks. `still`:
    how long the shell before a boot may have run on after `last`."""
    if end <= start:
        return
    if last.get("boot_id") and last.get("boot_id") == now.get("boot_id"):
        synth(state, start, end, away_s(last, now), out)
        note_jump(state, last, now)
    else:
        since_boot = max(0.0, now.get("boot", 0) - now.get("mono", 0))
        synth(state, start, end, since_boot, out, off_until=now.get("btime") or None,
              awake_until=last.get("wall"), still=still)  # fmt: skip


# ---- the clock set back (M201, M276) ---------------------------------------------


def note_jump(state, last, now):
    """The wall clock went ahead of the boot clock between two readings of
    one boot: remembered with where the clock stood before, by the boot
    clock (M276). The first such step of a boot is kept: everything
    written since rests on it."""
    wall = last.get("wall")
    if isinstance(wall, bool) or not isinstance(wall, (int, float)):
        return
    skipped = now["wall"] - wall - (now["boot"] - last["boot"])
    held = state.get("jump") or {}
    if skipped > JUMP_S and held.get("boot_id") != now["boot_id"]:
        state["jump"] = {"boot_id": now["boot_id"], "offset": wall - last["boot"]}


def proven_ahead(state, now):
    """Whether the boot clock proves that the clock ran ahead (M276): this
    boot's wall clock went ahead and is back where it was before, within
    JUMP_S. Every minute written since that step is dated in a time that
    has not come. Nothing else tells a clock that ran ahead from one that
    is behind now."""
    jump = state.get("jump")
    if not jump or jump["boot_id"] != now.get("boot_id"):
        return False
    return abs(now["wall"] - now["boot"] - jump["offset"]) <= JUMP_S


def observed_run(run):
    return run["label"] not in SYNTHETIC


def cut_point(runs, home):
    """Where runs written under a clock that ran ahead are cut: the first
    minute from `home` on that nobody observed, a gap's own; with none
    within WAIT_S, the end of the run that holds `home`, which is the
    stretch a tick was recording (a run never crosses an hour). None when
    no run reaches past `home`: nothing stands ahead."""
    ahead = [r for r in runs if r["t1"] > home]
    if not ahead:
        return None
    seen_to = home
    for run in ahead:
        if not observed_run(run):
            break
        seen_to = run["t1"]
    return seen_to if seen_to - home <= WAIT_S else ahead[0]["t1"]


def unobserved_end(runs, home):
    """Where the ledger's end that nobody observed begins (M276): after the
    last minute a tick observed, and never before `home`. None when the
    ledger ends in a minute a tick observed, or does not reach past
    `home`: there is nothing to take back."""
    seen = [r["t1"] for r in runs if observed_run(r)]
    cut = max([home, *seen])
    return cut if any(r["t1"] > cut for r in runs) else None


def awake_before(runs, cut, most):
    """The cut moved back over up to `most` minutes nobody observed: the
    laptop is known to have been awake that long just before, so they
    read Not recorded, never asleep. Never over a minute a tick observed."""
    for run in reversed([r for r in runs if r["t0"] < cut]):
        if most <= 0 or observed_run(run):
            break
        take = min(most, (min(run["t1"], cut) - run["t0"]) // minutes.MINUTE)
        cut, most = min(run["t1"], cut) - take * minutes.MINUTE, most - take
        if cut > run["t0"]:
            break
    return cut


def observed_from(runs, t):
    """The minutes of `runs` at or after `t` that a tick observed."""
    return sum(
        (r["t1"] - max(r["t0"], t)) // minutes.MINUTE
        for r in runs
        if r["t1"] > t and observed_run(r)
    )


def stored_runs(doc):
    """A day file's runs as they are stored, the open one last."""
    runs = list(doc.get("runs") or [])
    return runs + [doc["open"]] if isinstance(doc.get("open"), dict) else runs


def cut_doc(doc, cut, out):
    """A day file with everything from minute `cut` on taken out and the
    day open again. The run `cut` falls in is one nobody observed (it has
    no credit to divide), by where a cut can fall."""
    kept = [r for r in stored_runs(doc) if r["t1"] <= cut]
    kept += [
        dict(r, t1=cut, to=clock_text(cut))
        for r in stored_runs(doc)
        if r["t0"] < cut < r["t1"]
    ]
    return dict(doc, runs=kept, open=None, end=None, clock=out["clock"])


def awake_since(since, now):
    """The minutes the laptop has been awake since recording stopped, by
    the clock no change of the date moves. Across a start, since that
    start: before it nothing is known."""
    if since.get("boot_id") and since.get("boot_id") == now.get("boot_id"):
        return max(0, round((now["mono"] - since["mono"]) / minutes.MINUTE))
    return max(0, round(now.get("mono", 0) / minutes.MINUTE))


def stands_ahead(home, proven, awake):
    """What the day files hold ahead of the clock that may be taken back
    (M276): (the day files to set aside whole, newest first; the file to
    cut with where, or None). When the boot clock proved that the clock
    ran ahead (`proven`), what was written under it; else only what
    nobody observed at the ledger's end, a gap's fill for a time that has
    not come. Never a minute a tick observed under a clock that may have
    been right, nor a day file that holds one. By the minutes they hold,
    never by their names: a day file is named in the zone it was begun
    in, and a journey west is no clock set back. A file that cannot be
    read is not judged here: the write that meets it sets it aside.
    `awake`: how long the laptop is known to have been up before now."""
    docs = []
    for day in reversed(day_files()):
        doc = load_day(day)
        if doc is None:
            continue
        docs.insert(0, doc)
        if (doc.get("start") or 0) <= home:
            break
    runs = [r for doc in docs for r in stored_runs(doc)]
    cut = cut_point(runs, home) if proven else unobserved_end(runs, home)
    if cut is None or all(r["t1"] <= cut for r in runs):
        return [], None
    held = [d for d in docs if (d.get("start") or 0) < cut]
    if held:
        mine = stored_runs(held[-1])
        cut = awake_before(mine, cut, observed_from(runs, cut) + awake)
    later = [d["day"] for d in reversed(docs) if (d.get("start") or 0) >= cut]
    held = [d for d in docs if (d.get("start") or 0) < cut]
    if not held or all(r["t1"] <= cut for r in stored_runs(held[-1])):
        return later, None
    return later, (held[-1], cut)


def take_back(home, out, proven, awake):
    """The day files' minutes that stand ahead of the clock and may be
    taken back (`stands_ahead`): whether anything changed. Only the shell
    that owns the ledger, under the lock. A file that loses a minute is
    kept as it was beside itself: a later day's renamed, today's linked
    before it is rewritten. No record is handed back for a day set aside
    (M276): history.json keeps the one it has until that day comes and
    the tick writes it, and a day with nothing in it is no day the
    archive takes (M244)."""
    if not out.get("may_write") or not day_files():
        return False
    with Lock() as held:
        if not held:
            return False
        later, cut = stands_ahead(home, proven, awake)
        if not later and cut is None:
            return False
        when = int(out["clock"]["wall"])
        for day in later:
            os.replace(day_path(day), f"{day_path(day)}.{AHEAD}-{when}")
        if cut is not None:
            doc = cut_doc(*cut, out)
            path = day_path(doc["day"])
            try:
                os.link(path, f"{path}.{AHEAD}-{when}")
            except FileExistsError:
                pass  # the same second's: this file as it was is kept already
            write_json(path, doc)
            out["records"][doc["day"]] = record_of_doc(doc)
        out["wrote"] = True
        return True


def clock_waited_for(state, last, now, home, out, new_shell):
    """The ledger against the clock, each tick (M201, M276): the state to
    carry on with. While the ledger stands ahead the tick waits, and the
    state says since when (`wait`): the reading recording stopped at,
    from which the time until the clock has come round is filled. One
    reading of a clock proves nothing: only once BEHIND ticks in a row
    have found it behind, none of them a shell's first, is anything
    taken back."""
    if state["next"] <= home:
        state["wait"] = None
        return state
    wait = state.get("wait")
    if wait is None and state["next"] - home <= AHEAD_S:
        return state
    wait = wait or {"since": last, "still": 0, "ticks": 0}
    wait["ticks"] = 1 if new_shell else wait["ticks"] + 1
    state["wait"] = wait
    if wait["ticks"] < BEHIND or state["next"] - home <= AHEAD_S:
        return state
    return set_back(state, now, home, out)


def set_back(state, now, home, out):
    """The clock has stood behind the ledger for BEHIND ticks: what may be
    taken back is, once everything this state holds is in the day files;
    then the tick begins again from them, as a new shell does. With
    nothing to take back (minutes a tick observed, and no proof that the
    clock ran ahead) the tick waits on and writes nothing. One that
    cannot write this minute (the lock held, another shell's ledger)
    waits too, and tries again."""
    proven = proven_ahead(state, now)
    awake = awake_since(state["wait"]["since"], now)
    if stands_ahead(home, proven, awake) == ([], None):
        return state
    if state["pending"] or state["acc"] or not out.get("may_write"):
        return state
    flush(state, out, checkpoint=True)
    if state["unwritten"] or state["closing"]:
        return state
    if not take_back(home, out, proven, awake):
        return state
    fresh = dict(blank_state(), counters=state["counters"], rebuilt=state["rebuilt"],
                 last_apps=state["last_apps"], capped=state["capped"])  # fmt: skip
    recover(fresh, now, out)
    return fresh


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


def take_left(state, left, pause, skipped=None):
    """What the stopped shell saw after its last tick: its monitor's changes,
    and the rest into the minute it stopped in (the minute before, for a
    tick it had sent that never answered). That minute may be past the
    first one nothing has observed (M249): the shell's last tick gave no
    answer and took what it had seen with it, or the stop came in the
    half second before a minute's own tick. The minutes between are a gap
    like any other (M188), and `skipped` has them wait for their label.
    The keyboard is not taken to have stopped for that (M277): the
    monitor's own word, in what the shell left, says whether it did."""
    at = left.get("at")
    if isinstance(at, bool) or not isinstance(at, (int, float)):
        return
    stopped = at / 1000
    if not 0 <= stopped - state["last"]["wall"] <= GAP_S:
        return
    m = floor_minute(stopped) - (0 if left.get("stopped") is True else minutes.MINUTE)
    if m > seen_to(state) and skipped is not None:
        skipped(m)
    apply_edges(state, left, stopped, state["last"]["wall"])
    if m >= (state["next"] or 0):
        paused = seen_paused(pause, state["last"]["wall"], m)
        observe_into(state, m, left, [], {}, paused)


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
    first = new_shell = state is None
    # what this tick is handed began at this shell's last tick: a new
    # shell's first has seen nothing of the time before it started
    seen_since = home if first else (state["last"] or now)["wall"]
    if first and left is not None:
        # M174: the shell before this one stopped cleanly: one shell in two
        state, first = left["state"], False
        take_left(
            state,
            left,
            pause,
            lambda m: wait_unseen(state, m, 0, input_only, pause),
        )
    elif first:
        state = blank_state()
        recover(state, now, out, rest and (rest, input_only, pause))
    keep_paused_blank(state)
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
        # M188: a minute nothing observed is a gap however little the
        # clocks moved (a tick with no answer, a minute asleep, a small step)
        nobody_saw = home > seen_to(state)
        if moved or late:
            # what was observed before the gap is all there will be
            close_input_at(state, last["wall"])
            take_acc(state, None, input_only, pause)
            finalize(state, wall, out, upto=math.inf)
            if home > state["next"]:
                # M276: after a wait for the clock, from where recording
                # stopped: the laptop was up while it waited
                wait = state.get("wait") or {"since": last, "still": 0}
                gap(state, wait["since"], now, state["next"], home, out,
                    still=wait["still"])  # fmt: skip
                state["next"] = home
        elif nobody_saw:
            # M277: and no more than that. The keyboard is not taken to
            # have stopped, and no minute before it is labelled early
            wait_unseen(state, home, away_s(last, now), input_only, pause)
    state = clock_waited_for(state, last, now, home, out, new_shell)
    # after a gap: the monitor's edges are stamped after waking, so input
    # before the gap ended at its last proof (close_input_at) and they
    # tell only what came after
    apply_edges(state, inp, wall, last["wall"])
    scan_stores(state, now, procs)
    if home >= state["next"]:
        paused = seen_paused(pause, seen_since, home)
        observe_into(state, home, inp, busy, agent_bytes, paused)
    elif state["next"] - home > AHEAD_S and out["notice"] in ("", NO_INPUT):
        # M201: never ahead of the clock, recording nothing, without saying so
        out["notice"] = CLOCK_BACK.format(at=when_text(state["next"], wall))
    take_acc(state, home, input_only, pause)
    finalize(state, wall, out)
    rebuilt(state, out)
    upgrade_blocks(state, out)
    due = state["open"] is not None and wall - (state["written"] or 0) >= CHECKPOINT_S
    # M276: no checkpoint while the clock is waited for. The day file stays
    # as the last tick that recorded left it, with the clock it was
    # written under: the next shell would fill the time from this one's
    due = due and not state.get("wait")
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


def seen_to(state):
    """The first minute nothing has observed: after the ones a tick or a
    hand-over is still adding to, else where the ledger stands."""
    held = [a["m"] + minutes.MINUTE for a in state["acc"].values()]
    return max([state["next"] or 0, *held])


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
    since a tracker may drop a record (0.9.12's kept only three days).
    A day whose file cannot be read has nothing to hand back, so it is not
    waited for (M272): it keeps the block it has, and the mark names it
    (`left`). With one such file the wait never ended: every minute, for
    good, all of history.json was read to find that day still behind."""
    if not out.get("may_write") or not os.path.isdir(ledger_dir()):
        return
    path = os.path.join(ledger_dir(), "blocks.json")
    done = read_json(path) or {}
    if done.get("v") == BLOCK_VERSION and done.get("held") is True:
        return
    first = done.get("v") != BLOCK_VERSION
    days = [d for d in day_files() if d != state["day"]]
    behind = days if first else blocks_behind(days)
    left = []
    for day in behind:
        doc = load_day(day)
        if doc:
            out["records"][day] = record_of_doc(doc)
            out["wrote"] = True
        else:
            left.append(day)
    if first or left == behind:
        mark = {"v": BLOCK_VERSION, "held": not first, "at": time.time()}
        if left and not first:
            mark["left"] = left
        write_json(path, mark)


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
    # in the zone the day's file names, as its record will be once it closes
    with in_zone(doc.get("tz")):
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


def check_doc(doc, history_day=None, first=False, zones=None):
    """[(invariant number, what fails)] for one day file; [] when it holds.
    The day is read in its own zone (M243): a sound day of another zone is
    sound wherever the laptop is now. `first`: the ledger's first day,
    which begins at its first minute. `zones`: the zones the day files
    before and after this one name (none given: its own, so both ends are
    held to its midnights). A day begins and ends at its zone's
    midnight unless the zone changed there: flying east the date jumps and
    a day begins in the middle of a morning, and the day a zone changes in
    ends at the new zone's midnight, hours short or long."""
    with in_zone(doc.get("tz")):
        return checked(doc, history_day, first, zones or (doc.get("tz"),) * 2)


def checked(doc, history_day, first, zones):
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
        before, after = zones
        if start != midnight_of(doc["day"]) and before == doc.get("tz"):
            fails.append((1, "the day does not start at midnight"))
        elif end != next_midnight(start) and after == doc.get("tz"):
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
    docs = {}

    def zone_at(i):
        """The zone the i-th day file names; past the newest, the laptop's
        now; None for a file that cannot be read."""
        if i >= len(every):
            return tz_name()
        if every[i] not in docs:
            docs[every[i]] = load_day(every[i])
        return (docs[every[i]] or {}).get("tz")

    for i, day in enumerate(every):
        if day not in days:
            continue
        zones = (zone_at(i - 1) if i else None, zone_at(i + 1))
        zone_at(i)
        doc = docs[day]
        if doc is None:
            results.append(
                {"day": day, "ok": False, "fails": [[0, "the day file cannot be read"]]}
            )
            continue
        fails = check_doc(doc, hist.get(day), first=i == 0, zones=zones)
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
    # the day's own hours and clock times (M243), as its record has them
    with in_zone(doc.get("tz")):
        return hours_in_zone(day, doc)


def hours_in_zone(day, doc):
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
