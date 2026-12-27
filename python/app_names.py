"""What an app is called when its stored key alone does not say (M149).

The Time engine's names for the keys no launcher names by file id or window
class: a web app's window class trimmed the way the tracker trims it, a web
app started by a handler script, a browser extension's window, a command
typed in a terminal, and the cleaned word that stands in for a key nothing
names. Every reader here opens files read-only and size-capped, and a match
that could be two different apps is no match (never guess).
"""

import json
import os
import re
import shlex
import stat

BROWSERS = "chrome|chromium|brave|msedge|vivaldi"
# the stored key of a web app's window, as the tracker (js/Model.js) trims it
WEB_CLASS_RE = re.compile(
    rf"^((?:{BROWSERS})-[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)__.*-(?:Default|Profile_[0-9]+)\Z",
    re.IGNORECASE,
)
# a browser extension's own window: its 32-letter id where a host would be
EXTENSION_RE = re.compile(
    rf"^({BROWSERS})-([a-p]{{32}})-(Default|Profile_[0-9]+)\Z", re.IGNORECASE
)
# a page opened from a file: no host at all, the path in the class
LOCAL_PAGE_RE = re.compile(
    rf"^({BROWSERS})-_.*-(?:Default|Profile_[0-9]+)\Z", re.IGNORECASE
)
URL_HOST_RE = re.compile(r"https?://([^/\s\"'?#$]+)", re.IGNORECASE)
HANDLER_RE = re.compile(r"^omarchy-webapp-handler-[A-Za-z0-9._-]+\Z")
IPV4_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){3}\Z")
RAW_WORD_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*\Z")
# one word with a dot in it: a file's name (deploy.sh, a.out) or a
# window's own name for itself (Launcher.exe, Paintr-2.10)
FILE_WORD_RE = re.compile(r"^[A-Za-z0-9_+-][A-Za-z0-9._+-]*\Z")
# M252: what such a word must end in to be a file a terminal runs by its
# name, a script or a built program; and the two classes Omarchy gives a
# terminal window itself. Any other is a window nothing names: "Terminal"
# for every word with a dot put a Wine window's time in the Terminal row.
RUN_ENDINGS = frozenset(
    ["sh", "bash", "zsh", "fish", "py", "pl", "rb", "lua", "js", "php", "out", "bin", "run"]
)  # fmt: skip
OMARCHY_TERMINALS = frozenset(["TUI.float", "TUI.tile"])
OMARCHY_TUI = "org.omarchy."

HANDLER_MAX_BYTES = 64 * 1024
MANIFEST_MAX_BYTES = 256 * 1024
MESSAGES_MAX_BYTES = 2 * 1024 * 1024
NAME_MAX_CHARS = 60

TERMINAL = "Terminal"
BROWSER = "Browser"
UNNAMED = "Unnamed app"

# The browser a window-class prefix may be: its stored key, and its folder
# under the config home. Chromium's windows say "chrome" too.
BROWSER_KEYS = {
    "chrome": ("google-chrome", "chromium"),
    "chromium": ("chromium",),
    "brave": ("brave",),
    "msedge": ("microsoft-edge",),
    "vivaldi": ("vivaldi",),
}
BROWSER_FOLDERS = {
    "google-chrome": "google-chrome",
    "chromium": "chromium",
    "brave": os.path.join("BraveSoftware", "Brave-Browser"),
    "microsoft-edge": "microsoft-edge",
    "vivaldi": "vivaldi",
}
# where a store listing's tagline starts ("Name: what it does")
TAGLINE_MARKS = (":", " - ", " \u2013 ")
# the few names whose spelling is fixed, as a host or inside a cleaned name
FIXED_SPELLINGS = {
    "github": "GitHub",
    "youtube": "YouTube",
    "linkedin": "LinkedIn",
    "whatsapp": "WhatsApp",
}
# Omarchy's own windows whose launcher does not say what they are (M175).
# The window `omarchy-agent` opens for the default coding agent is "Agent"
# in its launcher and on its key; the launcher's own Comment says what it
# starts: "a coding agent in a terminal". A built-in, so the row reads the
# same with the launcher and without it; a rename still wins.
OMARCHY_WINDOWS = {"org.omarchy.agent": "Coding agent"}
# a second-level label that is part of the suffix under a country's domain
SUFFIX_LABELS = frozenset(["co", "com", "org", "net", "ac", "gov", "edu"])
# a reverse-DNS id's last part that says nothing about which app it is
GENERIC_PARTS = frozenset(
    ["desktop", "app", "application", "client", "linux", "gui", "main", "electron"]
)
# what a two-part window id starts with (org.quickshell); any other word
# with a dot in it is a file run in a terminal (deploy.sh, a.out) or a
# window's own name for itself (M252)
ID_HEADS = frozenset(
    ["org", "com", "net", "io", "dev", "app", "ai", "me", "md", "im", "co",
     "de", "uk", "fr", "nl", "eu", "us", "ca", "ch", "se", "xyz"]
)  # fmt: skip


