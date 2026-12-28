"""The unprivileged category scanners (§7), one function per category.

Each returns result()'s fields, among them:
    state   ok · needs sudo · absent (not installed) · not running · error ·
            protected (it holds a path from protect.json: never offered)
    bytes   what it holds; None whenever it could not be measured, never 0
    frees   now · after updates (§6: off `/`'s mount it frees now; on `@` only
            once the snapshots holding it rotate) · n/a
    items   [{path, bytes, ...}] for the report, absolute paths; an offered
            folder measured alone also has frees_bytes (D99); a path offered
            one by one also has own_bytes, its own size on disk (M132)
    emptied the folders the row empties and leaves in place (the Trash's
            two): what is in them is its size, never their own blocks. A
            folder that goes whole is listed only when it holds something
            besides folders (M122)
    exact   reclaimable is what cleaning frees: a measured nothing here;
            otherwise only once settle() (ext4, D76) or apply_exact() (the
            helper on btrfs, D69) measured it. Never an estimate (D78)
No scanner deletes, moves or changes anything. Commands are only ever
read-only (`journalctl --disk-usage`, `docker system df`, `ollama list`), and
Docker is asked only when its socket is readable AND the daemon already runs,
so a scan never socket-activates dockerd.
"""

import json
import os
import re
import shutil
import stat
import subprocess

import devcaches
import journal as journals
import mounts
import names as filenames
import units
import userdirs
import walk

GIB = units.GIB
MIB = 1024**2
DAY = units.DAY
OLD_DOWNLOAD = 90 * DAY
# The old files in Downloads the row lists, largest first (run 7f, item 32):
# every listed path is one the helper measures, and its request holds 5,000
# paths for all rows together, so a folder of thousands of small old files
# must not take them all. The rest are counted, never listed.
DOWNLOADS_MOST = 200
# ... and the files with an unusual name it still lists, never offered
DOWNLOADS_ODD = 4
# The paths a task or the card offers one by one, whose own size on disk is
# measured for each (M132): every listed cache folder, and the old files in
# Downloads a plan can hold (the tick-list's four and the eight after them).
# The helper measures 400 in all.
OWN_MOST = {"app-caches": 150, "electron-caches": 150, "downloads": 12}
UNUSED_MODEL = 60 * DAY
JOURNAL_KEEP = 500 * MIB  # D23: the report suggests vacuuming down to this
TIMEOUT = 10
# the App caches folders the report gives commands for, each measured alone (D99)
EACH = 5


# A row whose folder is on another disk than `/` (M256): Worldpoint's free
# space is `/`'s, so clearing the row frees none of it. `frees` answers so
# while the row is scanned, and scan_all then keeps nothing of the row but
# its folder: no size, no item, no command.
OTHER_DISK = "other disk"
OTHER_DISK_NOTE = "On another disk: clearing it frees no space on this one."


class Context:
    """Where to look and how to run things; tests swap in a fake tree."""

    def __init__(self, home, mount_table, now, root="/", run=None, protected=()):
        self.home = home
        # protect.json's paths: nothing at, under or around one is offered
        self.protected = tuple(protected)
        self.mounts = mount_table
        self.now = now
        self.root = root
        self.foreign = walk.foreign_mount_points(mount_table)
        self.run = run or run_command
        self.root_mount = mounts.root_mount(mount_table)
        # the filesystem decides what can be exact (D76)
        self.fstype = self.root_mount["fstype"] if self.root_mount else ""

    def path(self, absolute):
        """A system path, under the test root when there is one."""
        return (
            os.path.join(self.root, absolute.lstrip("/"))
            if self.root != "/"
            else absolute
        )

    def other_disk(self, path):
        """Whether `path` really is on another disk than `/` (M256): one
        reached through a link is on the disk the link leads to. Under the
        test suite only a mount in the made-up home or tree can say so: a
        made-up path lies under any other mount point (a table's /tmp)
        only by where the test's temp folder is (M123)."""
        table = self.mounts
        if os.environ.get("WORLDPOINT_TESTING") == "1":
            table = [m for m in table if self.made_up(m["mount_point"])]
        return mounts.other_disk(os.path.realpath(path), table)

    def holds_mount(self, path):
        """Whether a disk is mounted at `path` or inside it (M209), asked of
        the path as it is written and as where it leads: the kernel names
        a mount point by its real path, the scan a folder by the home's,
        and ~/.cache or ~/.config may be a link."""
        spellings = {path, os.path.realpath(path)}
        return any(mounts.held_in(p, self.mounts) for p in spellings)

    def made_up(self, point):
        """A mount point of the made-up computer a test names: `/`, or one
        in its home or its tree."""
        tops = [self.home] + ([self.root] if self.root != "/" else [])
        return point == "/" or any(mounts.under(point, top) for top in tops)

    def frees(self, path):
        if self.other_disk(path):
            return OTHER_DISK
        return "now" if mounts.frees_now(path, self.mounts) else "after updates"

    def frees_system(self, absolute):
        """frees() for a system path such as /var/log/journal."""
        return self.frees(self.path(absolute))


