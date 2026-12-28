"""A test's stand-in for something the Space half reads of the machine: the
disk, the boot, the mount table. Honoured under the test suite only (M230).

And the other side of the same line: under the test suite nothing that
writes runs on the real account's folders (D38, M282)."""

import os
import sys

APP = "worldpoint"


def named(name):
    """What the environment names as this stand-in (a WORLDPOINT_TEST_ name),
    and only while the test suite runs (WORLDPOINT_TESTING=1): on a live
    install one left in the shell's environment changes nothing. None when
    the suite is not running, or when none is named."""
    if os.environ.get("WORLDPOINT_TESTING") != "1":
        return None
    return os.environ.get(name) or None


def suite_runs():
    return named("WORLDPOINT_TESTING") is not None


class Unnamed(Exception):
    """Under the test suite, something of the machine was asked for and no
    test named its stand-in (M306). Not an OSError: the verb refuses
    (exit 3), it does not say that a disk could not be read."""

    def __init__(self, what, name):
        super().__init__(
            f"WORLDPOINT_TESTING=1 and no test named {what} ({name}, M306)"
        )


def real_home():
    """The account's own home: by the password database, never by $HOME,
    which a test sets. WORLDPOINT_TEST_REAL_HOME stands in for it in the
    guards' own tests: one that aimed HOME at the real home would write it
    the moment a guard broke. None when the database has no such account."""
    try:
        import pwd

        hook = named("WORLDPOINT_TEST_REAL_HOME")
        return hook or pwd.getpwuid(os.getuid()).pw_dir
    except (KeyError, ImportError):
        return None


def the_users(*folders):
    """Under the test suite, whether one of `folders` is the real account's:
    the folder Worldpoint keeps its state in, or its history and settings.
    Outside the suite never: there those are the ones to write. With no
    account to compare with, every folder may be its own."""
    if not suite_runs():
        return False
    home = real_home()
    if home is None:
        return True
    real = (os.path.join(home, ".local", "state", APP),
            os.path.join(home, ".config", "omarchy", APP))  # fmt: skip
    real = {os.path.realpath(p) for p in real}
    return any(os.path.realpath(f) in real for f in folders)


def own_folders():
    """Where this run would keep Worldpoint's things: its state, the Space
    half's settings, and the Time half's folder, which follows HOME."""
    home = os.path.expanduser("~")
    state = os.environ.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return (os.path.join(state, APP), os.path.join(config, "omarchy", APP),
            os.path.join(home, ".config", "omarchy", APP))  # fmt: skip


def refuses(what, *folders):
    """Whether a run that writes must stop here: one of `folders` (this
    run's own when none is named) is the real account's and the test
    suite runs. It says so on stderr; the caller answers 3, as the Space
    engine's tick does (D38)."""
    if not the_users(*(folders or own_folders())):
        return False
    print(f"refusing to {what}: these are the real account's folders and "
          "WORLDPOINT_TESTING=1 (D38)", file=sys.stderr)  # fmt: skip
    return True


if __name__ == "__main__":
    # bin/worldpoint asks before a verb that writes, hands off or moves
    sys.exit(3 if refuses(" ".join(sys.argv[1:]) or "run") else 0)
