#!/usr/bin/env python3
"""unused_store.py: Unused apps, worked out in the background into one
stored result (Worldpoint; blueprint §5 and §8's defaults).

    unused_store.py compute    the Time engine's Unused apps section (Screen
                               Time's python/unused_apps.py, through
                               `screen_time.py report --json`), with
                               Worldpoint's rules on top, into unused.json
    unused_store.py keep KEY   never list that candidate again ("package:<name>"
                               or "webapp:<name>", as unused.json names it):
                               into kept.json, then compute again
    unused_store.py show       the stored result, for a test or a terminal

The card, the bar's menu and the report read the stored result; nothing on a
hover runs this, and the report never works the section out live (the prior
work's menu took 171 ms instead of 3.7 ms doing that).

WORLDPOINT'S RULES, over the section's candidates (each one has its own test
in tests/test_unused_store.py and its own mutant):
  K1 tracked  a candidate is offered only when the days since its clock
              started hold at least MIN_TRACKED days on which Screen Time
              recorded anything (§8 Q8); else it waits, with both counts.
  K2 kept     a kept candidate is never offered again; it is listed as kept.
              A kept.json that cannot be read offers nothing at all: a keep
              the user asked for must never be lost to a broken file.
  K3 size     a package's size is the allocated bytes of its own regular
              files (`pacman -Qlq`, each inode once, st_blocks × 512), with the
              command that recomputes it; a web app has none ("launcher").
  K4 written  unused.json and kept.json are written atomically, 0600 in a 0700
              folder, and unused.json only when its content changed.

Every rule of the section itself (who is a candidate at all, Can't tell, the
protections, the commands) is unused_apps.py's, pinned by Screen Time's
oracle; this file only narrows its candidates and adds sizes. It never
removes anything: a candidate carries its command, and that is all.
"""

import contextlib
import datetime
import fcntl
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# Run as `python3 -I` the script's folder is not on sys.path (Worldpoint M11).
sys.path.insert(0, HERE)
# Never write __pycache__ into the plugin folder (docs/space-decisions.md D39).
sys.dont_write_bytecode = True

import names as filenames
import standins
import units

SCHEMA = 2
MIN_TRACKED = 30
APP = "worldpoint"
STORE_NAME = "unused.json"
KEPT_NAME = "kept.json"
TIMEOUT = 60
MONTHS = units.MONTHS
NOT_JUDGED = "Not judged: command-line tools and services. Screen time can't see them."
REMOVE_ACTION = "Remove apps I don't use ›"
# The page's one sentence and each app's reason (M68): the rule in plain
# words, on the page and nowhere on the row that opens it.
INTRO = f"Apps show up here when you haven't opened them in {MIN_TRACKED} days of use."
NEVER_OPENED = "Never opened"
NONE_YET = "none yet"
NO_VALUE = "—"
NOT_YET = "Unused apps: not worked out yet."
SIZES_NOTE = (
    "A package's size is the allocated bytes of its own files, each counted once; "
    "a web app is only its launcher."
)
# the report is all that Remove apps I don't use is handed: what its
# receipt takes for an app must be in it
KEY_NOTE = "An app's key is the word that names it to the receipt once it is removed."


# ---- where things are -------------------------------------------------------------


def state_dir():
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state"
    )
    return os.path.join(base, APP)


def store_path():
    return os.path.join(state_dir(), STORE_NAME)


def kept_path():
    return os.path.join(state_dir(), KEPT_NAME)


def time_engine():
    # (a test's own, under the test suite only: M230)
    return standins.named("WORLDPOINT_STORE_TIME_ENGINE") or os.path.join(
        HERE, "screen_time.py"
    )


# ---- K4: private, atomic, only when changed ---------------------------------------


def private_dir(path):
    """The folder, made 0700 under umask 077, and set 0700 if it was not."""
    old = os.umask(0o077)
    try:
        os.makedirs(path, exist_ok=True)
    finally:
        os.umask(old)
    if stat.S_IMODE(os.lstat(path).st_mode) != 0o700 and not os.path.islink(path):
        os.chmod(path, 0o700)