def tool_path(name):
    """Where the tool `name` is, or None. Under the test suite only a
    stand-in in the WORLDPOINT_TEST_TOOLS folder answers, never a tool the
    machine has installed (M123): no test reads this machine's journal,
    its Docker or its services."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return shutil.which(name)
    folder = os.environ.get("WORLDPOINT_TEST_TOOLS")
    return shutil.which(name, path=folder) if folder else None


def run_command(argv):
    """(exit code, stdout, stderr); (127, "", "not found") without the tool."""
    tool = tool_path(argv[0])
    if tool is None:
        return 127, "", "not found"
    try:
        # (`executable`: the one found above, which under the test suite
        # is never the PATH's)
        p = subprocess.run(
            argv,
            executable=tool,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return p.returncode, p.stdout, p.stderr


def result(cid, ctx, **fields):
    out = {
        "id": cid,
        # its own label, even for a scanner that failed (D62)
        "label": dict(LABELS)[cid],
        "state": "ok",
        "bytes": None,
        "reclaimable": None,
        "frees": "n/a",
        "undo": "",
        "qualifier": "",
        "items": [],
        "commands": {"dry_run": [], "real": []},
        "note": "",
        # whose words the note is: "" Worldpoint's own sentence; "tool" a
        # tool's own message, which the report prints as data (M235). A row
        # whose scanner failed needs no such word: its state says so
        "note_from": "",
        "unreadable": [],
        "measured_at": ctx.now,
        # the paths the measure helper measures for this row (D72); [] when
        # it measures none
        "measure_paths": [],
        # the offered folders it also measures one at a time (D99)
        "each": [],
        # the folders it empties and leaves in place (the Trash's, M122):
        # what is in them is freed, never their own blocks
        "emptied": [],
        # its standard folder: the one place a totals-only report names
        # (D127); "" when it has none
        "folder": "",
    }
    out.update(fields)
    if "exact" not in fields:
        # only a measured nothing is exact before settle() or apply_exact()
        out["exact"] = out["reclaimable"] == 0
    return out


def needs_sudo(cid, ctx, **fields):
    return result(cid, ctx, state="needs sudo", **fields)


AUR_CACHES = ("yay", "paru")


# A cache with its own cleaner (D107): the command that asks the tool where
# its cache is, and the one that empties it, at once rather than through the
# Trash. Each was checked read-only (uv 0.13.5, mise 2026.10.17, go 1.27.3;
# pip's `cache dir` and `cache purge` from its documentation, pip is not on
# the test machine). A folder gets the cleaner only when the tool names it as its cache.
CACHE_TOOLS = {
    "uv": (["uv", "cache", "dir"], ["uv", "cache", "clean"]),
    "mise": (["mise", "-C", "/", "cache", "path"], ["mise", "cache", "clear"]),
    "pip": (["pip", "cache", "dir"], ["pip", "cache", "purge"]),
    "go-build": (["go", "env", "GOCACHE"], ["go", "clean", "-cache"]),
}
# What is said of a folder in ~/.cache nobody here knows (M210): what is
# known of a cache, never a promise about what one app keeps in its own
REBUILT = "its app normally rebuilds it"
# Folders whose undo costs more than that (D108), or that hold what does
# not come back at all (M210): a login, a history, work not yet uploaded
COSTLY_UNDO = {
    "huggingface": (
        "models re-download on next use, and the Hugging Face login is gone: log in again"
    ),
    "torch": "models re-download on next use",
    "ms-playwright": "its browsers re-download on next use",
    "restic": (
        "restic re-fetches its index from the backup repository: the next "
        "backup is slower and uses the network"
    ),
    "spotify": "offline downloads download again, and Spotify may ask you to log in",
    "rbw": "rbw must log in and sync again before it can show a password",
    "debuginfod_client": "debug symbols re-download the next time a crash is diagnosed",
    "rclone": (
        "files written to a mounted remote and not yet uploaded are lost; the rest "
        "downloads again"
    ),
    "cliphist": "the clipboard history is gone",
    "pypoetry": (
        "every Poetry project's environment is gone: run poetry install in each again"
    ),
}
# `--` ends the options wherever a tool takes a path (D114)
# the one word of a printed command the reader fills in: named by whoever
# prints the pattern, never recognised by its form (M208)
STAND_IN = "<its absolute path>"
TRASH_PATTERN = ["gio", "trash", "--", STAND_IN]


def cache_tool(ctx, path):
    """The tool's own cleaner for `path`, when the tool says `path` is its
    cache; else None. Under the test suite only WORLDPOINT_TEST_CACHE_TOOLS
    ({name: folder}) answers, never the real tools."""
    name = os.path.basename(path)
    if name not in CACHE_TOOLS:
        return None
    ask, clean = CACHE_TOOLS[name]
    if os.environ.get("WORLDPOINT_TESTING") == "1":
        said = json.loads(os.environ.get("WORLDPOINT_TEST_CACHE_TOOLS") or "{}").get(
            name
        )
    else:
        code, out, _ = ctx.run(ask)
        said = out.strip() if code == 0 else None
    if not said or os.path.realpath(said) != os.path.realpath(path):
        return None
    return clean


def app_caches(ctx):
    top = os.path.join(ctx.home, ".cache")
    items, unreadable, total = [], [], 0
    try:
        names = sorted(os.listdir(top))
    except FileNotFoundError:
        names = []
    except OSError:
        return needs_sudo("app-caches", ctx, frees=ctx.frees(top))
    for name in names:
        if name in AUR_CACHES:
            continue
        path = os.path.join(top, name)
        if touches(path, ctx.protected):
            continue
        # a folder holding nothing but folders is never listed (M122)
        size, bad = walk.offered(path, ctx.foreign)
        unreadable += bad
        if size:
            items.append(cache_item(ctx, path, size))
    items.sort(key=lambda i: (-i["bytes"], i["path"]))
    # an unusual name is listed, never offered or counted (D114)
    usual = [i for i in items if not i.get("unusual")]
    total = sum(i["bytes"] for i in usual)
    offered = [i["path"] for i in usual[:EACH]]
    tools = [i["real"] for i in usual if i["real"][0] != "gio"]
    return result(
        "app-caches",
        ctx,
        folder=top,
        bytes=total,
        reclaimable=total,
        frees=ctx.frees(top),
        undo=REBUILT,
        items=items,
        qualifier=f"{len(items)} apps" if items else "",
        each=offered,
        commands={
            "dry_run": [["du", "-sh", "--", p] for p in offered],
            # every listed folder has its own command (D107): a tool's
            # cleaner, else the Trash
            "real": tools + [i["real"] for i in usual[:EACH] if i["real"][0] == "gio"],
            "pattern": TRASH_PATTERN if usual else [],
        },
        note=(
            "Per folder, with its app closed; never the whole of ~/.cache. A folder "
            "with its own cleaner is emptied by it and frees the space at once; any "
            "other goes to the Trash and frees the space once the Trash is emptied."
        ),
        unreadable=unreadable,
    )


def cache_item(ctx, path, size):
    """{path, bytes, real, undo?}: the folder's own command and, where
    regenerating it costs more than time, what undoing it means; an unusual
    name has no command (D114)."""
    if filenames.unusual(path):
        return {"path": path, "bytes": size, "unusual": True}
    if ctx.holds_mount(path):
        # listed, never offered or counted, as an unusual name is: the
        # Trash would take the disk mounted in it along (M209)
        return {"path": path, "bytes": size, "unusual": True, "holds_mount": True}
    item = {"path": path, "bytes": size,
            "real": cache_tool(ctx, path) or ["gio", "trash", "--", path]}  # fmt: skip
    undo = COSTLY_UNDO.get(os.path.basename(path))
    if undo:
        item["undo"] = undo
    return item


def aur_cache(ctx):
    """yay's build folders, never its top-level files (completion.cache,
    vcs.json), so no `yay -Y --gendb` is needed afterwards (D109); paru's
    folder whole. Every one to the Trash: no yay or paru command frees
    exactly these (D88)."""
    items, total, paths = [], 0, []
    for name in AUR_CACHES:
        path = os.path.join(ctx.home, ".cache", name)
        gone = yay_builds(path) if name == "yay" else [path]
        # a build folder with an unusual name is never offered (D114), nor
        # one that holds a mounted disk (M209)
        gone = [p for p in gone if not filenames.unusual(p)]
        gone = [p for p in gone if not ctx.holds_mount(p)]
        # a build folder holding nothing but folders is not counted (M122)
        sizes = {p: walk.offered(p, ctx.foreign)[0] or 0 for p in gone}
        gone = [p for p in gone if sizes[p]]
        size = sum(sizes.values())
        if size:
            items.append({"path": path, "bytes": size, "tool": name})
            paths += gone
            total += size
    return result(
        "aur-cache",
        ctx,
        folder=os.path.join(ctx.home, ".cache"),
        bytes=total,
        reclaimable=total,
        frees=ctx.frees(os.path.join(ctx.home, ".cache")),
        undo="rebuilds on the next install",
        items=items,
        measure_paths=paths,
        commands={
            "dry_run": [["du", "-sh", "--", i["path"]] for i in items],
            "real": [["gio", "trash", "--", p] for p in paths],
        },
        note=aur_note(items),
    )


def yay_builds(path):
    """yay's build folders: the real folders directly under its cache."""
    try:
        names = sorted(os.listdir(path))
    except OSError:
        return []
    out = []
    for name in names:
        p = os.path.join(path, name)
        try:
            if stat.S_ISDIR(os.lstat(p).st_mode):
                out.append(p)
        except OSError:
            continue
    return out


