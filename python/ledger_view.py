"""ledger_view.py: the Ledger page and its figures, from history.json's day
records (M154, card schema 12). Read only; the Time engine imports it.

A day the ledger recorded carries a `ledger` block (python/minute_ledger.py
record_of): every label's time, Awake and Active, and each app's full time
with what it did. Active is by you and playing, the card's time; agents and
busy are the laptop on its own, a group of their own (M164). Both are added
up here from their parts, whichever version wrote the block. The ledger's first day is `partial` when it began after
its midnight, and says from when ("ledger from 3:29 PM", M155). Nothing
from before the ledger's first day reaches here (the engine leaves it out).
The page for a period adds its ledger days up; nothing here reads the
ledger's own files.

Every app that was open or active is a row, with tags that carry their own
minutes: open · used · worked · busy · played (M162). "used" is the app's
credit, and where the period's card has the app's row it is that row's own
text, so the two never differ. "in front" stays in the file and leaves the
page. A day recorded before 0.9.7 has no open minutes: the note says from
when they were recorded, or that they were not yet, and none is made up.

The tags overlap: an agent's "worked" is every minute it worked, beside
the user too. What the rule gave it, the laptop on its own, is the app's
`own` in the block (M195), and that is the figure "How much did my agents
work?" gets: it adds up to the period's "agents" line.
"""

import re

import shown

LINES = (
    # (field, name, level, shown when zero)
    ("active", "Active", 0, True),
    ("by_you", "by you", 1, False),
    ("playing", "playing", 1, False),
    ("own", "On its own", 0, False),
    ("agent", "agents", 1, False),
    ("busy", "busy", 1, False),
    ("idle", "Idle", 0, True),
    ("paused", "Paused", 0, False),
    ("not_recorded", "Not recorded", 0, False),
    ("asleep", "asleep or off", 0, False),
)
FIELDS = ("awake", "active", "own", "by_you", "playing", "agent", "busy", "idle",
          "paused", "not_recorded", "asleep")  # fmt: skip
# M164: what makes each group, the same for every block
GROUPS = {"active": ("by_you", "playing"), "own": ("agent", "busy")}
HOW_WORDS = {
    "front": "in front",
    "worked": "worked",
    "played": "played",
    "busy": "busy",
}
HOW_ORDER = ("worked", "played", "busy", "front")
TAGS = ("open", "used", "worked", "busy", "played")
NO_OPEN = "open apps not recorded yet"
OPEN_FROM = "open apps from {first}"
RAN_TITLE = "Every app"  # M166: every app open or at work, not only what ran
# on the title's line, so short enough to fit beside it: the card never cuts
# its own words
RAN_NOTE = "these overlap"
MORE = "and {n} more"
MORE_NOTE = "Ask lists them all"
LINK = "Ledger ›"
AGENTS_NONE = "No agent worked on its own this {kind}."
# a day whose block is from before 1.0.3 holds no minute the rule gave an
# agent: until the update has derived it again nothing is split by guess.
# Some of a period's days: they are left out of the list, and it says so
AGENTS_NOT_YET = "Each agent's own time is not worked out yet for this {kind}."
AGENTS_SOME = (
    "The list leaves out {days}: each agent's own time is not worked out there."
)
AGENT_NO_BUSY = "none"
# the block version from which each app's `own` is kept (M195)
OWN_FROM = 5
OWN = ("agent", "busy")
TITLE = "Ledger"
NONE_YET = (
    "No ledger yet. It begins the first minute Worldpoint records with this version."
)
NONE = "No ledger for this {kind}."
PARTLY = "ledger from {first}"
CLOCK_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
# The page's one height holds this many lines in all (M76): the accounting
# above and the apps under "Every app"; the renders hold it.
# 13 since 0.9.8: On its own's line took a row of the list's, and the
# renders show room for one more (M164)
ROOM = 13
RAN_MIN = 2
# run 8b-2c (M168): every row up to this many goes to the card, with the
# words for each count of them shown; the page fits as many as its free
# height holds, a row whose name and tags do not fit side by side taking
# two lines. ROOM's cut stays in `ran` for a reader from before.
RAN_CAP = 40


def ledger_of(rec):
    """A day record's ledger block, or None for a day before the ledger."""
    block = rec.get("ledger") if isinstance(rec, dict) else None
    return block if isinstance(block, dict) else None


