#!/usr/bin/env python3
"""receipt.py: the one line a cleanup leaves, written by Worldpoint (M88).

    receipt.py start TASK [plan:MARK]
                                     the plan as JSON on stdin, for a task
                                     that has one; none for the others. MARK:
                                     the plan in hand's (`plan_mark`, M206):
                                     with --json a plan's start names it
    receipt.py done TASK [WHAT ...]  WHAT: which parts were run; `none`:
                                     nothing ran, so no line is written
    --json                           the answer as JSON, for a task's AI; a
                                     person gets the one plain sentence (M90)

`start` reads free space and keeps it, with what the task may run and what
each part should free, in receipt-open-<task>.json: one open receipt for
each task (M206). `done` reads free space again
and appends one whole line to cleanups.jsonl: the rows, the commands as the
plan or the scan gave them, the paths, free space before and after and the
figure expected. The user's AI passes only which parts it ran, each once: a
plan's step numbers, whole numbers the plan has, a cleanup row's id or one
of its folders' paths, an unused app's key. It never reads, adds or writes
a figure. Naming no part is never "all of them" (M192): it is refused, for
every task, and the receipt stays open. The one word `none` says nothing
ran (the user declined each command at their AI's own prompt, M183): the
receipt is closed and no line is written.

A plan's steps are named by their numbers, so the receipt must number them
as the plan its AI holds does (M206). `start` works the plan out again, and
what can be cleaned may have changed since: the plan's own command carries
that plan's mark, and a plan with other steps starts no receipt.

One line for each receipt: a second `done` is refused, and so
is one that comes more than two hours after its start. Once the line is
written, what the cleanup changed is marked as changed at once
(changed.json, M124): the rows it emptied, the folders and files it moved,
and the Trash when something went there. Then those rows are measured again
in the background (the Space engine's `rescan`, M90). Until that is done
the card, the report and every plan leave them out: nothing is offered
again at the size it had before. Nothing else is written, and nothing is
ever removed.
"""

import datetime
import hashlib
import json
import os
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import categories
import changed
import disk_space as space
import mounts
import names
import standins
import units
import unused_store

SCHEMA = 1
# the one file 1.0.2 kept for every task: a receipt it opened is still ended
OPEN = "receipt-open.json"
# the word a plan's own command names its plan by (M206)
MARKED = "plan:"
PLAN_CHANGED = (
    "What Worldpoint would clean changed since this plan was made, so nothing was "
    "started. Run nothing: ask for the plan again."
)
# a task's AI starts a plan's receipt by the plan's own command, which
# names the plan: one written by hand names none, and its step numbers
# could be another plan's (M206, the review of 2026-12-25, L3)
NO_MARK = (
    "Nothing was started: this start names no plan. Start the receipt with the "
    "plan's own command, as the plan gives it."
)
# a task whose parts are a plan's steps, and the row its cleanup is filed under
# ("": each step is filed under its own row, the one the plan names)
PLANNED = {"empty-the-trash": "trash", "clean-up-my-downloads": "downloads",
           "clear-an-apps-cache": "app-caches", "remove-an-app-completely": "apps",
           "free-up-space": ""}  # fmt: skip
# a task whose parts are the scan's rows and their folders
SCANNED = ("disk-cleanup",)
# a task whose parts are the unused apps Worldpoint offers
UNUSED = ("remove-apps-i-dont-use",)
TASKS = (*PLANNED, *SCANNED, *UNUSED)
STALE = 2 * 3600
# the one word that ends a receipt with nothing run; no part has this name
NONE = "none"
NOTHING_RAN = "Nothing was run, so nothing is recorded."
UNKNOWN_PART = "Name the parts that ran as the plan or the report names them."
# a plan's receipt ended with no step named (M192): a yes to the question
# may still be followed by a no to a command, so it is never "all of them"
NO_STEP = (
    "Say which steps ran: add their numbers after this command, each once. If none "
    "ran, add the one word none instead."
)
# what a removed package's files are filed under: the receipt names no file
# of the package's, only where packages live
PACKAGES = "/usr"


def no_disk_named():
    """Under the test suite, whether no test named the disk to read: the
    receipt then reads none, never the machine's own (M123)."""
    return standins.suite_runs() and not standins.named("WORLDPOINT_TEST_STATVFS")


def free_now():
    """Free space on "/", as the engine samples it, after the file system
    wrote its state: btrfs gives deleted space back only then. None under
    the test suite when no disk is named."""
    if no_disk_named():
        return None
    hooked = standins.named("WORLDPOINT_TEST_STATVFS")
    root = mounts.root_mount(mounts.read()) if not hooked else None
    if root and root.get("fstype") == "btrfs":
        try:
            subprocess.run(["btrfs", "filesystem", "sync", "/"], capture_output=True,
                           timeout=120, check=False)  # fmt: skip
        except (OSError, subprocess.SubprocessError):
            pass
    s = space.read_statvfs()
    return s["bavail"] * s["frsize"]


