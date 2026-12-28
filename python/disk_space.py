#!/usr/bin/env python3
"""The Space engine (ported from Disk Space): every number and string the bar and card show.

    disk_space.py tick     one statvfs sample, appended; prints the card + notify list
    disk_space.py card     the card from the current state, no new sample
    disk_space.py scan     measures the categories and the ledger (scan.json,
                           ledger.json; nice 19, idle I/O, 5-minute limit), then
                           prints the card. Service runs it daily. A scan that
                           runs the helper first prints the card as it starts,
                           one line, then the final card (D149)
    disk_space.py viewed   records a visit to the full view (views.json), the
                           change line's "since you last looked" (D115), then
                           prints the card. Service runs it on each full view
    disk_space.py seen     records the reclaimable now as the review baseline
                           (review.json, D58), then prints the card. Service runs
                           it when the full view shows Reclaim; `ask` runs it too
    disk_space.py preview DIR
                           the card for a saved fixture state (DIR holds the
                           state files and preview.json: now, settings,
                           readonly, boot, fstype, status, run, disktree, tz), never
                           writing anything: the preview mode (D130)
    disk_space.py report --md|--json|--goal [--out PATH]
                           the cleanup report (report.py), printed or written
                           atomically to PATH; --goal: the Ask agent prompt's
                           first sentence (D89)

Widget settings: --watch --low --critical --horizon (integers, GiB and days),
--notifications 0|1, --number-on-bar 0|1, --totals-only 0|1 (the report for
cloud agents names no folder or file, D127). Service passes them all on every
tick; a verb run without them uses the ones the last tick stored in
alerts.json, else the defaults (D29).

Options for every verb: --now <epoch seconds | ISO time> (tests; default the
clock). State lives in $XDG_STATE_HOME/worldpoint (default
~/.local/state/worldpoint, D6, Worldpoint M1) and is written by this engine only:
whole-file writes are a temp file plus os.replace, samples are appended one
whole line per write. It is private to the account: the folder and ledgers/
are 0700 and every file is 0600, whatever the umask; each tick (the first
runs at shell start) tightens what an older install, or the user's agent
appending to cleanups.jsonl, left 0755/0644.

Free space is `f_bavail * f_frsize` of statvfs("/"), which equals
`df --output=avail --block-size=1 /`, the number `omarchy update` refuses to
run under (§4.1, docs/machine-facts.md row 2, dev repo).

Test hooks (environment):
    WORLDPOINT_FAKE_AVAIL=<bytes>   tick uses this free value instead of statvfs;
                                    the sample is marked "fake": true (§5)
    WORLDPOINT_TEST_STATVFS=<json>  {"frsize", "blocks", "bfree", "bavail"} (tests only)
    WORLDPOINT_TEST_BOOT_ID=<id>    the boot id (tests only)
    WORLDPOINT_TEST_ROOT=<dir>      scan walks this tree instead of / (tests only;
                                    under the test suite never /, M123)
    WORLDPOINT_TEST_TOOLS=<dir>     the only folder a system tool is run from
                                    under the test suite (M123)
    WORLDPOINT_TEST_FOLDER_BYTES=<n> what a folder itself takes (walk.py, M122)
    WORLDPOINT_TEST_MOUNTINFO=<f>   the mount table (tests only)
    WORLDPOINT_TEST_FULL=1|<names>  a disk with no room: every state file's
                                    write fails, or the named ones' (tests
                                    only, M193)
    WORLDPOINT_TEST_SYSFS_BTRFS=<d> /sys/fs/btrfs (tests only)
    WORLDPOINT_TEST_READONLY, WORLDPOINT_TEST_BOOT, WORLDPOINT_TEST_MISE,
    WORLDPOINT_TEST_CACHE_TOOLS:    health.py and categories.py (tests only)
    WORLDPOINT_TEST_DISKTREE=<path> the disk explorer's stand-in (tests only)
    WORLDPOINT_TEST_JOIN=<json argv> what runs after a scan in the apps join's
                                    place (tests only; none named, none runs, M135)

The card's fields: docs/card-contract.md (the CARD CONTRACT).
"""

import argparse
import contextlib
import copy
import datetime
import errno
import fcntl
import fnmatch
import hashlib
import json
import os
import pwd
import shutil
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Never write __pycache__ into the plugin folder: the shell reloads a local
# plugin on any file written under it, so each first import would restart the
# Service and tick again (D39).
sys.dont_write_bytecode = True

import alerts
import categories
import changed
import changes
import chart
import cleanups
import exactness
import forecast
import health
import ledger
import levels
import measure
import mounts
import names as filenames
import notices
import report
import review
import standins
import theme
import trend
import units
import unsaved
import views

SCHEMA = 8
GIB = units.GIB
APP = "worldpoint"
KEEP_SECONDS = 120 * 86400  # §5: samples are kept 120 days
COMPACT_SLACK = 86400  # rewrite the file at most about once a day
# how long a reading of the clock has stood before a line is old by it (M292)
PROVEN = 86400
STALE_AFTER = 30 * 60  # two missed 15-minute ticks: Service has stalled
SCAN_EVERY = 24 * 3600  # §5: daily
# M125: this much more free space than at the last run, with no receipt of
# Worldpoint's to say why (a clean-up in Disktree, files deleted by hand),
# and the scan's rows are stale: scan again
FREED_SCAN = units.GIB
# ... but not within an hour of the last run: a build that writes and
# deletes gigabytes must not scan the disk round the clock
FREED_GAP = 3600


# a preview's fixture folder in place of the state folder (D130)
PREVIEW_DIR = None


def state_dir():
    if PREVIEW_DIR:
        return PREVIEW_DIR
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state"
    )
    return os.path.join(base, APP)


def real_state_dir():
    """The real user's state folder: the default under the home folder in
    the password database, which a test's HOME and XDG_STATE_HOME cannot
    move. WORLDPOINT_TEST_REAL_HOME stands in for it in the guard's own
    tests, which must never aim at the real one."""
    home = (
        os.environ.get("WORLDPOINT_TEST_REAL_HOME") or pwd.getpwuid(os.getuid()).pw_dir
    )
    return os.path.join(home, ".local", "state", APP)


def refuses_real_state():
    """Under the test suite (WORLDPOINT_TESTING=1), tick and scan never
    write the real state folder (D38)."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return False
    return os.path.realpath(state_dir()) == os.path.realpath(real_state_dir())


def state_file(name):
    """A state file; cleanups.jsonl is the one the user's agent appends to
    (skill rule 7). A preview fixture holds only what makes its state, and
    reads the rest from its sibling _base (D130)."""
    path = os.path.join(state_dir(), name)
    if PREVIEW_DIR and not os.path.exists(path):
        base = os.path.join(os.path.dirname(PREVIEW_DIR), "_base", name)
        if os.path.exists(base):
            return base
    return path


def write_json(path, doc):
    atomic_write(path, json.dumps(doc, indent=1) + "\n")


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(base, "omarchy", APP)


def parse_now(value):
    """Epoch seconds from --now (epoch seconds or an ISO time), else the clock."""
    if value is None:
        return int(time.time())
    try:
        return int(float(value))
    except ValueError:
        pass
    d = datetime.datetime.fromisoformat(value)
    if d.tzinfo is None:
        d = d.astimezone()
    return int(d.timestamp())


def read_statvfs():
    """{frsize, blocks, bfree, bavail} of "/". Under the test suite of the
    disk a test names, and with none named it refuses (M306): never the
    machine's own, which a tick and a scan would read."""
    hook = standins.named("WORLDPOINT_TEST_STATVFS")
    if hook:
        doc = json.loads(hook)
        return {k: int(doc[k]) for k in ("frsize", "blocks", "bfree", "bavail")}
    if standins.suite_runs():
        raise standins.Unnamed("the disk to read", "WORLDPOINT_TEST_STATVFS")
    s = os.statvfs("/")
    return {
        "frsize": s.f_frsize,
        "blocks": s.f_blocks,
        "bfree": s.f_bfree,
        "bavail": s.f_bavail,
    }


def boot_id():
    """Which boot this is. Under the test suite the one a test names, and
    with none named none, as where the system's cannot be read (M306)."""
    hook = standins.named("WORLDPOINT_TEST_BOOT_ID")
    if hook:
        return hook
    if standins.suite_runs():
        return ""
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            return f.read().strip()
    except OSError:
        return ""


def fake_avail():
    """WORLDPOINT_FAKE_AVAIL as bytes, or None. A malformed value is an error:
    a level test that silently measured the real disk would pass for the
    wrong reason."""
    value = os.environ.get("WORLDPOINT_FAKE_AVAIL")
    if value is None or value == "":
        return None
    # one plain message for every malformed value: it is what the card shows
    try:
        n = int(value)
    except ValueError:
        n = -1
    if n < 0:
        raise ValueError("WORLDPOINT_FAKE_AVAIL must be a byte count >= 0")
    return n