def full_ledger_days(hist):
    """The days the ledger recorded whole (its first, partial day left out)."""
    return sorted(
        k
        for k, rec in hist["days"].items()
        if ledger_of(rec) and not ledger_of(rec).get("partial")
    )


def first_ledger_day(hist):
    """The ledger's first day, partial or not, or None."""
    days = sorted(k for k, rec in hist["days"].items() if ledger_of(rec))
    return days[0] if days else None


def began_text(rec):
    """When a partial day's ledger began, as people say it ("3:29 PM"); ""
    for a day the ledger recorded whole, or none."""
    block = ledger_of(rec)
    if not block or not block.get("partial"):
        return ""
    return clock_words(block.get("from"))


def clock_words(text):
    """ "15:29" as people say it, "3:29 PM"; "" for anything else."""
    m = CLOCK_RE.match(text or "")
    if not m:
        return ""
    h, minute = int(m.group(1)), m.group(2)
    return f"{(h + 11) % 12 + 1}:{minute} {'AM' if h < 12 else 'PM'}"


def open_note(blocks, keys, kind, short_date):
    """M162: "" when every day's open windows were recorded; else from when
    they were ("open apps from 9:14 AM" on a day, "open apps from Dec 7" on
    a longer period), or that they were not yet. `blocks`, `keys`: the
    period's ledger days, in order."""
    reach = [b.get("open_from") for b in blocks]
    if all(r == "" for r in reach):
        return ""
    told = [i for i, r in enumerate(reach) if isinstance(r, str)]
    if not told:
        return NO_OPEN
    i = told[0]
    if kind == "day":
        return (
            OPEN_FROM.format(first=clock_words(reach[i]))
            if clock_words(reach[i])
            else NO_OPEN
        )
    return OPEN_FROM.format(first=short_date(keys[i]))


def tags_text(tags, fmt, used_text=""):
    """An app's tags in their order, each with its own minutes ("open 2h ·
    used 1h 5m"); `used_text`, the card row's own, where it has one."""
    words = []
    for tag in TAGS:
        ms = tags.get(tag, 0)
        if ms <= 0:
            continue
        words.append(f"{tag} {used_text if tag == 'used' and used_text else fmt(ms)}")
    return " · ".join(words)


def how_text(how):
    """What an app did, in a fixed order: "worked · in front"."""
    return " · ".join(HOW_WORDS[h] for h in HOW_ORDER if h in how)


def whole(value):
    """A stored whole number above 0 (a version), else 0; never a bool."""
    ok = isinstance(value, int) and not isinstance(value, bool) and value > 0
    return value if ok else 0


# The most one day's number may be (M250). 24 hours, the hour a day gains
# as summer time ends and what a day begun in another zone can add (M243)
# come to 51 hours: three days is past any day there is. A stored number
# above it is no time. One in a damaged history was shown as a figure 290
# digits long, and a larger one stopped every verb but the card.
MOST_MS = 3 * 24 * 3600 * 1000


def stored_ms(value):
    """A stored time: whole milliseconds, none below 0 and no more than a
    day can hold (M250), else 0; never a bool."""
    ok = isinstance(value, int) and not isinstance(value, bool)
    return value if ok and 0 < value <= MOST_MS else 0


def clean_own(own):
    """{"agent" | "busy": whole positive ms}: what the rule gave an app
    with the laptop on its own (M195); nothing else."""
    if not isinstance(own, dict):
        return {}
    return {
        label: stored_ms(own.get(label)) for label in OWN if stored_ms(own.get(label))
    }


def sum_blocks(blocks):
    """(each field's total, {key: [ms, how, tags, own]}): `own`, the agent
    and busy minutes the rule gave the key (M195)."""
    out = {f: 0 for f in FIELDS}
    ran = {}
    for b in blocks:
        for f in FIELDS:
            v = b.get(f)
            out[f] += v if isinstance(v, int) and v > 0 else 0
        for key, entry in (b.get("ran") or {}).items():
            if not isinstance(entry, dict):
                continue
            r = ran.setdefault(key, [0, set(), {}, {}])
            ms = entry.get("ms")
            r[0] += ms if isinstance(ms, int) and ms > 0 else 0
            r[1] |= {h for h in entry.get("how") or [] if h in HOW_WORDS}
            for tag, v in (entry.get("tags") or {}).items():
                if tag in TAGS and isinstance(v, int) and v > 0:
                    r[2][tag] = r[2].get(tag, 0) + v
            for label, v in clean_own(entry.get("own")).items():
                r[3][label] = r[3].get(label, 0) + v
    return out, ran


