"""The card's Cleanup and Usage tabs and the Glance's footer and rows, from
scan.json and ledger.json (§8.5, D49, D61–D64). The review condition is
review.py's (D58).

No estimated size appears anywhere (D78): a row shows its size only when it
was measured (on ext4 by the scan, on btrfs by the helper); otherwise "—".
Docker's own figure is shown as "reported by Docker", never counted (D75)."""

import changed
import ledger
import units

GIB = units.GIB
STALE_LEDGER = 36 * 3600
# The Cleanup tab's groups (D62): the main list has no title (it is what the
# hero counts); snapshots sit below a hairline, never in the totals (D54).
GROUPS = (
    ("now", ""),
    ("after", "After updates"),
    ("rollback", ""),
    ("sudo", "Not measured"),
)
UNMEASURED = "—"  # an unmeasured row's value; never a hero (D68)
NOT_MEASURED = "not measured"
NEVER_TEXT = "Not measured yet"
# What a page will hold once it has a scan, under the mark's line drawing
# (run 7g): one sentence each, the engine's
EMPTY_USAGE = "The first scan shows what takes the disk, largest first."
EMPTY_CLEANUP = "The first scan shows what could be cleared, and what each frees."
# the one verb for a scan going on, as "scanned 10:06" and "Scan now" (M103)
RUNNING_TEXT = "Scanning…"
SCAN_NOW = "Scan now"
ASK_AGENT = "Ask your AI ›"
RESCAN = "Rescan"
# Omarchy's own disk explorer since 4.5 (it replaced dua): a window on the
# whole of /, other filesystems left out as Disktree does by default (M54)
DISKTREE = {"text": "Open in Disktree ›", "argv": ["disktree", "/"]}


def disktree_at(path):
    """The change line's link (M72): Disktree on the one folder that grew."""
    return {"verb": "disktree", "argv": ["disktree", path]}


NEVER_TOUCHED = "Documents and git repos never touched"


SHOWN_MIN = GIB // 20  # a row must read at least "0.1 GiB" to be worth a line (D26)


def offered(cat):
    """A measured category with something to give back."""
    return cat["state"] == "ok" and (cat["reclaimable"] or 0) > 0


def shown(cat):
    """On the card: offered and big enough not to read "0.0 GiB", or waiting
    for its app to close (D129); the report still lists every byte."""
    if cat["state"] != "ok" or cat.get("waiting"):
        return True
    return (cat["reclaimable"] or 0) >= SHOWN_MIN


def group_of(cat):
    if cat["state"] == "needs sudo":
        return "sudo"
    # an error, a row a cleanup changed since it was measured (M124), or an
    # app's caches waiting for it to close (D129)
    if cat["state"] in ("error", "changed") or (
        cat["state"] == "ok" and cat.get("waiting")
    ):
        return "now" if cat["frees"] == "now" else "after"
    if offered(cat):
        if cat["frees"] == "rollback":
            return "rollback"
        return "now" if cat["frees"] == "now" else "after"
    return None


def qualifier_of(cat):
    """The muted words after a row's label (D62): "could not measure" for a
    scanner that failed, "not measured" for a size nothing measured (D78),
    else the category's own qualifier."""
    if cat["state"] == "error":
        return "could not measure"
    # cleaned since it was measured, whole or in part (M124)
    if cat["state"] == "changed" or cat.get("changed"):
        return changed.QUALIFIER
    # a cleaner whose share no path shows (pnpm's prune, D128) says why
    unsaid = not (cat.get("reported") or cat.get("unmeasurable") or cat.get("waiting"))
    if offered(cat) and not exact(cat) and unsaid:
        return NOT_MEASURED
    return cat["qualifier"]


def counted(c):
    """A row the totals count: measured, exact, not the rollback points (D54)
    and not a tool's own figure (D75)."""
    return (
        offered(c) and c["frees"] != "rollback" and exact(c) and not c.get("reported")
    )


def totals(cats):
    """(frees now, frees after updates): only counted rows (D78)."""
    now = sum(c["reclaimable"] for c in cats if counted(c) and c["frees"] == "now")
    after = sum(
        c["reclaimable"] for c in cats if counted(c) and c["frees"] == "after updates"
    )
    return now, after


def exact(cat):
    return cat["exact"]


