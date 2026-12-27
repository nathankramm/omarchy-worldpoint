#!/usr/bin/env python3
"""backup.py: Worldpoint's own data as one archive, and back again (M96).

    backup.py save FOLDER [--json]     one file in FOLDER, a folder the user
                                       picked; only reads Worldpoint's files
    backup.py save --planned FOLDER [--json]
                                       the same, and only into the folder
                                       the last plan named (backup-plan.json,
                                       M110, M204): the one form a task's AI
                                       may run
    backup.py restore FILE [--json]    back again, run by the tracker once
                                       it has let go of its days (M173)

`save` puts what Worldpoint recorded and what the user set (the history and
its archive, the names, the protected paths, the kept apps; the disk's
samples, scans, ledgers and cleanups) into FOLDER/worldpoint-backup-<day>.tar.gz,
with a list of every file and its checksum. Never Pause (M187): that is how
this computer is set now, and a restore leaves it as it finds it, whatever
an older backup holds. It reads; it changes nothing of
Worldpoint's. The archive is made new, readable by this account only, and never over
a file that is already there; one that could not be finished is taken away.

`restore` takes nothing on trust: only a backup the Restore page offers,
only regular files the archive's own list names, each with its checksum,
each under one of Worldpoint's two folders; no link, no path that climbs
out. It runs only once the tracker has let go (WORLDPOINT_TRACKER_QUIET=1,
set by the tracker itself, M173). What is there already is moved, never
deleted: into before-restore-<time>/ in its own folder, where Delete my
history finds it with the rest.

A restore brings the record back and nothing else (M205). What the user set
(names, protected paths, kept apps) stays as it is now, and comes from the
backup only where there is none. What was worked out from the disk on the
backup's day (the scan, the apps' folders, the unused apps, what a cleanup
changed) is not brought: the next scan makes it. A restore that fails
puts everything back as it was.
"""

import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import signal
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import disk_space as space
import observe
import screen_time as clock
import units

SCHEMA = 1
LIST = "worldpoint-backup.json"
PARTS = ("time", "space")
# what a task or a run leaves that is no part of the record
SKIP_PREFIXES = (
    "task-",
    "report-",
    "receipt-open",
    "measure-request",
    "measure-run",
    "backup-plan",
    "names-plan",
    # the ledger's owner, by process id: this computer's alone (M154)
    "writer.json",
    # what a stopped shell held for the next one, this boot's alone (M174)
    "handover.json",
    # Pause: how this computer is set now, no part of the record (M187)
    observe.PAUSE,
    ".",
)
SKIP_SUFFIXES = (".tmp", ".md")
QUIET = "WORLDPOINT_TRACKER_QUIET"
# what a restore finds already there goes here, in its own folder (M173)
ASIDE = "before-restore"
# the user's own settings, as this computer is set now: never set aside,
# and the backup's is brought only where there is none (M205)
SETTINGS = ("names.json", "protect.json", "kept.json")
# how this computer is now, kept the same way (M286): the level said, what
# was notified and the settings the last tick stored, Totals only among
# them (alerts.json); what the user last saw of Reclaim (review.json)
AS_NOW = ("alerts.json", "review.json")
STAYS = SETTINGS + AS_NOW
# worked out from the disk as it was on the backup's day: the rows the
# guarded move takes paths from, the command behind a folder's link, and
# when the helper last measured (with the scan held back, that was the
# last run the engine knew of, and the scan due at once waited, M286). A
# restore brings none of it; the next scan makes it new (M205)
WORKED_OUT = ("scan.json", "apps.json", "unused.json", "changed.json", "measure.json")
# everything else a backup holds is the record, and is brought: the Time
# folder's history, archive and ledger; of the Space folder samples.jsonl,
# cleanups.jsonl with expected.json, ledger.json and ledgers/ with
# views.json (the visits they are kept for), cache-sizes.json
# more than every member of a backup could add up to: such a file is
# refused before any of it is read into memory (M205)
MOST = 1 << 30
# the Space engine's lock file: never moved
LOCK = ".lock"
# the plan's note of its folder: the one folder `save --planned` writes
# into, so the command a task's AI runs can name no other (M110, M204)
PLANNED = "backup-plan.json"
# a plan older than this is not what the user said yes to today
PLAN_KEEPS = 2 * 3600
AS_JSON = False


def folders():
    """Worldpoint's two own folders, by the name each has in an archive."""
    return {"time": clock.DATA_DIR, "space": space.state_dir()}


