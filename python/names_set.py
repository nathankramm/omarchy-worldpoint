#!/usr/bin/env python3
"""names_set.py: one change to names.json, written whole (M79).

    names_set.py rename KEY LABEL   show the stored key KEY as LABEL
    names_set.py reset KEY          drop its label
    names_set.py hide KEY           fold it into Other
    names_set.py show KEY           stop hiding it
    names_set.py keys               every stored key with its label and total
    names_set.py --planned VERB KEY [LABEL]
                                    the change the last plan named, and no
                                    other (names-plan.json, M110, M204):
                                    the one form a task's AI may run

names.json is the user's file ({"rename": {key: label}, "hide": [key],
"ignore": [key]}). This writes it as AGENTS.md asks of anyone: a temp file in
the same folder, then a rename, valid JSON, private. It refuses a file it
cannot read (never written over), a key no recorded day holds (a typo would
do nothing, silently) and a label that is not one plain line. `ignore` is
never touched: it changes what is counted. History is only read.

Each change that was made leaves one line in receipts.jsonl, in Worldpoint's
state folder (M85): when, which key, what it was and what it is now. A
change that was refused, or that changed nothing, leaves none.
"""

import contextlib
import fcntl
import json
import os
import secrets
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import disk_space as space
import screen_time as clock
import standins

LABEL_CHARS = 60
VERBS = ("rename", "reset", "hide", "show")
# the plan's note of its change: the one change `--planned` makes, so the
# command a task's AI runs can name no other (M110, M204)
PLANNED = "names-plan.json"
# a plan older than this is not what the user said yes to today
PLAN_KEEPS = 2 * 3600


@contextlib.contextmanager
def one_at_a_time(path):
    """One change to names.json at a time (M215): a change reads the file,
    changes its copy and writes it back, so of two started together one was
    lost, and both said done. The next one waits, and reads only once it
    has the turn. The turn is a lock on the folder that holds the file: it
    needs no file of its own, and a lock on names.json itself would be on
    the file a write has just replaced."""
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    turn = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        fcntl.flock(turn, fcntl.LOCK_EX)
        yield
    finally:
        os.close(turn)