def cleanup_text(cleanup, now, expected=None):
    """The last real result (D62), against what it should have freed by the
    plugin's own figure (D111, D116): "Last cleanup today · 9.8 of 12.4 GiB
    freed" (today · yesterday · Oct 20), the agent's estimate when the plugin
    had none; "· 1.5 GiB freed" with nothing expected. A negative difference
    reads 0.0."""
    if cleanup is None:
        return ""
    freed = max(cleanup["freed"], 0)
    day = units.day_text(cleanup["t"], now)
    want = expected_of(cleanup, expected)
    # an expected figure that reads 0.0 says nothing: freed alone
    if units.shown_tenths(max(want, 0)) == 0:
        return f"Last cleanup {day} · {units.gib(freed)} freed"
    return f"Last cleanup {day} · {units.gib_number(freed)} of {units.gib(want)} freed"


def expected_of(cleanup, expected):
    return expected if expected is not None else cleanup["estimated"]


def receipt_text(cleanup, expected, cats):
    """Why a cleanup freed less than expected, named once (D116): the
    agent's estimate (no plugin figure), held by rollback points (a category
    that frees after updates), waiting in the Trash (moved there, not
    emptied), else plainly how much less; "" when it freed what it should."""
    if cleanup is None:
        return ""
    gap = expected_of(cleanup, expected) - max(cleanup["freed"], 0)
    if gap <= 0 or units.shown_tenths(gap) == 0:
        return ""
    if expected is None:
        return "Expected is your AI's estimate"
    frees = {c["id"]: c["frees"] for c in cats}
    if any(frees.get(cid) == "after updates" for cid in cleanup["categories"]):
        return f"{units.gib(gap)} still held by rollback points"
    if in_trash(cleanup["commands"]):
        return f"{units.gib(gap)} waiting in the Trash"
    return f"{units.gib(gap)} less than expected"


def in_trash(commands):
    """Whether the cleanup's last Trash step moved something there without
    emptying it afterwards."""
    waiting = False
    for c in commands:
        words = c.split()
        if words[:2] == ["gio", "trash"]:
            waiting = "--empty" not in words
    return waiting


def shown_split(sizes, total, fixed=()):
    """{key: tenths} for `sizes` ({key: bytes}) that add up exactly to the
    displayed `total` (bytes, D83): a key in `fixed` ({key: tenths}) keeps its
    own reading (a row of 100 GiB or more in whole GiB, Free truncated), and
    the tenths left go to the others by largest remainder."""
    out = dict(fixed)
    rest = [k for k in sizes if k not in out]
    left = units.shown_tenths(total) - sum(out.values())
    out.update(zip(rest, units.apportion([max(sizes[k], 0) for k in rest], left)))
    return out


def cleanup_tenths(cats):
    """Each shown counted row's displayed tenths: they add up to the hero
    (D83), which still counts the rows too small to show (D26)."""
    total = sum(c["reclaimable"] for c in cats if counted(c))
    sizes = {c["id"]: c["reclaimable"] for c in cats if counted(c) and shown(c)}
    big = {
        k: units.shown_tenths(v)
        for k, v in sizes.items()
        if units.shown_tenths(v) >= 1000
    }
    return shown_split(sizes, total, big)


def figured(c):
    """Whether a row shows a figure: measured and offered, or Docker's own."""
    return offered(c) and bool(exact(c) or c.get("reported"))


def cleanup_row(c, largest, tenths=None, shared=None):
    """{id, label, qualifier, text, bar, style} for one category. style:
    "row" (counted: a bar on the page's largest row's scale), "aside" (the
    snapshots, and Docker's own figure: muted value, no bar, D62, D75) or
    "dim" (not measured: "—")."""
    if not figured(c):
        style, text = "dim", UNMEASURED
    elif c["frees"] == "rollback" or c.get("reported"):
        # one figure, one reading: Snapshots as Usage shows it (D83)
        text = (shared or {}).get(c["id"]) or units.gib(c["reclaimable"])
        style = "aside"
    else:
        style = "row"
        text = (
            units.tenths_text(tenths[c["id"]])
            if tenths
            else units.gib(c["reclaimable"])
        )
    return {
        "id": c["id"],
        "label": c["label"],
        "qualifier": qualifier_of(c),
        "text": text,
        "bar": round(c["reclaimable"] / largest, 4)
        if style == "row" and largest
        else 0.0,
        "style": style,
    }