def write_private(path, text):
    """`text` into `path`, atomically and 0600, only when it differs from what
    is there. True when it wrote."""
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except (OSError, UnicodeDecodeError):
        pass
    folder = os.path.dirname(path)
    private_dir(folder)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)  # own-file: this write's temp file
        except OSError:
            pass
        raise
    return True


# ---- K2: the kept list --------------------------------------------------------------


def read_kept():
    """The kept keys, or None when kept.json exists and cannot be read."""
    try:
        with open(kept_path(), encoding="utf-8") as f:
            doc = json.load(f)
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    keys = doc.get("keys") if isinstance(doc, dict) else None
    if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
        return None
    return keys


def key_of(candidate):
    if candidate["kind"] == "package":
        return "package:" + candidate["package"]
    return "webapp:" + candidate["command"].split('"')[1]


# ---- K3: a package's size --------------------------------------------------------------


def size_command(package):
    """The shell line that recomputes a package's size: its own regular files,
    each inode once, allocated bytes."""
    return (
        f"pacman -Qlq {package} | xargs -d '\\n' stat -c '%d:%i %b %F' 2>/dev/null"
        " | awk '$3 == \"regular\" && !seen[$1]++ {s += $2 * 512} END {print s + 0}'"
    )


def package_size(package):
    """Allocated bytes of the package's own regular files, or None when pacman
    cannot list them."""
    pacman = shutil.which("pacman")
    if not pacman:
        return None
    try:
        p = subprocess.run(
            [pacman, "-Qlq", "--", package],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    seen, total = set(), 0
    for path in p.stdout.splitlines():
        try:
            st = os.lstat(path)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode) or (st.st_dev, st.st_ino) in seen:
            continue
        seen.add((st.st_dev, st.st_ino))
        total += st.st_blocks * 512
    return total


# ---- the stored result ----------------------------------------------------------------


def day_text(key, today):
    """'Mar 13' this year, 'Mar 13, 2099' another."""
    d = datetime.date.fromisoformat(key)
    text = f"{MONTHS[d.month - 1]} {d.day}"
    return text if d.year == today.year else f"{text}, {d.year}"


def section_of_engine():
    """The Time engine's whole-picture section, or (None, why)."""
    try:
        p = subprocess.run(
            [sys.executable, "-I", time_engine(), "report", "--json"],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None, "the Time engine could not be run"
    if p.returncode != 0:
        return None, "the Time engine failed"
    try:
        doc = json.loads(p.stdout)["unused_apps"]
    except (ValueError, KeyError, TypeError):
        return None, "the Time engine gave no Unused apps section"
    if not isinstance(doc, dict):
        return None, "the Time engine gave no Unused apps section"
    return doc, ""


# What the card says when the list could not be worked out: plain words. The
# precise reason (a file's name, which step failed) is `note`, for the report.
CANT_CHECK = "Can't check right now"
KEPT_UNREADABLE = "Your kept list can't be read, so no app is listed"


def unavailable(note, today, card_note=CANT_CHECK):
    return {
        "schema": SCHEMA,
        "state": "unavailable",
        "note": note,
        "as_of": today.isoformat(),
        "min_tracked": MIN_TRACKED,
        "candidates": [],
        "waiting_tracked": [],
        "kept": [],
        "section": None,
        "report_lines": [],
        "card": card_of([], [], card_note, today),
    }


def offered(section, kept):
    """(offered, waiting for tracked days, kept) from the section's candidates."""
    offer, waiting, kept_rows = [], [], []
    for c in section.get("candidates", []):
        row = dict(c, key=key_of(c))
        if row["key"] in kept:
            kept_rows.append({"key": row["key"], "names": row["names"]})
        elif row["tracked"] < MIN_TRACKED:
            waiting.append({"key": row["key"], "names": row["names"],
                            "days": row["days"], "tracked": row["tracked"]})  # fmt: skip
        else:
            offer.append(row)
    return offer, waiting, kept_rows


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
          "Dec")  # fmt: skip


def plain_day(iso, today):
    """ "May 1" for an ISO day, with its year when that is not this year's,
    as the Time card writes a day; "" for what is no day (M94)."""
    try:
        day = datetime.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    text = f"{MONTHS[day.month - 1]} {day.day}"
    return text if day.year == today.year else f"{text}, {day.year}"