def read_names(path):
    """(the document, why not). A missing file is an empty one."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except FileNotFoundError:
        return {}, ""
    except (OSError, UnicodeDecodeError, ValueError):
        return None, "names.json cannot be read: fix or move it first"
    if not isinstance(doc, dict) or not isinstance(doc.get("rename", {}), dict):
        return None, "names.json is not in its form: fix or move it first"
    for key in ("hide", "ignore"):
        if not isinstance(doc.get(key, []), list):
            return None, "names.json is not in its form: fix or move it first"
    return doc, ""


def stored_keys(history):
    """{stored key: total ms} over every recorded day."""
    hist, _ = clock.load_history(history)
    totals = {}
    for rec in (hist or {}).get("days", {}).values():
        for key, ms in rec["apps"].items():
            totals[key] = totals.get(key, 0) + ms
        # a program the ledger saw run and never gave a minute (M154)
        for key in clock.ledger_view.ran_keys(rec):
            totals.setdefault(key, 0)
    return totals


def changed(doc, verb, key, label):
    """The document after one change; the same object's content when the
    change is already so."""
    out = json.loads(json.dumps(doc))
    rename = out.setdefault("rename", {})
    hide = out.setdefault("hide", [])
    if verb == "rename":
        rename[key] = label
    elif verb == "reset":
        rename.pop(key, None)
    elif verb == "hide" and key not in hide:
        hide.append(key)
    elif verb == "show":
        out["hide"] = [k for k in hide if k != key]
    return out


def write(path, doc):
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    tmp = os.path.join(folder, f".names-{secrets.token_hex(8)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)  # own-file: this write's temp file, never names.json
        except OSError:
            pass
        raise


def shown_as(doc, key):
    """How names.json has one key: its label ("" for none), and hidden or not."""
    return {
        "label": doc.get("rename", {}).get(key, ""),
        "hidden": key in doc.get("hide", []),
    }


def receipt(verb, key, before, after):
    """One line for a change that was made, appended whole and private."""
    line = json.dumps({"t": int(time.time()), "what": "names", "verb": verb, "key": key,
                       "before": before, "after": after}, ensure_ascii=False)  # fmt: skip
    folder = space.state_dir()
    space.private_dir(folder)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_CLOEXEC
    fd = os.open(os.path.join(folder, "receipts.jsonl"), flags, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def note_plan(verb, key, label, now):
    """Keep the change a plan named, for `--planned`. Nothing is kept under
    the test suite on the real state folder (D38)."""
    if space.refuses_real_state():
        return
    space.private_dir(space.state_dir())
    space.write_json(space.state_file(PLANNED), {"schema": 1, "verb": verb, "key": key,
                     "label": label, "planned": now, "used": False})  # fmt: skip


def planned_change(now):
    """The words of the change the last plan named, or None when there is
    none to make: no plan, one made already, or one from hours ago."""
    doc = space.load_state(space.state_file(PLANNED))
    if not doc or doc.get("used"):
        return None
    planned = doc.get("planned")
    if not isinstance(planned, int) or not 0 <= now - planned <= PLAN_KEEPS:
        return None
    words = [doc.get("verb"), doc.get("key"), *([doc.get("label")] if doc.get("verb") == "rename" else [])]  # fmt: skip
    return words if all(isinstance(w, str) for w in words) else None


def run_planned(named, names, history):
    """The planned change, once: the plan is used up once it was run. The
    command names the change, word for word as the plan printed it, and no
    other is made (M204): what Claude Code's prompt shows is what changes,
    also after a plan made again."""
    words = planned_change(int(time.time()))
    if words is None:
        print("names: no change is planned now: ask for it again", file=sys.stderr)
        return 2
    if named != words:
        print("names: that is not the change the plan named: nothing was changed; ask for it again",
              file=sys.stderr)  # fmt: skip
        return 2
    code = main(words, names, history)
    if code == 0:
        doc = space.load_state(space.state_file(PLANNED))
        space.write_json(space.state_file(PLANNED), {**doc, "used": True})
    return code


def main(argv=None, names=None, history=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    names = names or clock.DEFAULT_NAMES
    history = history or clock.DEFAULT_HISTORY
    if argv == ["keys"]:
        doc, _ = read_names(names)
        rename = (doc or {}).get("rename", {})
        totals = stored_keys(history)
        keys = [{"key": k, "label": rename.get(k, ""), "hidden": k in (doc or {}).get("hide", []),
                 "ms": ms, "text": clock.fmt(ms)}
                for k, ms in sorted(totals.items(), key=lambda p: (-p[1], p[0]))]  # fmt: skip
        # a key or a label can hold a character nobody can see (M190)
        print(clock.json_line({"schema": 1, "keys": keys}))
        return 0
    # every other verb writes names.json and a line beside the state (M282)
    if standins.refuses("change names.json", os.path.dirname(names), space.state_dir()):
        return 3
    if argv[:1] == ["--planned"]:
        return run_planned(argv[1:], names, history)
    verb = argv[0] if argv else ""
    if verb not in VERBS or len(argv) != (3 if verb == "rename" else 2):
        print("usage: worldpoint names rename KEY LABEL | reset KEY | hide KEY | show KEY | keys | --planned ...",
              file=sys.stderr)  # fmt: skip
        return 2
    key, label = argv[1], argv[2] if verb == "rename" else ""
    if verb == "rename" and (
        not label.strip() or len(label) > LABEL_CHARS or not label.isprintable()
    ):
        print(f"names: a label is one plain line of 1 to {LABEL_CHARS} characters", file=sys.stderr)  # fmt: skip
        return 2
    if key not in stored_keys(history):
        print(f"names: no recorded app has the key {key!r}; see: worldpoint names keys", file=sys.stderr)  # fmt: skip
        return 2
    with one_at_a_time(names):
        doc, why = read_names(names)
        if doc is None:
            print(f"names: {why}", file=sys.stderr)
            return 1
        new = changed(doc, verb, key, label.strip())
        if new == doc:
            print("Nothing to change: it is already so.")
            return 0
        write(names, new)
        receipt(verb, key, shown_as(doc, key), shown_as(new, key))
    said, name = clock.seen(key), clock.seen(label.strip())
    print({"rename": f"{said} is now shown as {name}.", "reset": f"{said} has its own name again.",
           "hide": f"{said} is now folded into Other.", "show": f"{said} is shown again."}[verb])  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
