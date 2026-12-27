"""The two forecast lanes (§6 "Slow lane", "Fast lane").

Both read only real samples (never WORLDPOINT_FAKE_AVAIL's), in time order: a
sample whose clock went backwards is dropped, as is one from more than an
hour in the future.

Slow lane: the median of pairwise slopes (Theil–Sen) over the samples since
the last jump (a step of more than 5 GiB between consecutive samples) and
within 14 days. It needs 5 days and 96 samples, or 10 days and 40 (a laptop
awake an hour a day, M265). With more than 63 samples it
fits 63 evenly spaced ones (index round-half-up(k * (n - 1) / 62), k = 0..62,
so 1,953 pairs, under the blueprint's 2,000; D19). The range is the 10th and
90th percentile slopes (linear interpolation, position p * (m - 1)). The
target is Critical, never zero.

Jumps that keep coming are part of the trend (M194). The same fit is run
over what the jumps of the last 28 days alone add up to. Where 7 in 10 of
its pairs of samples have a fall between them, the jumps are a rate of their
own: the slope is then fitted over the 14 days with every jump taken out,
not only since the last one, and the jumps' rate is added to it and to both
ends of its range. One jump, or several close together, never reach 7 in
10: they are left out, as before, and the lane says a fall was left out
(`falls_left_out`), so the rate is never shown as the whole of it.

Fast lane: the rate over the last hour of contiguous samples (no gap over 30
minutes, one boot). A check runs every 30 minutes; two checks in a row that
each see the 10 GiB gate within 6 hours fire it, at most once in 6 hours.
"""

import bisect
import itertools

import levels
import units

GIB = units.GIB
DAY = units.DAY
HOUR = 3600
JUMP = 5 * GIB
SLOW_WINDOW = 14 * DAY
# the jumps' own rate looks back twice as far: a weekly one shows four times
STEP_WINDOW = 2 * SLOW_WINDOW
# the share of sample pairs that must have a fall between them. One jump
# gives at most 1 in 2, two at most 2 in 3, three spread out 3 in 4.
STEP_SHARE = 0.7
SLOW_MIN_SPAN = 5 * DAY
SLOW_MIN_SAMPLES = 96
# A laptop awake an hour a day never has 96 samples inside the 14 days
# (M265). Over ten days 40 are enough, an hour's four a day: the slope is
# the median over pairs of samples, and nearly all of those are days apart
SLOW_SPARSE_SPAN = 10 * DAY
SLOW_SPARSE_SAMPLES = 40
FIT_POINTS = 63
REARM_DAYS = 21
GAP = 30 * 60
FAST_WINDOW = HOUR
FAST_SLACK = 5 * 60  # a tick lands a little after its 15-minute mark (D18)
FAST_MIN_SPAN = 30 * 60
# a check per 30 minutes, with 2 minutes of tick slack (D18)
CHECK_EVERY = 30 * 60 - 2 * 60
CHECK_PAIR = HOUR  # two checks are "in a row" if the earlier is within the hour
FAST_HORIZON = 6 * HOUR
FAST_COOLDOWN = 6 * HOUR


def ordered(samples, now):
    """Real samples as one clock running forward wrote them (M228): the
    longest run in strictly rising time. A line a clock gone back wrote is
    dropped (D20), and so are the few a clock that ran ahead wrote, never
    the real ones written after them."""
    usable = []
    for s in samples:
        if s.get("fake") or s["t"] > now + units.FUTURE_SLACK:
            continue
        usable.append(s)
    return rising(usable)


def rising(lines):
    """The longest run of `lines` in strictly rising time and, of two as
    long, the one written first: D20's own run wherever no longer one can
    be read."""
    # ahead[i]: how many lines the longest rising run that begins at line i
    # holds, found from the file's end (each time is taken negative, so the
    # run looked up among `ends` is a rising one)
    ahead, ends = [0] * len(lines), []
    for i in range(len(lines) - 1, -1, -1):
        at = bisect.bisect_left(ends, -lines[i]["t"])
        ahead[i] = at + 1
        ends[at : at + 1] = [-lines[i]["t"]]
    # The first line that begins a run of the length still needed is always
    # dated after the one taken before it: one dated at or before it could
    # stand in its place, and the run from there would be longer than the
    # longest.
    out, need = [], len(ends)
    for i, s in enumerate(lines):
        if ahead[i] == need:
            out.append(s)
            need -= 1
    return out


def jumps(series):
    """[(t, delta)] for each step of more than 5 GiB between neighbours."""
    return [
        (b["t"], b["avail"] - a["avail"])
        for a, b in itertools.pairwise(series)
        if abs(b["avail"] - a["avail"]) > JUMP
    ]


def since_last_jump(series):
    start = 0
    for i in range(1, len(series)):
        if abs(series[i]["avail"] - series[i - 1]["avail"]) > JUMP:
            start = i
    return series[start:]