def aur_note(items):
    if not items:
        return ""
    note = (
        "With the AUR helper not running. Moved to the Trash, it frees the space "
        "once the Trash is emptied."
    )
    if any(i["tool"] == "yay" for i in items):
        note += (
            " yay: only its build folders; vcs.json and completion.cache stay, "
            "so nothing needs rebuilding."
        )
    return note


MISE_INSTALLS = ".local/share/mise/installs"


def mise_prunable(ctx):
    """(exit code, `mise ls --prunable --json`'s document or None). Run from
    / so no project config in the scan's folder is loaded (and tracked).
    Under the test suite only WORLDPOINT_TEST_MISE answers ("absent", or the
    document), never the real mise."""
    if os.environ.get("WORLDPOINT_TESTING") == "1":
        hook = os.environ.get("WORLDPOINT_TEST_MISE") or "absent"
        return (127, None) if hook == "absent" else (0, json.loads(hook))
    code, out, _ = ctx.run(["mise", "-C", "/", "ls", "--prunable", "--json"])
    try:
        return code, json.loads(out) if code == 0 else None
    except ValueError:
        return code, None


def mise_versions(ctx):
    """D100: exactly the versions `mise prune --tools` deletes: `mise ls
    --prunable` lists them, sparing a version a running program was started
    from as prune does (checked on mise 2026.10.17). Their install folders,
    each a real folder the user owns under ~/.local/share/mise/installs; one
    anywhere else is not measured. No row (None) when mise is absent or
    nothing is prunable. prune also clears each version's download record in
    ~/.cache/mise, which App caches counts."""
    code, doc = mise_prunable(ctx)
    if code == 127:
        return None
    if not isinstance(doc, dict):
        return result(
            "mise-versions", ctx, state="error", note="mise ls --prunable failed"
        )
    top = os.path.join(ctx.home, MISE_INSTALLS)
    items, outside = [], []
    for tool, versions in sorted(doc.items()):
        for v in versions if isinstance(versions, list) else []:
            if not isinstance(v, dict) or v.get("installed") is not True:
                continue
            path = v.get("install_path")
            if not mise_folder(path, top):
                outside.append(str(path))
                continue
            size, _ = walk.offered(path, ctx.foreign)
            items.append({"path": path, "bytes": size or 0,
                          "name": f"{tool}@{v.get('version')}"})  # fmt: skip
    if outside:
        return result("mise-versions", ctx, state="error",
                      note=f"mise lists versions outside {top}: {outside[0]}")  # fmt: skip
    if not items:
        return None
    total = sum(i["bytes"] for i in items)
    n = len(items)
    return result(
        "mise-versions",
        ctx,
        folder=top,
        bytes=total,
        reclaimable=total,
        frees=ctx.frees(top),
        undo="reinstalls on next use",
        items=items,
        qualifier=f"{n} old version{'s' if n != 1 else ''}",
        commands={
            "dry_run": [["mise", "prune", "--dry-run", "--tools"]],
            # --yes: without a terminal mise stops for confirmation (D141)
            "real": [["mise", "prune", "--tools", "--yes"]],
        },
        note=(
            "Versions no config file or running program uses. Omarchy's updates "
            "install new ones and never prune."
        ),
    )


def mise_folder(path, top):
    """A plain absolute path below `top`, a real folder (no symlink) the
    user owns: the only kind the helper measures (D72)."""
    if not isinstance(path, str) or os.path.normpath(path) != path:
        return False
    if not path.startswith(top.rstrip("/") + "/"):
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()


def in_git_work_tree(path, stop, seen=None):
    """Whether a folder from `path`'s up to `stop` holds a .git. `seen`
    remembers each folder's answer: a walk asks for every file in it."""
    seen = {} if seen is None else seen
    d = os.path.dirname(path)
    asked = []
    found = False
    while d.startswith(stop) and len(d) >= len(stop):
        if d in seen:
            found = seen[d]
            break
        asked.append(d)
        if os.path.exists(os.path.join(d, ".git")):
            found = True
            break
        d = os.path.dirname(d)
    for folder in asked:
        seen[folder] = found
    return found


