"""alerts.json and the notification decisions (§6, §8.6).

alerts.json remembers the level and when each notification was last sent, so
a shell restart, which reruns Service and its first tick, never sends a
notification twice. A notification goes out on a move into a WORSE level;
improving is silent. Each level's repeats at most once a day (D13 for
Critical, M263 for Low and Blocked): one that limit holds back is kept as
`held`, and goes out when its day has passed if the level still holds, or
gives way at once to a worse level's (M278).
"""

import json

import levels
import units

SCHEMA = 1
# a level entered again within this long of its own last notification sends
# nothing new: a disk going in and out of a level says it once a day
LEVEL_REPEAT = 86400
NOTED = ("low", "critical", "blocked")  # the levels that have a notification
APP_NAME = "Worldpoint"
GLYPH = "\uf0a0"  # a plain drive outline,  (D41: picked over nf-md-harddisk in P7)


def empty():
    return {
        "schema": SCHEMA,
        "level": "fine",
        "effective": "fine",
        "sent": {},
        "held": None,
        "slow": {"armed": True},
        "fast": {"last_check": None, "last_fire": 0},
        "metadata": None,
        "updated": 0,
        "settings": None,
    }


def load(path):
    """(doc, ok): ok is False for a missing or corrupt file, which starts over
    from Fine, as on a first run: at worst one notification repeats."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return empty(), False
    return checked(doc)


def checked(doc):
    """(doc, ok) for a document read back, from alerts.json or from what a
    tick kept when the disk was too full for it (M193): one check for both."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return empty(), False
    base = empty()
    base.update({k: v for k, v in doc.items() if k in base})
    if base["level"] not in levels.LEVELS or base["effective"] not in levels.LEVELS:
        return empty(), False
    if not isinstance(base["sent"], dict):
        base["sent"] = {}
    if not isinstance(base["held"], str) or base["held"] not in NOTED:
        # nothing waits (M226: a value nobody wrote there too)
        base["held"] = None
    if not levels.metadata_as_written(base["metadata"]):
        # the next tick's check writes it again (M226)
        base["metadata"] = None
    if not isinstance(base["slow"], dict):
        base["slow"] = {"armed": True}
    if not isinstance(base["fast"], dict) or not valid_check(
        base["fast"].get("last_check")
    ):
        base["fast"] = {"last_check": None, "last_fire": 0}
    return base, True


def valid_check(check):
    if check is None:
        return True
    return (
        isinstance(check, dict) and isinstance(check.get("t"), int) and "hit" in check
    )


def sent_at(sent, kind):
    """When `kind` was last sent, or None: never, or a value nobody wrote
    there, read as if it had never been sent (M226)."""
    t = sent.get(kind)
    return t if isinstance(t, (int, float)) else None


def in_its_day(sent, kind, now):
    """Whether `kind` was last sent under a day ago (M263). One dated after
    now was sent while the clock ran ahead and holds nothing back."""
    last = sent_at(sent, kind)
    return last is not None and 0 <= now - last < LEVEL_REPEAT


def level_decision(prev, new, sent, held, now, said=True):
    """(the level notification to send now or None, the level whose
    notification waits or None), as the level goes from `prev` to `new`.

    A move into a worse level sends that level's notification, unless it
    is within a day of its own last one (M263): then it is `held` back.
    What is held back is not lost (M278): it goes out once its day has
    passed, if that level still holds; it is dropped when the level gets
    better than it; and when the level gets worse than it, the worse
    level's notification goes out at once, its own day or not: nothing
    has been said of this fall yet. `said`: whether `new` is the level as
    it is said just now. Blocked kept above Omarchy's line is not (M262),
    and "Updates blocked" does not go out while they are not."""
    if new not in NOTED:
        return None, None
    if held is not None and levels.rank(new) < levels.rank(held):
        held = None
    if levels.rank(new) > levels.rank(prev):
        past_held = held is not None and levels.rank(new) > levels.rank(held)
        if past_held or not in_its_day(sent, new, now):
            return new, None
        return None, new
    if held == new and said and not in_its_day(sent, new, now):
        return new, None
    return None, held


# One verb on every toast that opens Cleanup (D66, D146).
CLEAN_UP = "Click to clean up."
# A toast's click opens the card, never the agent (D145): bin's `open`, the
# bar widget's IPC. Cleanup, as the bar's click at Low and worse (D117), or a
# warning's What now panel, as the bar's click opens it (D131).
CLICK_CLEANUP = ["open", "reclaim"]


def click_panel(panel_id):
    return ["open", "panel", panel_id]


# The app name Do Not Disturb lets through at critical urgency (D9, D148;
# Delivery.js bypassesQuiet): fast-fill and read-only only.
BREAKS_QUIET = "notify-send"


# (urgency, title, body) per note; "metadata" is Critical lifted by btrfs
# metadata (D47). D66: space freed under / (subvolume @) comes back only as
# Omarchy's root snapshots rotate.
NOTES = {
    "low": ("normal", "Disk space low · {free} free", "{lead}" + CLEAN_UP),
    "metadata": ("normal", "Metadata nearly full · {free} free",
                 "Writes can fail while space still shows free. Click to check."),
    "critical": ("normal", "Disk space critical · {free} free",
                 f"Updates need 10 GiB free. {CLEAN_UP}"),
    "blocked": ("critical", "Updates blocked · {free} free",
                f"Updates need 10 GiB free. {CLEAN_UP}"),
}  # fmt: skip


def level_note(kind, avail, cause, forecast_text=""):
    """{kind, urgency, app, title, body} for low, critical and blocked. No
    path from the home folder ever appears: notification history is not
    private (§8.6)."""
    key = "metadata" if kind == "critical" and cause == "metadata" else kind
    if key not in NOTES:
        key = kind = "blocked"
    urgency, title, body = NOTES[key]
    lead = f"{forecast_text} " if forecast_text and kind == "low" else ""
    return {
        "kind": kind,
        "urgency": urgency,
        "app": APP_NAME,
        "title": title.format(free=units.free_gib(avail)),
        "body": body.format(lead=lead),
        # metadata's "Click to check." opens its What now panel, as the bar does
        "click": click_panel("metadata") if key == "metadata" else CLICK_CLEANUP,
    }


def argv(note, plugin_bin):
    """The exact omarchy-notification-send command. --app-name and -u are
    always given: the script's default app name, omarchy-action, would break
    through Do Not Disturb (D9). --exec must come last: the note's click, bin's
    `open` (D145); a note without one, or no plugin_bin, has no click."""
    cmd = [
        "omarchy-notification-send",
        "--app-name",
        note["app"],
        "-u",
        note["urgency"],
        "-g",
        GLYPH,
        note["title"],
        note["body"],
    ]
    click = note.get("click")
    return cmd + ["--exec", plugin_bin, *click] if plugin_bin and click else cmd