def jumps_alone(window):
    """The window as its jumps alone would leave it: each sample holds what
    the jumps up to it add up to, and nothing of the use between them."""
    out, total = [], 0
    for i, s in enumerate(window):
        step = s["avail"] - window[i - 1]["avail"] if i else 0
        if abs(step) > JUMP:
            total += step
        out.append({"t": s["t"], "avail": total})
    return out


def without_jumps(window):
    """The window with every jump taken out: the use between them."""
    return [
        {**s, "avail": s["avail"] - j["avail"]}
        for s, j in zip(window, jumps_alone(window), strict=True)
    ]


def step_rate(alone):
    """Bytes a day the jumps themselves fall by (< 0), or 0.0 when they are
    no trend (M194): the fit's own median, over what the jumps add up to. A
    trend only where 7 in 10 of the pairs of samples have a fall between
    them, and one that shows ("0.1 GiB a day" or more). Never above 0:
    cleanups that keep coming promise nothing."""
    all_slopes = slopes(fit_points(alone))
    if not all_slopes or percentile(all_slopes, STEP_SHARE) >= 0:
        return 0.0
    rate = median(all_slopes) * DAY
    return rate if units.rate_tenths(rate) else 0.0


def step_part(series, now):
    """(bytes a day, a fall left out?) from the jumps of the last 28 days:
    their own rate where they are a trend, else whether one of them was a
    fall the rate does not hold."""
    alone = jumps_alone([s for s in series if s["t"] >= now - STEP_WINDOW])
    rate = step_rate(alone)
    fell = any(b["avail"] < a["avail"] for a, b in itertools.pairwise(alone))
    return rate, fell and not rate