def cleanup_groups(cats, shared=None):
    rows = [c for c in cats if group_of(c) and shown(c)]
    largest = max([c["reclaimable"] for c in rows if counted(c)], default=0)
    tenths = cleanup_tenths(cats)
    groups = []
    for gid, title in GROUPS:
        # a row with no figure ("—": not measured, pnpm's prune, an app still
        # running) after every row with one, then biggest first (D131)
        mine = sorted(
            (c for c in rows if group_of(c) == gid),
            key=lambda c: (not figured(c), -(c["reclaimable"] or 0)),
        )
        if not mine:
            continue
        sized = [c for c in mine if counted(c)]
        # a total only where it adds something: a titled group of counted
        # rows with more than one size (the main list's total is the hero)
        total = ""
        if gid == "after" and len(sized) > 1:
            total = units.tenths_text(sum(tenths[c["id"]] for c in sized))
        groups.append(
            {
                "id": gid,
                "title": title,
                "total_text": total,
                "hairline": gid == "rollback",
                "rows": [cleanup_row(c, largest, tenths, shared) for c in mine],
            }
        )
    return groups


NO_LINK = {"text": "", "verb": ""}
# beside "scanned …" once there is a scan to repeat (M91)
SCAN_LINK = {"text": SCAN_NOW, "verb": "scan"}
SCANNING_TEXT = RUNNING_TEXT
# the block's second line (M103), as the GNOME and Fluent guides have a wait:
# the time left, "About" because it is an estimate, units spelled out; a
# fixed guess only before any scan was timed, and no "almost done"
SCAN_FIRST = "This may take a few minutes."
SCAN_SECONDS_LEFT = "About {n} seconds left"
SCAN_MINUTES_LEFT = "About {n} minutes left"
SCAN_LATE = "Taking longer than expected"
# the block's one line since M107, read like a media player: a count up from
# the scan's real start, against the last scan's length in whole minutes; the
# card fills in {count} as m:ss. No countdown: one that reaches zero and
# keeps waiting feels broken, and a count up never lies.
SCAN_COUNT = SCANNING_TEXT + " {count}"
SCAN_COUNT_OF = SCANNING_TEXT + " {count} of about {minutes} min"
SCAN_COUNT_LATE = SCANNING_TEXT + " {count}, longer than last time"


