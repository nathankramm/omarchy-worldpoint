"""minutes.py: the Time rule, one label per awake minute (M154). Pure: no file,
no clock, no process; python/minute_ledger.py feeds it what it observed.

Each minute the laptop is awake goes to exactly one thing, first match wins:

    by_you        keyboard, mouse or touchpad input (gaps under 5 minutes
                  bridged, nothing after the last input), not locked, and an
                  app in front: the apps in front, split by their seconds
    playing       a player reports Playing: the one playing longest
    agent         a file in an agent's store changed (gaps under 5 minutes
                  bridged, nothing after the last change): the one whose
                  store changed last
    busy          one program used at least BUSY_CPU_S CPU-seconds or moved
                  at least BUSY_BYTES bytes: the most CPU, then bytes
    idle          none of the above

and three that are not a choice: paused (Pause is on: nothing else is kept),
not_recorded (awake, but nothing observed it) and asleep (suspended or off,
or skipped by a clock set ahead: no laptop was awake in it, M201).
A minute's credit is its 60 seconds, given to one or more app keys; only the
first four labels have one (CREDITED). RULE_TEXT is the README's paragraph,
word for word.

Active, the card's time, is by_you and playing only: the minutes that were
you (run 8b-2a, M164). An agent's and a busy program's minutes are the
laptop working on its own (ON_ITS_OWN): every one is kept, with its credit,
and only the Ledger shows them. Nothing in a day file says which is which:
the labels do, so a day recorded before is read the same way.

Beside the rule, and never part of it (run 8b-1, M162): the apps with a
window open in the minute, on any workspace, shown or not, by app key; the
ones in front are always among them. A minute observed by a tracker that
does not say (0.9.6 and before) has no `open` at all, never an empty one.
"""

BRIDGE_S = 300  # the input and agent bridge, and the input tail cut
# Tuned on three real nights with nobody at the laptop (run 8b-2b, M177):
# the smallest round values above the most any one program reached in a
# minute of them, desktop parts left out: 13.8 CPU-seconds and 333.5 MiB
# (a browser on its own, apps open). 0.9.5 to 0.9.11 had 20 and 64 MiB
# from 45 measured minutes; a day file says which numbers labelled it
# (docs/run-report.md, run 8b-2b, "N and M").
BUSY_CPU_S = 20.0
BUSY_BYTES = 400 * 1024 * 1024
MINUTE = 60
RULE = 1
# (at most task_cut.MAX_CHARS, 400: a longer one reaches an AI cut short)
RULE_TEXT = (
    "Each minute your laptop is awake goes to exactly one thing. If you used the "
    "keyboard, mouse or touchpad, pauses under 5 minutes included, it goes to the "
    "app on screen. If not, to what was playing audio or video. Those two are "
    "Active. If nothing was playing, to an agent that was working, or else to the "
    "program keeping the laptop busy: the laptop on its own, kept in the Ledger. "
    "Otherwise it is Idle."
)
ACTIVE = ("by_you", "playing")  # the card's time: you (M164)
ON_ITS_OWN = ("agent", "busy")  # the Ledger's, never the card's
CREDITED = ACTIVE + ON_ITS_OWN  # every minute of these goes to an app
LABELS = CREDITED + ("idle", "paused", "not_recorded", "asleep")
TOP_BUSY = 5  # a run keeps its five busiest programs by CPU and by bytes
EVIDENCE = 3  # and, per minute, the three busiest of each, for a rebuild with new N, M


def overlaps(spans, m):
    """Whether the minute [m, m + 60) touches a closed span [start, end]."""
    return any(start < m + MINUTE and end >= m for start, end in spans)


def bridged(times, gap=BRIDGE_S):
    """Change or input times as closed spans: two under `gap` apart are one
    span; one alone is a point. Nothing reaches past the last time."""
    spans = []
    for t in sorted(times):
        if spans and t - spans[-1][1] < gap:
            spans[-1][1] = t
        else:
            spans.append([t, t])
    return spans