def part(name, commands, paths, size, row_steps=None):
    """`row_steps`: how many steps its row has when the row is cleaned
    whole by several commands and has one size for them all (M281)."""
    doc = {"name": name, "commands": commands, "paths": paths, "size_bytes": size}
    return dict(doc, row_steps=row_steps) if row_steps else doc


def recorded(argv):
    """A step as the record keeps it: Worldpoint's guarded move (M102) as
    the `gio trash --` it ran, so every move to the Trash is kept in one form
    and the record names no folder of the plugin's."""
    if (
        len(argv) >= 4
        and os.path.basename(argv[0]) == "worldpoint"
        and argv[1] == "move-to-trash"
    ):
        return ["gio", "trash", "--", argv[-1]]
    return argv


def plan_parts(plan):
    """A plan's steps, numbered from 1."""
    parts = {}
    for n, step in enumerate(plan.get("steps") or [], 1):
        argv = recorded([str(a) for a in step.get("argv") or []])
        paths = [p for p in step.get("paths") or [] if str(p).startswith("/")]
        parts[str(n)] = part(step.get("row") or step.get("text", ""), [shlex.join(argv)],
                             paths, step.get("size_bytes"), step.get("row_steps"))  # fmt: skip
    return parts


def expected_of(parts, ran):
    """(what the parts that ran were expected to free, whether all of it
    was measured). A row cleaned whole by several commands has one size
    for them all: it counts when every step of that row ran, and with one
    declined (M183) nothing is expected of the rest (M281)."""
    total, measured, rows = 0, True, set()
    for p in ran:
        if not p.get("row_steps"):
            total += p["size_bytes"] or 0
            measured = measured and p["size_bytes"] is not None
            continue
        if p["name"] in rows:
            continue
        rows.add(p["name"])
        steps = [
            q for q in parts.values() if q.get("row_steps") and q["name"] == p["name"]
        ]
        sizes = [q["size_bytes"] for q in steps if q["size_bytes"] is not None]
        if sizes and all(q in ran for q in steps):
            total += sum(sizes)
        else:
            measured = False
    return total, measured


def plan_mark(plan):
    """A plan's steps as one short word: each step's commands and paths, in
    the plan's order. Not its sizes or its words: a size measured again is
    still the same plan, and its numbers still name the same steps."""
    held = [[n, p["commands"], p["paths"]] for n, p in plan_parts(plan).items()]
    return hashlib.sha256(json.dumps(held).encode()).hexdigest()[:12]


def open_file(task):
    """One open receipt for each task (M206): a second task that starts
    before the first ends takes nothing of the first one's."""
    return space.state_file(f"receipt-open-{task}.json")


def opened(task):
    """(the task's open receipt, its file): its own, else the one file an
    older version kept for every task; (None, "") with none."""
    for path in (open_file(task), space.state_file(OPEN)):
        doc = space.load_state(path)
        if isinstance(doc, dict) and doc.get("task") == task:
            return doc, path
    return None, ""


def scan_parts():
    """Each measured cleanup row, whole, and each folder it offers alone."""
    scan = space.guarded(space.load_state(space.state_file("scan.json"))) or {}
    parts = {}
    for c in scan.get("categories") or []:
        if not isinstance(c, dict) or c.get("state") != "ok":
            continue
        real = [shlex.join(a) for a in (c.get("commands") or {}).get("real") or []]
        exact = c.get("reclaimable") if c.get("exact") else None
        paths = categories.paths_of(c)
        if real and paths:
            parts[c["id"]] = part(c["id"], real, paths, exact)
        for item in c.get("items") or []:
            own = [r for r in real if shlex.split(r)[-1:] == [item.get("path")]]
            if own and not item.get("unusual"):
                parts[item["path"]] = part(c["id"], own, [item["path"]], item.get("frees_bytes"))  # fmt: skip
    return parts