def say(state, text, code=0, **more):
    if AS_JSON:
        print(json.dumps({"schema": SCHEMA, "state": state, "text": text, **more}, ensure_ascii=False))  # fmt: skip
    else:
        print(text)
    return code


def kept(name):
    """Whether a file or a folder of this name is part of the record. Never
    an earlier restore's set-aside (M205): each later backup held every
    earlier copy."""
    if name.startswith(ASIDE):
        return False
    return not name.startswith(SKIP_PREFIXES) and not name.endswith(SKIP_SUFFIXES)


def files_of(folder):
    """Every regular file of the record under `folder`, by its path from
    there; a link is never followed and never taken."""
    out = []
    for top, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = sorted(
            d for d in dirs if kept(d) and not os.path.islink(os.path.join(top, d))
        )
        for name in sorted(names):
            path = os.path.join(top, name)
            if kept(name) and os.path.isfile(path) and not os.path.islink(path):
                out.append(os.path.relpath(path, folder))
    return out


def inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder.rstrip("/") + "/")


def default_folder():
    """~/Backups: where a backup goes unless the user names a folder. It is
    the one folder a backup may make, and only when it is not there."""
    return os.path.join(os.path.expanduser("~"), "Backups")


def to_make(dest):
    """Whether `dest` is the default folder, not there yet, in a home
    folder that can be written to: then the backup makes it."""
    return (
        dest == default_folder()
        and not os.path.lexists(dest)
        and os.access(os.path.dirname(dest), os.W_OK)
    )


def refuse_folder(dest):
    """Why `dest` is no place for a backup ("" when it is one). A folder the
    user names must be there already; only the default may be made."""
    if not dest or not os.path.isabs(dest):
        return "Give the folder as a full path."
    if to_make(dest):
        return ""
    if not os.path.isdir(dest):
        return "That folder is not there."
    if any(inside(dest, f) for f in folders().values()):
        return (
            "That is one of Worldpoint's own folders: a backup belongs somewhere else."
        )
    if not os.access(dest, os.W_OK):
        return "That folder cannot be written to."
    return ""


def free_name(dest, day):
    """A name in `dest` that is not taken: never over a file that is there."""
    base = f"worldpoint-backup-{day.isoformat()}"
    for n in range(1, 1000):
        name = f"{base}.tar.gz" if n == 1 else f"{base}-{n}.tar.gz"
        if not os.path.lexists(os.path.join(dest, name)):
            return name
    return ""


def data_size():
    """What a backup would hold, in bytes: the files it takes, as they are
    now; None when nothing is recorded yet. It reads only their sizes."""
    total, found = 0, False
    for folder in folders().values():
        for rel in files_of(folder):
            try:
                total += os.path.getsize(os.path.join(folder, rel))
                found = True
            except OSError:
                continue
    return total if found else None


NEVER_THE_REAL = "A test never touches the real folders. Nothing was saved."


