#!/usr/bin/env python3
"""The Ask page's rows and the tasks behind them (M73): one list,
agents/catalog.json, read here and nowhere else.

    catalog.py check                  every rule below; exit 1 with the reasons
    catalog.py page [--agent NAME]    the Ask page as JSON: the header, the
                                      four tabs and each one's shown rows
    catalog.py task <id>              how bin/worldpoint starts a shown task:
                                      its start, then one figure per line
    catalog.py tasks                  the shown tasks in one line, for the
                                      plain hand-off's prompt

A row is shown only once its task exists and passes its tests: `shown` in
the file, and the rules here hold a shown row to a skill that is there, to
figures the script prints and to nothing still to be built. The page never
offers a row that would do nothing. Read only; it writes no file.
"""

import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import backup
import copies
import settings
import unused_store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = os.path.join(ROOT, "agents")
PATH = os.path.join(AGENTS, "catalog.json")
RULES = "agents/RULES.md"
SCHEMA = 1
PAGE_SCHEMA = 1
ROWS = 46
ROW_CHARS = 36  # what the page's widest row was proved at (docs/ask-layout)
ROWS_PER_TAB = 14  # the most a tab holds without the card growing
NAME_CHARS = 64  # the Agent Skills format's limits
DESCRIPTION_CHARS = 1024
TABS = ("screen-time", "disk", "apps", "worldpoint")
KINDS = ("read", "act")
# the figures bin/worldpoint json prints (tests hold the two lists equal)
PERIODS = ("day", "week", "month", "year")
TOPICS = (
    *PERIODS, *("last-" + p for p in PERIODS), "disk", "apps", "unused",
    "hours", "warnings", "usage", "trend", "room", "fit", "cleanups", "held", "averages", "periods",
    "feedback", "counting", "about", "health", "keys", "settings", "ledger", "ledger-hours", "busy",
)  # fmt: skip
# the figures that may name a period after them ("ledger week", M154)
PERIOD_TOPICS = ("hours", "ledger", "busy")
# the two figures too large to hand over whole, and the cuts of each a task
# may name (python/task_cut.py; a test holds the two lists equal)
CUTS = {
    "apps": ("sizes", "installs", "use", "details", "cached", "names", "caches"),
    "disk": ("cleanable",),
}
# the acting rows whose plan `worldpoint plan <id>` prints (python/plans.py;
# a test holds the two lists equal)
PLANS = ("empty-the-trash", "clean-up-my-downloads", "remove-an-app-completely", "clear-an-apps-cache",
         "back-up-my-history", "bring-back-something-i-removed",
         "remove-worldpoint-completely", "rename-or-hide-an-app", "free-up-space")  # fmt: skip
