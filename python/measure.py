"""The optional root helper's snapshot measurement (D53).

`worldpoint-space measure-install` puts bin/worldpoint-measure at INSTALLED,
root-owned, with a sudoers rule for exactly that path and no arguments. The
daily scan calls run(), which never runs a helper that differs from the
plugin's copy (sha256), runs a matching one with `sudo -n` under a hard
timeout, and trusts nothing in its output beyond the fields it checks.

    state  ok · absent · out-of-date · refused · denied · timeout ·
           unsupported · incomplete · invalid · error · link
"link" is the helper refusing because the plugin folder or its copy is
reached through a symlink (exit 3, D98), with its own line as `reason`
(D110).
"timeout" is the run left at TIMEOUT (stopped, where this account can stop
it: sudo's own process it cannot, M258), or a compsize pass inside it
that ran out of time (the helper's timed_out, D101). Only "ok" carries numbers:
snapshots, root_bytes, all_bytes, only_bytes, and the exact block
(D69–D73): {state ok · refused · incomplete · stale-request, reason, rows
{home, system, var, swap, snapshots}, children {path: bytes}, unreached
[names], categories {id: {state, now_bytes, after_bytes, each {path:
{now_bytes, after_bytes}}} (D99), own_bytes (what the row's paths hold
together, M257; none from an older helper), or for a kept row {state,
size_bytes} (D104)}.

Before it runs the helper, the scan writes RUN_NAME: when it started, and
its own pid with that process's start time, so a card made meanwhile can
say the run is going on, and only while it is alive and within
run_limit() (D149).

The paths come from a request the engine writes as the user just before it
runs the helper (request_doc, REQUEST_NAME); a response is applied only when
it names that request's sha256.

Test hooks, honoured only under the test suite (WORLDPOINT_TESTING=1, as
D38): WORLDPOINT_TEST_MEASURE_INSTALLED (the installed path),
WORLDPOINT_TEST_MEASURE_ARGV (a JSON argv run instead of sudo -n), and
WORLDPOINT_TEST_MEASURE_TIMEOUT (seconds).
"""

import hashlib
import json
import os
import subprocess

import categories
import units

INSTALLED = "/usr/local/libexec/worldpoint-measure"
PLUGIN_COPY = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "bin",
    "worldpoint-measure",
)
# Each compsize pass inside the helper stops at 300 s; the whole run here.
TIMEOUT = 660
OUT_OF_DATE = "measure helper out of date: run worldpoint-space measure-install"
FIELDS = ("snapshots", "root_bytes", "all_bytes", "only_bytes")
REQUEST_NAME = "measure-request.json"
# the run going on (D149): a run is shown as measuring only while its scan is
# alive and within the whole run's timeout plus this margin
RUN_NAME = "measure-run.json"
RUN_MARGIN = 60
ROWS = ("home", "system", "var", "swap", "snapshots")
CHILDREN_PER_ROW = 3
SUDO = ("sudo", "-n")
# the helper's refusal for a symlink on the way to its plugin copy (D98)
LINK_EXIT = 3
LINK_WORDS = "which the helper does not follow"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def hook(name):
    """A WORLDPOINT_TEST_MEASURE_* value, only under the test suite."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return None
    return os.environ.get(f"WORLDPOINT_TEST_MEASURE_{name}") or None


def installed_path():
    return hook("INSTALLED") or INSTALLED


def status():
    """absent · out-of-date · current, without running anything."""
    path = installed_path()
    if not os.path.exists(path):
        return "absent"
    try:
        same = sha256(path) == sha256(PLUGIN_COPY)
    except OSError:
        return "out-of-date"
    return "current" if same else "out-of-date"


def parse(text):
    """{state, ...} from the helper's one JSON line; never trusted further."""
    lines = text.strip().splitlines()
    try:
        doc = json.loads(lines[-1]) if lines else None
    except ValueError:
        doc = None
    # only a sha-matched helper runs, and it speaks schema 2
    if not isinstance(doc, dict) or doc.get("schema") != 2:
        return {"state": "invalid"}
    if doc.get("supported") is False:
        return {"state": "unsupported"}
    if doc.get("supported") is not True:
        return {"state": "invalid"}
    if doc.get("complete") is not True:
        return {"state": "timeout" if doc.get("timed_out") is True else "incomplete"}
    if not all(units.whole(doc.get(k), 0) for k in (*FIELDS, "measured_at")):
        return {"state": "invalid"}
    # the helper clamps: run-to-run churn can put all a little under root
    # when the snapshots hold almost nothing (D53)
    if doc["only_bytes"] != max(0, doc["all_bytes"] - doc["root_bytes"]):
        return {"state": "invalid"}
    sha = doc.get("request_sha256")
    return {"state": "ok", "measured_at": doc["measured_at"]} | {
        k: doc[k] for k in FIELDS
    } | {"exact": parse_exact(doc.get("exact")),
         "request_sha256": sha if isinstance(sha, str) else ""}  # fmt: skip