def unused_parts():
    """Each unused app Worldpoint offers, by its key."""
    try:
        with open(unused_store.store_path(), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return {}
    parts = {}
    for c in doc.get("candidates") or []:
        if isinstance(c, dict) and c.get("key") and c.get("command"):
            parts[c["key"]] = part(
                "apps", [c["command"]], [PACKAGES], c.get("size_bytes")
            )
    return parts


# --json was given: the answer as JSON, else the plain sentence alone
AS_JSON = False


def say(state, text, code=0, **more):
    if AS_JSON:
        print(json.dumps({"schema": SCHEMA, "state": state, "text": text, **more}, ensure_ascii=False))  # fmt: skip
    else:
        print(text)
    return code


def tenth(size):
    """Free space to one decimal, whatever its size: "807.4", where the
    card's own reading would round a number this large to "807" and a
    cleanup of 1 GiB would not show."""
    tenths = (abs(size) * 10 + units.GIB // 2) // units.GIB
    return f"{tenths // 10}.{tenths % 10}"


def mark_changed(ran, task, now):
    """What this cleanup changed, kept at once (M124); returns the scan's
    rows to measure again: those changed whole, and any that lists a moved
    folder or file. A part's row is the plan's own where it names one, else
    the row the task is filed under."""
    ids = {cid for cid, _ in categories.LABELS}
    parts = [(PLANNED.get(task) or p["name"], [shlex.split(c) for c in p["commands"]],
              p["paths"]) for p in ran]  # fmt: skip
    whole, paths = changed.marks(parts, ids)
    again = set(whole)
    scan = space.load_state(space.state_file("scan.json")) or {}
    for c in scan.get("categories") or []:
        if isinstance(c, dict) and paths & {
            i.get("path") for i in c.get("items") or []
        }:
            again.add(c.get("id"))
    if whole or paths:
        with space.state_lock():
            doc = changed.noted(space.changed_marks(), whole, paths, now)
            space.write_json(space.state_file(changed.NAME), doc)
    return again & ids


def remeasure(rows):
    """The scan's rows this cleanup touched, measured again, detached: the
    receipt has been given and does not wait for it. Under the tests it is
    waited for, so they can read what it wrote."""
    rows = sorted(rows)
    # (the suite may leave it out, to read the marks before any re-measure)
    held = os.environ.get("WORLDPOINT_TESTING") == "1" and os.environ.get(
        "WORLDPOINT_TEST_NO_REMEASURE"
    )
    if not rows or held:
        return
    engine = os.path.join(os.path.dirname(os.path.abspath(__file__)), "disk_space.py")
    argv = [sys.executable, engine, "rescan", "--only", ",".join(rows)]
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
             "stderr": subprocess.DEVNULL}  # fmt: skip
    try:
        if os.environ.get("WORLDPOINT_TESTING") == "1":
            subprocess.run(argv, timeout=600, check=False, **quiet)
        else:
            subprocess.Popen(argv, start_new_session=True, **quiet)
    except (OSError, subprocess.SubprocessError):
        pass


def start(task, now, mark=None):
    if task in PLANNED:
        try:
            plan = json.loads(sys.stdin.read())
        except ValueError:
            return say("no-plan", "There is no plan to keep a receipt for.", 1)
        if not isinstance(plan, dict) or plan.get("state") != "ok":
            return say("no-plan", "The plan has nothing to run, so there is no receipt.", 1)  # fmt: skip
        # the plan in hand, step for step, or its numbers would name other
        # steps here (M206). A person at a terminal holds none: no mark.
        # A task's AI always holds one, and names it
        if mark is None and AS_JSON:
            return say("no-mark", NO_MARK, 1)
        if mark is not None and mark != plan_mark(plan):
            return say("plan-changed", PLAN_CHANGED, 1)
        parts = plan_parts(plan)
    elif task in SCANNED:
        parts = scan_parts()
    else:
        parts = unused_parts()
    if not parts:
        return say("nothing", "Worldpoint lists nothing this task could run.", 1)
    space.write_json(open_file(task), {
        "schema": SCHEMA, "task": task, "started": now, "avail_before": free_now(),
        "done": False, "parts": parts})  # fmt: skip
    return say("started", "Free space is noted. Run the commands, then finish the receipt.")  # fmt: skip


def chosen(doc, what):
    """The parts that ran, and the words that name none. Each part is one
    `start` wrote down (a plan's steps are "1", "2", ...), named once: a
    part named twice would count its size twice. None named is none chosen,
    for every task (M192): a step the user declined was never run."""
    parts = doc["parts"]
    unknown = [w for i, w in enumerate(what) if w not in parts or w in what[:i]]
    return [parts[w] for w in what if w in parts], unknown


def done(task, what, now):
    doc, held_in = opened(task)
    if doc is None or doc.get("done"):
        return say("not-started", "No receipt was started for this task.", 1)
    if not 0 <= now - doc.get("started", 0) <= STALE:
        return say("too-late", "The receipt was started too long ago to be read against.", 1)  # fmt: skip
    if what == [NONE]:
        # nothing ran (the user declined each command, M183): the receipt
        # is closed and no line is written, so no cleanup is recorded
        space.write_json(held_in, {**doc, "done": True})
        return say("nothing-ran", NOTHING_RAN)
    ran, unknown = chosen(doc, what)
    if unknown or not ran:
        text = NO_STEP if not what and task in PLANNED else UNKNOWN_PART
        return say("unknown-part", text, 2, unknown=unknown)
    after = free_now()
    before = doc["avail_before"]
    expected, measured = expected_of(doc["parts"], ran)
    rows, paths, commands = [], [], []
    for p in ran:
        row = PLANNED.get(task) or p["name"]
        rows += [row] if row not in rows else []
        commands += [c for c in p["commands"] if c not in commands]
        paths += [x for x in p["paths"] if x not in paths]
    line = {
        "t": datetime.datetime.fromtimestamp(now).astimezone().isoformat(timespec="seconds"),
        "categories": rows, "commands": commands, "paths": paths or [PACKAGES],
        "avail_before": before, "avail_after": after, "freed_bytes": after - before,
        "estimated_bytes": expected, "task": task,
    }  # fmt: skip
    # one whole line, in one write: the engine reads this file while it grows.
    # One line to every reader (M261): a name's U+2028 is a line end to many
    # of them, so a character nobody can see is written as its escape
    space.make_dir(space.state_dir())
    fd = os.open(space.state_file("cleanups.jsonl"), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)  # fmt: skip
    try:
        os.write(fd, (names.json_text(line) + "\n").encode())
    finally:
        os.close(fd)
    space.write_json(held_in, {**doc, "done": True})
    freed = after - before
    remeasure(mark_changed(ran, task, now))
    emptied = any(shlex.split(c)[:3] == ["gio", "trash", "--empty"] for c in commands)
    trashed = [to_trash(p) for p in ran]
    text = sentence(before, after, expected, measured, trashed, emptied)
    if all(trashed):
        # nothing was freed yet, and nothing was meant to be: no figures to
        # read as a failure (run 7f, item 33)
        return say("written", text, before_text="", after_text="", freed_text="",
                   expected_text="")  # fmt: skip
    return say("written", text, before_text=f"{tenth(before)} GiB", after_text=f"{tenth(after)} GiB",
               freed_text=units.reading(freed), expected_text=units.reading(expected) if measured else "")  # fmt: skip


MOVED = (
    "Moved to the Trash: you can bring it back until the Trash is emptied. The space "
    "comes back when you empty the Trash."
)
SOME_MOVED = "What went to the Trash frees its space when you empty the Trash."
UNSIZED = " Worldpoint hadn't measured its size."


def to_trash(p):
    """Whether a part only moved things to the Trash, which frees nothing
    until the Trash is emptied."""
    return bool(p["commands"]) and all(
        shlex.split(c)[:3] == ["gio", "trash", "--"] for c in p["commands"]
    )


def sentence(before, after, expected, measured, trashed, emptied=False):
    """The receipt in one plain sentence (item 29): a cleanup that only
    moved things to the Trash says so, never "under 0.1 GiB freed".
    `emptied`: the Trash was emptied in the same cleanup, after the moves."""
    if all(trashed):
        return MOVED
    freed = after - before
    text = f"Free space went from {tenth(before)} to {tenth(after)} GiB: "
    text += f"{units.reading(freed)} freed." if freed >= 0 else f"{units.reading(-freed)} less than before."  # fmt: skip
    text += f" Worldpoint expected {units.reading(expected)}." if measured else UNSIZED
    return text + (" " + SOME_MOVED if any(trashed) and not emptied else "")


def main(argv=None):
    global AS_JSON
    argv = list(sys.argv[1:] if argv is None else argv)
    AS_JSON = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if len(argv) < 2 or argv[0] not in ("start", "done") or argv[1] not in TASKS:
        print("usage: worldpoint receipt " + "|".join(TASKS) + " start [plan:MARK] | [PART ...] [--json]",
              file=sys.stderr)  # fmt: skip
        return 2
    if space.refuses_real_state():
        print("refusing to write a receipt: this is the real state folder and "
              "WORLDPOINT_TESTING=1 (D38)", file=sys.stderr)  # fmt: skip
        return 3
    if no_disk_named():
        print("refusing to read free space: WORLDPOINT_TESTING=1 and no test named "
              "the disk to read (M123)", file=sys.stderr)  # fmt: skip
        return 3
    now = int(space.parse_now(None))
    if argv[0] == "start":
        marks = [a[len(MARKED) :] for a in argv[2:] if a.startswith(MARKED)]
        return start(argv[1], now, marks[0] if marks else None)
    return done(argv[1], argv[2:], now)


if __name__ == "__main__":
    sys.exit(main())
