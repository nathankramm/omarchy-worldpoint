"""ledger_shape.py: what the ledger must be handed before it trusts it (M176).
Pure: no file, no clock, no process.

Three things reach python/minute_ledger.py from outside the tick that made
them, and each is checked here, value by value, before it is used:

    a hand-over   what a stopped shell left in ledger/handover.json: its
                  state and what it saw since (`left_ok`). Strict: one
                  wrong value and the whole hand-over is refused, and the
                  ledger carries on from the day files as after a crash.
    a day file    its runs and the values beside them, before a reader or
                  the tick works with them (`day_ok`). Lenient: only what
                  the code needs so as not to stop on it. A file an older
                  version wrote passes.
    runs to write before they are added to a day file (`follows`): each one
                  whole, in order, and after everything the file holds, so
                  no minute is ever written twice.

A check that is wrong in the strict direction costs minutes (a good
hand-over refused: Not recorded); in the lenient one it costs the ledger
(bad runs in a day file stop every later tick). Hence strict for what is
taken up once, lenient for what is read every minute.
"""

import sys

import minutes

LAST_MOMENT = 10**11  # seconds: far past any date a clock here can hold
BIGGEST = sys.float_info.max  # past it an integer is no number a clock sums
STATE_KEYS = ("v", "last", "scan", "counters", "input", "changes", "acc", "pending",
              "next", "day", "start", "open", "unwritten", "closing", "written",
              "rebuilt", "last_apps", "capped", "seen")  # fmt: skip


def num(x):
    """A number the tick can reckon with: no nan, no infinity, and no
    integer past what a float holds (M250). Compared, never asked
    `math.isfinite`: that raises for such an integer, the check then
    stopped where it should have said no, and so did every tick."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    return -BIGGEST <= x <= BIGGEST


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def moment(x):
    """A time in seconds a clock could have given."""
    return num(x) and 0 <= x < LAST_MOMENT


def minute(x):
    """The start of a minute, in epoch seconds."""
    return whole(x) and x % 60 == 0 and 0 <= x < LAST_MOMENT


def text(x):
    return isinstance(x, str)


def flag(x):
    return isinstance(x, bool)


def amount(x):
    return num(x) and x >= 0


def mapping(d, value):
    return isinstance(d, dict) and all(text(k) and value(v) for k, v in d.items())


def listing(xs, item, length=None):
    if not isinstance(xs, list) or (length is not None and len(xs) != length):
        return False
    return all(item(x) for x in xs)


def maybe(x, check):
    return x is None or check(x)


def day_name(x):
    return (
        text(x)
        and len(x) == 10
        and x[4] == x[7] == "-"
        and (x[:4] + x[5:7] + x[8:]).isdigit()
    )


# ---- runs -----------------------------------------------------------------------


def busy_entry(e):
    """One program in a minute's evidence: [name, CPU-seconds, bytes]."""
    return (
        isinstance(e, list)
        and len(e) == 3
        and text(e[0])
        and amount(e[1])
        and amount(e[2])
    )


def stored_busy(b):
    """A run's busy programs as a day file holds them."""
    return listing(
        b,
        lambda e: (
            isinstance(e, dict)
            and text(e.get("name"))
            and all(amount(e.get(k, 0)) for k in ("cpu_s", "bytes", "minutes"))
        ),
    )


def working_busy(b):
    """A run's busy programs as the tick holds them: {name: [CPU, bytes, minutes]}."""
    return mapping(b, lambda v: listing(v, amount, 3))