def parse_exact(block):
    """The exact block, checked field by field; anything malformed is
    {"state": "invalid"}, and no row is measured by it."""
    if not isinstance(block, dict) or block.get("state") not in (
        "ok",
        "refused",
        "incomplete",
    ):
        return {"state": "invalid"}
    if block["state"] != "ok":
        reason = block.get("reason")
        return {
            "state": block["state"],
            "reason": reason if isinstance(reason, str) else "",
        }
    rows, children = block.get("rows"), block.get("children")
    unreached, cats = block.get("unreached"), block.get("categories")
    if (
        not isinstance(rows, dict)
        or set(rows) != set(ROWS)
        or not all(units.whole(v, 0) for v in rows.values())
        or not isinstance(children, dict)
        or not all(
            isinstance(k, str) and units.whole(v, 0) for k, v in children.items()
        )
        or not isinstance(unreached, list)
        or not all(isinstance(u, str) for u in unreached)
        or not isinstance(cats, dict)
    ):
        return {"state": "invalid"}
    out_cats = {}
    for cid, c in cats.items():
        if not isinstance(c, dict) or c.get("state") != "ok":
            out_cats[cid] = {
                "state": c.get("state") if isinstance(c, dict) else "invalid"
            }
            continue
        if cid in categories.KEPT:
            size = c.get("size_bytes")
            out_cats[cid] = ({"state": "ok", "size_bytes": size}
                             if units.whole(size, 0) else {"state": "invalid"})  # fmt: skip
            continue
        if not freed(c):
            out_cats[cid] = {"state": "invalid"}
            continue
        out_cats[cid] = {
            "state": "ok",
            "now_bytes": c["now_bytes"],
            "after_bytes": c.get("after_bytes"),
            "each": each_of(c.get("each")),
            "own": own_of(c.get("own")),
            # what the row's paths hold together (M257); an older helper
            # gives none
            "own_bytes": own if units.whole(own := c.get("own_bytes"), 0) else None,
        }
    return {"state": "ok", "rows": dict(rows), "children": dict(children),
            "unreached": list(unreached), "categories": out_cats}  # fmt: skip


def freed(c):
    """A {now_bytes, after_bytes} the engine may read: whole bytes, after
    None or whole."""
    if not isinstance(c, dict):
        return False
    after = c.get("after_bytes")
    return units.whole(c.get("now_bytes"), 0) and (
        after is None or units.whole(after, 0)
    )


def each_of(each):
    """The folder figures (D99); a malformed one is dropped, never shown."""
    if not isinstance(each, dict):
        return {}
    return {
        p: {"now_bytes": e["now_bytes"], "after_bytes": e.get("after_bytes")}
        for p, e in each.items()
        if isinstance(p, str) and freed(e)
    }


def own_of(own):
    """Each path's own size on disk (M132); a malformed one is dropped."""
    if not isinstance(own, dict):
        return {}
    return {p: n for p, n in own.items() if isinstance(p, str) and units.whole(n, 0)}


def timeout():
    return int(hook("TIMEOUT") or TIMEOUT)


def run_limit():
    """How long a run may be shown as going on (D149)."""
    return timeout() + RUN_MARGIN


def start_ticks(pid):
    """The process's start time in clock ticks since boot (/proc/<pid>/stat
    field 22), or None: with the pid, it names one process, never a later
    one given the same pid."""
    try:
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as f:
            fields = f.read().rpartition(")")[2].split()
        return int(fields[19])
    except (OSError, ValueError, IndexError):
        return None


def run_doc(now):
    """measure-run.json for the scan about to run the helper (D149)."""
    pid = os.getpid()
    return {"schema": 1, "started_at": now, "pid": pid, "start": start_ticks(pid)}


def valid_run(doc):
    """measure-run.json as written by run_doc, else None."""
    if not isinstance(doc, dict) or not units.whole(doc.get("started_at"), 0):
        return None
    if not units.whole(doc.get("pid"), 1) or not units.whole(doc.get("start"), 0):
        return None
    return doc


def alive(doc):
    """Whether the run's scan is still the process that wrote it."""
    return start_ticks(doc["pid"]) == doc["start"]


