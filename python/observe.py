"""observe.py: what a ledger tick reads from the system (M154). Read only.

The clocks; every process's CPU time and, for the user's own, the bytes it
moved; the compositor's windows; which agent stores changed (modification
times only: no store is ever opened, read or queried); the Pause file.

Under the test suite (WORLDPOINT_TESTING=1, M123) nothing here reads the
real computer: processes come only from WORLDPOINT_TEST_PROC (a made-up
/proc), whose account the laptop is only from WORLDPOINT_TEST_UID, the
windows and the compositor's version only from WORLDPOINT_TEST_HYPR (a
JSON file), and the stores only under the test's HOME; with none named
there are none.
"""

import json
import os
import re
import socket
import time

TESTING = os.environ.get("WORLDPOINT_TESTING") == "1"
HERE = os.path.dirname(os.path.abspath(__file__))

# The desktop's own parts are never busy (plan §2.4): the compositor, the
# shell (Worldpoint inside it), audio, Xwayland, the D-Bus broker and the
# user's systemd, by their process names; and everything in the session's
# own slice, where Omarchy runs the compositor and the shell's helpers.
DESKTOP = frozenset(
    ["hyprland", "quickshell", "qs", "pipewire", "pipewire-pulse", "wireplumber",
     "xwayland", "dbus-broker", "dbus-broker-lau", "dbus-daemon", "systemd"]
)  # fmt: skip
SHELLS = frozenset(["quickshell", "qs"])
TERMINALS = frozenset(
    ["foot", "alacritty", "kitty", "ghostty", "wezterm", "wezterm-gui", "konsole",
     "gnome-terminal-", "tilix", "xfce4-terminal", "st", "blackbox", "warp", "ptyxis"]
)  # fmt: skip
SESSION_SLICE = "/session.slice/"
# A container's processes (plan §12.1): not this laptop's agents or apps,
# whatever they are called; their work here is System's. Docker, Podman,
# containerd, LXC and systemd-nspawn, by the cgroups they make.
CONTAINER = re.compile(
    r"/(?:docker|libpod|cri-containerd|containerd|lxc)[-./]|/machine\.slice/"
)
# Another account's processes (M239): /proc lists everybody's, and so does
# the tick. They are not this account's agents or apps either, whatever
# they are called; their work here is System's. By the slice systemd keeps
# each account's sessions and units in, which every process says of itself.
ACCOUNT_SLICE = re.compile(r"/user-(\d+)\.slice/")

# Tier 1 (plan §12.1): agents whose own store says when they work. Each:
# its key (the row it is credited to), the process names it runs as, and
# where its store is: (the variable that moves it, the default under HOME,
# what to add to the variable's folder). Read from Omarchy's own agents
# panel (shell/plugins/agents/collectors.py), which counts the same stores.
STORES = (
    ("claude", ("claude",), (("CLAUDE_CONFIG_DIR", ".claude", "projects"),)),
    ("codex", ("codex",), (("CODEX_HOME", ".codex", "sessions"),
                           ("CODEX_HOME", ".codex", "archived_sessions"))),
    ("opencode", ("opencode",), ()),  # its database: opencode_paths
    ("pi", ("pi",), (("PI_CODING_AGENT_DIR", ".pi/agent", "sessions"),
                     ("PI_CODING_AGENT_SESSION_DIR", ".pi/agent/sessions", ""))),
    ("omp", ("omp",), (("", ".omp/agent", "sessions"),)),
    ("gemini", ("gemini",), (("", ".gemini/tmp", ""),)),
    ("kimchi", ("kimchi",), (("KIMCHI_CODING_AGENT_DIR", ".config/kimchi/harness", "sessions"),)),
    ("dsh", ("dsh",), (("DSH_HOME", ".dsh", "sessions"),)),
    ("minimax", ("minimax", "mcode", "mavis"), (("MINIMAX_DATA_DIR", ".minimax", "v2/sessions"),
                                                ("MAVIS_DATA_DIR", ".minimax", "v2/sessions"))),
)  # fmt: skip
TIER1 = {key: names for key, names, _ in STORES}
# pi's and Oh My Pi's profiles each keep their own sessions, as Omarchy's
# panel finds them (a profile's settings.json is never read: plan §12.1)
PROFILES = {"pi": ".pi/profiles", "omp": ".omp/profiles"}
# Tier 2 (plan §12.1): agents with no store to watch. Their own processes'
# bytes are recorded beside tier 1's, never counted: switched on only once
# the byte signal agrees with the store signal on 95 % of minutes (run 8b).
TIER2 = {
    "copilot": ("copilot",), "crush": ("crush",), "grok": ("grok",),
    # Omarchy launches Antigravity's CLI as `agy` (run 8b-1)
    "antigravity": ("antigravity", "agy"), "ori": ("ori",), "kimi": ("kimi",),
    "hermes": ("hermes",), "muse": ("muse",), "cursor-agent": ("cursor-agent",),
    "qwen": ("qwen",), "aider": ("aider",),
}  # fmt: skip
AGENT_NAMES = {n: key for key, names in {**TIER1, **TIER2}.items() for n in names}
# a script run by an interpreter is named by its file (node .../gemini)
INTERPRETERS = frozenset(["node", "bun", "deno", "python", "python3"])
PIDS_CAP = 8192
STORE_FILES_CAP = 20000