def own_kept(block):
    """Whether a day's block keeps what the rule gave each app (M195)."""
    return whole(block.get("v")) >= OWN_FROM


def ran_keys(rec):
    """The keys of everything a day's ledger saw run; none before the ledger."""
    ran = (ledger_of(rec) or {}).get("ran")
    return list(ran) if isinstance(ran, dict) else []


def ran_rows(ran, names):
    """One row per app, whichever of its keys a minute came from (its
    window, its unit, its player: M172): its keys' full time together, what
    they did."""
    by = {}
    for key, (ms, how, tags, own) in ran.items():
        if key in names.hidden or ms <= 0:
            continue
        app = names.group(key)
        row = by.setdefault(app, {"name": names.label(key), "app": app, "keys": [],
                                  "ms": 0, "how": set(), "tags": {},
                                  "own": dict.fromkeys(OWN, 0)})  # fmt: skip
        row["keys"].append(key)
        row["ms"] += ms
        row["how"] |= how
        for tag, v in tags.items():
            row["tags"][tag] = row["tags"].get(tag, 0) + v
        for label in OWN:
            row["own"][label] += own.get(label, 0)
    rows = sorted(by.values(), key=lambda r: (-r["ms"], r["name"]))
    return [dict(r, keys=sorted(r["keys"]), how=sorted(r["how"]),
                 tags={t: r["tags"][t] for t in TAGS if r["tags"].get(t, 0) > 0})
            for r in rows]  # fmt: skip


def page(hist, day_keys, kind, today_key, names, fmt, short_date, card_rows=()):
    """The Ledger page for a period's days (the ones up to today).
    `card_rows`: the period's own rows on the card, whose texts "used" takes."""
    first = first_ledger_day(hist)
    days = [k for k in day_keys if k <= today_key]
    ledger_keys = [k for k in days if k in hist["days"] and ledger_of(hist["days"][k])]
    blocks = [ledger_of(hist["days"][k]) for k in ledger_keys]
    # the card's row of the same app, never of a name that happens to match
    used = {names.group(r["keys"][0]): r["value_text"]
            for r in card_rows if not r.get("other") and r.get("keys")}  # fmt: skip
    doc = {
        "state": "ok",
        "note": "",
        "link_text": LINK,
        "title": TITLE,
        "label": "awake",
    }
    if not blocks:
        state = "none"
        note = NONE_YET if first is None else NONE.format(kind=kind)
        return dict(doc, state=state, note=note, awake_ms=0, awake_text="", lines=[], ran=[],
                    ran_title="", ran_note="", more_text="", more_note="",
                    ran_all=[], ran_count=0, more_texts=[""], left_out_note="")  # fmt: skip
    totals, ran = sum_blocks(blocks)
    partly = any(ledger_of(hist["days"].get(k, {})) is None or ledger_of(hist["days"][k]).get("partial")
                 for k in days if k in hist["days"])  # fmt: skip
    texts = line_texts(totals, fmt)
    lines = [
        {"key": f, "name": name, "level": level, "ms": totals[f], "text": texts[f],
         "muted": f == "asleep"}
        for f, name, level, always in LINES
        if always or totals[f] > 0
    ]  # fmt: skip
    rows = ran_rows(ran, names)
    room = max(RAN_MIN, ROOM - len(lines))
    shown = rows if len(rows) <= room else rows[: room - 1]
    left = len(rows) - len(shown)
    notes = [partly_note(hist, days, kind, first, short_date) if partly else "",
             open_note(blocks, ledger_keys, kind, short_date)]  # fmt: skip
    return dict(
        doc,
        state="partial" if partly else "ok",
        note=" · ".join(n for n in notes if n),
        awake_ms=totals["awake"],
        awake_text=fmt(totals["awake"]),
        lines=lines,
        ran_title=RAN_TITLE,
        ran_note=RAN_NOTE,
        ran=[page_row(r, fmt, used) for r in shown],
        more_text=MORE.format(n=left) if left else "",
        more_note=MORE_NOTE if left else "",
        ran_all=[page_row(r, fmt, used) for r in rows[:RAN_CAP]],
        ran_count=len(rows),
        more_texts=more_texts(len(rows)),
        left_out_note=MORE_NOTE,
    )