def with_sizes(rows, today):
    out = []
    for row in rows:
        # the day in plain words beside the ISO one, for an answer to quote
        row = dict(row, since_text=plain_day(row.get("since"), today))
        if row["kind"] == "package":
            size = package_size(row["package"])
            row = dict(row, size_bytes=size, size_command=size_command(row["package"]),
                       size_text=units.fine_size(size) if size is not None else "size unknown")  # fmt: skip
        else:
            row = dict(row, size_bytes=None, size_command="", size_text="launcher")
        out.append(row)
    return out


def empty_text(section, today):
    """The page's one line when nothing is offered, true to why."""
    opens = (section or {}).get("first_possible") or ""
    if opens and opens > today.isoformat():
        return f"None yet: no app can be listed before {day_text(opens, today)}."
    return "No unused apps found."


def card_of(rows, kept, note, today, section=None):
    """What the card paints for Unused apps: its one Cleanup row ("3 · 2.1
    GiB", or "none yet") and its page."""
    n = len(rows)
    sized = [r["size_bytes"] for r in rows if r.get("size_bytes")]
    total = sum(sized)
    value = f"{n} · {units.reading(total)}" if sized else str(n) if n else NONE_YET
    return {
        "row": {"label": "Unused apps", "value_text": value if not note else NO_VALUE},
        "intro": INTRO,
        "rows": [
            {
                "key": r["key"],
                "name": r["name"],
                "reason_text": NEVER_OPENED,
                "size_text": r["size_text"],
            }
            for r in rows
        ],
        "kept_count": len(kept),
        "empty_text": empty_text(section, today) if not note else note,
        "footer": NOT_JUDGED,
        "action": REMOVE_ACTION if rows else "",
    }


def code(text):
    """`text` as one Markdown code span no backtick in it can end."""
    fence = "`"
    while fence in text:
        fence += "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def key_cell(key):
    """A candidate's key, the one word the removal's receipt takes for it:
    all its job is handed is this report. Left out where it holds what
    nobody can see: a word copied from here must be the key itself."""
    if filenames.unusual(key):
        return ""
    return code(key).replace("|", "\\|")


def report_lines(offer, waiting, kept_rows):
    """The report's lines after the section's own: each candidate's size and
    the command that recomputes it (K3), who waits for tracked days (K1) and
    who is kept (K2). Names arrive escaped (unused_apps.shown) and go out in
    code spans."""
    lines = []
    if offer:
        lines += ["", "### Sizes", "", SIZES_NOTE, KEY_NOTE, "",
                  "| App | Key | Size | Bytes | Recompute with |", "|---|---|---|---|---|"]  # fmt: skip
        for r in offer:
            names = ", ".join(code(n) for n in r["names"]).replace("|", "\\|")
            exact = "" if r["size_bytes"] is None else str(r["size_bytes"])
            again = (
                code(r["size_command"]).replace("|", "\\|") if r["size_command"] else ""
            )
            lines.append(f"| {names} | {key_cell(r['key'])} | {r['size_text']} | {exact} | {again} |")  # fmt: skip
    if waiting:
        lines += ["", f"Waiting for {MIN_TRACKED} tracked days, so not offered yet: "
                  + "; ".join(f"{', '.join(code(n) for n in w['names'])} ({w['tracked']} "
                              f"tracked of {w['days']} days)" for w in waiting) + "."]  # fmt: skip
    if kept_rows:
        lines += ["", "Kept by the user, never offered again: "
                  + ", ".join(code(n) for k in kept_rows for n in k["names"]) + "."]  # fmt: skip
    return lines


def build(section, kept, today):
    """The stored document from the section and the kept list."""
    if section.get("state") != "ok":
        return unavailable(section.get("note") or "Unused apps: left out.", today)
    if kept is None:
        return unavailable(
            "Unused apps: left out (kept.json could not be read).",
            today,
            KEPT_UNREADABLE,
        )
    offer, waiting, kept_rows = offered(section, kept)
    offer = with_sizes(offer, today)
    narrowed = dict(section, candidates=offer, apps=[])
    return {
        "schema": SCHEMA,
        "state": "ok",
        "note": "",
        "as_of": today.isoformat(),
        "min_tracked": MIN_TRACKED,
        "candidates": offer,
        "waiting_tracked": waiting,
        "kept": kept_rows,
        "section": narrowed,
        "report_lines": report_lines(offer, waiting, kept_rows),
        "card": card_of(offer, kept_rows, "", today, section),
    }