def named_change_times():
    """Under the test suite, the change times a test names
    (WORLDPOINT_TEST_CHANGE_TIMES, {path: seconds}); else None. No test can
    set a file's own change time, and the one its files have is this run's
    clock, never the fixtures' (M123)."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return None
    return json.loads(os.environ.get("WORLDPOINT_TEST_CHANGE_TIMES") or "{}")


def last_changed(path, st, named):
    """When a file last changed in any way (M200): the newest of its
    modification time and its change time. A file unpacked, copied with its
    times, saved with the server's date or moved in keeps an old
    modification time; its change time is when it arrived. Under the test
    suite the change time is the one named for the path, else the
    modification time itself."""
    changed = st.st_ctime if named is None else named.get(path, st.st_mtime)
    return max(st.st_mtime, changed)


def downloads(ctx, protected=()):
    """The files in Downloads nobody has changed for 90 days, whatever their
    size (run 7f, item 32), largest first: never one that arrived or was
    changed since, whatever its own date (last_changed, M200), never one in
    a git work tree, never a protected one. The row's size is what its
    listed files take together, at most DOWNLOADS_MOST of them. No file is
    measured by difference (M132): one file is smaller than what a live
    disk moves by between two passes over it. The first of them get their
    own size on disk instead (own_paths)."""
    top = userdirs.resolve(ctx.home, "DOWNLOAD")
    items = []
    if top is None:
        return result(
            "downloads",
            ctx,
            state="absent",
            bytes=0,
            reclaimable=0,
            note="XDG_DOWNLOAD_DIR is the home folder itself, so there is no Downloads folder.",
        )
    if not os.path.isdir(top):
        return result("downloads", ctx, bytes=0, reclaimable=0, frees=ctx.frees(top))
    w = walk.Walk(ctx.foreign, lambda p: p)
    w.run(top)
    in_git = {}
    named = named_change_times()
    for path, size in sorted(w.sizes.items()):
        try:
            st = os.stat(path, follow_symlinks=False)
        except OSError:
            continue
        # a file that takes no space gives none back (M122)
        if not stat.S_ISREG(st.st_mode) or not size:
            continue
        changed = last_changed(path, st, named)
        if ctx.now - changed < OLD_DOWNLOAD:
            continue
        if in_git_work_tree(path, top, in_git) or touches(path, protected):
            continue
        item = {"path": path, "bytes": size, "modified": int(changed)}
        if filenames.unusual(path):
            # listed, never offered or counted (D114)
            item["unusual"] = True
        items.append(item)
    items.sort(key=lambda i: (-i["bytes"], i["path"]))
    old = [i for i in items if not i.get("unusual")]
    usual = old[:DOWNLOADS_MOST]
    more = len(old) - len(usual)
    odd = [i for i in items if i.get("unusual")][:DOWNLOADS_ODD]
    listed = sorted(usual + odd, key=lambda i: (-i["bytes"], i["path"]))
    total = sum(i["bytes"] for i in usual)
    n = len(usual)
    qualifier = f"{n} old file{'s' if n != 1 else ''}" if n else ""
    note = (
        "Files untouched for 90 days, whatever their size, largest first. The Trash "
        "holds them until emptied."
    )
    if more:
        qualifier = f"{n} largest old files"
        note += f" Only the {n} largest are listed: {more} more old files are not."
    return result(
        "downloads",
        ctx,
        folder=top,
        bytes=total,
        reclaimable=total,
        frees=ctx.frees(top),
        undo="restore from the Trash until it is emptied",
        items=listed,
        qualifier=qualifier,
        more_files=more,
        commands={
            "dry_run": [["ls", "-l", "--", i["path"]] for i in usual],
            "real": [["gio", "trash", "--", i["path"]] for i in usual],
        },
        note=note,
    )


# The Trash's own folders: what was thrown away, and a note of where each
# thing came from. Emptying the Trash empties both, and both stay.
TRASH_HOLDS = ("files", "info")
# its command empties every Trash the desktop knows, and the row measures
# the home Trash alone (M303): whoever asks has to say so
TRASH_NOTE = (
    "Emptying the Trash is final, and it empties the Trash of every other drive that "
    "is plugged in too: ask first. Only the home Trash is this row's size."
)


def trash(ctx):
    """What is in the Trash, never its own folders (M122): an empty Trash
    reads 0 on every filesystem. Emptying it frees what its two folders
    hold; they stay, and on ext4 and xfs each takes 4 KiB for good."""
    top = os.path.join(ctx.home, ".local", "share", "Trash")
    holds = [os.path.join(top, name) for name in TRASH_HOLDS]
    size, bad = 0, []
    for folder in holds:
        part, unreadable = walk.inside(folder, ctx.foreign)
        if part is None:
            return needs_sudo("trash", ctx, frees=ctx.frees(top))
        size += part
        bad += unreadable
    return result(
        "trash",
        ctx,
        folder=top,
        emptied=holds,
        bytes=size,
        reclaimable=size,
        frees=ctx.frees(top),
        undo="none: emptying is final",
        items=[{"path": top, "bytes": size}] if size else [],
        commands={
            "dry_run": [["gio", "list", "trash://"]],
            "real": [["gio", "trash", "--empty"]],
        },
        note=TRASH_NOTE,
        unreadable=bad,
    )


PKG_SUFFIX = re.compile(r"\.pkg\.tar(\.[a-z0-9]+)?(\.sig)?$")


def package_name(filename):
    """'linux-7.2.8-1-x86_64.pkg.tar.zst' → 'linux'; None if not a package."""
    stem = PKG_SUFFIX.sub("", filename)
    if stem == filename:
        return None
    parts = stem.rsplit("-", 3)
    return parts[0] if len(parts) == 4 else None


def pacman_cache(ctx):
    """Reclaimable = every cached version but the newest of each package
    (by modification time; paccache -rk1 compares versions, D23)."""
    top = ctx.path("/var/cache/pacman/pkg")
    shown = "/var/cache/pacman/pkg"
    try:
        names = sorted(os.listdir(top))
    except FileNotFoundError:
        return result(
            "pacman-cache",
            ctx,
            state="absent",
            frees=ctx.frees_system(shown),
        )
    except OSError:
        return needs_sudo("pacman-cache", ctx, frees=ctx.frees_system(shown))
    newest, total, files = {}, 0, []
    for name in names:
        path = os.path.join(top, name)
        try:
            st = os.stat(path, follow_symlinks=False)
        except OSError:
            continue
        size = st.st_blocks * 512
        total += size
        pkg = package_name(name)
        files.append((name, pkg, size, path, st))
        if pkg and not name.endswith(".sig"):
            newest[pkg] = max(newest.get(pkg, (0, "")), (st.st_mtime, name))
    keep = {name for _, name in newest.values()} | {
        name + ".sig" for _, name in newest.values()
    }
    gone = [
        (size, path, st)
        for name, pkg, size, path, st in files
        if pkg and name not in keep
    ]
    reclaimable = sum(size for size, _, _ in gone)
    # the qualifier counts what would go, not what is cached (D62)
    old = sum(1 for _, path, _ in gone if not path.endswith(".sig"))
    return result(
        "pacman-cache",
        ctx,
        folder=shown,
        bytes=total,
        reclaimable=reclaimable,
        frees=ctx.frees_system(shown),
        undo="re-downloads if a downgrade is needed",
        qualifier=f"{old} old version{'s' if old != 1 else ''}" if old else "",
        measure_paths=sorted(path for _, path, _ in gone),
        items=[{"path": shown, "bytes": total}],
        commands={
            "dry_run": [["paccache", "-dk1"]],
            "real": [["sudo", "paccache", "-rk1"]],
        },
        note="omarchy update prunes this itself before its snapshot; cleaning by hand is "
        "for when the update is blocked.",
    )


def docker_running(ctx):
    code, out, _ = ctx.run(["systemctl", "is-active", "docker.service"])
    return code == 0 and out.strip() == "active"


SIZE_RE = re.compile(r"^([\d.]+)\s*([kKMGTP]?)B$")
DECIMAL = {"": 1, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15}


def docker_size(text):
    """Docker prints decimal units ("1.2GB", "512.3MB"); None if unreadable."""
    m = SIZE_RE.match(text.strip().split(" ")[0])
    return int(float(m.group(1)) * DECIMAL[m.group(2)]) if m else None


# The rows of `docker system df` that the row's two commands free (M211):
# `builder prune` the build cache, `image prune -a` the images no container
# uses. Never a volume or a stopped container: no command here removes one.
DOCKER_FREED = ("Images", "Build Cache")
DOCKER_UNDO = (
    "an image from a registry can be pulled again; one built or loaded here is "
    "gone; build cache rebuilds"
)


def docker(ctx, socket="/var/run/docker.sock"):
    data_root = "/var/lib/docker"
    # D52: installed? running? only then readable? The socket is never
    # touched while docker.service is inactive (socket activation would
    # start dockerd), and no row shows unless the daemon already runs.
    if ctx.run(["docker", "--version"])[0] == 127:
        return result("docker", ctx, state="absent")
    if not docker_running(ctx):
        return result(
            "docker", ctx, state="not running", frees=ctx.frees_system(data_root)
        )
    if not os.access(ctx.path(socket), os.R_OK | os.W_OK):
        return needs_sudo(
            "docker",
            ctx,
            frees=ctx.frees_system(data_root),
            note="Its storage driver cannot be read without sudo, so this assumes it frees after updates.",
        )
    code, out, err = ctx.run(["docker", "system", "df", "--format", "json"])
    if code != 0:
        return result("docker", ctx, state="error", note=err.strip()[:200])
    total = reclaim = 0
    for line in out.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        total += docker_size(str(row.get("Size", ""))) or 0
        if row.get("Type") in DOCKER_FREED:
            reclaim += docker_size(str(row.get("Reclaimable", ""))) or 0
    code, driver, _ = ctx.run(["docker", "info", "-f", "{{.Driver}}"])
    btrfs = code == 0 and driver.strip() == "btrfs"
    # The btrfs driver keeps layers as nested subvolumes, which snapshots of @
    # do not include; overlay2 keeps plain files on @. On another disk
    # neither frees anything here (M256).
    where = ctx.frees_system(data_root)
    frees = "now" if btrfs and where != OTHER_DISK else where
    return result(
        "docker",
        ctx,
        # no path of its own to measure: the folder protect.json covers it
        # by (M185)
        folder=data_root,
        bytes=total,
        reclaimable=reclaim,
        frees=frees,
        undo=DOCKER_UNDO,
        # Docker's own figure: its layers map to paths only through its
        # databases, so it is shown, never counted (D75)
        qualifier="reported by Docker",
        reported="docker",
        commands={
            "dry_run": [["docker", "system", "df", "-v"]],
            "real": [
                # --force: each prune asks [y/N] otherwise (D141)
                ["docker", "builder", "prune", "--force"],
                ["docker", "image", "prune", "-a", "--force"],
            ],
        },
    )


# Where Ollama keeps its models: the user's, or the system service's (Arch
# runs it as user ollama with its home in /var/lib/ollama).
OLLAMA_STORES = ("~/.ollama/models", "/var/lib/ollama/.ollama/models",
                 "/var/lib/ollama/models", "/usr/share/ollama/.ollama/models")  # fmt: skip


def ollama_store(ctx):
    for store in OLLAMA_STORES:
        path = (os.path.join(ctx.home, store[2:]) if store.startswith("~/")
                else ctx.path(store))  # fmt: skip
        if os.path.isdir(os.path.join(path, "manifests")):
            return path
    return None


# Ollama's own host and namespace, which a model's name leaves out, and what
# it allows in each part of a name (its types/model/name.go, read on
# 2026-12-23): letters, digits, "_", "-" and ".", beginning with a letter, a
# digit or "_", at most 80; no "." in a namespace; a host at most 350, with
# ":" for its port.
OLLAMA_HOST, OLLAMA_NAMESPACE = "registry.ollama.ai", "library"
OLLAMA_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}")
OLLAMA_NAMESPACE_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,79}")
OLLAMA_HOST_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,349}")


def ollama_name(rel):
    """The name Ollama itself prints for the manifest at manifests/<rel>
    (host, namespace, model, tag), which is the one `ollama rm` takes; None
    for a path that is no name to it. Only its own host and namespace are
    left out (M186): "someuser/llama3:latest" is another model than
    "llama3:latest", and `ollama rm` has no Trash behind it."""
    if len(rel) != 4:
        return None
    host, namespace, model, tag = rel
    fits = (
        OLLAMA_HOST_PART.fullmatch(host),
        OLLAMA_NAMESPACE_PART.fullmatch(namespace),
        OLLAMA_PART.fullmatch(model),
        OLLAMA_PART.fullmatch(tag),
    )
    if not all(fits):
        return None
    name = f"{model}:{tag}"
    if host.lower() != OLLAMA_HOST:
        return f"{host}/{namespace}/{name}"
    return name if namespace.lower() == OLLAMA_NAMESPACE else f"{namespace}/{name}"


def ollama_manifests(store):
    """[(model name or None, manifest path, mtime, {blob paths})] from the
    store's manifests: plain JSON, each listing its config and layer
    digests."""
    top = os.path.join(store, "manifests")
    out = []
    for d, _, names in os.walk(top):
        for n in names:
            path = os.path.join(d, n)
            try:
                st = os.lstat(path)
                with open(path, encoding="utf-8") as f:
                    doc = json.load(f)
            except (OSError, ValueError):
                continue
            digests = [doc.get("config", {}).get("digest")]
            digests += [layer.get("digest") for layer in doc.get("layers") or []]
            blobs = {os.path.join(store, "blobs", dg.replace(":", "-"))
                     for dg in digests if isinstance(dg, str) and dg.startswith("sha256:")}  # fmt: skip
            name = ollama_name(os.path.relpath(path, top).split(os.sep))
            out.append((name, path, st.st_mtime, blobs))
    # by name, then by path: os.walk's order is the directory's
    return sorted(out, key=lambda m: (m[0] or "", m[1]))


# What the row says of its models (M186). Ollama writes a manifest when a
# model is pulled or made and never when it is run: the manifest's age is
# since the pull, and nothing here knows when a model was last used.
OLLAMA_UNDO = "a model from a registry can be pulled again; one you made is gone"
OLLAMA_NOTE = (
    "The age is since the model was pulled or made, the date `ollama list` shows "
    "as modified: Ollama notes that date, never when it is run."
)


def ollama(ctx):
    """D74: models pulled over 60 days ago (their manifest's age, what
    `ollama list` calls modified), and exactly what `ollama rm` deletes:
    their manifests and the blobs no kept model references. A model whose
    manifest is no name to Ollama gets no command and stays, with every
    blob it holds (M186)."""
    store = ollama_store(ctx)
    if store is None:
        return result("ollama", ctx, state="absent")
    models = ollama_manifests(store)
    old = [m for m in models if ctx.now - m[2] >= UNUSED_MODEL]
    stale = [m for m in old if m[0]]
    kept = set().union(*[m[3] for m in models if m not in stale])
    gone = sorted({b for m in stale for b in m[3]} - kept)
    gone_paths = [p for p in gone if os.path.lexists(p)] + sorted(m[1] for m in stale)

    def allocated(path):
        try:
            return os.lstat(path).st_blocks * 512
        except OSError:
            return 0

    every = set().union(*[m[3] for m in models]) if models else set()
    n = len(stale)
    # listed, never offered or counted (D114): `unusual`, with no name
    items = [{"name": m[0] or "", "path": m[1], "pulled_days": int((ctx.now - m[2]) // DAY),
              **({} if m[0] else {"unusual": True})}
             for m in stale + [m for m in old if not m[0]]]  # fmt: skip
    return result(
        "ollama",
        ctx,
        folder=store,
        bytes=sum(allocated(b) for b in every),
        reclaimable=sum(allocated(p) for p in gone_paths),
        frees=ctx.frees(store),
        undo=OLLAMA_UNDO,
        items=items,
        qualifier=f"{n} pulled over 60 days ago" if n else "",
        measure_paths=gone_paths,
        commands={
            "dry_run": [["ollama", "list"]],
            "real": [["ollama", "rm", "--", m[0]] for m in stale],
        },
        note=OLLAMA_NOTE,
    )


JOURNAL_RE = re.compile(r"take up ([\d.]+)([BKMGT])")
BINARY = {"B": 1, "K": 1024, "M": MIB, "G": GIB, "T": 1024 * GIB}


def journal(ctx):
    code, out, err = ctx.run(["journalctl", "--disk-usage"])
    m = JOURNAL_RE.search(out)
    if code != 0 or not m:
        return needs_sudo(
            "journal",
            ctx,
            frees=ctx.frees_system("/var/log/journal"),
            # journalctl's own words, not Worldpoint's
            note=(err or out).strip()[:200],
            note_from="tool",
        )
    size = int(float(m.group(1)) * BINARY[m.group(2)])
    # the files journald itself removes (D106); none known when one could
    # not be read
    gone, unreadable = journals.vacuumed(ctx.path("/var/log/journal"), JOURNAL_KEEP)
    if unreadable:
        gone = []
    return result(
        "journal",
        ctx,
        folder="/var/log/journal",
        bytes=size,
        reclaimable=sum(allocated(p) for p in gone)
        if gone
        else max(0, size - JOURNAL_KEEP),
        frees=ctx.frees_system("/var/log/journal"),
        undo="none: old logs are gone",
        measure_paths=gone,
        commands={
            "dry_run": [["journalctl", "--disk-usage"]],
            "real": [["sudo", "journalctl", "--vacuum-size=500M"]],
        },
    )


def allocated(path):
    try:
        return os.lstat(path).st_blocks * 512
    except OSError:
        return 0


def snapper_layout(ctx):
    """(standard, limit): standard is snapper's root config for / on a btrfs
    root with its snapshots at /.snapshots (D54), read without root; the
    helper checks it again as root. limit is NUMBER_LIMIT ("" if unset)."""
    root = ctx.root_mount
    try:
        with open(ctx.path("/etc/snapper/configs/root"), encoding="utf-8") as f:
            conf = f.read()
    except OSError:
        return False, ""
    m = re.search(r'^\s*NUMBER_LIMIT="(\d+)', conf, re.MULTILINE)
    standard = (
        root is not None
        and root["fstype"] == "btrfs"
        and re.search(r'^SUBVOLUME="/"$', conf, re.MULTILINE) is not None
        and re.search(r'^FSTYPE="btrfs"$', conf, re.MULTILINE) is not None
        and os.path.isdir(ctx.path("/.snapshots"))
    )
    return standard, m.group(1) if m else ""


SNAPPER_LIST = ["sudo", "snapper", "-c", "root", "--csvout", "list", "--columns",
                "number,cleanup,date"]  # fmt: skip
# What deleting every snapshot would free is the root helper's figure and no
# one else's (M304): /.snapshots is root-only, and the two totals it comes
# from are never handed to a reader to subtract. Unmeasured, the row says so
# and names what measures it.
SNAPSHOTS_UNMEASURED = (
    "What deleting every snapshot would free is not measured: Worldpoint measures "
    'it once exact sizes are on ("Turn on exact sizes" on the card\'s Ask page, '
    "which asks for the password once)."
)


def snapshots_note(size=None, reading=None):
    """The Snapshots row's note (M304): the engine's own figure, quoted, or
    that there is none yet. `reading`: how the row reads where it is shown
    beside Usage's split (D83); else the size's own."""
    if size is None:
        return (
            "Their space is inside the Used view's remainder. "
            f"{SNAPSHOTS_UNMEASURED} Deleting a snapshot follows the cleanup "
            "skill's rule 6."
        )
    return (
        "Rollback points for omarchy update, measured with compsize: deleting "
        f"them all would free {reading or units.reading(size)} ({size:,} B). "
        "Omarchy removes old ones itself, and Worldpoint never offers to delete "
        "one (the cleanup skill's rule 6)."
    )


def snapshots(ctx, measured=None):
    """Snapper's rollback points. With the root helper's measurement (D53):
    exact, in their own group, never in the reclaimable total (D54).
    Without it: "?" under Needs sudo on the standard layout, no row on any
    other (no btrfs root, no snapper, another layout)."""
    standard, limit = snapper_layout(ctx)
    if not standard:
        return result("snapshots", ctx, state="absent")
    if measured and measured.get("state") == "ok":
        size = measured["only_bytes"]
        return result(
            "snapshots",
            ctx,
            bytes=size,
            reclaimable=size,
            # the root helper's compsize difference (D53)
            exact=True,
            frees="rollback",
            undo="none: an update can no longer be rolled back to it",
            qualifier=f"{measured['snapshots']} kept for rollback",
            commands={"dry_run": [SNAPPER_LIST], "real": []},
            note=snapshots_note(size),
        )
    return needs_sudo(
        "snapshots",
        ctx,
        qualifier=f"{limit} kept for rollback" if limit else "",
        commands={"dry_run": [SNAPPER_LIST], "real": []},
        note=snapshots_note(),
    )


def coredumps(ctx):
    """Shown, never offered: systemd ages them out, and Omarchy's crash
    diagnosis reads them (D24). The report shows their size (D104): exact on
    ext4 from the walk, on btrfs once the helper measured the dump files
    (size_bytes); None until then, never 0 while they exist."""
    top = ctx.path("/var/lib/systemd/coredump")
    # the dumps, never the folder's own blocks (M122)
    size, _ = walk.inside(top, ctx.foreign)
    if size is None:
        return needs_sudo(
            "coredumps",
            ctx,
            frees=ctx.frees_system("/var/lib/systemd/coredump"),
        )
    try:
        dumps = sorted(os.path.join(top, n) for n in os.listdir(top))
    except OSError:
        dumps = []
    dumps = [p for p in dumps if os.path.isfile(p) and not os.path.islink(p)]
    return result(
        "coredumps",
        ctx,
        bytes=size,
        reclaimable=0,
        frees=ctx.frees_system("/var/lib/systemd/coredump"),
        undo="",
        note="Keep: Omarchy's crash diagnosis reads them, and systemd removes old ones itself.",
        measure_paths=dumps,
        size_bytes=0 if not size else None,
    )


def paths_of(c):
    """The paths a row frees: its own list, else its items' paths."""
    return c.get("measure_paths") or [
        i["path"]
        for i in c.get("items") or []
        if i.get("path") and not i.get("unusual")
    ]