def split_minute(front_ms, seconds=MINUTE):
    """A minute's seconds split over the apps in front by their time in
    front, in whole seconds (largest remainder; ties by key)."""
    keys = sorted(k for k, ms in front_ms.items() if ms > 0)
    total = sum(front_ms[k] for k in keys)
    if not keys or total <= 0:
        return {}
    shares = {k: front_ms[k] * seconds / total for k in keys}
    credit = {k: int(shares[k]) for k in keys}
    left = seconds - sum(credit.values())
    order = sorted(keys, key=lambda k: (-(shares[k] - credit[k]), k))
    for k in order[:left]:
        credit[k] += 1
    return {k: s for k, s in credit.items() if s > 0}


def longest_playing(playing):
    """The player playing longest: the earliest `since`, then the key."""
    return min(playing, key=lambda k: (playing[k], k))


def last_working(working):
    """The agent whose store changed last, then the key."""
    return min(working, key=lambda k: (-working[k], k))


def over(entry, cpu_s, data):
    return entry[1] >= cpu_s or entry[2] >= data


def busiest(busy, cpu_s=BUSY_CPU_S, data=BUSY_BYTES):
    """The busy program a minute goes to, or None: of those over N or M,
    the most CPU, then the most bytes, then the name."""
    hot = [e for e in busy if over(e, cpu_s, data)]
    if not hot:
        return None
    return min(hot, key=lambda e: (-e[1], -e[2], e[0]))[0]


def label_minute(raw, you, working, cpu_s=BUSY_CPU_S, data=BUSY_BYTES):
    """(label, credit) for one observed minute. `you`: input covers it;
    `working`: {agent: its store's last change} for agents working in it."""
    if raw.get("paused"):
        return "paused", {}
    if you and not raw.get("locked") and raw.get("input") is not False:
        credit = split_minute(raw.get("front") or {})
        if credit:
            return "by_you", credit
    playing = raw.get("playing") or {}
    if playing:
        return "playing", {longest_playing(playing): MINUTE}
    if working:
        return "agent", {last_working(working): MINUTE}
    name = busiest(raw.get("busy") or [], cpu_s, data)
    if name:
        return "busy", {name: MINUTE}
    return "idle", {}


def kept_busy(busy, cpu_s=BUSY_CPU_S, data=BUSY_BYTES, top=EVIDENCE):
    """A minute's evidence, [name, cpu_s, bytes], most CPU first: every
    program over N or M (so the one credited), and the `top` busiest by
    CPU and by bytes. A program that moved data with little CPU is kept,
    so a rebuild with another M can credit it (run 8b-1: a minute was
    credited to a browser its evidence did not hold)."""
    by_cpu = sorted(busy, key=lambda e: (-e[1], -e[2], e[0]))
    by_bytes = sorted(busy, key=lambda e: (-e[2], -e[1], e[0]))
    keep = {e[0] for e in by_cpu[:top] + by_bytes[:top]}
    keep |= {e[0] for e in busy if over(e, cpu_s, data)}
    return [[e[0], round(e[1], 2), int(e[2])] for e in by_cpu if e[0] in keep]


def final_minute(raw, you, working, cpu_s=BUSY_CPU_S, data=BUSY_BYTES):
    """One labelled minute, everything kept that the ledger records."""
    label, credit = label_minute(raw, you, working, cpu_s, data)
    minute = {"m": raw["m"], "label": label, "credit": credit, "placed": False}
    seen_open = raw.get("open")
    if seen_open is not None:
        # an app in front has a window open, whatever the list missed
        front = [k for k, v in (raw.get("front") or {}).items() if v > 0]
        minute["open"] = sorted(set(seen_open) | set(front))
    if label == "paused":
        # while Paused only that is kept: no apps, players, agents or programs
        if told_open(raw):
            minute["open"] = []
        return dict(minute, front={}, playing=[], agents=[], busy=[], locked=False)
    busy = kept_busy(raw.get("busy") or [], cpu_s, data)
    return dict(
        minute,
        front={k: v for k, v in (raw.get("front") or {}).items() if v > 0},
        playing=sorted(raw.get("playing") or {}),
        agents=sorted(working),
        busy=busy,
        hot=sorted(e[0] for e in busy if over(e, cpu_s, data)),
        locked=bool(raw.get("locked")),
        input="unknown" if raw.get("input") is None else "seen",
        agent_io=raw.get("agent_io") or {},
    )