def request_doc(cats, ledger_doc, now, essentials=False):
    """What the helper is asked to measure: each measured category's paths
    and frees, and each folder row's named folders (D72). `essentials` (the
    retry after a timeout, D121) leaves out every per-folder figure: no
    Usage folders, no offered folder alone; the helper skips what a request
    does not name, so this needs no change to it."""
    out = {"schema": 1, "written_at": now, "categories": {}, "children": {}}
    for c in cats:
        if c["id"] in categories.KEPT and c["state"] == "ok" and c.get("measure_paths"):
            # its size only: shown, never offered (D104)
            out["categories"][c["id"]] = {"kept": True, "paths": c["measure_paths"]}
            continue
        if (
            c["id"] not in categories.MEASURED
            or c["state"] != "ok"
            or not c["reclaimable"]
        ):
            continue
        paths = categories.paths_of(c)
        if paths:
            out["categories"][c["id"]] = {"frees": c["frees"], "paths": sorted(paths)}
            if c.get("each") and not essentials:
                # the offered folders, each alone, biggest first (D99)
                out["categories"][c["id"]]["each"] = c["each"]
            own = [] if essentials else categories.own_paths(c)
            if own:
                # the paths offered one by one: each one's own size (M132)
                out["categories"][c["id"]]["own"] = own
    for row in [] if essentials else (ledger_doc or {}).get("rows", []):
        if row["id"] in ("home", "system", "var") and row["children"]:
            out["children"][row["id"]] = [
                os.path.join(row["path"], c["path"])
                for c in row["children"][:CHILDREN_PER_ROW]
            ]
    return out


def request_bytes(doc):
    return (json.dumps(doc, sort_keys=True) + "\n").encode()


def refused_under_tests():
    """Under the test suite the real installed helper is never run, whatever
    the environment says (D60): a test that forgets the INSTALLED hook gets
    "refused", never `sudo -n` of the real thing."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return False
    return os.path.realpath(installed_path()) == os.path.realpath(INSTALLED)


# how long a run that was stopped at its limit is given to end
REAP = 1


def answer_of(argv, limit):
    """(exit code, stdout, stderr) of the helper's run, or None once it has
    run `limit` seconds. The run is sudo's, and so root's: this account
    cannot stop it. `subprocess.run` kills at its timeout, and when the
    kill is refused it waits for the run with no limit and then raises
    (M258). Here the run is told to stop, whether or not it can be, and
    left: nobody waits for what they cannot stop."""
    run = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, stdin=subprocess.DEVNULL)  # fmt: skip
    try:
        stdout, stderr = run.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        leave(run)
        return None
    return run.returncode, stdout, stderr


def leave(run):
    """Stop a run at its limit if this account may, and stop listening to
    it either way: one that goes on writes to nobody."""
    try:
        run.kill()
    except OSError:
        pass  # root's: it ends at its own limits
    for pipe in (run.stdout, run.stderr):
        pipe.close()
    try:
        run.wait(timeout=REAP)
    except subprocess.TimeoutExpired:
        pass


def run(request_sha="", known=None):
    """The measurement, or why there is none. Never raises. The exact block
    is kept only when it answers the request with `request_sha`."""
    if refused_under_tests():
        return {"state": "refused"}
    # the caller's status() when it already has one
    state = status() if known is None else known
    if state == "absent":
        return {"state": "absent"}
    if state == "out-of-date":
        # never run a helper that is not the plugin's own copy
        return {"state": "out-of-date", "message": OUT_OF_DATE}
    argv_hook = hook("ARGV")
    if not argv_hook and os.environ.get("WORLDPOINT_TESTING") == "1":
        # under the test suite nothing is run through sudo (M123): a test
        # names the stand-in to run, or gets "refused". `sudo -n` of a
        # test's own file ran as root wherever sudo asks no password, as on
        # a CI runner
        return {"state": "refused"}
    argv = json.loads(argv_hook) if argv_hook else [*SUDO, installed_path()]
    try:
        answer = answer_of(argv, timeout())
    except OSError:
        return {"state": "error"}
    if answer is None:
        return {"state": "timeout"}
    code, stdout, stderr = answer
    if code != 0:
        line = (stderr.strip().splitlines() or [""])[-1]
        if code == LINK_EXIT and LINK_WORDS in line:
            # a dotfiles tool's symlink, not a failure: its own words (D110)
            return {"state": "link", "reason": line}
        denied = "password" in stderr or "not allowed" in stderr
        return {"state": "denied" if denied else "error"}
    out = parse(stdout)
    exact = out.get("exact")
    if (
        exact
        and exact.get("state") == "ok"
        and out.get("request_sha256") != request_sha
    ):
        # an answer to another request (a race, or a stale run): not applied
        out["exact"] = {"state": "stale-request", "reason": ""}
    return out