def fit_points(series):
    n = len(series)
    if n <= FIT_POINTS:
        return series
    last = FIT_POINTS - 1
    return [series[(2 * k * (n - 1) + last) // (2 * last)] for k in range(FIT_POINTS)]


def median(values):
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def percentile(values, p):
    s = sorted(values)
    pos = p * (len(s) - 1)
    lo = int(pos)
    if lo + 1 >= len(s):
        return s[-1]
    return s[lo] + (s[lo + 1] - s[lo]) * (pos - lo)


def slopes(points):
    return [
        (b["avail"] - a["avail"]) / (b["t"] - a["t"])
        for i, a in enumerate(points)
        for b in points[i + 1 :]
    ]


def days_until(avail, line, per_day):
    """Days until `avail` falls to `line` at `per_day` bytes a day (< 0)."""
    if per_day >= 0:
        return None
    return (avail - line) / -per_day


def enough(span, count):
    """Whether a window of `count` samples over `span` seconds carries a
    trend: 5 days and 96 samples, or 10 days and 40 (M265)."""
    if span >= SLOW_MIN_SPAN and count >= SLOW_MIN_SAMPLES:
        return True
    return span >= SLOW_SPARSE_SPAN and count >= SLOW_SPARSE_SAMPLES


def learning_days(span_days, count):
    """While learning: the whole days until the window is long enough for
    the samples it holds, or None when samples are what is missing (M265).
    Under five days it counts to five, when a laptop in daily use is ready;
    from there the ten days that 40 samples need are all there is to wait
    for, and with fewer no count of days would come true."""
    if span_days < SLOW_MIN_SPAN // DAY:
        return SLOW_MIN_SPAN // DAY - span_days
    if count >= SLOW_SPARSE_SAMPLES and span_days < SLOW_SPARSE_SPAN // DAY:
        return SLOW_SPARSE_SPAN // DAY - span_days
    return None


def slow_lane(samples, now, critical_line, series=None):
    """{state, ...}: state no-data · learning · steady · falling · freeing ·
    below (already under Critical). Rates are bytes a day. Below Critical but
    still above the update gate, the lane also forecasts the gate (D50):
    gate_days, gate_days_soonest, gate_days_latest from the same fit.
    step_per_day: the part of per_day that is jumps which keep coming, 0.0
    where they are no trend; falls_left_out: a fall among the last 28 days'
    jumps is in no rate (M194)."""
    series = ordered(samples, now) if series is None else series
    if not series:
        return {"state": "no-data", "jumps": []}
    steps, left_out = step_part(series, now)
    if steps:
        # the jumps are part of the trend: the fit does not start again at
        # each, it takes the 14 days with them taken out (M194)
        window = without_jumps([s for s in series if s["t"] >= now - SLOW_WINDOW])
    else:
        window = [s for s in since_last_jump(series) if s["t"] >= now - SLOW_WINDOW]
    # the oldest sample: Big changes says "none in 90 days" only once the
    # samples reach that far back (D133)
    out = {"jumps": jumps(series), "first_t": series[0]["t"]}
    out.update(step_per_day=steps, falls_left_out=left_out)
    span = window[-1]["t"] - window[0]["t"] if window else 0
    out["span_days"] = span // DAY
    out["samples"] = len(window)
    if not enough(span, len(window)):
        return {**out, "state": "learning"}
    all_slopes = slopes(fit_points(window))
    per_day = median(all_slopes) * DAY + steps
    low = percentile(all_slopes, 0.10) * DAY + steps
    high = percentile(all_slopes, 0.90) * DAY + steps
    out.update(per_day=per_day, per_day_low=low, per_day_high=high)
    avail = series[-1]["avail"]
    if per_day < 0 and avail <= critical_line:
        if avail > levels.BLOCKED_ENTER:
            out.update(
                gate_days=days_until(avail, levels.BLOCKED_ENTER, per_day),
                gate_days_soonest=days_until(avail, levels.BLOCKED_ENTER, low),
                gate_days_latest=days_until(avail, levels.BLOCKED_ENTER, high),
            )
        return {**out, "state": "below"}
    if units.rate_tenths(per_day) == 0:
        return {**out, "state": "steady"}
    if per_day > 0:
        return {**out, "state": "freeing"}
    return {
        **out,
        "state": "falling",
        "days": days_until(avail, critical_line, per_day),
        "days_soonest": days_until(avail, critical_line, low),
        "days_latest": days_until(avail, critical_line, high),
    }


def rearm_days(horizon_days):
    """The days to Critical past which the slow lane is armed again: 21,
    one and a half times the 14 days the horizon ships at, and one and a
    half times a longer horizon (M264). A line under the horizon would arm
    it again before it could fire; one at the horizon, each time the
    forecast moved by a day."""
    return max(REARM_DAYS, horizon_days * 3 / 2)


def slow_decision(lane, state, horizon_days):
    """(fire, armed): fire once when Critical is under the horizon; re-arm
    only once the projection passes `rearm_days` or stops falling."""
    armed = state.get("armed", True)
    if lane["state"] in ("no-data", "learning", "below"):
        return False, armed
    if lane["state"] != "falling" or lane["days"] > rearm_days(horizon_days):
        return False, True
    if armed and lane["days"] < horizon_days:
        return True, False
    return False, armed


def contiguous_tail(series):
    """The newest run with no gap over 30 minutes and one boot id."""
    if not series:
        return []
    start = len(series) - 1
    while start > 0:
        a, b = series[start - 1], series[start]
        if b["t"] - a["t"] > GAP or a.get("boot_id") != b.get("boot_id"):
            break
        start -= 1
    return series[start:]


def fast_rate(samples, now, series=None):
    """{state ok · insufficient, rate (bytes/s), hour_delta, delta, span,
    avail, t, boot_id}. `delta` is what free space changed by between the
    window's two ends, `span` seconds apart: what happened, for the card's
    row (M266). `hour_delta` is the rate over an hour, the fast lane's own."""
    run = contiguous_tail(ordered(samples, now) if series is None else series)
    if not run:
        return {"state": "insufficient"}
    last = run[-1]
    window = [s for s in run if s["t"] >= last["t"] - FAST_WINDOW - FAST_SLACK]
    first = window[0]
    base = {"avail": last["avail"], "t": last["t"], "boot_id": last.get("boot_id", "")}
    span = last["t"] - first["t"]
    if span < FAST_MIN_SPAN:
        return {**base, "state": "insufficient"}
    delta = last["avail"] - first["avail"]
    rate = delta / span
    return {**base, "state": "ok", "rate": rate, "hour_delta": rate * HOUR,
            "delta": delta, "span": span}  # fmt: skip


def gate_in(rate):
    """Seconds until the 10 GiB gate at `rate`, or None when not falling."""
    if rate["state"] != "ok" or rate["rate"] >= 0:
        return None
    return (rate["avail"] - levels.BLOCKED_ENTER) / -rate["rate"]


def fast_hit(rate):
    seconds = gate_in(rate)
    return (
        seconds is not None
        and rate["avail"] > levels.BLOCKED_ENTER
        and seconds <= FAST_HORIZON
    )


def fast_decision(rate, state, now):
    """(fire, new state). state: {last_check: {t, hit, boot_id} | None, last_fire}."""
    last_check = state.get("last_check")
    last_fire = state.get("last_fire", 0)
    if rate["state"] != "ok":
        return False, {"last_check": last_check, "last_fire": last_fire}
    if last_check and rate["t"] - last_check["t"] < CHECK_EVERY:
        return False, {"last_check": last_check, "last_fire": last_fire}
    hit = fast_hit(rate)
    check = {"t": rate["t"], "hit": hit, "boot_id": rate["boot_id"]}
    in_a_row = (
        last_check is not None
        and last_check["hit"]
        and last_check.get("boot_id") == rate["boot_id"]
        and rate["t"] - last_check["t"] <= CHECK_PAIR
    )
    fire = hit and in_a_row and now - last_fire >= FAST_COOLDOWN
    return fire, {"last_check": check, "last_fire": now if fire else last_fire}