def blank_minute(m, label, placed=False):
    """A minute nothing observed: not_recorded, asleep or paused."""
    return {"m": m, "label": label, "credit": {}, "placed": placed, "front": {},
            "playing": [], "agents": [], "busy": [], "locked": False}  # fmt: skip


def signature(minute):
    """What must be equal for two neighbouring minutes to share a run."""
    return (
        minute["label"],
        tuple(sorted(minute["credit"])),
        tuple(sorted(minute.get("front") or {})),
        tuple(minute.get("playing") or ()),
        tuple(minute.get("agents") or ()),
        bool(minute.get("locked")),
        bool(minute.get("placed")),
        minute.get("input", "seen"),
        told_open(minute),
    )


def told_open(minute_or_run):
    """Whether its open windows were told (a tracker before 0.9.7 never
    told): a run holds minutes that all were, or none (M162)."""
    return minute_or_run.get("open") is not None


def new_run(minute):
    run = {
        "t0": minute["m"],
        "t1": minute["m"] + MINUTE,
        "label": minute["label"],
        "credit": dict(minute["credit"]),
        "front": {},
        "playing": list(minute.get("playing") or []),
        "agents": list(minute.get("agents") or []),
        "busy": {},
        "locked": bool(minute.get("locked")),
        "placed": bool(minute.get("placed")),
    }
    if minute.get("input") == "unknown":
        run["input"] = "unknown"
    if minute["label"] in ("busy", "idle"):
        run["evidence"] = []
    if minute.get("open") is not None:
        run["open"] = {}
    add_details(run, minute)
    return run


def add_details(run, minute):
    """The minute's front time, open apps, busy programs, evidence and
    agent bytes."""
    for k, ms in (minute.get("front") or {}).items():
        run["front"][k] = run["front"].get(k, 0) + ms
    if "open" in run:
        # {app: the run's minutes it had a window open}
        for k in minute.get("open") or ():
            run["open"][k] = run["open"].get(k, 0) + 1
    hot = set(minute.get("hot") or ())
    for name, cpu, data in minute.get("busy") or []:
        b = run["busy"].setdefault(name, [0.0, 0, 0])
        b[0] += cpu
        b[1] += data
        b[2] += name in hot
    if "evidence" in run:
        run["evidence"].append(minute.get("busy") or [])
    for agent, seen in (minute.get("agent_io") or {}).items():
        counts = run.setdefault("agent_io", {}).setdefault(agent, [0, 0, 0])
        log, moved = seen
        counts[0] += bool(log and moved)
        counts[1] += bool(log and not moved)
        counts[2] += bool(moved and not log)


def extend_run(run, minute):
    run["t1"] += MINUTE
    for k, s in minute["credit"].items():
        run["credit"][k] = run["credit"].get(k, 0) + s
    add_details(run, minute)


def shown_run(run, clock):
    """A run as the day file stores it: local times added, the front time in
    whole seconds, the busy programs as every one over N or M in any of
    its minutes and the top five over the run by CPU and by bytes."""
    by_cpu = sorted(run["busy"].items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[0]))
    by_bytes = sorted(run["busy"].items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))
    keep = {n for n, _ in by_cpu[:TOP_BUSY] + by_bytes[:TOP_BUSY]}
    keep |= {n for n, v in run["busy"].items() if v[2]}
    out = dict(run)
    out["from"], out["to"] = clock(run["t0"]), clock(run["t1"])
    out["front"] = {k: round(ms / 1000) for k, ms in sorted(run["front"].items())}
    out["busy"] = [{"name": n, "cpu_s": round(v[0], 1), "bytes": int(v[1]),
                    "minutes": int(v[2])} for n, v in by_cpu if n in keep]  # fmt: skip
    return out