def save(dest, today):
    # a backup is a copy of the whole record: never of the real one under
    # the test suite (M282)
    if under_test_on_real_folders():
        return say("refused", NEVER_THE_REAL, 3)
    why = refuse_folder(dest)
    if why:
        return say("refused", why, 2)
    members = []
    for part, folder in folders().items():
        for rel in files_of(folder):
            try:
                with open(os.path.join(folder, rel), "rb") as f:
                    members.append((f"{part}/{rel}", f.read()))
            except OSError:
                continue
    if not members:
        return say("nothing", "Worldpoint has recorded nothing yet: there is nothing to back up.", 1)  # fmt: skip
    if to_make(dest):
        # outside Worldpoint's own folders: the user's umask, as a folder
        # they made themselves would have
        try:
            os.mkdir(dest)
        except OSError:
            return say("failed", "The Backups folder could not be made.", 1)
    name = free_name(dest, today)
    if not name:
        return say("refused", "That folder already holds too many backups of today.", 2)
    listing = {"schema": SCHEMA, "made_on": today.isoformat(),
               "worldpoint": plugin_version(),
               "files": [{"name": n, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                         for n, data in members]}  # fmt: skip
    final = os.path.join(dest, name)
    try:
        # made new or not at all: never over a file that is there (and no
        # hard link, which a memory stick's file system would refuse)
        fd = os.open(final, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError:
        return say("failed", "The backup could not be written there.", 1)
    try:
        with os.fdopen(fd, "wb") as out, tarfile.open(fileobj=out, mode="w:gz") as tar:
            for member, data in [
                (LIST, json.dumps(listing, indent=1).encode()),
                *members,
            ]:
                info = tarfile.TarInfo(member)
                info.size, info.mode, info.mtime = len(data), 0o600, 0
                tar.addfile(info, io.BytesIO(data))
    except OSError:
        os.unlink(final)  # own-file: the half-written backup this run began
        return say("failed", "The backup could not be written there.", 1)
    size = os.path.getsize(os.path.join(dest, name))
    return say("saved", f"Saved {name}: {len(members)} files, {units.task_size(size)}. It "
               "holds your screen time and your folders' names: keep it somewhere private.",
               file=os.path.join(dest, name), files=len(members), size_text=units.task_size(size))  # fmt: skip


def note_plan(folder, now):
    """Keep the folder a plan named, for `save --planned`. Nothing is kept
    under the test suite on the real state folder (D38)."""
    if space.refuses_real_state():
        return
    space.make_dir(space.state_dir())
    space.write_json(space.state_file(PLANNED),
                     {"schema": SCHEMA, "folder": folder, "planned": now, "used": False})  # fmt: skip


def planned_folder(now):
    """The folder the last plan named, or "" when there is none to use: no
    plan, one used already, or one from more than two hours ago."""
    doc = space.load_state(space.state_file(PLANNED))
    if not doc or doc.get("used") or not isinstance(doc.get("folder"), str):
        return ""
    planned = doc.get("planned")
    if not isinstance(planned, int) or not 0 <= now - planned <= PLAN_KEEPS:
        return ""
    return doc["folder"]


OTHER_FOLDER = "That is not the folder the plan named: nothing was saved. Ask for the backup again."  # fmt: skip


def save_planned(now, today, named):
    """`save` into the planned folder, once: the plan is used up by a backup
    that was written. The command names the folder, word for word as the
    plan printed it, and no other is taken (M204): what Claude Code's
    prompt shows is where the backup goes, also after a plan made again."""
    folder = planned_folder(now)
    if not folder:
        return say("not-planned", "No backup is planned now: ask for it again.", 2)
    if named != folder:
        return say("other-folder", OTHER_FOLDER, 2)
    code = save(folder, today)
    if code == 0:
        doc = space.load_state(space.state_file(PLANNED))
        space.write_json(space.state_file(PLANNED), {**doc, "used": True})
    return code


# a backup's own name, as free_name gives it
BACKUP_NAME = re.compile(
    r"worldpoint-backup-(\d{4}-\d{2}-\d{2})(?:-(\d{1,3}))?\.tar\.gz"
)


def backups():
    """The backups the card offers to restore (M173): files in the default
    folder named as `save` names them, newest first. A link is not one."""
    folder = default_folder()
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    out = []
    for name in names:
        m = BACKUP_NAME.fullmatch(name)
        path = os.path.join(folder, name)
        if not m or os.path.islink(path) or not os.path.isfile(path):
            continue
        try:
            day = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        out.append((day, int(m.group(2) or 1), path))
    return sorted(out, reverse=True)


def offered(path):
    """Whether `path` is one of the backups the card offers."""
    return any(p == path for _, _, p in backups())


def plugin_version():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        with open(os.path.join(here, "manifest.json"), encoding="utf-8") as f:
            return str(json.load(f).get("version", ""))
    except (OSError, ValueError, AttributeError):
        return ""


def read_archive(path):
    """({member: bytes}, "") for an archive that is whole and only what its
    own list names; else (None, why)."""
    try:
        with tarfile.open(path, mode="r:gz") as tar:
            infos = tar.getmembers()
            if any(not i.isfile() for i in infos):
                return None, "The backup holds something that is no plain file."
            if sum(i.size for i in infos) > MOST:
                return None, "That file holds more than a Worldpoint backup could."
            data = {i.name: tar.extractfile(i).read() for i in infos}
    except (OSError, tarfile.TarError, EOFError):
        return None, "That file is no Worldpoint backup."
    try:
        listing = json.loads(data.pop(LIST))
        listed = {f["name"]: f for f in listing["files"]}
    except (KeyError, ValueError, TypeError):
        return None, "That file is no Worldpoint backup."
    if listing.get("schema") != SCHEMA or set(listed) != set(data):
        return None, "The backup's own list does not match what is in it."
    for name, content in data.items():
        part, _, rel = name.partition("/")
        parts = rel.split("/")
        if (
            part not in PARTS
            or not rel
            or ".." in parts
            or "" in parts
            or rel.startswith("/")
        ):
            return None, "The backup names a place outside Worldpoint's folders."
        if hashlib.sha256(content).hexdigest() != listed[name].get("sha256"):
            return (
                None,
                "The backup is damaged: a file in it is not what its list says.",
            )
    return data, ""


def under_test_on_real_folders():
    """Under the test suite, whether either folder is the real user's: the
    Space engine's own guard (D38), and the same for the Time folder, which
    follows HOME."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return False
    real_home = os.path.dirname(
        os.path.dirname(os.path.dirname(space.real_state_dir()))
    )
    real_time = os.path.join(real_home, ".config", "omarchy", "worldpoint")
    return space.refuses_real_state() or os.path.realpath(clock.DATA_DIR) == os.path.realpath(real_time)  # fmt: skip


def to_set_aside(folder):
    """The entries of `folder` a restore moves aside: everything recorded
    or worked out. What the user set (M205), how this computer is now (M286), earlier set-asides, the lock,
    temp files and Pause (the switch as it is now, M187) stay where they
    are."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    # Pause is the switch as it is now: never moved (M187)
    names = [n for n in names if n != observe.PAUSE]
    return [n for n in names
            if n != LOCK and not n.endswith(".tmp") and not n.startswith(ASIDE)
            and n not in STAYS]  # fmt: skip


def aside_name(folder, stamp):
    """A name for this restore's set-aside that nothing in `folder` has."""
    name = f"{ASIDE}-{stamp}"
    for n in range(2, 1000):
        if not os.path.lexists(os.path.join(folder, name)):
            break
        name = f"{ASIDE}-{stamp}-{n}"
    return name


def brought(folder, rel):
    """Whether a restore writes the backup's file `rel` (its path inside
    one of the two folders, as the archive names it) into `folder`. Only
    what a backup of today would hold: no name `kept` refuses (a set-aside,
    a lock, a temp file, another computer's hand-over, the Pause of its day,
    M187; an older backup may hold some), nothing worked out from the
    disk, and no setting or word of how it is now that this computer
    already has (M205, M286)."""
    parts = rel.split("/")
    if not all(kept(part) for part in parts):
        return False
    if rel in WORKED_OUT:
        return False
    return rel not in STAYS or not os.path.lexists(os.path.join(folder, rel))


class Stopped(Exception):
    """The restore was told to stop: the tracker's limit (M216)."""


class Stop:
    """A restore told to stop (SIGTERM) ends before the next file it
    would write, never inside one, and what it changed by then is put back
    like after any other failure. While it only waits for the Space
    engine's lock it has changed nothing, and ends at once: that wait can
    be longer than the limit. Left to die where it stood, it left the Time
    folder the backup's and the Space folder today's."""

    asked = False
    waiting = False

    @staticmethod
    def told(_signal, _frame):
        Stop.asked = True
        if Stop.waiting:
            raise Stopped

    @staticmethod
    def here():
        """Before a file is written: where a stop asked for takes effect."""
        if Stop.asked:
            raise Stopped


@contextlib.contextmanager
def space_lock():
    """The Space engine's lock, waited for where a stop ends the wait."""
    Stop.waiting = True
    try:
        with space.state_lock():
            Stop.waiting = False
            yield
    finally:
        Stop.waiting = False


class Part:
    """One of the two folders in a restore: what was set aside, what was
    written, so a restore that fails can put the folder back as it was."""

    def __init__(self, folder, stamp):
        self.folder = folder
        self.stamp = stamp
        self.aside = ""
        self.written = []
        self.made = []
        self.tmp = ""

    def set_aside(self):
        """Move what is in the folder into before-restore-<stamp>/ inside
        it: moved, never deleted."""
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        names = to_set_aside(self.folder)
        if not names:
            return
        self.aside = aside_name(self.folder, self.stamp)
        target = os.path.join(self.folder, self.aside)
        os.mkdir(target, 0o700)
        for entry in names:
            os.rename(os.path.join(self.folder, entry), os.path.join(target, entry))

    def make_folders(self, target):
        """The folders `target` needs, each noted when this restore made it."""
        missing = []
        folder = os.path.dirname(target)
        while not os.path.isdir(folder):
            missing.append(folder)
            folder = os.path.dirname(folder)
        for folder in reversed(missing):
            os.mkdir(folder, 0o700)
            self.made.append(folder)

    def write(self, files):
        write_part(self, files)

    def put_back(self):
        """After a restore that failed: take away what this restore wrote,
        then move what it set aside back to where it was. A rename needs
        no room, so this works on the full disk that stopped the restore."""
        for path in [self.tmp, *self.written]:
            if path and os.path.lexists(path):
                os.unlink(path)  # own-file: what this restore itself wrote
        self.tmp, self.written = "", []
        for folder in reversed(self.made):
            os.rmdir(folder)  # own-file: an empty folder this restore itself made
        self.made = []
        if not self.aside:
            return
        target = os.path.join(self.folder, self.aside)
        for entry in sorted(os.listdir(target)):
            os.rename(os.path.join(target, entry), os.path.join(self.folder, entry))
        os.rmdir(target)  # own-file: this restore's own set-aside folder, empty again
        self.aside = ""


def write_part(part, files):
    """Each {rel: bytes} under the part's folder, private, made whole then
    renamed; the part notes each as it goes."""
    for rel, content in sorted(files.items()):
        Stop.here()
        target = os.path.join(part.folder, rel)
        part.make_folders(target)
        fd, part.tmp = tempfile.mkstemp(prefix=".restore-", suffix=".tmp", dir=os.path.dirname(target))  # fmt: skip
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        os.replace(part.tmp, target)
        part.tmp = ""
        part.written.append(target)


def restore(path, now):
    if under_test_on_real_folders():
        return say("refused", "A test never writes the real folders.", 3)
    if os.environ.get(QUIET) != "1":
        return say("held", "Restore from the card: Worldpoint's tracker has to let go of "
                   "your history first.", 3)  # fmt: skip
    # the page's own check, whoever asks (M205): never a file from elsewhere
    if not offered(path):
        return say("refused", "That backup is not in your Backups folder.", 2)
    data, why = read_archive(path)
    if data is None:
        return say("refused", why, 2)
    stamp = units.local(now).strftime("%Y%m%d-%H%M%S")
    parts = {name: Part(folder, stamp) for name, folder in folders().items()}
    files = {name: {} for name in PARTS}
    for name, content in data.items():
        part, _, rel = name.partition("/")
        if brought(parts[part].folder, rel):
            files[part][rel] = content
    count = sum(len(of_part) for of_part in files.values())
    old = os.umask(0o077)
    before = signal.signal(signal.SIGTERM, Stop.told)
    try:
        restore_parts(parts, files)
    except Exception:  # noqa: BLE001 (whatever stopped it, the folders go back as they were)
        return say("failed", put_back(parts), 1)
    finally:
        signal.signal(signal.SIGTERM, before)
        os.umask(old)
    moved = " What was there before is kept beside it." if any(p.aside for p in parts.values()) else ""  # fmt: skip
    return say("restored", f"Restored {count} files.{moved}", files=count)


def restore_parts(parts, files):
    """Under the Space engine's lock, the Time folder, then the Space
    folder: in each, what is there set aside, then the backup's files. The
    lock is waited for before anything is changed: a wait stopped at the
    tracker's limit leaves no folder half restored. A Space folder that
    fails goes back as it was while the lock is still held: a tick must
    not write into a folder half put back."""
    os.makedirs(parts["space"].folder, mode=0o700, exist_ok=True)
    with space_lock():
        parts["time"].set_aside()
        parts["time"].write(files["time"])
        try:
            parts["space"].set_aside()
            parts["space"].write(files["space"])
        except Exception:
            parts["space"].put_back()
            raise


AS_IT_WAS = "The backup could not be restored. Everything is as it was."
SET_ASIDE = "The backup could not be restored. What was there is in before-restore folders beside it."  # fmt: skip


def put_back(parts):
    """Both folders back as they were (the Space folder already is, unless
    that failed too); the line to say. Where even this fails, what was
    there is still in its set-aside."""
    try:
        for name in reversed(PARTS):
            parts[name].put_back()
    except OSError:
        return SET_ASIDE
    return AS_IT_WAS


def main(argv=None):
    global AS_JSON
    argv = list(sys.argv[1:] if argv is None else argv)
    AS_JSON = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    planned = argv[:2] == ["save", "--planned"] and len(argv) in (2, 3)
    if not planned and (
        len(argv) != 2 or argv[0] not in ("save", "restore", "offered")
    ):
        print(
            "usage: worldpoint backup FOLDER | --planned FOLDER | restore FILE  [--json]",
            file=sys.stderr,
        )
        return 2
    if argv[0] == "offered":
        return 0 if offered(argv[1]) else 1
    now = space.parse_now(None)
    if planned:
        return save_planned(now, units.local(now).date(), "".join(argv[2:]))
    if argv[0] == "save":
        return save(argv[1], units.local(now).date())
    return restore(argv[1], now)


if __name__ == "__main__":
    sys.exit(main())