def own_paths(c):
    """The row's paths whose own size on disk is measured one by one (M132),
    in the row's order: only a path the row frees, never an unusual name."""
    most = OWN_MOST.get(c["id"], 0)
    frees = set(paths_of(c))
    listed = [i.get("path") for i in c.get("items") or [] if not i.get("unusual")]
    return [p for p in listed if p in frees][:most]


# Rows measured by path, with the helper on btrfs or natively on ext4 (D69,
# D76); Docker reports its own figure (D75)
MEASURED = ("app-caches", "aur-cache", "downloads", "trash", "pacman-cache", "journal",
            "ollama", "mise-versions", "npm-cache", "bun-cache", "go-modules",
            "rust-toolchains", "cargo-registry", "electron-caches")  # fmt: skip
# Rows shown, never offered: only their own size is measured (D104)
KEPT = ("coredumps",)


def settle(cats, ctx):
    """No estimate is ever shown (D78): on ext4 every measured row is the
    exact bytes deleting its paths frees (D76); everywhere else a row is
    exact only once the helper has measured it (apply_exact)."""
    for c in cats:
        if c["state"] != "ok" or c["id"] == "snapshots":
            continue
        if c["id"] in KEPT and ctx.fstype == "ext4":
            # no compression, no shared extents: the walk's size is exact
            c["size_bytes"] = c["bytes"]
        if not c["reclaimable"]:
            c["exact"] = True
            continue
        c["exact"] = False
        # a tool reports space its paths were not found for (an unreadable
        # folder lists none): not measured, never an exact 0
        # the folders a row empties and leaves in place (the Trash's): what
        # is in them, never their own blocks (M122)
        emptied = c.get("emptied") or []
        paths = emptied or paths_of(c)
        if ctx.fstype == "ext4" and c["id"] in MEASURED and paths:
            freed, unreadable = walk.contained(paths, ctx.foreign, bool(emptied))
            if not unreadable:
                c.update(reclaimable=freed, exact=True,
                         measured="native")  # fmt: skip
                settle_each(c, ctx)
                settle_own(c)
    return cats