def scan_minutes(took):
    """The last scan's length in whole minutes, halves up, at least 1."""
    return max(1, (took + 30) // 60)


def scanning(took, started=0):
    """What the card says while Service scans (M91, M103, M107): the word;
    the one line in its three forms, the card filling in {count} from
    `started_at` (when the helper's run going on began, measure-run.json;
    0 when no start is known, and then no count is shown) and its own
    clock; and how long the last scan took in seconds, 0 before one has
    been timed. The M103 second line's words, `unit` and `last_text` stay
    for a card loaded before this change. The card counts the seconds: the
    engine cannot be asked every second."""
    took = took if units.whole(took, 1) else 0
    started = started if units.whole(started, 1) else 0
    return {
        "text": SCANNING_TEXT,
        "started_at": started,
        "count": SCAN_COUNT,
        "count_of": SCAN_COUNT_OF.replace("{minutes}", str(scan_minutes(took)))
        if took
        else "",
        "count_late": SCAN_COUNT_LATE if took else "",
        "first": SCAN_FIRST,
        "seconds_left": SCAN_SECONDS_LEFT,
        "minutes_left": SCAN_MINUTES_LEFT,
        "late": SCAN_LATE,
        "unit": "s",
        "last_seconds": took,
        "last_text": f"last scan took {took} s" if took else "",
    }


def footers(left="", action="", verb="", argv=(), busy=True):
    """A page's pinned footer (D94): {left, action, verb, argv}, idle and
    while Service scans. A scan's own action and Ask agent wait for the scan
    (`busy`); Open in Disktree does not."""
    idle = {"left": left, "action": action, "verb": verb, "argv": list(argv)}
    scanning = {**idle, "action": "", "verb": "", "argv": []} if busy else idle
    return {"footer": idle, "scanning_footer": scanning}


TOTALS_ONLY = "Report for your AI: totals only, no names"


def reclaim_view(scan, now, cleanup=None, shared=None, reclaimable=None, expected=None,
                 totals_only=False):  # fmt: skip
    """The Cleanup tab (D62); `cleanup` is the newest valid cleanups.jsonl
    entry (cleanups.check). Warnings sit above every page (D119). With the
    agent report set to totals only, a muted line says so above the footer
    (D127), beside Ask agent. Before
    the first scan: no hero number, the muted "Not measured yet" in its place,
    and "Scan now" (D67, D68)."""
    out = {
        "state": "never",
        "when_text": "",
        "hero_text": "",
        "hero_unit": "GiB",
        "hero_caption": "reclaimable",
        "groups": [],
        **footers(action=SCAN_NOW, verb="scan"),
        "never_text": NEVER_TEXT,
        "empty_text": EMPTY_CLEANUP,
        "running_text": RUNNING_TEXT,
        "receipt_text": "",
        "mode_text": TOTALS_ONLY if totals_only else "",
        "scan_link": NO_LINK,
    }
    if scan is None:
        return out
    cats = scan["categories"]
    if reclaimable is None:
        reclaimable = sum(totals(cats))
    # the left: the last cleanup once one is logged; no Ask agent until
    # there is something to clean (D67)
    left = cleanup_text(cleanup, now, expected) or NEVER_TOUCHED
    ask = (ASK_AGENT, "ask") if reclaimable > 0 else ("", "")
    return {
        **out,
        "state": "ok",
        "empty_text": "",
        "when_text": scanned_text(scan["measured_at"], now),
        "hero_text": units.gib_number(reclaimable),
        "groups": cleanup_groups(cats, shared),
        **footers(left, *ask),
        "receipt_text": receipt_text(cleanup, expected, cats),
        "scan_link": SCAN_LINK,
    }


def reclaim_footer(scan, reclaimable=None):
    """The Glance's footer: "12.4 GiB reclaimable" (D63: no "up to")."""
    if scan is None:
        return ""
    if reclaimable is None:
        reclaimable = sum(totals(scan["categories"]))
    return f"{units.gib(reclaimable)} reclaimable"


def where_rows(doc):
    """The Glance's rows under the bar (D61): the ledger's three biggest
    measured rows by name and size, no folder hints, no title."""
    if doc is None:
        return []
    rows = sorted(
        (r for r in doc["rows"] if r["id"] in MEASURED_ROWS),
        key=lambda r: -r["bytes"],
    )
    # the same readings as Usage (D83)
    tenths = used_tenths(doc)
    return [
        {"label": r["label"], "text": usage_text(tenths[r["id"]])} for r in rows[:3]
    ]


MEASURED_ROWS = ("home", "system", "var", "swap", "snapshots", "metadata")


def used_view(doc, now, level_colour, disktree, change="", grown=None):
    """The Usage tab (D64). Before the first scan: no hero number, the muted
    "Not measured yet" in its place, and "Scan now" (D67, D68). A last run
    that did not finish is a warning with its own Rescan (D119). Its
    sub-line is the change line ("Used +22.1 GiB since Mon · Downloads
    +8.0"), and a link into Disktree at `grown`, the folder that grew, when
    there is one and Disktree is installed (M72); a stale ledger says that
    instead."""
    out = {
        "state": "never",
        "hero_text": "",
        "hero_unit": "GiB",
        "hero_caption": "",
        # the headline as free space (run 7g), and the used figure beside it
        "free_text": "",
        "free_caption": "",
        "used_text": "",
        "when_text": "",
        "sub_text": "",
        "sub_colour": "muted",
        "sub_link": None,
        "rows": [],
        **footers(action=SCAN_NOW, verb="scan"),
        "never_text": NEVER_TEXT,
        "empty_text": EMPTY_USAGE,
        "running_text": RUNNING_TEXT,
        "scan_link": NO_LINK,
    }
    if doc is None:
        return out
    disk = doc["disk"]
    stale = now - doc["measured_at"] > STALE_LEDGER
    when = units.when_text(doc["measured_at"], now)
    tenths = used_tenths(doc)
    # a stale ledger's folders may be gone: no links into them
    rows = [used_row(r, doc, disk, level_colour, tenths, disktree and not stale)
            for r in doc["rows"]]  # fmt: skip
    if stale:
        footer = footers(action=RESCAN, verb="rescan")
    elif disktree:
        footer = footers(action=DISKTREE["text"], verb="disktree", argv=DISKTREE["argv"],
                         busy=False)  # fmt: skip
    else:
        footer = footers()
    return {
        **out,
        "state": "ok",
        # the hero and Free add up to the total as shown (D132)
        "hero_text": units.usage_number(units.tenths(disk) - tenths["free"]),
        # with its unit: beside "Scan now" a bare "951.9" read as part
        # of the next words (plan §30)
        "hero_caption": f"used of {units.usage_number(units.tenths(disk))} GiB",
        # the headline the page paints (run 7g): what is free, the Free
        # row's own figure, of the same total; and what is used, in words
        "free_text": units.usage_number(tenths["free"]),
        "free_caption": f"free of {units.usage_number(units.tenths(disk))} GiB",
        "used_text": f"{units.usage_number(units.tenths(disk) - tenths['free'])} GiB used",
        "empty_text": "",
        "when_text": scanned_text(doc["measured_at"], now),
        "scan_link": SCAN_LINK,
        # a stale ledger says so; else what changed since the last look
        "sub_text": f"measured {when}" if stale else change,
        "sub_colour": "urgent" if stale else "muted",
        "sub_link": disktree_at(grown) if grown and disktree and not stale else None,
        "rows": rows,
        **footer,
    }


def scanned_text(t, now):
    """Beside the Reclaim and Used heroes (D44): 'scanned 07:36', 'scanned
    yesterday 07:36' or 'scanned Oct 19 07:36'."""
    return f"scanned {units.when_text(t, now)}"


# The Usage rows' names and fixed sub-lines (D64); folder rows get their
# biggest folders with sizes.
FOLDER_ROWS = ("home", "system", "var")
FIXED_SUBS = {
    "metadata": "file system bookkeeping",
    "reserved": "kept back by the file system",
    "factory": "the system as first installed",
}
# What a name that is jargon means, beside the name (run 7g). Under 31
# characters: a longer one meets the row's value on the narrowest card.
MEANINGS = {
    "swap": "memory kept on disk",
    "snapshots": "earlier states to roll back to",
}
DIM_ROWS = ("remainder", "reserved", "metadata", "factory")


def used_label(row):
    # the walk's remainder, on ext4 only (D76): an exact count of the bytes
    # no readable folder holds
    return "Other" if row["id"] == "remainder" else row["label"]


def used_tenths(doc):
    """Each Usage row's displayed tenths, one decimal at every size (D132):
    the total is the disk rounded half up, Free is truncated (D11), the used
    hero is the total less Free, and every other row shares the hero by
    largest remainder (D83); a negative row (ext4 churn) keeps its own
    reading. So the hero and Free add up to the total, the rows to the hero."""
    sizes = {r["id"]: r["bytes"] for r in doc["rows"] if r["id"] != "free"}
    free = next(r["bytes"] for r in doc["rows"] if r["id"] == "free")
    out = {"free": units.tenths(max(free, 0), floor=True)}
    out |= {rid: units.tenths(b) for rid, b in sizes.items() if b < 0}
    rest = [rid for rid in sizes if rid not in out]
    left = units.tenths(doc["disk"]) - sum(out.values())
    out.update(zip(rest, units.apportion([sizes[k] for k in rest], left)))
    return out


def usage_text(tenths):
    """'855.9 GiB': a Usage reading (D132)."""
    return f"{units.usage_number(tenths)} GiB"


def shared_readings(doc):
    """Cleanup's side rows that are a Usage row's measurement read as Usage
    shows it (D83): Snapshots."""
    if doc is None or not any(r["id"] == "snapshots" for r in doc["rows"]):
        return {}
    return {"snapshots": usage_text(used_tenths(doc)["snapshots"])}


def folder_links(row, shown, disktree):
    """A folder row's sub-line as its parts, each a link that opens Disktree
    on that folder (run 7f, 24C): [{text, argv}], "other" and a folder with
    no absolute path with no argv. [] while Disktree is not installed: the
    card then paints the plain sub-line."""
    if not disktree:
        return []
    parts = ledger.child_parts(row, shown)
    # `lead`: the dot that stands before a part, so the card joins nothing
    # itself; it paints the two a label's width apart, as the tabs are
    return [{"lead": "·" if n else "", "text": text,
             "argv": disktree_at(folder)["argv"] if folder.startswith("/") else []}
            for n, (text, folder) in enumerate(parts)]  # fmt: skip


def used_row(row, doc, disk, level_colour, tenths, disktree=False):
    rid = row["id"]
    sub = FIXED_SUBS.get(rid, "")
    links = []
    if rid in FOLDER_ROWS and row["children"]:
        sub = ledger.child_names(row, tenths[rid])
        links = folder_links(row, tenths[rid], disktree)
    if rid == "remainder":
        sub = ledger.remainder_sub(doc)
    colour = {rid: "muted" for rid in DIM_ROWS} | {"free": level_colour}
    # the total's tenths, Free truncated as in the Glance (D63, D83, D132)
    text = usage_text(tenths[rid])
    return {
        "id": rid,
        "label": used_label(row),
        "qualifier": MEANINGS.get(rid, ""),
        "sub": sub,
        # the same line in parts, each folder a link into Disktree (24C)
        "sub_parts": links,
        "text": text,
        "bar": round(max(row["bytes"], 0) / disk, 4) if disk else 0.0,
        "colour": colour.get(rid, "accent"),
        "dim": rid in DIM_ROWS,
    }
