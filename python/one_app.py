"""one_app.py: one app, one row (run 8b-2d, M172). Pure; the Time engine's
Names uses it.

The ledger stores one app under up to three keys: its window's app id
(google-chrome), the systemd unit its busy minutes come from
(com.google.chrome) and its player's name for playing minutes (Chrome).
Each key is linked only to what certainly names it: the launchers that
name it (by file id or window class, ignoring case, only when they all say
one Name), the key it is named as (a browser alias, a toolkit suffix, a
terminal app's command, the browser an extension window is in, a unit name
in systemd's escapes), or, for a key no launcher names, its own name, the
one a person reads for a program that is no app ("Omarchy Browser
Prewarm", "Terminal"). A rename joins every key renamed alike, as
names.json has always said. Keys linked, directly or through each other,
are one app: one row on every page, under one name.
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_ALIASES = os.path.join(HERE, os.pardir, "js", "browser_aliases.json")
try:
    with open(_ALIASES, encoding="utf-8") as _f:
        BROWSER_ALIASES = json.load(_f)
except (OSError, ValueError):
    BROWSER_ALIASES = {}

# systemd's escape in a unit name: app-claude\x2ddesktop-1234.scope
UNIT_ESCAPE_RE = re.compile(r"\\x([0-9a-fA-F]{2})")
# which key's name a group takes: a rename first, then a fixed name, then a
# launcher's, then what a key's own form says
SOURCE_RANK = {"rename": 0, "builtin": 1, "desktop": 2, "terminal": 3}


def unescaped(key):
    """A key as systemd meant it: each \\xNN its character, where that is a
    printable one; else the key unchanged."""

    def one(m):
        ch = chr(int(m.group(1), 16))
        return ch if ch.isprintable() and ch != "/" else m.group(0)

    return UNIT_ESCAPE_RE.sub(one, key)


def alias_of(key):
    """The browser a key names by the browser table, ignoring case (a
    player says "Chrome"), when that is another key; else ""."""
    target = BROWSER_ALIASES.get(key.lower(), "")
    return target if target and target != key else ""


def node_of_launcher(file_id):
    return "launcher:" + file_id


def node_of_name(name):
    return "name:" + name


def node_of_key(key):
    return "key:" + key


class Groups:
    """A union-find over keys and what links them; a group is its root."""

    def __init__(self):
        self.parent = {}

    def find(self, node):
        self.parent.setdefault(node, node)
        root = node
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[node] != root:
            self.parent[node], node = root, self.parent[node]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            # the smaller root stays, so a group's id never depends on order
            low, high = sorted((ra, rb))
            self.parent[high] = low


def best_label(named):
    """The group's name from its keys' (label, source, key): a rename
    first, then a fixed name, a launcher's, a command's, any other; the
    first key in order among equals."""
    if not named:
        return ""
    return min(named, key=lambda n: (SOURCE_RANK.get(n[1], 9), n[2]))[0]