def settle_own(c):
    """On ext4, a path's own size on disk is what the walk counted for it
    (M132): no compression and no shared extents to see past."""
    own = set(own_paths(c))
    for item in c["items"]:
        if item.get("path") in own and units.whole(item.get("bytes"), 0):
            item["own_bytes"] = item["bytes"]


def settle_each(c, ctx):
    """On ext4, each offered folder alone, as the whole row (D99)."""
    for item in c["items"]:
        if item.get("path") in c["each"]:
            freed, unreadable = walk.contained([item["path"]], ctx.foreign)
            if not unreadable:
                item["frees_bytes"] = freed


def apply_exact(cats, exact):
    """The measure helper's exact bytes on the rows it measured (D69, D70):
    what deleting the row frees now, or, for a row that frees after updates,
    what it frees once the snapshots rotate. A row it refused, or did not
    measure, stays not measured (D78)."""
    if not exact or exact.get("state") != "ok":
        return cats
    for c in cats:
        e = exact["categories"].get(c["id"])
        if not e or e.get("state") != "ok" or c["state"] != "ok":
            continue
        if c["id"] in KEPT:
            c["size_bytes"] = e.get("size_bytes")
            continue
        if moved(c, e):
            continue
        c.update(reclaimable=frees_of(c, e), exact=True,
                 measured="helper", now_bytes=e["now_bytes"])  # fmt: skip
        for item in c["items"]:
            one = (e.get("each") or {}).get(item.get("path"))
            own = (e.get("own") or {}).get(item.get("path"))
            if one is not None and not above_own(frees_of(c, one), own):
                item["frees_bytes"] = frees_of(c, one)
            if own is not None:
                # its own size on disk: never what deleting it frees (M132)
                item["own_bytes"] = own
    return cats