# how a shown task starts: its figures written first, or the whole report
# under the script's one acting hand-off left (Free up space is planned now,
# run 7e item 30)
STARTS = ("figures", "report:unused")
# how a row Worldpoint does itself starts, with no AI (M80): the row turns
# into its question in place; it opens a page of the card (the settings, the
# apps picker); or it opens the exact-sizes setup the Space half already has
OWN_STARTS = ("confirm", "page:settings", "page:apps", "page:restore", "setup")
# what fits one row of the card beside the two answers (docs/renders/*/ask-*)
QUESTION_CHARS = 43
YES_CHARS = 13
CANCEL = "Cancel"
BACK = "‹ Back"
# the two exact-sizes rows: the Ask page shows the one the Space engine's
# exactness names (its ask_row, M101), or neither
EXACT_ROWS = ("turn-on-exact-sizes", "turn-off-exact-sizes")
APPS_TITLE = "Never suggest removing an app"
APPS_INTRO = "An app you keep is never suggested for removal again."
APPS_EMPTY = "No app is suggested for removal, and none is kept."
NEVER, AGAIN = "Never suggest", "Suggest again"
NAME_IN_QUESTION = 24
CHEVRON = " ›"
# An acting row that needs an app picks it in the card first (run 7e, items
# 26 and 28), so its plan is written before the AI opens: the apps as the
# stored join has them, largest first, each with its size.
PICKS = {
    "clear-an-apps-cache": {
        "title": "Clear an app's cache",
        "intro": "Pick an app: its cache goes to the Trash, and the app builds it again.",
        "empty_text": "No app has a cache folder Worldpoint is sure is its own.",
        # ... and while the stored apps were worked out under "Report for
        # your AI: totals only", which lists none (M240)
        "totals_text": "Totals only is on: no cache folder is listed.",
        "size": "cache",
        # a cache's size is what it takes on disk, said so (M132)
        "says": "takes {size}",
    },
    "remove-an-app-completely": {
        "title": "Remove an app completely",
        "intro": "Pick an app: you are asked once before anything is removed.",
        "empty_text": "No app can be removed by one command.",
        "size": "size",
    },
}
ANOTHER = "Another app"
# Restore my history (M173): the backups in the Backups folder, each a
# question in place; the tracker lets go, then restores
RESTORE_TITLE = "Restore my history from a backup"
RESTORE_INTRO = "What is here now is kept beside it, never deleted."
RESTORE_EMPTY = "No backup is in your Backups folder yet."
RESTORE_QUESTION = "Set your history aside and restore this?"
RESTORE_YES = "Restore"
# Delete my history (M191): its question says what a delete does not reach,
# in copies.py's words, counted where the row has room for the counts
DELETE = "delete-my-history"
STAYS_QUESTION = "To the Trash? {stays}"
STAYS_BOTH = "To the Trash? Backups and saved files stay"
# The header says whose AI answers, not that every row is answered by it:
# some rows Worldpoint does itself (M77).
YOUR_AI = "Your AI: "
NO_AI = YOUR_AI + "none chosen"
NO_AI_HINT = "Choose one in Omarchy menu › Install › AI"
# Every AI `omarchy default agent` can set, by its command, under the name
# Omarchy's own menu gives it (Install › AI › CLI, omarchy-menu.jsonc;
# tools/omarchy_names.py holds this to an installed Omarchy's file, and the
# suite to a list pinned by hand, M273). The last four are not
# on that list: Omarchy's desktop list names OpenClaw and Hermes, Pi is its
# own name, and `local` is whichever local model Omarchy starts. Any other
# command is shown as it is.
AI_NAMES = {
    "claude": "Claude Code",
    "codex": "Codex",
    "opencode": "OpenCode",
    "amp": "Amp",
    "agy": "Antigravity",
    "copilot": "GitHub Copilot",
    "crush": "Crush",
    "cursor-agent": "Cursor CLI",
    "dsh": "DeepSeek Harness",
    "devin": "Devin",
    "freebuff": "Freebuff",
    "grok": "Grok Build",
    "kilo": "Kilo",
    "kimi": "Kimi Code",
    "mcode": "MiniMax Code",
    "muse": "Muse Code",
    "omp": "Oh My Pi",
    "ori": "Ori",
    "qwen": "Qwen Code",
    "openclaw": "OpenClaw",
    "hermes": "Hermes",
    "pi": "Pi",
    "local": "a local model",
}
# the four above that Omarchy's CLI install list does not carry
NOT_ON_THE_CLI_LIST = ("openclaw", "hermes", "pi", "local")
NAME_SHOWN = 32