_ALIASES = os.path.join(HERE, os.pardir, "js", "browser_aliases.json")
try:
    with open(_ALIASES) as _f:
        BROWSER_ALIASES = json.load(_f)
except (OSError, ValueError):
    BROWSER_ALIASES = {}
# the tracker's Model.canonicalApp, so a window's busy time lands on its row
WEB_APP_RE = re.compile(
    r"^((?:chrome|chromium|brave|msedge|vivaldi)-([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?))"
    r"(__.*-(?:Default|Profile_[0-9]+))?$",
    re.IGNORECASE,
)


def canonical_app(name):
    key = str(name or "")
    if key in BROWSER_ALIASES:
        return BROWSER_ALIASES[key]
    m = WEB_APP_RE.match(key)
    if m and m.group(3):
        return m.group(1)
    return key


def plain_key(text, cap=128):
    """A name from the system as a key: its unseen characters dropped, cut."""
    return "".join(c for c in str(text) if c.isprintable())[:cap]


# ---- clocks -------------------------------------------------------------------


def read_text(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return default


def boot_time():
    for line in read_text("/proc/stat").splitlines():
        if line.startswith("btime "):
            return int(line.split()[1])
    return 0


def clocks(given=None):
    """Wall, boot (runs through suspend) and monotonic (does not) seconds,
    and which boot. A test names them all (WORLDPOINT_TESTING=1)."""
    if TESTING:
        return dict(given or {})
    return {
        "wall": time.time(),
        "boot": time.clock_gettime(time.CLOCK_BOOTTIME),
        "mono": time.clock_gettime(time.CLOCK_MONOTONIC),
        "boot_id": read_text("/proc/sys/kernel/random/boot_id").strip(),
        "btime": boot_time(),
    }


# ---- processes ----------------------------------------------------------------


def proc_root():
    if TESTING:
        return os.environ.get("WORLDPOINT_TEST_PROC") or None
    return "/proc"


def clock_ticks():
    try:
        return os.sysconf("SC_CLK_TCK")
    except (ValueError, OSError):
        return 100


def own_uid():
    """The number of the account the tick runs as. Under the test suite the
    one the test names (WORLDPOINT_TEST_UID), never the test runner's own;
    with none named, no account is this one (M123)."""
    if TESTING:
        named = os.environ.get("WORLDPOINT_TEST_UID", "")
        return int(named) if named.isdigit() else None
    return os.getuid()


def another_account(cgroup):
    """Whether a process is in another account's slice (M239)."""
    m = ACCOUNT_SLICE.search(cgroup)
    return bool(m) and int(m.group(1)) != own_uid()


def parse_stat(text):
    """(comm, ppid, cpu ticks, start ticks) from /proc/<pid>/stat."""
    close = text.rindex(")")
    comm = text[text.index("(") + 1 : close]
    f = text[close + 2 :].split()
    return comm, int(f[1]), int(f[11]) + int(f[12]), int(f[19])


def parse_io(text):
    """Bytes read and written through any call (sockets and pipes too)."""
    seen = {}
    for line in text.splitlines():
        k, _, v = line.partition(":")
        if k in ("rchar", "wchar"):
            seen[k] = int(v)
    return seen.get("rchar", 0) + seen.get("wchar", 0) if seen else None


def argv_name(root, pid):
    raw = read_text(f"{root}/{pid}/cmdline")
    parts = [p for p in raw.split("\0") if p]
    if not parts:
        return ""
    first = os.path.basename(parts[0])
    if first.split(".")[0] in INTERPRETERS and len(parts) > 1:
        return os.path.basename(parts[1])
    return first


def processes():
    """{pid: {comm, ppid, cpu (ticks), start, io (bytes, own only), cgroup,
    name (argv[0]'s file, or the script's for an interpreter)}}."""
    root = proc_root()
    if not root:
        return {}
    try:
        pids = [int(d) for d in os.listdir(root) if d.isdigit()][:PIDS_CAP]
    except OSError:
        return {}
    out = {}
    for pid in pids:
        try:
            comm, ppid, cpu, start = parse_stat(read_text(f"{root}/{pid}/stat"))
        except (ValueError, IndexError):
            continue
        io = parse_io(read_text(f"{root}/{pid}/io"))
        cgroup = read_text(f"{root}/{pid}/cgroup").strip().split("::")[-1]
        out[pid] = {"comm": comm, "ppid": ppid, "cpu": cpu, "start": start, "io": io,
                    "cgroup": cgroup, "name": argv_name(root, pid)}  # fmt: skip
    return out


def agent_of(p):
    """The agent a process is, by its name or its script's, or ""."""
    for word in (p["comm"].lower(), p.get("name", "").lower()):
        if word in AGENT_NAMES:
            return AGENT_NAMES[word]
    return ""


def unit_key(cgroup):
    """A process's systemd user unit, cleaned to a key; "" outside one."""
    parts = [p for p in cgroup.split("/") if p.endswith((".service", ".scope"))]
    if "/user@" not in cgroup or not parts:
        return ""
    unit = re.sub(r"\.(service|scope)$", "", parts[-1])
    unit = re.sub(r"@.*$", "", unit)
    unit = re.sub(r"^app-", "", unit)
    # app-<launcher>-<app id>-<random>.scope: the app id
    unit = re.sub(r"-[0-9a-f]{6,}$|-[0-9]+$", "", unit)
    unit = re.sub(r"^(?:Hyprland|uwsm|graphical|flatpak)-", "", unit)
    return unit


def origin(pid, procs, windows):
    """Who a process's work is credited to (plan §2.4): the first known owner
    up its parents: an agent, or a window's app (a terminal: "terminal"); a
    desktop part none; then its user unit; else "system". A container's and
    another account's: "system" before any of that. None: never busy."""
    p = procs.get(pid)
    if p is None or p["comm"].lower() in DESKTOP:
        return None
    if CONTAINER.search(p["cgroup"]) or another_account(p["cgroup"]):
        return "system"
    seen, cur = 0, pid
    while cur in procs and seen < 64:
        q = procs[cur]
        agent = agent_of(q)
        if agent:
            return agent
        if cur in windows:
            cls = windows[cur]
            if (
                q["comm"].lower() in TERMINALS
                or cls.lower().split(".")[-1] in TERMINALS
            ):
                return "terminal"
            return canonical_app(cls)
        if q["comm"].lower() in SHELLS:
            return None
        cur, seen = q["ppid"], seen + 1
    if SESSION_SLICE in p["cgroup"]:
        return None
    unit = unit_key(p["cgroup"])
    if unit:
        if unit.lower() in TERMINALS:
            return "terminal"
        return plain_key(canonical_app(unit.lower()))
    return "system"


def counters(procs):
    """{pid: [start, cpu ticks, bytes or -1]}: what the next tick compares."""
    return {str(pid): [p["start"], p["cpu"], -1 if p["io"] is None else p["io"]]
            for pid, p in procs.items()}  # fmt: skip


def busy_programs(procs, before, windows, awake_s):
    """[[name, cpu_s, bytes], ...] per program since the last tick, scaled to
    one minute of awake time; desktop parts left out. And {agent: bytes} of
    every agent's own processes (tier 1 and tier 2), for the evidence."""
    hz = clock_ticks()
    scale = 60.0 / max(60.0, awake_s)
    by, agent_bytes = {}, {}
    for pid, p in procs.items():
        was = before.get(str(pid))
        if not was or was[0] != p["start"]:
            continue
        cpu = max(0, p["cpu"] - was[1]) / hz
        moved = 0 if p["io"] is None or was[2] < 0 else max(0, p["io"] - was[2])
        if cpu <= 0 and moved <= 0:
            continue
        name = origin(pid, procs, windows)
        if name is None:
            continue
        e = by.setdefault(name, [0.0, 0])
        e[0] += cpu
        e[1] += moved
        agent = agent_of(p)
        if agent and not another_account(p["cgroup"]):
            agent_bytes[agent] = agent_bytes.get(agent, 0) + moved
    out = [[n, v[0] * scale, int(v[1] * scale)] for n, v in by.items()]
    return out, {a: int(b * scale) for a, b in agent_bytes.items()}


# ---- the compositor -------------------------------------------------------------


def hypr_request(what):
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    run = os.environ.get("XDG_RUNTIME_DIR", "")
    if not sig or not run:
        return None
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(2)
            s.connect(f"{run}/hypr/{sig}/.socket.sock")
            s.sendall(("j/" + what).encode())
            buf = b""
            while chunk := s.recv(65536):
                buf += chunk
        return json.loads(buf)
    except (OSError, ValueError):
        return None


def test_hypr():
    path = os.environ.get("WORLDPOINT_TEST_HYPR")
    if not path:
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def windows():
    """{window's pid: its class}: whose app a process's work is."""
    doc = test_hypr().get("clients") if TESTING else hypr_request("clients")
    out = {}
    for c in doc or []:
        if isinstance(c, dict) and isinstance(c.get("pid"), int) and c.get("class"):
            out[c["pid"]] = str(c["class"])
    return out


# ext_idle_notifier_v1 version 2, the input-only notification Quickshell's
# IdleMonitor asks for with respectInhibitors false (plan §11): Hyprland has
# it from v0.50.0. Below that, or on another compositor, Quickshell falls
# back to an idle that inhibitors hide, and only logs a warning.
INPUT_ONLY_SINCE = (0, 50, 0)


def version_tuple(text):
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", str(text or ""))
    return tuple(int(x) for x in m.groups()) if m else None


def input_only():
    """True when the idle monitor sees input alone; False when it cannot."""
    doc = (
        test_hypr().get("version")
        if TESTING
        else (hypr_request("version") or {}).get("version")
    )
    v = version_tuple(doc)
    return v is not None and v >= INPUT_ONLY_SINCE


# ---- agent stores ---------------------------------------------------------------


def environ_value(pid, name):
    """One variable from a process's own environment; nothing else is kept."""
    root = proc_root()
    if not root or not name:
        return ""
    raw = read_text(f"{root}/{pid}/environ")
    prefix = name + "="
    for item in raw.split("\0"):
        if item.startswith(prefix):
            return item[len(prefix) :].strip()
    return ""


def moved_to(agent, var, running, env):
    """The folders a variable names for an agent: each running agent's own
    environment first, then this one's."""
    if not var:
        return []
    values = [environ_value(pid, var) for pid in running.get(agent, [])]
    values.append(env.get(var, "").strip())
    return list(dict.fromkeys(v for v in values if v))


def opencode_paths(home, running, env):
    """OpenCode's database and its write-ahead log (as Omarchy's panel finds
    them: OPENCODE_DB, relative to the data folder; else opencode.db there)."""
    data = os.path.join(
        env.get("XDG_DATA_HOME") or os.path.join(home, ".local/share"), "opencode"
    )
    named = moved_to("opencode", "OPENCODE_DB", running, env)
    # opencode-v2.db: the one older install channel's name, as Omarchy's panel
    dbs = [os.path.join(data, os.path.expanduser(v)) for v in named] or [
        os.path.join(data, "opencode.db"),
        os.path.join(data, "opencode-v2.db"),
    ]
    return [p for db in dbs for p in (db, db + "-wal")]


def profile_sessions(folder):
    """Each profile's sessions folder under `folder`, by name only."""
    try:
        with os.scandir(folder) as it:
            names = sorted(e.name for e in it if e.is_dir(follow_symlinks=False))
    except OSError:
        return []
    return [os.path.join(folder, n, "agent", "sessions") for n in names]


def store_paths(home, procs, env=None):
    """{agent: [paths]}: where each tier-1 agent's store is. A running
    agent's own environment names a moved store; else this one's; else the
    default under HOME (plan §12.1)."""
    env = os.environ if env is None else env
    running = {}
    for pid, p in procs.items():
        agent = agent_of(p)
        if agent in TIER1:
            running.setdefault(agent, []).append(pid)
    out = {}
    for agent, _, places in STORES:
        if agent == "opencode":
            out[agent] = opencode_paths(home, running, env)
            continue
        paths = []
        for var, default, tail in places:
            bases = [os.path.expanduser(v) for v in moved_to(agent, var, running, env)]
            for base in bases or [os.path.join(home, default)]:
                paths.append(os.path.join(base, tail) if tail else base)
        if agent in PROFILES:
            paths += profile_sessions(os.path.join(home, PROFILES[agent]))
        out[agent] = list(dict.fromkeys(paths))
    return out


def changes_since(paths, since, cap=STORE_FILES_CAP):
    """(the modification times after `since` of the files at or under the
    paths, whether the walk stopped at `cap` files with folders left).
    Only stat: nothing is opened."""
    found, seen = [], 0
    stack = list(paths)
    while stack and seen < cap:
        path = stack.pop()
        try:
            st = os.stat(path, follow_symlinks=False)
        except OSError:
            continue
        if os.path.isdir(path) and not os.path.islink(path):
            try:
                with os.scandir(path) as it:
                    for entry in it:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            seen += 1
                            try:
                                m = entry.stat(follow_symlinks=False).st_mtime
                            except OSError:
                                continue
                            if m > since:
                                found.append(m)
            except OSError:
                continue
        elif st.st_mtime > since:
            found.append(st.st_mtime)
    return found, bool(stack)


def store_changes(home, procs, since):
    """({agent: [modification times after `since`]} for each store, the
    agents whose store is over STORE_FILES_CAP files: walked in part, so
    some of their work may be missed; health says so, run 8b-1)."""
    out, capped = {}, set()
    for agent, paths in store_paths(home, procs).items():
        times, cut = changes_since(paths, since)
        if times:
            out[agent] = times
        if cut:
            capped.add(agent)
    return out, capped


# ---- Pause ------------------------------------------------------------------------

# The switch's own file in the Time folder. It is how the computer is set,
# not something recorded (M187): Delete my history leaves it while it is
# on, and a backup neither takes it nor brings one back.
PAUSE = "pause.json"


def paused_now(path, now):
    """Whether Pause is on at `now`: set, begun and not yet over."""
    held = pause(path)
    return bool(
        held and held["since"] <= now and (held["until"] is None or held["until"] > now)
    )


def pause(path):
    """{since, until} while Pause is set (until None: until resumed), or None."""
    try:
        with open(path) as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get("since"), (int, float)):
        return None
    until = doc.get("until")
    return {
        "since": doc["since"],
        "until": until if isinstance(until, (int, float)) else None,
    }