def run_ok(r, working=False):
    """A run the code can work with: its times, its label and every part
    of the kind the code reads. Lenient about what an older version left
    out; `working`: the tick's own form (the open run of a state)."""
    if not isinstance(r, dict):
        return False
    busy = r.get("busy")
    return (
        minute(r.get("t0"))
        and minute(r.get("t1"))
        and r["t0"] < r["t1"]
        and r.get("label") in minutes.LABELS
        and mapping(r.get("credit"), lambda s: whole(s) and s >= 0)
        and mapping(r.get("front") or {}, amount)
        and listing(r.get("playing") or [], text)
        and listing(r.get("agents") or [], text)
        and flag(r.get("locked", False))
        and flag(r.get("placed", False))
        and r.get("input", "unknown") == "unknown"
        and (working_busy(busy) if isinstance(busy, dict) else stored_busy(busy or []))
        and (not working or isinstance(busy, dict))
        and maybe(r.get("evidence"), lambda ev: listing(ev, lambda m: listing(m, busy_entry)))
        and maybe(r.get("open"), lambda o: mapping(o, lambda n: whole(n) and n >= 0))
        and maybe(r.get("agent_io"), lambda io: mapping(io, lambda c: listing(c, whole, 3)))
    )  # fmt: skip


def run_whole(r, working=False):
    """A run as this version writes it: `run_ok`, every part there, and its
    credit its length (the ledger's second invariant)."""
    if not run_ok(r, working):
        return False
    if any(k not in r for k in ("front", "playing", "agents", "busy", "locked", "placed")):  # fmt: skip
        return False
    want = r["t1"] - r["t0"] if r["label"] in minutes.CREDITED else 0
    return sum(r["credit"].values()) == want


def day_runs_ok(doc):
    """Whether a day file's runs, and its open one, can be worked with."""
    return listing(doc.get("runs"), run_ok) and maybe(doc.get("open"), run_ok)


def day_ok(doc, day):
    """Whether the day file named `day` can be worked with (M245): its runs,
    and the values beside them that the code reads as they come. The day it
    says it is, where it starts and ends, the clock it was last written
    under, the agents whose store was read in part. Lenient about what a
    file leaves out, never about a value of another kind: one of those
    stopped every tick."""
    return (
        day_runs_ok(doc)
        and doc.get("day") == day
        and maybe(doc.get("start"), minute)
        and maybe(doc.get("end"), minute)
        and maybe(doc.get("clock"), clock_ok)
        and maybe(doc.get("capped"), lambda agents: listing(agents, text))
    )


def in_order(runs, after=0):
    """Whether the runs follow one another, none before `after`: no minute twice."""
    t = after
    for r in runs:
        if r["t0"] < t:
            return False
        t = r["t1"]
    return True


def follows(doc, runs, open_run):
    """Whether `runs`, then `open_run`, may be added to a day file's: each
    whole, in order, and after every run the file holds (its own open run
    is written again, closed or longer, so it is not one of those)."""
    new = list(runs) + ([open_run] if open_run is not None else [])
    if not all(run_whole(r) for r in new):
        return False
    held = doc["runs"][-1]["t1"] if doc["runs"] else 0
    return in_order(new, held)


# ---- a tick's state ---------------------------------------------------------------


def clock_ok(c):
    return (
        isinstance(c, dict)
        and moment(c.get("wall"))
        and amount(c.get("boot"))
        and amount(c.get("mono"))
        and maybe(c.get("boot_id"), text)
    )


def input_ok(box):
    return (
        isinstance(box, dict)
        and "since" in box
        and box.get("assumed") in (True, False, None)
        and maybe(box["since"], moment)
        and listing(box.get("spans"), lambda s: listing(s, moment, 2) and s[0] <= s[1])
    )


def seen_ok(m):
    """What a minute saw, in an accumulator or waiting to be labelled."""
    return (
        isinstance(m, dict)
        and minute(m.get("m"))
        and mapping(m.get("front"), amount)
        and mapping(m.get("playing"), num)
        and flag(m.get("locked"))
        and maybe(m.get("open"), lambda o: listing(o, text))
    )


def acc_ok(acc):
    return mapping(
        acc,
        lambda a: (
            seen_ok(a)
            and mapping(a.get("busy"), lambda v: listing(v, amount, 2))
            and mapping(a.get("agent_bytes"), amount)
            and maybe(a.get("paused"), flag)
        ),
    ) and all(k == str(a["m"]) for k, a in acc.items())