def kebab(row):
    """A row's words as its task's name: 'What's using my disk?' is
    whats-using-my-disk."""
    plain = row.lower().replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def load(path=PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def front_matter(text):
    """(name, description) of a SKILL.md, or None when it has no valid one."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        return None
    name = re.search(r"^name: (\S+)$", m.group(1), re.MULTILINE)
    desc = re.search(r"^description: >\n((?:  .*\n?)+)", m.group(1), re.MULTILINE)
    if not name or not desc:
        return None
    return name.group(1), " ".join(desc.group(1).split())


def skill_fails(row, agents):
    """Why a shown AI row's skill is not one; [] when it is."""
    path = os.path.join(agents, "skills", row["id"], "SKILL.md")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return [f"{row['id']}: shown, but it has no SKILL.md"]
    front = front_matter(text)
    if front is None:
        return [f"{row['id']}: its SKILL.md has no name and description"]
    name, desc = front
    fails = []
    if name != row["id"]:
        fails.append(f"{row['id']}: its skill is named {name}")
    if not desc or len(desc) > DESCRIPTION_CHARS:
        fails.append(f"{row['id']}: its description is empty or too long")
    if f"<plugin>/{RULES}" not in text:
        fails.append(f"{row['id']}: its skill does not link {RULES}")
    return fails


def figure_known(figure):
    """A figure is a topic `worldpoint json` prints; `hours` may name its
    period after it ("hours month"). The apps and the disk report are never
    handed over whole: each names its cut ("apps sizes", M121)."""
    words = figure.split(" ") if isinstance(figure, str) else [""]
    if words[0] not in TOPICS:
        return False
    if words[0] in CUTS:
        return len(words) == 2 and words[1] in CUTS[words[0]]
    return len(words) == 1 or (
        words[0] in PERIOD_TOPICS and len(words) == 2 and words[1] in PERIODS
    )


def row_fails(row):
    """Why one row is not well formed; [] when it is."""
    rid = row.get("id", "?")
    fails = []
    text = row.get("row", "")
    if not isinstance(text, str) or not text or len(text) > ROW_CHARS:
        fails.append(f"{rid}: a row is 1 to {ROW_CHARS} characters")
        text = ""
    if rid != kebab(text) or len(rid) > NAME_CHARS:
        fails.append(f"{rid}: a task is named after its row ({kebab(text)})")
    if row.get("tab") not in TABS:
        fails.append(f"{rid}: no such tab")
    if row.get("kind") not in KINDS:
        fails.append(f"{rid}: a row reads or acts")
    for key in ("ai", "shown"):
        if not isinstance(row.get(key), bool):
            fails.append(f"{rid}: {key} is true or false")
    for key in ("figures", "needs"):
        if not isinstance(row.get(key), list):
            fails.append(f"{rid}: {key} is a list")
    for figure in row.get("figures") or []:
        if not figure_known(figure):
            fails.append(f"{rid}: no figures called {figure}")
    # a plan is an acting row's, named after it, and one the script prints
    if "plan" in row and (
        row["plan"] != rid or rid not in PLANS or row.get("kind") != "act"
    ):
        fails.append(f"{rid}: no plan of that name for a row that acts")
    # a question only reads, a job changes something (the wording rule)
    if text and text.endswith("?") != (row.get("kind") == "read"):
        fails.append(f"{rid}: a question reads and a job acts")
    return fails


def shown_fails(row, agents):
    """Why a shown row would be a dead one; [] when its task is there."""
    rid = row["id"]
    fails = []
    if row.get("needs"):
        fails.append(f"{rid}: shown, but it still needs {row['needs'][0]}")
    start = row.get("start")
    if start not in STARTS:
        fails.append(f"{rid}: shown, but nothing says how it starts")
    if start == "figures" and not row.get("figures"):
        fails.append(f"{rid}: it starts from figures and names none")
    if row.get("kind") == "read" and start != "figures":
        fails.append(f"{rid}: a task that only reads starts from its figures")
    return fails + skill_fails(row, agents)


def own_fails(row):
    """Why a shown row Worldpoint does itself would be a dead one (M80)."""
    rid = row["id"]
    fails = []
    if row.get("needs"):
        fails.append(f"{rid}: shown, but it still needs {row['needs'][0]}")
    start = row.get("start")
    if start not in OWN_STARTS:
        fails.append(f"{rid}: shown, but a row without an AI has no way to start")
    if start == "confirm":
        question, yes = row.get("question", ""), row.get("yes", "")
        if not question.endswith("?") or len(question) > QUESTION_CHARS:
            fails.append(
                f"{rid}: its question is one of up to {QUESTION_CHARS} characters"
            )
        if not yes or len(yes) > YES_CHARS or yes == CANCEL:
            fails.append(
                f"{rid}: its yes is a word of its own, up to {YES_CHARS} characters"
            )
    return fails


def check(doc, agents=AGENTS):
    """Every reason the catalog, the skills and the rules file are out of
    step; [] when they agree."""
    fails = []
    if doc.get("schema") != SCHEMA:
        fails.append(f"schema is not {SCHEMA}")
    tabs = doc.get("tabs") or []
    if tuple(t.get("id") for t in tabs) != TABS or not all(t.get("text") for t in tabs):
        fails.append("the tabs are " + ", ".join(TABS))
    if set((doc.get("opens_on") or {}).values()) - set(TABS):
        fails.append("opens_on names a tab that is not there")
    if not doc.get("last_row"):
        fails.append("no last row")
    rows = doc.get("rows") or []
    if len(rows) != ROWS:
        fails.append(f"{len(rows)} rows, not {ROWS}")
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        fails.append("two rows share an id")
    for row in rows:
        fails += row_fails(row)
    if fails:
        return fails
    for tab in TABS:
        mine = [r for r in rows if r["tab"] == tab]
        if [r["order"] for r in mine] != list(range(1, len(mine) + 1)):
            fails.append(f"{tab}: its rows are not numbered 1, 2, 3 in order")
        if len(mine) > ROWS_PER_TAB:
            fails.append(f"{tab}: more than {ROWS_PER_TAB} rows")
    shown = [r for r in rows if r["shown"]]
    for row in shown:
        fails += shown_fails(row, agents) if row["ai"] else own_fails(row)
    # every skill folder is a shown task or a named support file: no orphan
    want = sorted([r["id"] for r in shown if r["ai"]] + list(doc.get("support") or []))
    try:
        have = sorted(os.listdir(os.path.join(agents, "skills")))
    except OSError:
        have = []
    if have != want:
        fails.append(f"the skill folders are {have}, the catalog's {want}")
    if not os.path.isfile(os.path.join(agents, os.path.basename(RULES))):
        fails.append(f"{RULES} is missing")
    return fails


def ai_name(agent):
    """The name the header gives the user's AI. The command's name is data:
    control characters go, and a long one is cut."""
    agent = "".join(c for c in (agent or "").strip() if c.isprintable())
    return AI_NAMES.get(agent, agent)[:NAME_SHOWN]


# A tab's rows in two named groups (run 7g): what only answers first,
# then what changes something. The names are the page's, never the card's.
GROUPS = {"read": "Questions", "act": "Jobs"}


def page_order(row):
    """Where a row stands on its tab: the questions in the catalog's order,
    then the jobs in theirs."""
    return (row["kind"] == "act", row["order"])


def delete_question(plain, backups, saved):
    """Delete my history's question: the catalog's own while no copy of the
    history lies outside Worldpoint's folders; else what stays, with the
    counts where they fit the row and the kinds alone where they do not
    (M191)."""
    left = copies.stays(backups, saved)
    if not left:
        return plain
    asked = STAYS_QUESTION.format(stays=left)
    return asked if len(asked) <= QUESTION_CHARS else STAYS_BOTH


def page_row(row, exact, asks=None):
    """One row as the page paints it: an AI's task, a question in place, a
    page of the card, or the exact-sizes setup; with its group's name.
    `asks` holds a row's question where the page words it anew."""
    out = {"id": row["id"], "text": row["row"], "ai": row["ai"], "kind": "task",
           "group": GROUPS[row["kind"]]}  # fmt: skip
    start = row.get("start", "")
    if row["ai"] and row["id"] in PICKS:
        out.update(kind="pick", page="pick:" + row["id"])
    if row["ai"]:
        return out
    if start == "confirm":
        question = (asks or {}).get(row["id"], row["question"])
        out.update(kind="confirm", question=question, yes=row["yes"], no=CANCEL)
    elif start.startswith("page:"):
        out.update(kind="page", page=start[5:])
    elif start == "setup":
        out.update(kind="setup")
    if row["id"] in EXACT_ROWS:
        out["shown_by"] = "exactness"
    return out


def picks_page(apps):
    """Each picking row's list (PICKS): the apps of the stored join that
    row could act on, largest first, then the ones with no size by name.
    Clear an app's cache: an app with a cache folder certainly its own.
    Remove an app completely: an app the join says one command removes
    (M93). A row has the id its task takes (`app:<id>`), the name and the
    size in the join's words. Nothing is worked out but the order."""
    totals = isinstance(apps, dict) and apps.get("detail") == "totals"
    apps = (apps or {}).get("apps") if isinstance(apps, dict) else None
    apps = [a for a in apps or [] if isinstance(a, dict) and a.get("id")]
    out = {}
    for row_id, words in PICKS.items():
        key = words["size"]
        if key == "cache":
            fit = [a for a in apps if a.get("folders")]
        else:
            fit = [a for a in apps if a.get("removable") is True]
        fit.sort(key=lambda a: (a.get(f"{key}_bytes") is None, -(a.get(f"{key}_bytes") or 0),
                                str(a.get("name", "")).lower()))  # fmt: skip
        # "not measured" beside a row says something only where another row
        # has a size: with none measured the list is names alone, each with
        # the mark every other row of the page has (run 7f)
        sized = any(a.get(f"{key}_bytes") is not None for a in fit)
        rows = [{"key": f"app:{a['id']}", "name": plain(a.get("name") or a["id"]),
                 "action": pick_size(a, key, words) if sized else CHEVRON.strip()}
                for a in fit]  # fmt: skip
        empty = words.get("totals_text") if totals else ""
        out[row_id] = {"title": words["title"], "intro": words["intro"],
                       "rows": rows[: ROWS_PER_TAB - 3], "another": ANOTHER + CHEVRON,
                       "empty_text": "" if rows else empty or words["empty_text"]}  # fmt: skip
    return out


def pick_size(app, key, words):
    """A picking row's size in the join's words: "takes 1.2 GiB" where the
    row's words say how a measured size reads, else the words alone."""
    text = str(app.get(f"{key}_text") or "")
    if app.get(f"{key}_bytes") is not None and words.get("says"):
        return words["says"].format(size=text)
    return text


def stored_apps():
    """The stored join (apps.json), beside unused.json; None when unread."""
    path = os.path.join(os.path.dirname(unused_store.store_path()), "apps.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def plain(name):
    """An app's name as data: one printable line, cut to fit a question."""
    name = "".join(c for c in str(name) if c.isprintable()).strip()
    return name if len(name) <= NAME_IN_QUESTION else name[: NAME_IN_QUESTION - 1] + "…"


def apps_page(unused, kept_keys=()):
    """The apps a user can stop Worldpoint suggesting, and the ones they
    already did: Unused apps' stored result (unused.json). Each row turns
    into its question; a kept app's is the undo. `kept_keys` is the kept list
    itself: an app on it that the stored result no longer names (it was
    removed, or the result could not be worked out) can still be taken off,
    under the name its key holds."""
    unused = unused if isinstance(unused, dict) else {}
    rows = []
    for c in unused.get("candidates") or []:
        if isinstance(c, dict) and c.get("key"):
            name = plain(c.get("name") or c["key"])
            rows.append({"key": c["key"], "name": name, "kept": False, "action": NEVER,
                         "question": f"Never suggest removing {name}?", "yes": "Yes",
                         "no": CANCEL, "verb": "never-suggest"})  # fmt: skip
    named = {c["key"]: (c.get("names") or [""])[0] for c in unused.get("kept") or []
             if isinstance(c, dict) and c.get("key")}  # fmt: skip
    for key in [*named, *(k for k in kept_keys if k not in named)]:
        c = {"key": key}
        if isinstance(key, str) and key:
            name = plain(named.get(key) or key.partition(":")[2] or key)
            rows.append({"key": c["key"], "name": name, "kept": True, "action": AGAIN,
                         "question": f"Suggest removing {name} again?", "yes": "Yes",
                         "no": CANCEL, "verb": "suggest-again"})  # fmt: skip
    return {"title": APPS_TITLE, "intro": APPS_INTRO, "rows": rows[:ROWS_PER_TAB - 2],
            "empty_text": "" if rows else APPS_EMPTY}  # fmt: skip


def restore_page(found):
    """The backups a user can restore (backup.backups(): (day, n, path),
    newest first), each row its question in place."""
    rows = []
    for day, n, path in found[: ROWS_PER_TAB - 2]:
        name = f"Backup of {day:%b} {day.day}, {day.year}" + (
            f" ({n})" if n > 1 else ""
        )
        rows.append({"key": path, "name": name, "kept": False, "action": RESTORE_YES,
                     "question": RESTORE_QUESTION, "yes": RESTORE_YES, "no": CANCEL,
                     "verb": "restore"})  # fmt: skip
    return {"title": RESTORE_TITLE, "intro": RESTORE_INTRO, "rows": rows,
            "empty_text": "" if rows else RESTORE_EMPTY}  # fmt: skip


def page(doc, agent="", settings_page=None, unused=None, kept_keys=(), apps=None,
         found=(), saved=0):  # fmt: skip
    """The Ask page: what qml/AskPage.qml paints, every string. `found` are
    the backups in the Backups folder, `saved` how many files Worldpoint
    saved in Documents: the copies Delete my history leaves (M191)."""
    name = ai_name(agent)
    rows = [r for r in doc["rows"] if r["shown"]]
    asks = {r["id"]: delete_question(r["question"], len(found), saved)
            for r in rows if r["id"] == DELETE}  # fmt: skip
    return {
        "schema": PAGE_SCHEMA,
        "header": YOUR_AI + name if name else NO_AI,
        "hint": "" if name else NO_AI_HINT,
        "tabs": [
            {
                "id": tab["id"],
                "text": tab["text"],
                "rows": [
                    page_row(r, None, asks)
                    for r in sorted(rows, key=page_order)
                    if r["tab"] == tab["id"]
                ],
            }
            for tab in doc["tabs"]
        ],
        "last": doc["last_row"] + CHEVRON,
        "opens_on": doc["opens_on"],
        "back": BACK,
        # the pages a row opens inside the card
        "pages": {
            "settings": settings_page,
            "apps": apps_page(unused, kept_keys),
            "picks": picks_page(apps),
            "restore": restore_page(list(found)),
        },
    }


def shown_task(doc, task_id):
    """A shown row an AI does: the only kind `worldpoint task` starts."""
    for row in doc["rows"]:
        if row["id"] == task_id and row["shown"] and row["ai"]:
            return row
    return None


def own_row(doc, row_id):
    """A shown row Worldpoint does itself, or None."""
    for row in doc["rows"]:
        if row["id"] == row_id and row["shown"] and not row["ai"]:
            return row
    return None


# the page's own name, as the card's foot says it
ASK = "Ask"


def where(doc, row_id):
    """Where on the card a row is, in the page's own words: "Ask ›
    Worldpoint › Delete my history". None for a row the page does not
    show. A sentence that tells someone how to do something is made from
    this, never written out: two said a row was not switched on long after
    it was (M267)."""
    row = next((r for r in doc["rows"] if r["id"] == row_id and r["shown"]), None)
    if row is None:
        return None
    tab = next(t["text"] for t in doc["tabs"] if t["id"] == row["tab"])
    return f"{ASK} › {tab} › {row['row']}"


def stored_unused():
    try:
        with open(unused_store.store_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=("check", "page", "task", "tasks", "own"))
    ap.add_argument("task_id", nargs="?", default="")
    ap.add_argument("--agent", default="")
    ap.add_argument("--catalog", default=PATH)
    ap.add_argument("--setting", action="append", default=[],
                    help="page: KEY=VALUE, a setting as Omarchy holds it")  # fmt: skip
    args = ap.parse_args(argv)
    try:
        doc = load(args.catalog)
    except (OSError, ValueError) as e:
        print(f"catalog: cannot read {args.catalog}: {e}", file=sys.stderr)
        return 1
    fails = check(doc, os.path.dirname(os.path.abspath(args.catalog)))
    if fails:
        # a catalog out of step starts nothing and paints nothing
        print("\n".join(fails), file=sys.stderr)
        return 1
    if args.verb == "page":
        settings_page = settings.page(settings.schema(), settings.given(args.setting))
        kept = unused_store.read_kept() or []
        out = page(doc, args.agent, settings_page, stored_unused(), kept, stored_apps(),
                   backup.backups(), len(copies.saved()))  # fmt: skip
        print(json.dumps(out, ensure_ascii=False))
    elif args.verb == "own":
        # a row Worldpoint does itself: `worldpoint do` asks before it acts
        if own_row(doc, args.task_id) is None:
            return 2
    elif args.verb == "task":
        row = shown_task(doc, args.task_id)
        if row is None:
            names = "|".join(r["id"] for r in doc["rows"] if r["shown"] and r["ai"])
            print(f"usage: worldpoint task {names}", file=sys.stderr)
            return 2
        # how it starts, whether it reads or acts, then a figure a line
        # how it starts, whether it reads or acts, its plan ("-": none), its figures
        print(
            "\n".join(
                [row["start"], row["kind"], row.get("plan") or "-", *row["figures"]]
            )
        )
    elif args.verb == "tasks":
        print(
            ", ".join(
                f"{r['id']} ({r['row']})" for r in doc["rows"] if r["shown"] and r["ai"]
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