def take_sample(now):
    fs = read_statvfs()
    sample = {
        "t": now,
        "avail": fs["bavail"] * fs["frsize"],
        "size": fs["blocks"] * fs["frsize"],
        "boot_id": boot_id(),
    }
    fake = fake_avail()
    if fake is not None:
        sample["avail"] = fake
        sample["fake"] = True
    return sample


def avail_now():
    """Free space on "/" read at this moment, or None where it cannot be
    read (M255). The newest sample is up to 15 minutes old, and a download
    running since then is not in it: a question about now ("will this
    fit") goes by this. WORLDPOINT_FAKE_AVAIL is what is free, as for a
    tick; a value that is no byte count is none given. Under the test
    suite only a stand-in disk is read, never the machine's (M123): with
    none named, None."""
    try:
        fake = fake_avail()
    except ValueError:
        fake = None
    if fake is not None:
        return fake
    testing = os.environ.get("WORLDPOINT_TESTING") == "1"
    if testing and not standins.named("WORLDPOINT_TEST_STATVFS"):
        return None
    try:
        fs = read_statvfs()
        return fs["bavail"] * fs["frsize"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def private_dir(directory):
    """Make `directory` 0700: under umask 077, its parent with the user's
    umask; an existing one loses its group and other bits (owner bits stay,
    so a read-only folder stays read-only). One that is a link keeps the
    mode of where it leads (M293, as the tracker's start, M231): that
    folder is its owner's to keep private."""
    os.makedirs(os.path.dirname(directory), exist_ok=True)
    old = os.umask(0o077)
    try:
        os.makedirs(directory, mode=0o700, exist_ok=True)
    finally:
        os.umask(old)
    if os.path.islink(directory):
        return
    mode = stat.S_IMODE(os.stat(directory).st_mode)
    if mode & 0o077:
        os.chmod(directory, mode & 0o700)


def state_folders():
    """The state folder and its ledgers/, the folders private_dir keeps 0700."""
    return state_dir(), os.path.join(state_dir(), changes.FOLDER)


def make_dir(directory):
    """A state folder private (private_dir), any other (a report's --out
    folder, ~/Documents) as the user's umask makes it."""
    real = os.path.realpath(directory)
    if real in (os.path.realpath(d) for d in state_folders()):
        private_dir(state_dir())  # ledgers/'s parent is private too
        private_dir(directory)
    else:
        os.makedirs(directory, exist_ok=True)


# The files of the state folder and of ledgers/ that private_state sets 0600.
STATE_FILES = ("*.json", "*.jsonl", ".lock", "report-*.md", ".tmp-*")
LEDGER_FILES = ("*.json", ".tmp-*")


def private_state():
    """The state folder and ledgers/ 0700, every state file in them 0600.
    Never follows a link, to a file or to one of the two folders (M293);
    a file it cannot change is left as it is."""
    for folder, patterns in zip(state_folders(), (STATE_FILES, LEDGER_FILES)):
        if folder != state_dir() and not os.path.isdir(folder):
            continue
        try:
            private_dir(folder)
            names = [] if os.path.islink(folder) else os.listdir(folder)
        except OSError as e:
            print(f"disk_space: {folder}: {e}", file=sys.stderr)
            continue
        for name in names:
            if not any(fnmatch.fnmatchcase(name, p) for p in patterns):
                continue
            path = os.path.join(folder, name)
            try:
                st = os.lstat(path)
                mode = stat.S_IMODE(st.st_mode)
                if stat.S_ISREG(st.st_mode) and mode & 0o177:
                    os.chmod(path, mode & 0o600)
            except OSError as e:
                print(f"disk_space: {path}: {e}", file=sys.stderr)


def no_room(path):
    """The test suite's full disk (WORLDPOINT_TEST_FULL: "1" for every state
    file, or the names of those that find no room): the write fails as the
    kernel fails it. Never outside the suite."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return
    hook = os.environ.get("WORLDPOINT_TEST_FULL") or ""
    if hook == "1" or os.path.basename(path) in hook.split(","):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), path)


def atomic_write(path, text):
    """A temp file in the same directory, then os.replace: never a torn file.
    mkstemp makes the temp file 0600, so the file is 0600 from its first byte."""
    no_room(path)
    directory = os.path.dirname(path)
    make_dir(directory)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)  # own-file: our own temp file
        raise


@contextlib.contextmanager
def state_lock():
    """One writer at a time: a tick from Service and one by hand must not
    interleave their read-modify-write of alerts.json."""
    directory = state_dir()
    private_dir(directory)
    lock = os.path.join(directory, ".lock")
    if not os.path.exists(lock):
        no_room(lock)  # a full disk still opens a file that is there
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_CLOEXEC
    fd = os.open(lock, flags, 0o600)
    with os.fdopen(fd, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


BIGGEST = sys.float_info.max  # an integer past it is no reading of a disk


def valid_sample(doc):
    if not isinstance(doc, dict):
        return False
    t, avail, size = doc.get("t"), doc.get("avail"), doc.get("size")
    numbers = (t, avail, size)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in numbers):
        return False
    # compared, never asked math.isfinite: that raises for an integer no
    # float can hold (M250), and the line stopped every tick, card and report
    if not all(-BIGGEST <= v <= BIGGEST for v in numbers):
        return False
    # no clock of this kernel reads before 1970: a time before it is a
    # damaged line, and one far enough back has no date to be said as,
    # which stopped the card until a tick wrote a newer line
    if t < 0:
        return False
    # more free than the disk holds is no reading of a disk (M227); a test
    # value may be, on a small disk: it is somebody's own, and marked
    if avail > size and doc.get("fake") is not True:
        return False
    return avail >= 0 and size > 0 and isinstance(doc.get("boot_id", ""), str)


def load_samples(path):
    """Valid samples in file order. A corrupt or torn line is skipped, never
    repaired: the file is append-only in spirit."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    doc = json.loads(line)
                except ValueError:
                    continue
                if valid_sample(doc):
                    doc["t"] = int(doc["t"])
                    doc["avail"] = int(doc["avail"])
                    doc["size"] = int(doc["size"])
                    doc.setdefault("boot_id", "")
                    out.append(doc)
    except FileNotFoundError:
        pass
    return out


def append_sample(path, sample):
    """One whole line per write. If the file ends in a torn line (a crash
    mid-write), start on a new line so the next sample is not glued to it."""
    no_room(path)
    make_dir(os.path.dirname(path))
    line = json.dumps(sample, separators=(",", ":")) + "\n"
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_CLOEXEC
    with os.fdopen(os.open(path, flags, 0o600), "ab+") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() > 0:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                line = "\n" + line
        f.write(line.encode())


def proven_time(samples, now):
    """The latest time the lines themselves vouch for (M292): a day after
    the newest line that has another at least a day newer, and never past
    the clock. One reading of a clock proves nothing: a line written under
    a clock that stands ahead says only that it stood there once, and one
    dated ahead of the clock vouches for nothing. None while no line is a
    day older than the newest."""
    times = [s["t"] for s in samples if s["t"] <= now + units.FUTURE_SLACK]
    newest = max(times, default=now)
    behind = [t for t in times if t <= newest - PROVEN]
    return min(now, max(behind) + PROVEN) if behind else None


def compact_samples(path, samples, now):
    """Drop samples older than 120 days, at most about once a day. By the
    oldest line's own time, wherever it stands (M228): a first line that a
    clock running ahead dated next year kept every older one for good. No
    line is dropped for being dated ahead: under a clock that is wrong now,
    every line is. And none for being old by one reading of the clock
    (M292): one tick under a clock 130 days ahead dropped every line. A
    line is old by the time the lines vouch for (proven_time)."""
    proven = proven_time(samples, now)
    if proven is None:
        return samples
    oldest = min(s["t"] for s in samples)
    if oldest >= proven - KEEP_SECONDS - COMPACT_SLACK:
        return samples
    kept = [s for s in samples if s["t"] >= proven - KEEP_SECONDS]
    atomic_write(
        path, "".join(json.dumps(s, separators=(",", ":")) + "\n" for s in kept)
    )
    return kept


def unsaved_tick():
    """(alerts document, sample) of the last tick, where the disk was too
    full to keep them (M193), each checked as the state's own files are.
    None once a tick saved again, or when it cannot be used. (A preview's
    state folder is its fixture, which no tick kept anything for.)"""
    kept = unsaved.held(os.path.realpath(state_dir()))
    if kept is None:
        return None
    doc, ok = alerts.checked(kept.get("alerts"))
    sample = kept.get("sample")
    if not ok or not valid_sample(sample) or not whole(doc["updated"]):
        return None
    # a tick that saved since is the newer word, though the copy it should
    # have ended is still there (the runtime folder refused that write)
    disk, disk_ok = alerts.load(state_file("alerts.json"))
    if disk_ok and whole(disk["updated"]) and disk["updated"] > doc["updated"]:
        return None
    return doc, sample


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def last_alerts():
    """(doc, ok) as the last tick left the levels: alerts.json, or what a
    tick the disk was too full for kept instead."""
    kept = unsaved_tick()
    return (kept[0], True) if kept else alerts.load(state_file("alerts.json"))


def samples_now():
    """The stored samples, and after them the one sample the last tick
    could not keep: a card must show what that tick saw (M193)."""
    samples = load_samples(state_file("samples.jsonl"))
    kept = unsaved_tick()
    if kept and (not samples or kept[1]["t"] > samples[-1]["t"]):
        samples.append(kept[1])
    return samples


def full_where(table):
    """Which disk a failed write found full (M193): "here", the one whose
    free space the card shows, or "elsewhere", when the state folder is on
    another. By the mount's source device: a btrfs subvolume has a device
    number of its own."""
    root = mounts.root_mount(table)
    mine = mounts.mount_of(os.path.realpath(state_dir()), table)
    if root is None or mine is None or mine["source"] == root["source"]:
        return "here"
    return "elsewhere"


def newest(samples, now, real_only=False):
    """The newest usable sample: not from the future (a wrong clock)."""
    for s in reversed(samples):
        if s["t"] > now + units.FUTURE_SLACK:
            continue
        if real_only and s.get("fake"):
            continue
        return s
    return None


def read_cleanups():
    """(valid entries in file order, skipped lines). Every skipped line is a
    warning on stderr, never a failure (D36)."""
    try:
        with open(
            state_file("cleanups.jsonl"), encoding="utf-8", errors="replace"
        ) as f:
            entries, skipped = cleanups.parse(f.read())
    except OSError:
        return [], []
    for s in skipped:
        print(
            f"worldpoint: warning: cleanups.jsonl line {s['line']} skipped: "
            f"{s['reason']}",
            file=sys.stderr,
        )
    return entries, skipped


def read_last_cleanup():
    entries, _ = read_cleanups()
    return entries[-1] if entries else None


def disktree_installed():
    """Whether Omarchy's disk explorer is there to open (M54). Under the test
    suite only WORLDPOINT_TEST_DISKTREE stands in for it, so no test depends
    on what the machine has installed: with no stand-in named there is none
    (M123)."""
    if os.environ.get("WORLDPOINT_TESTING") == "1":
        hook = os.environ.get("WORLDPOINT_TEST_DISKTREE")
        return bool(hook) and os.access(hook, os.X_OK)
    return shutil.which("disktree") is not None


def protect_path():
    return os.path.join(config_dir(), "protect.json")


# what a test's scan walks when it names no tree: a folder that is not there
NO_ROOT = "/nonexistent/worldpoint-root"


def walk_root():
    """WORLDPOINT_TEST_ROOT: tests walk a made-up tree instead of /. Under
    the test suite no verb reads the real disk (M123): a test that names no
    tree gets one that is not there, never the machine's own."""
    hook = standins.named("WORLDPOINT_TEST_ROOT")
    if hook:
        return hook
    return NO_ROOT if os.environ.get("WORLDPOINT_TESTING") == "1" else "/"


def plugin_bin():
    return os.path.join(os.path.dirname(HERE), "bin", "worldpoint-space")


def settings_from(args, stored):
    """(settings, notice): each flag Service passes, else the value the
    last tick stored, else the default. The right-click menu and a
    notification click pass none, and must still use the user's lines (D29).
    notice is "" or, for lines that do not fall, the lines as given."""
    stored = stored if isinstance(stored, dict) else {}
    s = {}
    for key in levels.DEFAULTS:
        given = getattr(args, key)
        default = levels.DEFAULTS[key]
        if given is not None:
            s[key] = bool(given) if isinstance(default, bool) else given
        elif type(stored.get(key)) is type(default):
            s[key] = stored[key]
        else:
            s[key] = default
    if levels.settings_valid(s):
        return s, ""
    # the lines as given, for the level settings' What now (D131)
    notice = {k: s[k] for k in ("watch", "low", "critical")}
    # invalid lines never widen the report: totals only stays as set (D127)
    return {**levels.DEFAULTS, "totals_only": s["totals_only"]}, notice


def stored_settings():
    """The settings a verb given no flag runs with (D29): what the last tick
    stored, else the defaults. For a reader outside this engine that must
    print as the report would (the apps join, M199)."""
    stored = last_alerts()[0].get("settings")
    return settings_from(parser().parse_args(["card"]), stored)[0]


def totals_only_of(stored):
    """A stored settings' totals-only, as settings_from reads it."""
    return isinstance(stored, dict) and stored.get("totals_only") is True


def base_card(now, state, message):
    return {
        "schema": SCHEMA,
        "state": state,
        "message": message,
        "as_of": now,
        "notify": [],
        "level": {"id": "fine", "word": "", "colour": "muted"},
        "bar": {
            "glyph": alerts.GLYPH,
            "text": "",
            # the level in a word, before the number (M146): "" until Low
            "word": "",
            # no sample yet or an engine error: dim, Omarchy's "inactive"
            "colour": "muted",
            # once the Service has stalled the glyph dims, Omarchy's "inactive" (D67)
            "stale_colour": "muted",
            # the full view's page a click opens (D117)
            "click_page": "used",
            # the What now panel a click opens instead, or "" (D131)
            "click_panel": "",
        },
        "glance": {
            "hero_text": "",
            "hero_unit": "GiB",
            "hero_caption": "",
            "stale_after": 0,
            "stale_steps": [],
            # what changed since the user last looked (D115), or ""
            "change_text": "",
            "disk": {
                "used": 0.0,
                "colour": "accent",
                "used_text": "",
                "free_text": "free",
            },
            "scanned": False,
            "running_text": views.RUNNING_TEXT,
            "where_rows": [],
            "footer_text": "",
            "footer_colour": "muted",
        },
        "exactness": {
            "full": False,
            "trend_only": False,
            "line": "",
            # before the first scan (scan_at 0) a scan is due, and at once
            "scan_due": True,
            "scan_may_wait": False,
            "panel": None,
        },
        "trend": {
            "line": {"text": "", "style": "dim"},
            "rows": [],
            "sub_text": chart.SUB_TEXT,
            "growing": False,
        },
        "chart": {
            "points": [],
            "lines": [],
            "ticks": [],
            "band": {"y": 0.0, "text": ""},
            "forecast": None,
            "jumps": [],
            "months": [],
            "note_text": "",
        },
        "reclaim": views.reclaim_view(None, now),
        "used": views.used_view(None, now, "muted", False),
        "scanning": views.scanning(None),
        "palette": {"yellow": ""},
        "scan_at": 0,
        # whether Disktree is installed: the card's folder links (24C)
        "disktree": False,
        # every warning, gravest first, and the What now panels (D119, D120)
        "warnings": [],
        "panels": {},
        "strings": notices.strings(),
    }


# The Glance's whole-disk bar (D49): the used part in the level's colour,
# except Fine, whose level colour is muted: there it is accent.
BAR_COLOURS = {**levels.COLOURS, "fine": "accent"}


# The levels whose bar click opens Cleanup (D117)
CLICK_TO_CLEANUP = ("low", "critical", "blocked")
# The levels the bar names in a word (M146): the ones it shows the drive
# for. Yellow and red are two greys on a theme without colour, and
# Critical and Blocked are one red on every theme: the word tells them
# apart. It does not go with the number's setting: it is the sign.
WORD_ON_BAR = ("low", "critical", "blocked")


# The bar glyph (D59): Omarchy's bar draws status icons in foreground and
# keeps dim for inactive or empty, so Fine and Watch are foreground like
# every other icon; colour is for problems. The card keeps levels.COLOURS.
GLYPH_COLOURS = {**levels.COLOURS, "fine": "foreground"}


def stale_steps(t):
    """The Glance's urgent line once the Service has stalled (D67), as steps
    the QML picks by the clock (the last whose `after` has passed): "not
    updated since 14:54", from midnight "…since yesterday 14:54", from the
    next "…since Oct 22 14:54"."""
    clock = units.clock(t)
    day = units.local(t).date()
    return [
        {"after": t + STALE_AFTER, "text": f"not updated since {clock}"},
        {
            "after": units.midnight(day + datetime.timedelta(days=1)),
            "text": f"not updated since yesterday {clock}",
        },
        {
            "after": units.midnight(day + datetime.timedelta(days=2)),
            "text": f"not updated since {units.date_text(t)} {clock}",
        },
    ]


def disk_bar(avail, size, level_id):
    """{used (0..1 of the disk), colour, used_text, free_text} for the Glance."""
    used = max(size - avail, 0)
    return {
        "used": round(used / size, 4) if size else 0.0,
        "colour": BAR_COLOURS[level_id],
        "used_text": f"{units.gib(used)} used",
        "free_text": "free",
    }


def card_level(doc, alerts_ok, avail, settings):
    """(level, effective) as the last tick left them and as they are said
    (M262); without alerts.json, the raw level of the newest sample."""
    if not alerts_ok:
        level = levels.raw_level(avail, levels.lines(settings))
        return level, level
    return levels.said(doc["level"], avail), levels.said(doc["effective"], avail)


def metadata_percent(doc):
    """How much of btrfs's metadata is used, in whole percent rounded down,
    from the last tick's check; None without one."""
    meta = (doc or {}).get("metadata") or {}
    if meta.get("state") != "ok" or not meta.get("total"):
        return None
    return meta["used"] * 100 // meta["total"]


def build_card(samples, doc, alerts_ok, settings, settings_notice, now, known=None):
    """The card. `known` holds what the verb already computed this run (the
    mount table and root mount, the helper's status, the ordered series, the
    slow lane and the fast rate), so nothing is worked out twice."""
    known = dict(known or {})
    known.setdefault("readonly", health.readonly())
    if "boot" not in known:
        known["boot"] = health.boot_percent(known.get("table") or mounts.read())
    if "full" not in known:
        # the last tick found no room to save (M193): every card says so
        table = known.get("table") or mounts.read()
        known["full"] = full_where(table) if unsaved_tick() else ""
    latest = newest(samples, now)
    if latest is None:
        return base_card(now, "no-samples", "No samples yet")
    card = base_card(now, "ok", "")
    avail, size = latest["avail"], latest["size"]
    level, eff = card_level(doc, alerts_ok, avail, settings)
    colour = levels.COLOURS[eff]
    card["level"] = {"id": eff, "word": levels.WORDS[eff], "colour": colour}
    # the free number beside the glyph from Watch on (D59)
    counted = levels.rank(eff) >= levels.rank("watch")
    card["bar"].update(
        text=units.bar_number(avail) if counted and settings["number_on_bar"] else "",
        word=levels.WORDS[eff] if eff in WORD_ON_BAR else "",
        colour=GLYPH_COLOURS[eff],
        # at Low and worse a click goes straight to what can be freed (D117)
        click_page="reclaim" if eff in CLICK_TO_CLEANUP else "used",
    )
    card["glance"].update(
        hero_text=units.gib_number(avail, floor=True),
        hero_caption=f"free of {units.gib_number(size)} GiB",
        stale_after=latest["t"] + STALE_AFTER,
        stale_steps=stale_steps(latest["t"]),
        disk=disk_bar(avail, size, eff),
    )
    # metadata, not free space, lifts the level when eff differs (D47)
    known.update(level=eff, metadata=eff != level, totals_only=settings["totals_only"],
                 facts={"free": avail, "low": settings["low"],
                        "metadata": metadata_percent(doc if alerts_ok else None)})  # fmt: skip
    known.setdefault("ledgers", [])
    known["samples"] = samples
    scan_fields(card, colour, size, settings_notice, now, known)
    series = known.get("series")
    if series is None:
        series = forecast.ordered(samples, now)
    lane = known.get("lane") or forecast.slow_lane(
        samples, now, settings["critical"] * GIB, series
    )
    rate = known.get("rate") or forecast.fast_rate(samples, now, series)
    card["trend"] = {
        "line": trend.glance_line(lane),
        # each big change's rows from the daily ledgers (D115)
        "rows": trend.rows(lane, rate, now, known.get("ledgers", [])),
        "sub_text": chart.SUB_TEXT,
        "growing": trend.growing(lane),
    }
    card["chart"] = chart.build(samples, lane, now, settings, series)
    card["palette"] = theme.level_palette()
    return card


def load_state(path):
    """A state document the engine wrote, or None if missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("schema") == 1 else None


# What reading a stored document raises when it is not as the engine wrote
# it (M226): a field or a row that is not there, a value of another kind.
NOT_AS_WRITTEN = (KeyError, TypeError, AttributeError, IndexError, ValueError,
                  StopIteration)  # fmt: skip


def readable(build, scan, ledger_doc):
    """build(scan, ledger) from as much of the stored scan and ledger as can
    be read (M226). One that is not as the engine wrote it (edited by hand,
    cut by a disk fault) is left out, as before the first scan, and the next
    scan writes it again: both, then without the ledger, then without the
    scan, then neither. Never a guess at which field is wrong: what `build`
    cannot read is what is left out. `build` changes nothing it is handed."""
    for held in ((scan, ledger_doc), (scan, None), (None, ledger_doc)):
        try:
            return build(*held)
        except NOT_AS_WRITTEN:
            continue
    return build(None, None)


def expected_figures():
    """expected.json's figures by cleanup time (D111): only what the engine
    writes there, a whole number or none, and nothing from a file that is
    not as written (M226)."""
    by_t = (load_state(state_file("expected.json")) or {}).get("by_t")
    if not isinstance(by_t, dict):
        return {}
    # (None is kept: a cleanup the scan before it had no exact figure for)
    return {t: v for t, v in by_t.items() if v is None or units.whole(v, 0)}


def last_measure():
    """measure.json, how the helper's last run ended, or None: one whose
    time is no whole number is not as written (M226)."""
    doc = load_state(state_file("measure.json"))
    if doc is None or not units.whole(doc.get("measured_at"), 0):
        return None
    return doc


def run_now(last_run, now, known=None):
    """The helper's run going on (exactness.run_state, D149) from
    measure-run.json; a preview gives it in preview.json."""
    known = known or {}
    if "run" in known:
        return known["run"]
    marker = measure.valid_run(load_state(state_file(measure.RUN_NAME)))
    alive = bool(marker) and measure.alive(marker)
    return exactness.run_state(marker, last_run, now, alive, measure.run_limit())


def exactness_now(scan, last_run, known=None, now=None):
    """exactness.block for this machine now: the root filesystem, the
    helper's state, its last run, measure.json (D76, D77, D79), and the run
    going on (D149)."""
    known = known or {}
    if "root" in known:
        root = known["root"]
    else:
        root = mounts.root_mount(known.get("table") or mounts.read())
    fstype = root["fstype"] if root else ""
    if "status" in known:
        status = known["status"]
    else:
        status = measure.status() if fstype == "btrfs" else "absent"
    measured_at = scan["measured_at"] if scan and scan.get("measured") else 0
    run = run_now(last_run, int(time.time()) if now is None else now, known)
    return exactness.block(fstype, status, last_run, measured_at, run)


def scan_due(scan_at, last_run, ex, cleanup, now, started=0, freed=0):
    """Service scans when this is true (§5, D94): more than a day after the
    last run (before the first, scan_at is 0), at once for a current helper
    that has not measured (D77; also when the last scan ran before setup or
    the Update, D149), at once after one timeout, for the essentials-only
    retry (D121), and after a cleanup newer than the last run (D95); never
    while a run is going on (D149). A run is the last scan, or the helper's
    last run, which a failed one does not replace (D79), or the start of one
    that never finished (`started`): a run that did not finish is not due
    again for a day (D101), and a cleanup is never due twice. One dated over
    an hour ahead of the clock waits (a wrong clock must not rescan every
    tick)."""
    return scan_reason(scan_at, last_run, ex, cleanup, now, started, freed) != ""


def last_ran(scan_at, last_run, started=0):
    """When the last run was: the last scan, the helper's last run, or the
    start of one that never finished (D79, D149)."""
    return max(scan_at, (last_run or {}).get("measured_at") or 0, started)


def freed_since(samples, ledger_doc, ran, now):
    """How much more space is free now than at the last run (M125), by the
    newest real sample after it: against the ledger's own Free where the
    ledger is that run's, else against the newest real sample up to it. 0
    where either side is missing: no base, no rise. Fake samples (a level
    test) never count."""
    real = [
        s for s in samples if not s.get("fake") and s["t"] <= now + units.FUTURE_SLACK
    ]
    after = [s for s in real if s["t"] > ran]
    if not after or ran <= 0:
        return 0
    base = None
    if ledger_doc and ledger_doc.get("measured_at") == ran:
        base = next((r.get("bytes") for r in ledger_doc.get("rows") or []
                     if isinstance(r, dict) and r.get("id") == "free"), None)  # fmt: skip
    if not units.whole(base, 0):
        before = [s for s in real if s["t"] <= ran]
        if not before:
            return 0
        base = before[-1]["avail"]
    return max(after[-1]["avail"] - base, 0)


def scan_reason(scan_at, last_run, ex, cleanup, now, started=0, freed=0):
    """Why Service should scan, as scan_due says it should: "" (it should not);
    "now" for every reason that cannot wait (no run yet, a helper that has not
    measured, the retry after a timeout, a cleanup newer than the last run,
    and `freed`: a gigabyte or more freed since the last run, an hour or more
    ago, M125); "daily" when the one reason is that a day has passed since
    the last run. Only the daily scan may wait for a good moment (M62)."""
    if ex["issue"] == "measuring":
        return ""
    ran = last_ran(scan_at, last_run, started)
    unrun = ex["mode"] == "exact" and exactness.unrun(last_run)
    if ex["mode"] == "pending" or unrun or exactness.retrying(last_run):
        return "now"
    cleaned = cleanup is not None and cleanup["t"] <= now + units.FUTURE_SLACK
    if cleaned and cleanup["t"] > ran:
        return "now"
    if now - ran > SCAN_EVERY:
        # before the first run there is nothing to show meanwhile
        return "daily" if ran > 0 else "now"
    if freed >= FREED_SCAN and now - ran >= FREED_GAP:
        return "now"
    return ""


# The levels at which fresh figures matter most: a due scan never waits there.
URGENT_LEVELS = ("low", "critical", "blocked")


def scan_may_wait(reason, level):
    """Whether Service may hold a due scan for a good moment (M62): only the
    daily one, and never at Low or worse."""
    return reason == "daily" and level not in URGENT_LEVELS


def scan_fields(card, colour, size, settings_notice, now, known=None):
    """Everything that comes from the last scan and ledger, from as much of
    the two as can be read (M226): on a copy, so a card half filled from a
    document that then could not be read is never the one painted."""

    def build(scan, doc):
        trial, seen = copy.deepcopy(card), dict(known)
        fill_scan_fields(trial, scan, doc, colour, size, settings_notice, now, seen)
        return trial, seen

    scan = load_state(state_file("scan.json"))
    trial, seen = readable(build, scan, load_state(state_file("ledger.json")))
    card.clear()
    card.update(trial)
    known.update(seen)


def fill_scan_fields(card, scan, doc, colour, size, settings_notice, now, known):
    """The Glance's footer and "where the space is" rows, the review
    condition (D58), and the Reclaim and Used views."""
    scan = guarded(scan)
    last_run = last_measure()
    cleanup = read_last_cleanup()
    ex = exactness_now(scan, last_run, known, now)
    stored_ledger = doc
    # when it last scanned, shown or not: Service's daily cadence (§5)
    card["scan_at"] = scan["measured_at"] if scan else 0
    # the count runs from the helper's run going on, never from a run gone (M107)
    marker = measure.valid_run(load_state(state_file(measure.RUN_NAME)))
    running = marker and run_now(last_run, now, known) == "running"
    card["scanning"] = views.scanning(
        (scan or {}).get("took_seconds"), marker["started_at"] if running else 0
    )
    card["exactness"] = {
        k: ex[k] for k in ("full", "trend_only", "line", "panel", "ask_row")
    }
    measured_at = scan["measured_at"] if scan and scan.get("measured") else 0
    card["warnings"] = notices.build(
        known.get("level"), known.get("metadata"), known.get("readonly"),
        known.get("boot"), health.BOOT_LIMIT, ex, measured_at, settings_notice,
        plugin_bin(), protect_invalid=protect_list()[1], full=known.get("full") or "",
    )  # fmt: skip
    facts = {**known.get("facts", {}), "boot": known.get("boot"),
             "readonly": known.get("readonly"), "lines": settings_notice or {}}  # fmt: skip
    card["panels"] = notices.panels(facts, plugin_bin(), card["warnings"])
    card["bar"]["click_panel"] = notices.click_panel(card["warnings"])
    # a read-only disk could not keep a scan (D102), nor could a full one
    # (M193); a run that never finished counts from its start (D149)
    started = marker["started_at"] if marker else 0
    ran = last_ran(card["scan_at"], last_run, started)
    freed = freed_since(known.get("samples") or [], stored_ledger, ran, now)
    kept = not (known or {}).get("readonly") and not (known or {}).get("full")
    card["exactness"]["scan_due"] = kept and scan_due(
        card["scan_at"], last_run, ex, cleanup, now, started, freed
    )
    reason = scan_reason(card["scan_at"], last_run, ex, cleanup, now, started, freed)
    level = (known or {}).get("level")
    card["exactness"]["scan_may_wait"] = card["exactness"]["scan_due"] and scan_may_wait(reason, level)  # fmt: skip
    if ex["issue"] == "measuring":
        # the block says it; never "Scanning…" under it as well (D149)
        card["glance"]["running_text"] = ""
    grown = None
    if not ex["full"]:
        # only what is exact: free, the bar, the levels and the trend (D76)
        scan = doc = None
    else:
        known["ledgers"] = changes.load_all(state_file(changes.FOLDER))
        looked = (
            known["ledgers"], changes.snapshot(doc) if doc else None,
            load_state(state_file("views.json")), now,
        )  # fmt: skip
        card["glance"]["change_text"] = changes.line(*looked)
        paths = {r["id"]: r.get("path") for r in doc["rows"]} if doc else {}
        grown = changes.grown_folder(*looked, paths)
    have = review.reclaimable(scan)  # the hero's bytes, worked out once
    card["glance"]["footer_text"] = views.reclaim_footer(scan, have)
    card["glance"]["where_rows"] = views.where_rows(doc)
    # before the first scan the Glance shows no rows and no footer (D67)
    card["glance"]["scanned"] = scan is not None
    # the review condition shows in the Glance only, never on the bar (D59)
    if review.holds(scan, size, load_state(state_file("review.json")), have):
        card["glance"]["footer_colour"] = "accent"
    expected = expected_figures().get(str(cleanup["t"])) if cleanup else None
    card["reclaim"] = views.reclaim_view(
        scan, now, cleanup, views.shared_readings(doc), have, expected,
        known.get("totals_only", False),
    )  # fmt: skip
    # whether Disktree is there to open: the card's folder links show only
    # then (Usage's are the engine's own; Caches by app and an app page
    # carry each folder's command in the stored join, run 7f, 24C)
    card["disktree"] = bool(known.get("disktree", disktree_installed()))
    card["used"] = views.used_view(
        doc, now, colour, card["disktree"],
        card["glance"].get("change_text", "") if doc else "", grown if doc else None,
    )  # fmt: skip


def evaluate(doc, samples, sample, meta, settings, now, lane, rate):
    """Advance alerts.json by one sample; the notes to send, in order."""
    level = levels.next_level(doc["level"], sample["avail"], levels.lines(settings))
    eff = levels.effective(level, meta["pressure"])
    notes = []
    said = levels.said(eff, sample["avail"]) == eff
    kind, held = alerts.level_decision(
        doc["effective"], eff, doc["sent"], doc["held"], now, said
    )
    if not settings["notifications"]:
        # nothing is sent, and nothing waits to be
        kind = held = None
    if kind:
        cause = "metadata" if eff != level else "space"
        lead = trend.low_lead(lane) if kind == "low" else ""
        notes.append(alerts.level_note(kind, sample["avail"], cause, lead))
    if not sample.get("fake"):
        # M278: a level test (WORLDPOINT_FAKE_AVAIL) says its level and
        # leaves no word of it: what was sent and what waits are the disk's
        if kind:
            doc["sent"][kind] = now
        doc["held"] = held
        notes += lane_notes(doc, lane, rate, settings, now, bool(notes))
    doc.update(
        level=level, effective=eff, metadata=meta, updated=now, settings=settings
    )
    return notes


def lane_notes(doc, lane, rate, settings, now, level_sent):
    """The fast and slow lanes advance on real samples only. A level
    notification already sent this tick carries the forecast, so the slow
    lane's would say the same thing twice (D17)."""
    out = []
    fire_fast, doc["fast"] = forecast.fast_decision(rate, doc["fast"], now)
    if fire_fast and settings["notifications"]:
        out.append(trend.fast_note(rate))
        doc["sent"]["fast"] = now
    fire_slow, armed = forecast.slow_decision(lane, doc["slow"], settings["horizon"])
    doc["slow"] = {"armed": armed}
    if fire_slow and settings["notifications"] and not level_sent:
        out.append(trend.slow_note(lane))
        doc["sent"]["slow"] = now
    return out


def cmd_tick(now, settings, settings_notice, loaded=None):
    # alerts.json is read again under the lock: another writer may have run
    # since main() read it
    path = state_file("samples.jsonl")
    table = mounts.read()
    root = mounts.root_mount(table)
    readonly = health.readonly()
    if readonly:
        return readonly_tick(now, settings, settings_notice, table, readonly)
    private_state()
    # the state files a full disk refused (M193): the tick goes on without
    # them, and the level and the notes come from what it holds in memory
    missed = []
    with contextlib.ExitStack() as held:
        lock_or_miss(held, missed)
        sample = take_sample(now)
        samples = keep_sample(path, sample, now, missed)
        meta = levels.metadata(table, root)
        doc, _ = last_alerts()
        series = forecast.ordered(samples, now)
        lane = forecast.slow_lane(samples, now, settings["critical"] * GIB, series)
        rate = forecast.fast_rate(samples, now, series)
        was_totals = totals_only_of(doc.get("settings"))
        notes = evaluate(doc, samples, sample, meta, settings, now, lane, rate)
        save_alerts(doc, sample, missed)
    if was_totals != settings["totals_only"]:
        # the stored apps were joined under the other setting: they follow
        # this tick, not the Service's next 6-hour run (M199)
        FOLLOW.append("setting")
    known = {"table": table, "root": root, "series": series, "lane": lane, "rate": rate,
             "readonly": [], "full": full_where(table) if missed else ""}  # fmt: skip
    card = build_card(samples, doc, True, settings, settings_notice, now, known)
    card["notify"] = [{"argv": alerts.argv(n, plugin_bin())} for n in notes]
    # a read-only state that cleared is ready to notify again (D102)
    health.first_notice([])
    return card


def lock_or_miss(held, missed):
    """The state lock; none on a disk too full to make its file. A tick
    without the lock writes no state file at all: no lock, no write."""
    try:
        held.enter_context(state_lock())
    except OSError as e:
        if not unsaved.full(e):
            raise
        missed.append(".lock")


def keep_sample(path, sample, now, missed):
    """Every sample, this one last. A disk too full to take it leaves it in
    memory, after the one the last tick could not keep either."""
    if not missed:
        try:
            append_sample(path, sample)
        except OSError as e:
            if not unsaved.full(e):
                raise
            missed.append("samples.jsonl")
    if missed:
        return [*samples_now(), sample]
    samples = load_samples(path)
    try:
        return compact_samples(path, samples, now)
    except OSError as e:
        if not unsaved.full(e):
            raise
        missed.append("samples.jsonl")
        return samples


def save_alerts(doc, sample, missed):
    """alerts.json. Where the disk was too full for it or for the sample,
    both go to the runtime folder instead, for the next tick and for every
    card until then; a tick that saved everything ends that."""
    if ".lock" not in missed:
        try:
            write_json(state_file("alerts.json"), doc)
        except OSError as e:
            if not unsaved.full(e):
                raise
            missed.append("alerts.json")
    folder = os.path.realpath(state_dir())
    if missed:
        unsaved.keep(folder, doc, sample)
    else:
        unsaved.clear(folder)


def readonly_tick(now, settings, settings_notice, table, readonly):
    """A tick on a read-only disk (D102): nothing can be written, so the
    sample is shown but not kept, the levels stay as the last tick left them,
    and the one urgent notification goes out once per episode."""
    samples = [*samples_now(), take_sample(now)]
    doc, ok = last_alerts()
    known = {"table": table, "readonly": readonly}
    card = build_card(samples, doc, ok, settings, settings_notice, now, known)
    if health.first_notice(readonly):
        # through Do Not Disturb as fast-fill (D148); the panel, never the
        # agent, which could not write its report
        note = {**health.note(readonly), "app": alerts.BREAKS_QUIET,
                "click": alerts.click_panel("readonly")}  # fmt: skip
        card["notify"] = [{"argv": alerts.argv(note, plugin_bin())}]
    return card


# What an unreadable protect.json protects: everything. A list that guards
# the user's files must fail closed, never open (M51).
EVERYTHING = ["/"]


def no_key_twice(pairs):
    """json's hook for an object: a key written twice is refused. json keeps
    the last one, so `"paths"` twice would protect only the second list and
    say nothing (M185)."""
    doc = dict(pairs)
    if len(doc) != len(pairs):
        raise ValueError("a key is written twice")
    return doc


def protect_list():
    """(the paths protect.json protects, whether the file is there but cannot
    be used). No file: nothing protected. A file that cannot be read, is not
    {"paths": [...]}, writes a key twice, or holds anything but absolute
    paths is invalid: the user meant to protect something this cannot name,
    so everything is. Each entry is protected under every spelling of it and
    where it really leads, every link followed (M185): a text compare
    protects nothing behind `//`, `..` or a link."""
    try:
        with open(protect_path(), encoding="utf-8") as f:
            doc = json.load(f, object_pairs_hook=no_key_twice)
    except FileNotFoundError:
        return [], False
    except (OSError, ValueError):
        return EVERYTHING, True
    paths = doc.get("paths") if isinstance(doc, dict) else None
    if not isinstance(paths, list) or not all(
        isinstance(p, str) and p.startswith("/") for p in paths
    ):
        return EVERYTHING, True
    try:
        return categories.every_spelling(paths), False
    except ValueError:
        # a character no file name can hold (a NUL): no path this can name
        return EVERYTHING, True


def protected_paths():
    return protect_list()[0]


def guarded(scan):
    """The stored scan as it may be offered NOW. protect.json as it is now
    is kept out of it: a path protected since the scan, or a list that went
    bad, is never offered from an older scan's rows. The scan itself leaves
    protected folders out of App caches and Downloads one by one; here a row
    that touches one goes whole. And what a cleanup changed since a row was
    measured is taken out of that row (changed.json, M124): nothing is
    offered again at the size it had before the cleanup."""
    if not scan or not isinstance(scan.get("categories"), list):
        return scan
    at = scan.get("measured_at", 0)
    ctx = categories.Context(os.path.expanduser("~"), [], at)
    cats = changed.apply(scan["categories"], changed_marks(), at, ctx)
    paths = protected_paths()
    if paths:
        cats = categories.protect(cats, ctx, paths)
    return scan if cats is scan["categories"] else {**scan, "categories": cats}


def changed_marks():
    """changed.json: what cleanups changed since the rows were measured."""
    return changed.valid(load_state(state_file(changed.NAME)))


def settle_changed(now, ended):
    """A full scan that ran from `now` to `ended` settles every mark but
    the ones made while it ran (M124): the older ones, and one dated past
    its end by more than a clock may be out by, which a clock that ran
    ahead wrote (M260). Called under the state lock; written only when a
    mark goes."""
    doc = changed_marks()
    left = changed.pruned(doc, now, ended + units.FUTURE_SLACK)
    if left != doc:
        write_json(state_file(changed.NAME), left)


def lower_priority():
    """nice 19 and the idle I/O class (§5): the scan never competes with
    the user. Failing to lower it is not worth failing the scan; the ledger
    records what it got: {nice, io "idle" · "unchanged"}."""
    with contextlib.suppress(OSError):
        os.nice(19 - os.nice(0))
    io = "unchanged"
    # (under the test suite only a stand-in answers, M123)
    ionice = categories.tool_path("ionice")
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        if ionice:
            p = subprocess.run(
                ["ionice", "-c3", "-p", str(os.getpid())],
                executable=ionice,
                capture_output=True,
                timeout=5,
                check=False,
            )
            io = "idle" if p.returncode == 0 else io
    return {"nice": os.nice(0), "io": io}


# the runs of this process that wrote the scan's figures, or stored a changed
# totals-only setting (M199): main() starts the apps join once after any (M135)
FOLLOW = []
JOIN_NICE = 10


def join_command():
    """The apps join's own compute (python/apps_store.py). Under the test
    suite only the stand-in a test names runs (WORLDPOINT_TEST_JOIN, a JSON
    argv), never the real one: it would read the machine's apps (M123)."""
    if os.environ.get("WORLDPOINT_TESTING") == "1":
        hook = os.environ.get("WORLDPOINT_TEST_JOIN")
        return json.loads(hook) if hook else None
    return [sys.executable, "-I", os.path.join(HERE, "apps_store.py"), "compute"]


def follow_with_join():
    """The scan's new sizes reach the stored apps now, not at the Service's
    next 6-hour run (M135): the picker, Caches by app and the app pages read
    apps.json. Started once the card is printed, as this process's last
    act, and left to run on its own: the Service that waits for this
    process never waits for the join, so it holds none of this process's
    pipes and is in a session of its own. It starts no higher than
    JOIN_NICE, as the Service runs it: this process lowers itself first
    (a scan is at 19 already and stays there) and the join inherits it. A
    join that cannot start changes nothing: the Service's timer still runs."""
    argv = join_command()
    if not argv:
        return
    with contextlib.suppress(OSError):
        os.nice(max(0, JOIN_NICE - os.nice(0)))
    with contextlib.suppress(OSError, ValueError):
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def cmd_scan(now, settings, settings_notice, loaded=None):
    began = time.monotonic()
    priority = lower_priority()
    table = mounts.read()
    ctx = categories.Context(os.path.expanduser("~"), table, now, root=walk_root())
    cats = categories.scan_all(ctx, protected_paths())
    doc = ledger.measure(walk_root(), table, read_statvfs, now, foreign=ctx.foreign)
    doc["priority"] = priority
    doc["fstype"] = ctx.fstype
    categories.settle(cats, ctx)
    btrfs = ctx.fstype == "btrfs"
    status = measure.status() if btrfs else "absent"
    # after one timeout, the essentials only: no folder figures (D121)
    essentials = exactness.retrying(last_measure())

    def started():
        # the card as the helper starts: measuring, at once (D149)
        print(json.dumps(cmd_card(now, settings, settings_notice, loaded,
                                  {"table": table, "root": ctx.root_mount, "status": status}),
                         ensure_ascii=False), flush=True)  # fmt: skip

    measured = (run_helper(cats, doc, now, status, essentials, started) if btrfs
                else {"state": "absent"})  # fmt: skip
    if measured.get("state") == "ok":
        # D54: the snapshots row from the helper's figure
        cats = [categories.snapshots(ctx, measured) if c["id"] == "snapshots" else c
                for c in cats]  # fmt: skip
    exact = measured.get("exact") or {}
    categories.apply_exact(cats, exact)
    meta, data_used = levels.on_disk(table, ctx.root_mount)
    exact_ok = exact.get("state") == "ok" and meta is not None and data_used is not None
    if exact_ok:
        # D71: every row on disk, adding up to Data used and the disk
        ledger.on_disk(doc, exact, data_used, meta)
    measured_scan = ctx.fstype == "ext4" or exact_ok
    with state_lock():
        if btrfs:
            last = last_run(measured, now, last_measure())
            if last["exact_state"] == "ok" and not exact_ok:
                # measured, but Usage could not go on disk (no sysfs): not a
                # measured scan, so never shown as one (D78)
                last["exact_state"] = "no-metadata"
            write_json(state_file("measure.json"), last)
        old = load_state(state_file("scan.json"))
        record_expected(old)
        # D79: a run that did not measure never replaces a measured scan
        if measured_scan or not (old and old.get("measured")):
            atomic_write(
                state_file("scan.json"),
                json.dumps(
                    {
                        "schema": 1,
                        "measured_at": now,
                        "measured": measured_scan,
                        # how long it took, for the card to say while the
                        # next one runs (M91): never less than a second
                        "took_seconds": max(1, round(time.monotonic() - began)),
                        "categories": cats,
                        "measure": measured,
                    },
                    indent=1,
                )
                + "\n",
            )
            write_json(state_file("ledger.json"), doc)
            FOLLOW.append("scan")
            # by the seconds it ran, not the clock read again: a clock set
            # right while it ran would date its end before its beginning
            settle_changed(now, now + round(time.monotonic() - began))
            if measured_scan:
                keep_ledger(doc, now)
            # a cleanup lowers the review baseline to the new reclaimable (D58)
            rebased = review.rebase(
                load_state(state_file("review.json")), {"categories": cats}, now
            )
            if rebased is not None:
                write_json(state_file("review.json"), rebased)
    known = {"table": table, "root": ctx.root_mount, "status": status}
    return cmd_card(now, settings, settings_notice, loaded, known)


def cmd_rescan(now, settings, settings_notice, loaded=None, only=()):
    """Some rows of the last scan measured again, now (M90): before a task
    plans from them, and after a cleanup touched them. The rows' own scanners
    run, and where the last scan was measured by the helper, the helper
    measures these rows alone. Everything else in scan.json stays as the
    scan left it: its time, its other rows, the ledger. Before the first
    scan there is nothing to refresh, and while a scan's helper is running
    the rows are left to it."""
    table = mounts.read()
    ctx = categories.Context(os.path.expanduser("~"), table, now, root=walk_root())
    known = {"table": table, "root": ctx.root_mount}
    old = load_state(state_file("scan.json"))
    wanted = {cid for cid, _ in categories.LABELS} & set(only)
    if not old or not isinstance(old.get("categories"), list) or not wanted:
        return cmd_card(now, settings, settings_notice, loaded, known)
    cats = categories.scan_all(ctx, protected_paths(), only=wanted)
    categories.settle(cats, ctx)
    exact = {}
    if ctx.fstype == "btrfs" and old.get("measured"):
        known["status"] = status = measure.status()
        busy = run_now(last_measure(), now) == "running"
        if status == "current" and not busy:
            # the request alone, with no run marker: this is no scan, and a
            # marker with no measure.json after it would read as a run that
            # was abandoned (D149)
            data = measure.request_bytes(measure.request_doc(cats, None, now))
            with state_lock():
                atomic_write(state_file(measure.REQUEST_NAME), data.decode())
            answer = measure.run(hashlib.sha256(data).hexdigest(), known=status)
            exact = answer.get("exact") or {}
    categories.apply_exact(cats, exact)
    with state_lock():
        old = load_state(state_file("scan.json"))
        merged = refreshed(old, cats, exact)
        if merged is not None:
            # a cleanup logged since the scan takes its expected figure from
            # the rows as they were before it (D111)
            record_expected(old)
            atomic_write(state_file("scan.json"), json.dumps(merged, indent=1) + "\n")
            FOLLOW.append("rescan")
    return cmd_card(now, settings, settings_notice, loaded, known)


def refreshed(old, cats, exact):
    """The stored scan with these rows measured again and the rest as the
    scan left it; None before the first scan, and for a scan that is not as
    written (M226): that one is left for the next whole scan."""
    if not old or not isinstance(old.get("categories"), list):
        return None
    try:
        fresh = {c["id"]: c for c in cats}
        rows = [fresh.pop(c["id"], c) for c in old["categories"]]
        helper = old.get("measure")
        if exact.get("state") == "ok" and isinstance((helper or {}).get("exact"), dict):
            helper = {**helper, "exact": {**helper["exact"], "categories": {
                **(helper["exact"].get("categories") or {}), **exact["categories"]}}}  # fmt: skip
    except NOT_AS_WRITTEN:
        return None
    return {**old, "categories": [*rows, *fresh.values()], "measure": helper}


def keep_ledger(doc, now):
    """ledgers/<time>.json: every measured scan's ledger, for the change line
    and each big change's breakdown (D115, D126); files past
    changes.KEEP_DAYS are removed."""
    folder = state_file(changes.FOLDER)
    write_json(os.path.join(folder, changes.file_name(now)), changes.snapshot(doc))
    for name in changes.expired(os.listdir(folder), now):
        os.unlink(os.path.join(folder, name))  # own-file: the engine's own daily ledger


def record_expected(old):
    """expected.json: for each cleanup logged since the scan about to be
    replaced, the plugin's own figure from that scan (D111). Kept once
    written: a later scan no longer holds the figures from before it."""
    if not old:
        return
    by_t = expected_figures()
    entries, _ = read_cleanups()
    added = False
    try:
        for e in entries:
            key = str(e["t"])
            if e["t"] <= old["measured_at"] or key in by_t:
                continue
            by_t[key] = cleanups.expected(e, old["categories"])
            added = True
    except NOT_AS_WRITTEN:
        # a scan that is not as written holds no figure to keep (M226)
        return
    if added:
        write_json(state_file("expected.json"), {"schema": 1, "by_t": by_t})


def last_run(measured, now, before=None):
    """measure.json: how the helper's last run ended (exactness, D77, D79),
    and how many runs in a row have timed out (D101)."""
    exact = measured.get("exact") or {}
    timeouts, prev = 0, (before or {}).get("timeouts")
    if measured.get("state") == "timeout":
        timeouts = (prev if units.whole(prev, 0) else 0) + 1
    return {"schema": 1, "measured_at": now, "state": measured.get("state"),
            "exact_state": exact.get("state"),
            "reason": exact.get("reason") or measured.get("reason", ""),
            "timeouts": timeouts}  # fmt: skip


def run_helper(cats, doc, now, status, essentials=False, started=None):
    """The optional root helper (D53, D69–D73): only a current copy, only
    here, daily. Its request, the paths the scan found, is written first; an
    answer is applied only to that request (its sha256). `essentials` asks
    for no folder figures (D121). measure-run.json says a run is going on,
    and `started` is called once it is written (D149)."""
    if status != "current":
        return measure.run(known=status)
    data = measure.request_bytes(measure.request_doc(cats, doc, now, essentials))
    with state_lock():
        atomic_write(state_file(measure.REQUEST_NAME), data.decode())
        write_json(state_file(measure.RUN_NAME), measure.run_doc(now))
    if started:
        started()
    return measure.run(hashlib.sha256(data).hexdigest(), known=status)


def cmd_seen(now, settings, settings_notice, loaded=None):
    """Reclaim was opened in the full view, or Ask agent ran: record the
    reclaimable now as the review baseline (D58)."""
    with state_lock():
        doc = review.seen(load_state(state_file("scan.json")), now)
        if doc is not None:
            write_json(state_file("review.json"), doc)
    return cmd_card(now, settings, settings_notice, loaded)


def cmd_viewed(now, settings, settings_notice, loaded=None):
    """The full view opened: a visit, for "since you last looked" (D115)."""
    with state_lock():
        doc = changes.visit(load_state(state_file("views.json")), now)
        write_json(state_file("views.json"), doc)
    return cmd_card(now, settings, settings_notice, loaded)


def cmd_card(now, settings, settings_notice, loaded=None, known=None):
    """`loaded` is main()'s (doc, ok) of the levels as the last tick left
    them (last_alerts)."""
    doc, ok = loaded or last_alerts()
    return build_card(samples_now(), doc, ok, settings, settings_notice, now, known)


def parser():
    p = argparse.ArgumentParser(prog="disk_space.py")
    p.add_argument(
        "verb",
        choices=(
            "tick",
            "card",
            "scan",
            "rescan",
            "seen",
            "viewed",
            "report",
            "preview",
        ),
    )
    p.add_argument("dir", nargs="?", help="preview: the fixture state folder")
    p.add_argument("--now")
    p.add_argument("--only", default="", help="rescan: the rows, comma-separated")
    for name in ("watch", "low", "critical", "horizon"):
        p.add_argument(f"--{name}", type=int)
    p.add_argument("--notifications", type=int, choices=(0, 1))
    p.add_argument("--number-on-bar", type=int, choices=(0, 1))
    p.add_argument("--totals-only", type=int, choices=(0, 1))
    form = p.add_mutually_exclusive_group()
    form.add_argument("--md", action="store_const", const="md", dest="form")
    form.add_argument("--json", action="store_const", const="json", dest="form")
    # the Ask agent prompt's first sentence, by level (D89)
    form.add_argument("--goal", action="store_const", const="goal", dest="form")
    # a warning's Ask agent: boot · readonly (D123, D124)
    p.add_argument("--topic", choices=("boot", "readonly"), default="")
    p.add_argument("--out", help="report: write here atomically instead of stdout")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        now = parse_now(args.now)
    except ValueError:
        print(f"not a valid time: {args.now}", file=sys.stderr)
        return 2
    if args.verb == "preview":
        return cmd_preview(args)
    loaded = last_alerts()
    settings, settings_notice = settings_from(args, loaded[0].get("settings"))
    if args.verb == "report":
        return run_report(
            now, settings, args.form or "md", args.out, loaded, args.topic
        )
    if (
        args.verb in ("tick", "scan", "rescan", "seen", "viewed")
        and refuses_real_state()
    ):
        print(
            f"refusing to {args.verb}: {state_dir()} is the real state folder and "
            "WORLDPOINT_TESTING=1 (D38)",
            file=sys.stderr,
        )
        return 3
    verb = {"tick": cmd_tick, "card": cmd_card, "scan": cmd_scan, "seen": cmd_seen,
            "viewed": cmd_viewed}.get(args.verb)  # fmt: skip
    try:
        if verb is None:
            only = [w for w in args.only.split(",") if w]
            card = cmd_rescan(now, settings, settings_notice, loaded, only)
        else:
            card = verb(now, settings, settings_notice, loaded)
    except standins.Unnamed as e:
        # a test that named no disk: refused as the real state folder is
        # (D38), never painted as a disk that could not be read (M306)
        print(f"refusing to {args.verb}: {e}", file=sys.stderr)
        return 3
    except (OSError, ValueError) as e:
        text = str(e).splitlines()[0] if str(e) else type(e).__name__
        print(json.dumps(base_card(now, "error", text), ensure_ascii=False))
        return 1
    except Exception as e:  # noqa: BLE001 (whatever it is, a card says so)
        # nothing ends in a traceback (M226): the Service would have only
        # its last line, and no card at all
        text = f"{type(e).__name__}: {e}".splitlines()[0]
        print(json.dumps(base_card(now, "error", text), ensure_ascii=False))
        return 1
    print(json.dumps(card, ensure_ascii=False), flush=True)
    if FOLLOW:
        follow_with_join()
    return 0


def preview_known(spec):
    """`known` for a fixture: the root filesystem, the helper's status and
    its run going on, what statvfs says of / and /home and /boot, and
    whether Disktree is there."""
    fstype = spec.get("fstype", "btrfs")
    root = {
        "mount_point": "/",
        "fstype": fstype,
        "source": "/dev/preview",
        "subvol": "/@",
    }
    # a full disk as preview.json gives it, never from the runtime folder (M193)
    full = spec.get("full") if spec.get("full") in notices.FULL_FACTS else ""
    # the helper's run as preview.json gives it, never from a pid (D149)
    return {"table": [root], "root": root, "status": spec.get("status", "current"),
            "run": spec.get("run", ""),
            "full": full,
            "readonly": list(spec.get("readonly") or []), "boot": spec.get("boot"),
            "disktree": bool(spec.get("disktree", True))}  # fmt: skip


def cmd_preview(args):
    """The card of a saved fixture state (D130): the real card, painted from
    files, with nothing measured, run or written."""
    global PREVIEW_DIR
    if not args.dir or not os.path.isfile(os.path.join(args.dir, "preview.json")):
        print("preview needs a fixture folder with preview.json", file=sys.stderr)
        return 2
    PREVIEW_DIR = os.path.abspath(args.dir)
    with open(os.path.join(PREVIEW_DIR, "preview.json"), encoding="utf-8") as f:
        spec = json.load(f)
    if spec.get("tz"):
        os.environ["TZ"] = spec["tz"]
        time.tzset()
    settings, notice = settings_from(
        parser().parse_args(["card"]), spec.get("settings")
    )
    loaded = alerts.load(state_file("alerts.json"))
    card = cmd_card(int(spec["now"]), settings, notice, loaded, preview_known(spec))
    # a preview never goes stale on the wall clock (D130)
    card["glance"].update(stale_after=0, stale_steps=[])
    print(json.dumps(card, ensure_ascii=False))
    return 0


def report_doc(now, settings, loaded=None, path=None, stored=None):
    """`stored`: the (scan, ledger) to report from, where the caller has
    them (run_report, M226); else the stored ones."""
    samples = samples_now()
    latest = newest(samples, now)
    doc, ok = loaded or last_alerts()
    level = "unknown"
    if latest is not None:
        level = card_level(doc, ok, latest["avail"], settings)[1]
    lane = forecast.slow_lane(samples, now, settings["critical"] * GIB)
    if stored is None:
        stored = load_state(state_file("scan.json")), load_state(state_file("ledger.json"))  # fmt: skip
    scan = guarded(stored[0])
    last = last_measure()
    ex = exactness_now(scan, last)
    # the ledger's sizes are on disk only where the card shows them (D78);
    # the scan's rows say "not measured" themselves
    ledger_doc = stored[1] if ex["full"] else None
    # each candidate path's subvolume, and whether the root snapshots hold it (D87)
    table = mounts.read()
    layout = (table, report.snapper_subvolume(walk_root()))
    health_now = {"readonly": health.readonly(), "boot": health.boot_percent(table)}
    protected, protect_invalid = protect_list()
    out = report.build(latest, level, settings, lane, scan, ledger_doc,
                       os.path.expanduser("~"), [] if protect_invalid else protected,
                       now, read_cleanups(),
                       layout, expected_figures(),
                       os.path.abspath(path) if path else None, health_now,
                       avail_now())  # fmt: skip
    reason = (last or {}).get("reason", "") if ex["mode"] == "refused" else ""
    out["exactness"] = {"mode": ex["mode"], "line": "" if ex["full"] else ex["text"],
                        "reason": reason}  # fmt: skip
    out["never_touch"]["protect_invalid"] = protect_invalid
    return out


def run_report(now, settings, form, out, loaded=None, topic=""):
    """Print the report, or write it atomically to `out`: a reader of `out`
    never sees half a report. From as much of the stored scan and ledger as
    the report can be built and written out from (M226)."""

    def build(scan, ledger_doc):
        doc = report_doc(now, settings, loaded, out, (scan, ledger_doc))
        if form == "md":
            return report.md(doc)
        if form == "goal":
            return report.prompt_lines(doc, topic) + "\n"
        # a listed name may hold bytes that are not UTF-8 (M189)
        return filenames.json_text(doc, indent=1) + "\n"

    try:
        scan = load_state(state_file("scan.json"))
        text = readable(build, scan, load_state(state_file("ledger.json")))
        if out:
            atomic_write(out, text)
        else:
            sys.stdout.write(text)
    except (OSError, ValueError) as e:
        print(f"report failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