def page_row(r, fmt, used):
    """One row of "Every app" as the page paints it."""
    return {
        "name": r["name"],
        "keys": r["keys"],
        "ms": r["ms"],
        "text": fmt(r["ms"]),
        "how": r["how"],
        "how_text": how_text(r["how"]),
        "tags": r["tags"],
        "tags_text": tags_text(r["tags"], fmt, used.get(r["app"], "")),
    }


def more_texts(count):
    """M168: the words under the list for each number of rows shown, 0 up
    to every row sent: "and 4 more", or "" when none is left out."""
    sent = min(count, RAN_CAP)
    return [MORE.format(n=count - k) if count > k else "" for k in range(sent + 1)]


TOP = ("active", "own", "idle", "paused", "not_recorded")  # they make Awake


def line_texts(totals, fmt):
    """{field: its text}: the five that make Awake add up to Awake as shown,
    and each group's two parts to the group as shown (M157, M164); asleep or
    off, which is no part of Awake, on its own."""
    top, units = shown.texts(totals["awake"], [totals[f] for f in TOP], fmt)
    out = dict(zip(TOP, top))
    for group, parts in GROUPS.items():
        texts, _ = shown.texts(totals[group], [totals[f] for f in parts], fmt,
                               want=units[TOP.index(group)],
                               unit=shown.unit_of(totals["awake"]))  # fmt: skip
        out |= dict(zip(parts, texts))
    out["asleep"] = fmt(totals["asleep"])
    return out


def partly_note(hist, days, kind, first, short_date):
    """ "ledger from 3:29 PM" on the first day's own page, "ledger from Dec 6"
    on a longer period holding it (M155)."""
    began = began_text(hist["days"].get(days[0])) if kind == "day" else ""
    return PARTLY.format(first=began or short_date(first))


def figures(hist, day_keys, kind, key, today_key, names, fmt, short_date):
    """`worldpoint json ledger <period>`: the page's numbers, every "ran" row."""
    doc = page(hist, day_keys, kind, today_key, names, fmt, short_date)
    blocks = [
        ledger_of(hist["days"][k])
        for k in day_keys
        if k <= today_key and k in hist["days"]
    ]
    blocks = [b for b in blocks if b]
    _, ran = sum_blocks(blocks)
    rows = ran_rows(ran, names)
    # a day whose block keeps no app's own minutes adds none to the agents
    left_out = sum(1 for b in blocks if not own_kept(b))
    unknown = worked_unknown(blocks, names)
    return {
        "schema": 1,
        "kind": kind,
        "key": key,
        "state": doc["state"],
        "note": doc["note"],
        "first_ledger_day": first_ledger_day(hist) or "",
        "awake_text": doc["awake_text"],
        "lines": [
            {"name": line["name"], "text": line["text"], "ms": line["ms"]}
            for line in doc["lines"]
        ],
        "ran": [
            {
                "name": r["name"],
                "keys": r["keys"],
                "text": fmt(r["ms"]),
                "ms": r["ms"],
                "how_text": how_text(r["how"]),
                "tags": r["tags"],
                "tags_text": tags_text(r["tags"], fmt),
            }
            for r in rows
        ],
        "ran_note": RAN_NOTE if rows else "",
        **agents_figures(rows, kind, fmt, left_out, left_out == len(blocks), unknown),
    }


def worked_unknown(blocks, names):
    """The apps at work on a day whose block keeps no app's own minutes:
    what the rule gave them there is not known, so none of them is said
    to have worked only beside the user."""
    return {
        names.group(key)
        for b in blocks
        if not own_kept(b)
        for key, entry in (b.get("ran") or {}).items()
        if isinstance(entry, dict) and clean_tags(entry.get("tags")).get("worked")
    }


def days_text(n):
    return f"{n} day{'' if n == 1 else 's'}"