def raw_ok(raw):
    return (
        seen_ok(raw)
        and listing(raw.get("busy"), busy_entry)
        and mapping(raw.get("agent_io"), lambda io: listing(io, flag, 2))
        and flag(raw.get("paused"))
        and raw.get("input") in (True, None)
        # M277: a minute nobody saw, waiting in its place with its label
        and raw.get("blank") in (None, "not_recorded", "asleep")
        and maybe(raw.get("placed"), flag)
    )


def closing_ok(c):
    return (
        isinstance(c, dict)
        and day_name(c.get("day"))
        and maybe(c.get("start"), whole)
        and minute(c.get("end"))
        and listing(c.get("runs"), run_whole)
    )


def timeline_ok(state):
    """Whether everything the state holds is one line of minutes, each
    once: the runs waiting to be written, the open one, the minutes waiting
    for a label, the ones still being observed, and where the next goes."""
    runs = [r for c in state["closing"] for r in c["runs"]] + state["unwritten"]
    if state["open"] is not None:
        runs.append(state["open"])
    if not in_order(runs):
        return False
    t = runs[-1]["t1"] if runs else 0
    waiting = [raw["m"] for raw in state["pending"]]
    if waiting != sorted(set(waiting)) or (waiting and waiting[0] < t):
        return False
    t = waiting[-1] + 60 if waiting else t
    watched = [a["m"] for a in state["acc"].values()]
    if any(m < t for m in watched):
        return False
    return state["next"] is None or state["next"] >= t


def wait_ok(w):
    """The clock waited for (M276): the reading recording stopped at (a
    tick's, a day file's, or none for a file that kept none), how long a
    killed shell may have run on after it, and the ticks in a row."""
    return (
        isinstance(w, dict)
        and (w.get("since") == {} or clock_ok(w.get("since")))
        and amount(w.get("still"))
        and (whole(w.get("ticks")) and w["ticks"] >= 0)
    )


def jump_ok(j):
    """A clock set ahead, as the tick remembers it (M276): which start's,
    and where the wall clock stood against the boot clock before."""
    return isinstance(j, dict) and text(j.get("boot_id")) and num(j.get("offset"))


def state_ok(state, version):
    """Whether a state is one a tick of this version returned, value by value."""
    if not isinstance(state, dict) or state.get("v") != version:
        return False
    if any(k not in state for k in STATE_KEYS):
        return False
    return (
        clock_ok(state["last"])
        and amount(state["scan"])
        and mapping(state["counters"], lambda c: listing(c, num, 3))
        and input_ok(state["input"])
        and mapping(state["changes"], lambda ts: listing(ts, moment))
        and acc_ok(state["acc"])
        and listing(state["pending"], raw_ok)
        and maybe(state["next"], minute)
        and maybe(state["day"], day_name)
        and maybe(state["start"], lambda s: whole(s) and 0 <= s < LAST_MOMENT)
        and maybe(state["open"], lambda r: run_whole(r, working=True))
        and listing(state["unwritten"], run_whole)
        and listing(state["closing"], closing_ok)
        and amount(state["written"])
        and amount(state["rebuilt"])
        and maybe(state["last_apps"], lambda a: mapping(a, amount))
        and listing(state["capped"], text)
        and maybe(state["seen"], lambda s: listing(s, lambda _: True, 2)
                  and day_name(s[0]) and maybe(s[1], moment))
        # M276: a state from before them has neither
        and maybe(state.get("wait"), wait_ok)
        and maybe(state.get("jump"), jump_ok)
        and timeline_ok(state)
    )  # fmt: skip


def left_ok(left, version):
    """Whether a hand-over can be taken up: its state, and what the stopped
    shell saw after its last tick, of the kinds the tick reads."""
    return (
        isinstance(left, dict)
        and state_ok(left.get("state"), version)
        and moment(left.get("at", 0) / 1000 if num(left.get("at")) else None)
        and listing(left.get("idle_edges") or [],
                    lambda e: isinstance(e, list) and len(e) == 2 and moment(e[0] / 1000 if num(e[0]) else None) and flag(e[1]))
        and maybe(left.get("front"), lambda f: mapping(f, num))
        and maybe(left.get("playing"), lambda p: mapping(p, num))
    )  # fmt: skip
