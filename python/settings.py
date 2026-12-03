#!/usr/bin/env python3
"""settings.py: Worldpoint's settings, as the card's settings page (M80).

    settings.py keys                              the seven keys, one a line
    settings.py page [KEY=VALUE ...]              the page as JSON
    settings.py next KEY minus|plus|toggle [KEY=VALUE ...]
                                                  the value that step gives

The seven settings are the manifest's (barWidget.schema): its labels, and
for a number its min, max and step. Their values live in Omarchy's
shell.json, which Worldpoint never reads or writes itself: bin/worldpoint
asks `omarchy bar get` for each and hands them over as KEY=VALUE (a setting
never set is not given, and has the manifest's default), and makes a change
with one `omarchy bar set`. Here is every check: a step stays inside the
manifest's range, and the warning lines must still fall, Watch above Low
above Critical above Omarchy's own 10 GiB line (levels.settings_valid, the
Space engine's rule). A step that would break one is not offered, and `next`
refuses it. It reads the manifest and writes nothing.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# no bytecode beside the engines: the shell reloads a plugin on any file
# written under it (Disk Space D39)
sys.dont_write_bytecode = True

import levels

SCHEMA = 1
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "manifest.json")
TITLE = "Worldpoint's settings"
# the manifest's keys as the Space engine names them
ENGINE_KEYS = {"watchGiB": "watch", "lowGiB": "low", "criticalGiB": "critical",
               "slowHorizonDays": "horizon", "notifications": "notifications",
               "numberOnBar": "number_on_bar", "totalsOnly": "totals_only"}  # fmt: skip
ON, OFF = "On", "Off"
STEPS = ("minus", "plus", "toggle")
LINES_NOTE = "Watch stays above Low, and Low above Critical."


def schema(manifest=MANIFEST):
    with open(manifest, encoding="utf-8") as f:
        doc = json.load(f)
    return doc["barWidget"]["schema"]


def given(pairs):
    """{key: text} of the KEY=VALUE words bin/worldpoint hands over."""
    out = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if sep:
            out[key] = value.strip()
    return out


def value_of(entry, text):
    """A setting's value from what Omarchy holds, else the manifest's
    default: a value that is not of its kind or outside its range counts as
    not set, as the bar widget's own fallback would have it."""
    default = entry["defaultValue"]
    if text is None:
        return default
    if entry["type"] == "boolean":
        return {"true": True, "false": False}.get(text.lower(), default)
    try:
        number = int(text)
    except ValueError:
        return default
    return number if entry["min"] <= number <= entry["max"] else default


def values(entries, texts):
    return {e["key"]: value_of(e, texts.get(e["key"])) for e in entries}


def valid(current):
    """The Space engine's own rule on the lines, on these values."""
    return levels.settings_valid({ENGINE_KEYS[k]: v for k, v in current.items()})


def stepped(entry, current, direction):
    """The value one step gives, or None when the step is not allowed: off
    the manifest's range, or the lines would no longer fall."""
    key = entry["key"]
    if entry["type"] == "boolean":
        return (not current[key]) if direction == "toggle" else None
    if direction not in ("minus", "plus"):
        return None
    new = current[key] + (entry["step"] if direction == "plus" else -entry["step"])
    if not entry["min"] <= new <= entry["max"]:
        return None
    return new if valid({**current, key: new}) else None


def page(entries, texts):
    """The settings page: what qml/SettingsPage.qml paints, every string
    and every value a click may ask for."""
    current = values(entries, texts)
    rows = []
    for e in entries:
        key = e["key"]
        row = {"key": key, "label": e["label"], "note": e.get("description", "")}
        if e["type"] == "boolean":
            row.update(kind="switch", on=current[key],
                       value_text=ON if current[key] else OFF,
                       toggle=json.dumps(not current[key]))  # fmt: skip
        else:
            minus, plus = stepped(e, current, "minus"), stepped(e, current, "plus")
            row.update(kind="number", value_text=str(current[key]),
                       minus="" if minus is None else json.dumps(minus),
                       plus="" if plus is None else json.dumps(plus))  # fmt: skip
        rows.append(row)
    return {"schema": SCHEMA, "title": TITLE, "rows": rows, "note": LINES_NOTE,
            "state": "ok" if valid(current) else "invalid"}  # fmt: skip


def main(argv=None, manifest=MANIFEST):
    argv = list(sys.argv[1:] if argv is None else argv)
    entries = schema(manifest)
    if argv == ["keys"]:
        print("\n".join(e["key"] for e in entries))
        return 0
    if argv[:1] == ["page"]:
        print(json.dumps(page(entries, given(argv[1:])), ensure_ascii=False))
        return 0
    if argv[:1] == ["next"] and len(argv) >= 3 and argv[2] in STEPS:
        entry = next((e for e in entries if e["key"] == argv[1]), None)
        if entry is None:
            print(f"settings: no setting called {argv[1]}", file=sys.stderr)
            return 2
        new = stepped(entry, values(entries, given(argv[3:])), argv[2])
        if new is None:
            print("settings: that step is not allowed", file=sys.stderr)
            return 3
        print(json.dumps(new))
        return 0
    print("usage: settings.py page [KEY=VALUE ...] | next KEY minus|plus|toggle [KEY=VALUE ...]",
          file=sys.stderr)  # fmt: skip
    return 2


if __name__ == "__main__":
    sys.exit(main())
