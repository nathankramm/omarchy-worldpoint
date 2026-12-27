"""What a tick knew when the disk was too full to keep it (M193).

At 0 bytes free the tick cannot append its sample or write alerts.json. It
works out the level and the notifications in memory all the same, and what
it could not write goes here instead: one small document in the runtime
folder, a tmpfs a full disk cannot take away (as the read-only marker,
D102). The next tick starts from it, so "Updates blocked" is told once and
not every 15 minutes, and every card in between says what that tick saw.

The document holds the alerts document and that tick's one sample, for the
state folder it names. A tick that saves again writes it empty. Nothing
here is ever removed: the runtime folder goes with the session. A document
that cannot be written means a notification may repeat, never go missing.
"""

import errno
import json
import os

APP = "worldpoint"
NAME = "unsaved.json"
SCHEMA = 1
# a disk with no room: no space left on it, or a quota used up
FULL = (errno.ENOSPC, errno.EDQUOT)


def full(error):
    """Whether a write failed because the disk has no room."""
    return isinstance(error, OSError) and error.errno in FULL


def path():
    """The document, or None under the test suite without XDG_RUNTIME_DIR: a
    test never touches the real runtime folder."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    if not base and os.environ.get("WORLDPOINT_TESTING") == "1":
        return None
    return os.path.join(base or f"/run/user/{os.getuid()}", APP, NAME)


def write(doc):
    """Whether the document was written: whole, through a file beside it,
    and private (the folder 0700, the file 0600)."""
    target = path()
    if target is None:
        return False
    beside = target + ".tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
        with os.fdopen(os.open(beside, flags, 0o600), "w", encoding="utf-8") as f:
            json.dump(doc, f)
        os.replace(beside, target)
    except OSError:
        return False
    return True


def keep(folder, alerts_doc, sample):
    """What a tick could not write to `folder`, kept; whether it was."""
    return write(
        {"schema": SCHEMA, "folder": folder, "alerts": alerts_doc, "sample": sample}
    )


def held(folder):
    """The document a tick kept for `folder`, or None: none kept, one for
    another state folder, or one that cannot be read."""
    target = path()
    if target is None:
        return None
    try:
        with open(target, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return None
    return doc if doc.get("folder") == folder else None


def clear(folder):
    """A tick saved again: the document kept for `folder` is written empty,
    so it is never read as the newest word a second time."""
    if held(folder) is not None:
        write({"schema": SCHEMA})