# ---- where to look ---------------------------------------------------------------


def test_root():
    """Under the test suite, the one folder a test names for all of this
    (WORLDPOINT_TEST_NAMES; "" when it names none); None outside it. A test
    never reads this machine's PATH, Omarchy or browsers (M123)."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return None
    return os.environ.get("WORLDPOINT_TEST_NAMES", "")


def command_dirs():
    root = test_root()
    if root is not None:
        return [os.path.join(root, "bin")] if root else []
    return [d for d in os.environ.get("PATH", "").split(":") if os.path.isabs(d)]


def omarchy_app_dirs():
    """Omarchy's own launchers, as it ships them: read after every XDG
    folder, so a launcher the user removed still names its window."""
    root = test_root()
    if root is None:
        base = os.environ.get("OMARCHY_PATH") or "/usr/share/omarchy"
    else:
        base = os.path.join(root, "omarchy") if root else ""
    if not base or not os.path.isabs(base):
        return []
    return [
        os.path.join(base, "applications"),
        os.path.join(base, "default", "applications"),
    ]


def browser_home():
    root = test_root()
    if root is not None:
        return os.path.join(root, "browsers") if root else ""
    return os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )


def read_capped(path, cap):
    """A regular file's text when it is UTF-8 and no larger than cap, else None."""
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            return None
        with open(path, "rb") as f:
            raw = f.read(cap + 1)
    except OSError:
        return None
    if len(raw) > cap:
        return None
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


# ---- launchers -------------------------------------------------------------------


def one_name(names):
    """The one name in a set, else None: two different names are no match."""
    return next(iter(names)) if len(names) == 1 else None


def trimmed_class(wm):
    """A web app launcher's StartupWMClass as the tracker stores its window:
    chrome-<host>__<path>-Default is chrome-<host>, lower case; "" for any
    other class."""
    m = WEB_CLASS_RE.match(wm or "")
    return m.group(1).lower() if m else ""


def bare_host(host):
    host = host.lower().rsplit("@", 1)[-1].split(":", 1)[0]
    return host[4:] if host.startswith("www.") and len(host) > 4 else host


def exec_words(exe):
    try:
        return shlex.split(exe or "")
    except ValueError:
        return []


def exec_facts(exe):
    """(command, alone, app ids) of an Exec= line: the basename of what it
    runs, whether it runs it with nothing but field codes (%U), and the ids
    it names its window with (--app-id=x, --class=x), lower case."""
    words = exec_words(exe)
    if not words:
        return "", False, frozenset()
    ids = set()
    for w in words[1:]:
        for flag in ("--app-id=", "--class="):
            if w.startswith(flag) and len(w) > len(flag):
                ids.add(w[len(flag) :].lower())
    alone = all(w.startswith("%") for w in words[1:])
    return os.path.basename(words[0]), alone, frozenset(ids)


def find_command(name, dirs):
    """The first regular, runnable file of that name in dirs, or ""."""
    if not name or "/" in name:
        return ""
    for d in dirs:
        path = os.path.join(d, name)
        try:
            if stat.S_ISREG(os.stat(path).st_mode) and os.access(path, os.X_OK):
                return path
        except OSError:
            continue
    return ""