def stored_busy(run):
    """A stored run's busy list back as the working form."""
    busy = run.get("busy")
    if isinstance(busy, dict):
        return busy
    return {b["name"]: [float(b.get("cpu_s", 0)), int(b.get("bytes", 0)),
                        int(b.get("minutes", 0))] for b in busy or []}  # fmt: skip


def length(run):
    return run["t1"] - run["t0"]


def summary(runs):
    """A day's totals in ms from its runs: every label, Active, on its own,
    Awake, each app's Active credit, and each app's full time with what it
    did ("ran"): [ms, how, tags], tags {tag: ms} with each tag's own minutes
    (TAGS; "used" is the app's Active credit, the card's number). An agent's
    or a busy program's credit is no app's card time (M164). Its "worked"
    and "busy" tags are every minute it worked or was busy, beside the user
    too; the minutes the rule gave it, the laptop on its own, are the
    fourth thing back: {app: {"agent" | "busy": ms}} (M195)."""
    totals = {label: 0 for label in LABELS}
    apps, ran, given = {}, {}, {}
    for run in runs:
        ms = length(run) * 1000
        totals[run["label"]] = totals.get(run["label"], 0) + ms
        if run["label"] in ACTIVE:
            for k, s in run["credit"].items():
                apps[k] = apps.get(k, 0) + s * 1000
        if run["label"] in ON_ITS_OWN:
            for k, s in run["credit"].items():
                mine = given.setdefault(k, {})
                mine[run["label"]] = mine.get(run["label"], 0) + s * 1000
        for k, (how, minutes, tags) in ran_in(run).items():
            entry = ran.setdefault(k, [0, set(), {}])
            entry[0] += minutes * MINUTE * 1000
            entry[1] |= how
            for tag, n in tags.items():
                entry[2][tag] = entry[2].get(tag, 0) + n * MINUTE * 1000
    for k, ms in apps.items():
        ran.setdefault(k, [0, set(), {}])[2]["used"] = ms
    totals["active"] = sum(totals[label] for label in ACTIVE)
    totals["own"] = sum(totals[label] for label in ON_ITS_OWN)
    totals["awake"] = (
        totals["active"]
        + totals["own"]
        + sum(totals[label] for label in ("idle", "paused", "not_recorded"))
    )
    return (
        totals,
        apps,
        {k: [v[0], sorted(v[1], key=HOW.index), v[2]] for k, v in ran.items()},
        given,
    )


HOW = ("front", "worked", "played", "busy")
# what the Ledger page says an app did, each with its own minutes, in this
# order (M162); "used" is the credit, the rest from the runs (ran_in)
TAGS = ("open", "used", "worked", "busy", "played")


def ran_in(run):
    """{app: (what it did, its minutes, {tag: its minutes})} in one run: in
    front, worked, played the whole run; busy only its minutes over N or M;
    open the minutes it had a window open. The minutes are the most of
    these (or of its credit, rounded up), never their sum."""
    whole = length(run) // MINUTE
    out = {}

    def entry(k):
        return out.setdefault(k, [set(), 0, {}])

    for k in run.get("front") or {}:
        entry(k)[0].add("front")
    for k in run.get("agents") or []:
        entry(k)[0].add("worked")
        entry(k)[2]["worked"] = whole
    for k in run.get("playing") or []:
        entry(k)[0].add("played")
        entry(k)[2]["played"] = whole
    for e in out.values():
        e[1] = whole if e[0] else 0
    for name, (_, _, minutes) in stored_busy(run).items():
        if minutes:
            e = entry(name)
            e[0].add("busy")
            e[2]["busy"] = min(whole, minutes)
            e[1] = max(e[1], e[2]["busy"])
    for k, n in (run.get("open") or {}).items():
        if isinstance(n, int) and n > 0:
            e = entry(k)
            e[2]["open"] = min(whole, n)
            e[1] = max(e[1], e[2]["open"])
    for k, s in run["credit"].items():
        # a minute's credit is always one of these; kept whole if not
        e = entry(k)
        e[1] = max(e[1], -(-s // MINUTE))
    return {k: (v[0], v[1], v[2]) for k, v in out.items()}
