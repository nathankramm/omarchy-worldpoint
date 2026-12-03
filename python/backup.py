#!/usr/bin/env python3
"""backup.py: Worldpoint's own data as one archive, and back again (M96).

    backup.py save FOLDER [--json]     one file in FOLDER, a folder the user
                                       picked; only reads Worldpoint's files
    backup.py save --planned [--json]  the same, into the folder the last
                                       plan named (backup-plan.json, M110):
                                       the one form a task's AI may run
    backup.py restore FILE [--json]    built and held: it writes the
                                       tracker's files, so it refuses until
                                       the tracker can be told to let go

`save` puts what Worldpoint recorded and what the user set (the history and
its archive, the names, the protected paths, the kept apps; the disk's
samples, scans, ledgers and cleanups) into FOLDER/worldpoint-backup-<day>.tar.gz,
with a list of every file and its checksum. It reads; it changes nothing of
Worldpoint's. The archive is made new, readable by this account only, and never over
a file that is already there; one that could not be finished is taken away.

`restore` takes nothing on trust: only regular files the archive's own list
names, each with its checksum, each under one of Worldpoint's two folders;
no link, no path that climbs out. It restores only onto a computer with no
history of its own, and never while the tracker is running.
"""

import hashlib
import io
import json
import os
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import disk_space as space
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
    ".",
)
SKIP_SUFFIXES = (".tmp", ".md")
QUIET = "WORLDPOINT_TRACKER_QUIET"
# the plan's note of its folder: what `save --planned` writes into, so the
# command a task's AI runs carries no folder of its own (M110)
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


def save(dest, today):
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


def save_planned(now, today):
    """`save` into the planned folder, once: the plan is used up by a backup
    that was written."""
    folder = planned_folder(now)
    if not folder:
        return say("not-planned", "No backup is planned now: ask for it again.", 2)
    code = save(folder, today)
    if code == 0:
        doc = space.load_state(space.state_file(PLANNED))
        space.write_json(space.state_file(PLANNED), {**doc, "used": True})
    return code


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


def has_history():
    """Whether this computer has a record of its own already."""
    return any(files_of(f) for f in folders().values() if os.path.isdir(f))


def restore(path):
    if os.environ.get(QUIET) != "1":
        return say("held", "Restoring is not switched on yet: the tracker must first be able "
                   "to let go of its history.", 3)  # fmt: skip
    if under_test_on_real_folders():
        return say("refused", "A test never writes the real folders.", 3)
    data, why = read_archive(path)
    if data is None:
        return say("refused", why, 2)
    if has_history():
        return say("refused", "This computer already has a Worldpoint history: a backup is "
                   "restored only where there is none.", 2)  # fmt: skip
    old = os.umask(0o077)
    try:
        for name, content in sorted(data.items()):
            part, _, rel = name.partition("/")
            target = os.path.join(folders()[part], rel)
            os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                prefix=".restore-", suffix=".tmp", dir=os.path.dirname(target)
            )
            with os.fdopen(fd, "wb") as f:
                f.write(content)
            os.replace(tmp, target)
    except OSError:
        return say("failed", "The backup could not be restored.", 1)
    finally:
        os.umask(old)
    return say("restored", f"Restored {len(data)} files.", files=len(data))


def main(argv=None):
    global AS_JSON
    argv = list(sys.argv[1:] if argv is None else argv)
    AS_JSON = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if len(argv) != 2 or argv[0] not in ("save", "restore"):
        print(
            "usage: worldpoint backup FOLDER | --planned | restore FILE  [--json]",
            file=sys.stderr,
        )
        return 2
    now = space.parse_now(None)
    if argv == ["save", "--planned"]:
        return save_planned(now, units.local(now).date())
    if argv[0] == "save":
        return save(argv[1], units.local(now).date())
    return restore(argv[1])


if __name__ == "__main__":
    sys.exit(main())