def above_own(frees, own):
    """Deleting a path cannot free more than the path holds: a figure above
    its own size is the disk moving between the two passes it is a
    difference of (M136). It is left not measured, never cut down to the
    size: the next measurement settles it. With no own size there is
    nothing to hold it against. Above by more than half of what the size
    is read to, that is (M297): a live disk moves a little under every
    measurement, and a folder nothing else shares frees exactly what it
    holds, so with no slack any shrink at all dropped its figure. Never by
    more than the size itself: a folder that holds nothing frees nothing."""
    return own is not None and frees > own + min(units.read_to(own) // 2, own)


# A row is read in tenths of a GiB. A figure that stands above what the
# row's paths hold by less than half of one moves no shown figure by more
# than a tenth: a live disk moves a little under every measurement (M257).
ROW_SLACK = GIB // 20


def moved(c, e):
    """Whether the disk moved under a row's measurement (M257). What a row
    frees is the disk's total minus a later pass without the row: data
    removed anywhere else between the two counts as the row's. A row cannot
    free more than its paths hold, so a figure above that, by more than the
    card can show, is not the row's: the row is left not measured, never
    cut down (M136). With no own size there is nothing to hold it against.
    Never above by more than the paths hold themselves (M301): a plan reads
    a row under 1 GiB in MiB, and with the whole slack a Trash holding
    100 KiB read "It frees 50 MiB"."""
    own = e.get("own_bytes")
    if own is None:
        return False
    return max(e["now_bytes"], frees_of(c, e)) > own + min(ROW_SLACK, own)


def frees_of(c, e):
    """The helper's figure the row shows: what it frees once the snapshots
    rotate for a row that frees after updates (D70), else what it frees now."""
    after = c["frees"] == "after updates" and e.get("after_bytes") is not None
    return e["after_bytes"] if after else e["now_bytes"]


# Every category's id and label, in scan order: a scanner that raises keeps its
# label on the card (D62).
LABELS = (
    ("app-caches", "App caches"),
    ("aur-cache", "AUR build cache"),
    ("mise-versions", "Old mise versions"),
    ("npm-cache", "npm cache"),
    ("pnpm-store", "pnpm store"),
    ("bun-cache", "Bun cache"),
    ("go-modules", "Go module cache"),
    ("rust-toolchains", "Rust toolchains"),
    ("cargo-registry", "Cargo registry cache"),
    ("electron-caches", "App caches in ~/.config"),
    ("downloads", "Downloads"),
    ("trash", "Trash"),
    ("pacman-cache", "Package cache"),
    ("docker", "Docker images and build cache"),
    ("ollama", "Ollama models"),
    ("journal", "System logs"),
    ("snapshots", "Snapshots"),
    ("coredumps", "Core dumps"),
)


def within(path, top):
    """Whether `path` is `top` or inside it."""
    top = top.rstrip("/") or "/"
    return path == top or path.startswith(top if top == "/" else top + "/")


def spelled(path):
    """An absolute path with nothing in it that is only spelling: no `//`,
    no `/./`, no `..`, no `/` at its end."""
    return "/" + os.path.normpath(path).lstrip("/")


def spellings(path):
    """The paths `path` is compared as (M185): as it is written, cleaned of
    its spelling, and where it really leads, every link followed. `..`
    after a link leads one way by the text and another on the disk: both.
    One path when they are all the same."""
    out = [spelled(path)]
    for said in dict.fromkeys((path, out[0])):
        real = os.path.realpath(said)
        if real not in out:
            out.append(real)
    return out


def every_spelling(entries):
    """protect.json's entries as the paths they protect (M185): each under
    all its spellings, and an entry that ends in a space or a tab also
    without it: a slip far more often than a name, and a name Linux allows,
    so both are protected. Raises ValueError for an entry no file name can
    hold."""
    out = []
    for entry in entries:
        for said in dict.fromkeys((entry, entry.rstrip())):
            out += [form for form in spellings(said) if form not in out]
    return out


def touches(path, protected):
    """Whether offering `path` could touch a protected path: it is one, lies
    inside one, or holds one (a folder goes whole). A text compare alone
    protects nothing behind a link (M185): `path` is taken under all its
    spellings, as protect.json's entries are when they are read."""
    if not protected:
        return False
    forms = spellings(path)
    return any(within(f, p) or within(p, f) for f in forms for p in protected)


PROTECTED_NOTE = "Holds a path you protected in protect.json: not offered."


def protect(cats, ctx, protected):
    """protect.json covers every row, not Downloads alone: a row any of whose
    paths touches a protected path, or whose own folder lies inside one, is
    not offered at all: no size, no items, no command. (App caches and the
    Downloads list leave out the one folder or file instead, as they scan.)
    Coarse on purpose: a path the user protected must never be in an offer."""
    out = []
    # "/" protects everything: what an unreadable protect.json stands for
    everything = "/" in protected
    for c in cats:
        paths = [*paths_of(c), *(c.get("each") or [])]
        folder = c.get("folder") or ""
        inside = bool(folder) and any(
            within(f, p) for f in spellings(folder) for p in protected
        )
        # a row whose figure is its tool's own names no path (Docker's,
        # D75): its data folder stands for all of it, so a protected path
        # inside that folder takes the row out too (M185)
        if folder and c.get("reported"):
            paths.append(folder)
        if everything or inside or any(touches(p, protected) for p in paths):
            c = result(c["id"], ctx, state="protected", note=PROTECTED_NOTE,
                       measured_at=c.get("measured_at", ctx.now))  # fmt: skip
        out.append(c)
    return out


def off_this_disk(cats, ctx):
    """M256: a row whose folder is on another disk (its `frees` said so as
    it was scanned) is not offered: it keeps its folder and says why. A row
    with nothing there stays absent."""
    out = []
    for c in cats:
        if c["frees"] != OTHER_DISK:
            out.append(c)
        elif c["state"] == "absent":
            out.append({**c, "frees": "n/a"})
        else:
            out.append(result(c["id"], ctx, state=OTHER_DISK, note=OTHER_DISK_NOTE,
                              folder=c.get("folder") or "",
                              measured_at=c.get("measured_at", ctx.now)))  # fmt: skip
    return out


def scan_all(ctx, protected=(), only=None):
    """Every category, in the blueprint's order; one failing never stops the
    rest. `protected`: protect.json's paths, kept out of every row. `only`:
    the ids to scan, for a row measured again between two scans (M90)."""
    out = []
    ctx.protected = tuple(protected)
    scanners = (
        app_caches,
        aur_cache,
        mise_versions,
        *devcaches.DEV_SCANNERS,
        devcaches.electron_caches,
        lambda c: downloads(c, protected),
        trash,
        pacman_cache,
        docker,
        ollama,
        journal,
        snapshots,
        coredumps,
    )
    for (cid, _), scan in zip(LABELS, scanners, strict=True):
        if only is not None and cid not in only:
            continue
        try:
            row = scan(ctx)
        except (OSError, ValueError) as e:
            row = result(cid, ctx, state="error", note=str(e)[:200])
        # a scanner with nothing to say has no row (mise absent, D100)
        if row is not None:
            out.append(row)
    return protect(off_this_disk(out, ctx), ctx, ctx.protected)