def agents_figures(rows, kind, fmt, left_out=0, none_kept=False, unknown=()):
    """ "How much did my agents work?" (run 8b-2c, M169): every app that
    worked in the period, an agent by the rule's own label, with the
    minutes the rule gave it: worked, and busy (the busy work it started).
    Only the laptop on its own (M195): a minute the agent worked beside the
    user, or while something played, was theirs, and is in neither. So the
    worked list adds up to the period's "agents" line, and each list to its
    own shown total (M157); the "busy" line stays the whole of every
    program's. An agent the rule gave no minute is named in `agents_beside`.
    `left_out`: how many of the period's days keep no such minutes and so
    add none, said in the note; `none_kept`: none does, so nothing is listed;
    `unknown`: the apps at work on such a day, never named as beside."""
    if left_out and none_kept:
        return {"agents": [], "agents_worked_text": "", "agents_busy_text": "",
                "agents_note": AGENTS_NOT_YET.format(kind=kind), "agents_beside": []}  # fmt: skip
    none = AGENTS_SOME.format(days=days_text(left_out)) if left_out else ""
    at_work = [r for r in rows if r["tags"].get("worked", 0) > 0]
    agents = sorted((r for r in at_work if any(r["own"].values())),
                    key=lambda r: (-r["own"]["agent"], r["name"]))  # fmt: skip
    worked = [r["own"]["agent"] for r in agents]
    busy = [r["own"]["busy"] for r in agents]
    worked_texts, _ = shown.texts(sum(worked), worked, fmt)
    busy_texts, _ = shown.texts(sum(busy), busy, fmt)
    return {
        "agents": [
            {
                "name": r["name"],
                "keys": r["keys"],
                "worked_ms": w,
                "worked_text": wt if w > 0 else AGENT_NO_BUSY,
                "busy_ms": b,
                "busy_text": bt if b > 0 else AGENT_NO_BUSY,
            }
            for r, w, wt, b, bt in zip(agents, worked, worked_texts, busy, busy_texts)
        ],
        "agents_worked_text": fmt(sum(worked)) if any(worked) else "",
        "agents_busy_text": fmt(sum(busy)) if any(busy) else "",
        "agents_note": none or ("" if agents else AGENTS_NONE.format(kind=kind)),
        "agents_beside": sorted(
            r["name"]
            for r in at_work
            if not any(r["own"].values()) and r["app"] not in unknown
        ),
    }


def clean_tags(tags):
    """{tag: whole positive ms} for the known tags; nothing else."""
    if not isinstance(tags, dict):
        return {}
    return {t: stored_ms(v) for t, v in tags.items() if t in TAGS and stored_ms(v)}


def how_words(how):
    """The known words of an app's `how`, in the order written. Asked only
    of a string: a list or an object among them is no word, and asking a
    table for one raises."""
    if not isinstance(how, list):
        return []
    return [h for h in how if isinstance(h, str) and h in HOW_WORDS]


def clean_block(block):
    """A stored ledger block, kept only as far as it is well-formed: whole
    non-negative ms for every field, each app's ms and its words, none
    more than a day can hold (M250), and the version it was derived at
    (0: none it says)."""
    if not isinstance(block, dict):
        return None
    out = {}
    for f in FIELDS:
        out[f] = stored_ms(block.get(f))
    for group, parts in GROUPS.items():
        # one meaning of Active (M164): a block written before 0.9.8 counted
        # agents and busy in it, and had no `own`
        out[group] = sum(out[f] for f in parts)
    ran = {}
    raw = block.get("ran")
    for key, entry in raw.items() if isinstance(raw, dict) else ():
        if not (isinstance(key, str) and key and isinstance(entry, dict)):
            continue
        ms = stored_ms(entry.get("ms"))
        if ms:
            ran[key] = {
                "ms": ms,
                "how": how_words(entry.get("how")),
                "tags": clean_tags(entry.get("tags")),
            }
            mine = clean_own(entry.get("own"))
            if mine:
                ran[key]["own"] = mine
    out["ran"] = ran
    out["v"] = whole(block.get("v"))
    # M162: how far the open windows were recorded; absent: not at all
    reach = block.get("open_from")
    if reach == "" or (isinstance(reach, str) and CLOCK_RE.match(reach)):
        out["open_from"] = reach
    out["partial"] = block.get("partial") is True
    since = block.get("from")
    if out["partial"] and isinstance(since, str) and CLOCK_RE.match(since):
        out["from"] = since
    out["rule"] = block.get("rule") if isinstance(block.get("rule"), int) else 0
    return out
