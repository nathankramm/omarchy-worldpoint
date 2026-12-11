"""shown.py: a list's shown times add up to its shown total (M157). Pure.

Each row of a list rounded on its own can miss its total by a minute or two
("32m" over rows of 17m, 9m, 7m and 7s). Here the total is rounded once, as
the hero shows it, and its whole minutes go to the rows by largest
remainder: each row gets its whole minutes, and the minutes left over go to
the rows with the largest part of a minute left, then the larger row, then
the earlier one. A row under a minute that gets none shows its seconds; the
rows that show minutes then add up to the total exactly. Under a minute in
all, the same is done with seconds.
"""

MINUTE_MS = 60_000
SECOND_MS = 1000


def half_up(x):
    """JavaScript's Math.round: halves go up."""
    return int(x // 1 + (1 if x % 1 >= 0.5 else 0))


def unit_of(total_ms):
    return MINUTE_MS if total_ms >= MINUTE_MS else SECOND_MS


def units_of(total_ms, unit):
    """The total as it is shown, in whole units (fmt's own rounding)."""
    if total_ms <= 0:
        return 0
    if unit == SECOND_MS:
        return max(1, half_up(total_ms / SECOND_MS))
    return half_up(total_ms / MINUTE_MS)


def apportion(want, parts, unit):
    """`want` whole units over the parts (ms each) by largest remainder: a
    list of whole units, one a part, adding up to `want`."""
    parts = [max(0, int(p)) for p in parts]
    got = [p // unit for p in parts]
    left = want - sum(got)
    order = sorted(range(len(parts)), key=lambda i: (-(parts[i] % unit), -parts[i], i))
    for i in order[: max(0, left)]:
        got[i] += 1
    return got


def unit_text(units, unit, ms, fmt):
    """One part's text: its whole units; a part that got none shows its
    own time (under a minute: its seconds)."""
    if ms <= 0 or units <= 0:
        return fmt(ms)
    if unit == SECOND_MS:
        return f"{units}s"
    if units < 60:
        return f"{units}m"
    h, m = divmod(units, 60)
    return f"{h}h" if m == 0 else f"{h}h {m}m"


def texts(total_ms, parts, fmt, want=None, unit=None):
    """Each part's text, so the shown parts add up to the shown total.
    `want` and `unit`: a sub-list's total as its parent shows it (Active's
    two parts add up to Active's shown minutes, not its own)."""
    unit = unit or unit_of(total_ms)
    want = units_of(total_ms, unit) if want is None else want
    got = apportion(want, parts, unit)
    return [unit_text(u, unit, p, fmt) for u, p in zip(got, parts)], got