def handler_hosts(command, dirs):
    """The hosts of the URLs an Omarchy web app handler opens: the script
    itself is read, its comment lines left out (a comment may name any
    site). Nothing for any other command."""
    if not HANDLER_RE.match(command or ""):
        return frozenset()
    text = read_capped(find_command(command, dirs), HANDLER_MAX_BYTES)
    hosts = set()
    for line in (text or "").splitlines():
        if not line.lstrip().startswith("#"):
            hosts.update(bare_host(h) for h in URL_HOST_RE.findall(line))
    return frozenset(hosts)


def one_hit(hits):
    """(the one Name, every file id) of launcher entries, else (None, ()):
    two different names are no match (M149). Index entries are the
    engine's: (file id, Name, class, hosts, exec facts)."""
    name = one_name({e[1] for e in hits})
    return (name, tuple(sorted({e[0] for e in hits}))) if name else (None, ())


def launched_hit(key, index):
    """(Name, file ids) of the one launcher that starts this window without
    naming it as its class: its Exec gives the window this id (--app-id=),
    or it is Omarchy's terminal window for this command
    (org.omarchy.<command>), or its Exec runs this command and nothing
    else."""
    k = key.lower()
    by_flag = [e for e in index if k in e[4][2]]
    if by_flag:
        return one_hit(by_flag)
    tui = [e for e in index if (e[2] or "").lower() == OMARCHY_TUI + k]
    if tui:
        return one_hit(tui)
    return one_hit([e for e in index if e[4][1] and e[4][0].lower() == k])


def launched_name(key, index):
    return launched_hit(key, index)[0]


def family_hit(key, index):
    """For a reverse-DNS id, (Name, file ids) of the launcher whose own id
    it extends: com.example.app.picker is com.example.app's window. The
    launcher's id needs three parts, so org.gnome never claims a family."""
    k = key.lower()
    best, hits = 0, []
    for e in index:
        for own in (e[0], e[2] or ""):
            own = own.lower()
            if own.count(".") < 2 or not k.startswith(own + "."):
                continue
            if len(own) > best:
                best, hits = len(own), []
            if len(own) == best:
                hits.append(e)
    return one_hit(hits)


def family_name(key, index):
    return family_hit(key, index)[0]


# ---- browser extensions ----------------------------------------------------------


def message_of(folder, manifest, value):
    """A manifest string, looked up in the default locale when it is a
    __MSG_key__ placeholder."""
    if not isinstance(value, str):
        return ""
    m = re.fullmatch(r"__MSG_(.+)__", value.strip())
    if not m:
        return value
    locale = manifest.get("default_locale")
    if not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z0-9_]+", locale):
        return ""
    path = os.path.join(folder, "_locales", locale, "messages.json")
    try:
        doc = json.loads(read_capped(path, MESSAGES_MAX_BYTES) or "")
    except ValueError:
        return ""
    if not isinstance(doc, dict):
        return ""
    for k, v in doc.items():
        if k.lower() == m.group(1).lower() and isinstance(v, dict):
            return v.get("message") if isinstance(v.get("message"), str) else ""
    return ""


def plain_name(text):
    """A name fit to show: one line, no unseen character, not too long."""
    name = " ".join(str(text or "").split())
    if not name or len(name) > NAME_MAX_CHARS or not name.isprintable():
        return ""
    return name


def manifest_name(folder):
    """An unpacked extension's own name: its short name when it gives one."""
    try:
        manifest = json.loads(
            read_capped(os.path.join(folder, "manifest.json"), MANIFEST_MAX_BYTES) or ""
        )
    except ValueError:
        return ""
    if not isinstance(manifest, dict):
        return ""
    for field in ("short_name", "name"):
        name = plain_name(message_of(folder, manifest, manifest.get(field)))
        if name:
            return short_title(name)
    return ""


def short_title(name):
    """A store listing's name without its tagline: cut at the first ":",
    " - " or " – " ("Honey: Automated Coupons & Rewards" is Honey). A cut
    that would leave nothing leaves the name whole."""
    cuts = [name.find(mark) for mark in TAGLINE_MARKS if mark in name]
    head = name[: min(cuts)].strip() if cuts else name
    return head or name


