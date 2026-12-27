"""What a cleanup changed since the scan's rows were measured (M124).

A receipt knows what just ran; the next measurement of those rows takes
minutes with exact sizes on. In between, nothing may be offered again at the
size it had before: changed.json keeps, for each row a cleanup emptied or
added to and each folder or file it moved, the time of the receipt, and
`apply` takes them out of the stored scan wherever it is read (the card, the
report, a plan). A mark holds only while it is newer than the row's own
measurement, so the row measured again stands as measured, and a full scan
keeps only the marks made while it ran: it drops the older ones, and the
ones dated after its own end, which a clock that ran ahead wrote and no
scan could ever be newer than (M260).

    {"schema": 1, "rows": {"trash": t}, "paths": {"<home>/.cache/x": t}}

A row marked whole reads state "changed": no size, no folder, no command.
A row that lost a folder keeps the others, each with its own measured size,
and its total is not exact until it is measured again: never a figure
worked out by subtracting.
"""

import categories
import units

NAME = "changed.json"
NOTE = "Cleaned since it was measured: Worldpoint is measuring it again."
# the muted words after such a row's label on the card
QUALIFIER = "measuring again"
# the rows whose folders or files are offered one by one: a move takes the
# one item out; any other row a cleanup ran on is changed whole
BY_ITEM = ("app-caches", "electron-caches", "downloads")
TRASH = "trash"


def empty():
    return {"schema": 1, "rows": {}, "paths": {}}


def valid(doc):
    """changed.json's document, or an empty one for anything else: a file
    that cannot be read marks nothing, and the next scan settles it."""
    if not isinstance(doc, dict):
        return empty()
    out = empty()
    for key in ("rows", "paths"):
        held = doc.get(key)
        if isinstance(held, dict):
            out[key] = {k: t for k, t in held.items()
                        if isinstance(k, str) and units.whole(t, 1)}  # fmt: skip
    return out


def marks(ran, rows_of):
    """(rows, paths) a cleanup changed, from the parts that ran: `ran` is
    [(row, [command words], [paths])] and `rows_of` the scan's row ids. A
    move to the Trash changes the path it moved and the Trash, which now
    holds more; emptying the Trash changes the Trash; any other command
    changes its row whole, as does a move in a row not offered by item."""
    rows, paths = set(), set()
    for row, commands, moved in ran:
        trashed = bool(commands) and all(
            c[:3] == ["gio", "trash", "--"] for c in commands
        )
        if trashed:
            paths.update(moved)
            rows.add(TRASH)
        if row in rows_of and not (trashed and row in BY_ITEM):
            rows.add(row)
    return rows, paths


def noted(doc, rows, paths, t):
    """The document with these marks at `t`; a newer mark is kept."""
    out = {"schema": 1, "rows": dict(doc["rows"]), "paths": dict(doc["paths"])}
    for key, names in (("rows", rows), ("paths", paths)):
        for name in names:
            out[key][name] = max(t, out[key].get(name, 0))
    return out


def pruned(doc, t, until):
    """The document with only the marks made while a measurement ran, from
    `t` to `until`. One made before it began is settled by it. One dated
    after `until` was written by a clock that ran ahead (M260): what it
    marks was changed before this measurement, whatever its date says."""
    return {"schema": 1,
            "rows": {k: v for k, v in doc["rows"].items() if t < v <= until},
            "paths": {k: v for k, v in doc["paths"].items() if t < v <= until}}  # fmt: skip


def whole(c, ctx, at):
    """The row with nothing to offer: its label, where it frees and when it
    was measured, and the note that it is being measured again."""
    return categories.result(c["id"], ctx, state="changed", note=NOTE,
                             frees=c.get("frees", "n/a"), folder=c.get("folder", ""),
                             measured_at=at)  # fmt: skip


def without(c, gone):
    """The row with the moved items left out: the rest keep their own
    figures, and the row's total is no longer exact."""
    commands = c.get("commands") or {}
    kept = {k: [a for a in commands.get(k) or [] if not (a and a[-1] in gone)]
            for k in ("dry_run", "real")}  # fmt: skip
    return {**c, "items": [i for i in c["items"] if i.get("path") not in gone],
            "each": [p for p in c.get("each") or [] if p not in gone],
            "measure_paths": [p for p in c.get("measure_paths") or [] if p not in gone],
            "commands": {**commands, **kept}, "exact": False, "changed": True}  # fmt: skip


def apply(cats, doc, scanned_at, ctx):
    """The scan's rows with every mark newer than a row's own measurement
    taken out of it. `scanned_at`: the scan's time, for a row that carries
    none of its own."""
    if not doc["rows"] and not doc["paths"]:
        return cats
    out = []
    for c in cats:
        at = c.get("measured_at")
        at = at if units.whole(at, 0) else scanned_at
        if c.get("state") != "ok":
            out.append(c)
            continue
        if doc["rows"].get(c["id"], 0) > at:
            out.append(whole(c, ctx, at))
            continue
        gone = {p for p, t in doc["paths"].items() if t > at}
        own = {*categories.paths_of(c), *(c.get("each") or [])}
        if not gone & own:
            out.append(c)
            continue
        left = [i for i in c.get("items") or [] if i.get("path") not in gone]
        # nothing left to offer, or a path the row frees but lists no item
        # for: the row whole
        if not left or len(left) == len(c.get("items") or []):
            out.append(whole(c, ctx, at))
        else:
            out.append(without(c, gone))
    return out