def today_local():
    return datetime.datetime.now().astimezone().date()


def stored_from(section, why, today):
    """The store, written from the engine's section and the kept list as it
    is now; True when unused.json changed. The caller has the turn: the
    list read here is the one the result is written from, with no Keep in
    between."""
    if section is None:
        doc = unavailable(f"Unused apps: left out ({why}).", today)
    else:
        doc = build(section, read_kept(), today)
    return write_private(
        store_path(), json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )


def store_now():
    """Work it out and store it, for a Keep, which has the turn."""
    section, why = section_of_engine()
    return stored_from(section, why, today_local())


def compute():
    """The background's work. The engine is asked first: that takes its
    time and needs no turn, so a Keep never waits for it. The kept list is
    read only once this has the turn (M215), and the result is written
    before the turn is given up. Outside one it read the list, went on
    working, and wrote after a Keep had written its own: the kept app was
    offered again until the next compute, up to 6 hours."""
    today = today_local()
    section, why = section_of_engine()
    with one_at_a_time():
        return stored_from(section, why, today)


@contextlib.contextmanager
def one_at_a_time():
    """One change of the kept list at a time (M215): a Keep reads the list,
    adds to its copy and writes it back, so of two started together one was
    lost and that app came back. The next one waits, reads only once it has
    the turn, and works the result out before it gives the turn up. The
    turn is a lock on the state folder itself: it needs no file of its own,
    and a lock on kept.json would be on the file a write has just replaced."""
    private_dir(state_dir())
    turn = os.open(state_dir(), os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        fcntl.flock(turn, fcntl.LOCK_EX)
        yield
    finally:
        os.close(turn)


def keep(key):
    """Add `key` to the kept list, then compute again. Refuses a key that is
    not a candidate's form, and a kept.json it cannot read."""
    if not key.startswith(("package:", "webapp:")) or "\n" in key:
        print(f"unused_store: not a candidate key: {key!r}", file=sys.stderr)
        return 2
    with one_at_a_time():
        kept = read_kept()
        if kept is None:
            print(
                "unused_store: kept.json cannot be read; nothing kept", file=sys.stderr
            )
            return 1
        if key not in kept:
            write_private(
                kept_path(), json.dumps({"keys": [*kept, key]}, indent=1) + "\n"
            )
        store_now()
    return 0


def unkeep(key):
    """Take `key` off the kept list, then compute again: the undo of Keep
    (M80). The app may then be offered again. A key that is not kept changes
    nothing; a kept.json that cannot be read is never written over."""
    with one_at_a_time():
        kept = read_kept()
        if kept is None:
            print(
                "unused_store: kept.json cannot be read; nothing changed",
                file=sys.stderr,
            )
            return 1
        if key in kept:
            rest = [k for k in kept if k != key]
            write_private(kept_path(), json.dumps({"keys": rest}, indent=1) + "\n")
            store_now()
    return 0


def main(argv):
    # `show` only reads; every other verb writes the store or the kept apps
    if argv[:1] != ["show"] and standins.refuses("work out the unused apps"):
        return 3
    if argv[:1] == ["compute"] and len(argv) == 1:
        compute()
        return 0
    if argv[:1] == ["keep"] and len(argv) == 2:
        return keep(argv[1])
    if argv[:1] == ["unkeep"] and len(argv) == 2:
        return unkeep(argv[1])
    if argv[:1] == ["show"] and len(argv) == 1:
        try:
            with open(store_path(), encoding="utf-8") as f:
                sys.stdout.write(f.read())
        except OSError:
            print(NOT_YET, file=sys.stderr)
            return 1
        return 0
    print(
        "usage: unused_store.py compute | keep KEY | unkeep KEY | show", file=sys.stderr
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