def extension(prefix, ext_id, profile, home):
    """(name, browser key) of an extension's window: its own name from the
    browser's copy of its manifest, and the browser that holds it. Either is
    "" when it cannot be told: two browsers holding it under different
    names name nothing."""
    names, holders = set(), []
    for browser in BROWSER_KEYS.get(prefix.lower(), ()) if home else ():
        base = os.path.join(home, BROWSER_FOLDERS[browser], profile.replace("_", " "),
                            "Extensions", ext_id.lower())  # fmt: skip
        try:
            versions = sorted(os.listdir(base))
        except OSError:
            continue
        holders.append(browser)
        for version in reversed(versions):
            name = manifest_name(os.path.join(base, version))
            if name:
                names.add(name)
                break
    return one_name(names) or "", holders[0] if len(holders) == 1 else ""


# ---- cleaned names ---------------------------------------------------------------


def words_of(text):
    """Its words, each with a capital: budget-now-login -> Budget Now
    Login. Only the first letter changes, so PdfCraft stays PdfCraft."""
    words = [w for w in re.split(r"[-_.\s]+", text) if w]
    return " ".join(FIXED_SPELLINGS.get(w.lower(), w[0].upper() + w[1:]) for w in words)


def host_name(host):
    """A web app's host as a word: the label people know it by (github.com
    -> GitHub, app.zoom.us -> Zoom, intranet -> Intranet). "" for an
    address, which names nothing."""
    host = bare_host(host)
    if not host or IPV4_RE.match(host):
        return ""
    labels = [p for p in host.split(".") if p]
    if len(labels) > 1:
        tld = labels.pop()
        if len(tld) == 2 and len(labels) > 1 and labels[-1] in SUFFIX_LABELS:
            labels.pop()
    return words_of(labels[-1]) if labels else ""


def id_part(key):
    """A dotted id's meaningful last part, as stored: org.gnome.Nautilus ->
    Nautilus, com.example.chat.desktop -> chat."""
    parts = [p for p in key.split(".") if p]
    while len(parts) > 2 and parts[-1].lower() in GENERIC_PARTS:
        parts.pop()
    return parts[-1] if parts else ""


def id_name(key):
    """That part as words: org.gnome.Nautilus -> Nautilus."""
    return words_of(id_part(key))


def is_window_id(key):
    """org.quickshell: two parts, the first a domain's. (Three parts and
    more are the engine's REVERSE_DNS_RE.)"""
    head, dot, rest = key.partition(".")
    return bool(dot) and head.lower() in ID_HEADS and bool(rest)


def omarchy_command(key):
    """The command Omarchy's terminal launcher named this window after
    (org.omarchy.btop -> btop), or ""."""
    if key.lower().startswith(OMARCHY_TUI) and len(key) > len(OMARCHY_TUI):
        return key[len(OMARCHY_TUI) :]
    return ""


def runs_by_name(key):
    """Whether a word with a dot is a file a terminal runs by its name
    (M252): a script's or a built program's ending, or one of Omarchy's
    own two classes for a terminal window."""
    return key in OMARCHY_TERMINALS or key.rpartition(".")[2].lower() in RUN_ENDINGS


def plain_word(key, dirs):
    """(label, source) for a key that is one bare word nothing names. A
    two-part window id is cleaned; any other plain word with a dot is a
    file run in a terminal when its ending says so or the PATH can run it
    (M252), else a window nothing names, cleaned; a word with a capital or
    a space is already a name (a window's class, a game's title: commands
    are lower case); a command this machine can run was typed in a
    terminal; any other raw word is a window nothing names, and is
    cleaned."""
    if is_window_id(key):
        return id_name(key) or UNNAMED, "cleaned"
    if "." in key and FILE_WORD_RE.match(key):
        if runs_by_name(key) or (RAW_WORD_RE.match(key) and find_command(key, dirs)):
            return TERMINAL, "terminal"
        return words_of(key) or UNNAMED, "cleaned"
    if not RAW_WORD_RE.match(key):
        return key, "kept"
    if find_command(key, dirs):
        return TERMINAL, "terminal"
    return words_of(key) or UNNAMED, "cleaned"
