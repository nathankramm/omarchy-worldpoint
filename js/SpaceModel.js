// Pure helpers shared by the QML and Node tests. No formatting and no maths
// on sizes: the engine owns those (the Iron Rule).

// The colour for an engine colour role. Roles are the card's `colour` strings;
// "yellow" is the engine's contrast-checked theme yellow, because Commons.Color
// has no warning token. An unknown role paints muted rather than throwing.
function colourOf(role, color, palette) {
  if (!color) return ""
  if (role === "yellow")
    return palette && palette.yellow ? palette.yellow : color.urgent
  if (role === "foreground") return color.foreground
  if (role === "accent") return color.accent
  if (role === "urgent") return color.urgent
  return color.muted
}

// Where the chart's note goes (pixels, its top left), so it never overlaps
// drawn data (D131): the samples' line and the area under it fill the box
// from the first to the last point, from the highest point down to the
// baseline. The note takes the wider empty side when it fits there at its
// usual height, else the empty band above the data, else the top left.
// Geometry only: the engine owns every number on the card.
function notePlace(points, noteW, noteH, width, plotH, pad) {
  var usualY = Math.round(plotH * 0.42 - noteH / 2)
  if (!points || points.length === 0)
    return { x: Math.round((width - noteW) / 2), y: usualY }
  var minX = 1
  var maxX = 0
  var maxY = 0
  for (var i = 0; i < points.length; i++) {
    minX = Math.min(minX, points[i].x)
    maxX = Math.max(maxX, points[i].x)
    maxY = Math.max(maxY, points[i].y)
  }
  var left = minX * width - pad
  var right = width - maxX * width - pad
  var side =
    left >= right
      ? { from: 0, room: left }
      : { from: maxX * width + pad, room: right }
  if (side.room >= noteW + 2 * pad)
    return {
      x: Math.round(side.from + (side.room - noteW) / 2),
      y: usualY,
    }
  var above = plotH - maxY * plotH - pad
  if (above >= noteH + pad)
    return {
      x: Math.round((width - noteW) / 2),
      y: Math.round((above - noteH) / 2),
    }
  return { x: 0, y: 0 }
}

// The Service's clock (D150). Qt's Timer counts awake time only: it stops in
// suspend, so a 15-minute Timer fires as late after a resume as the machine
// slept. The card's times are wall-clock epochs. So the tick is due by the
// wall clock (a whole interval since the last one started, or the clock went
// back past it), checked every 30 s and when a card opens.
function tickDue(lastTick, now, interval) {
  return now < lastTick || now - lastTick >= interval
}

// Awake seconds left before the card counts as stalled: a newer sample
// (another stale_after) starts the count again from the engine's deadline;
// else `awake` seconds of awake time went by. A sleep spends none of it.
function awakeLeft(left, staleAfter, seenStaleAfter, now, awake) {
  if (staleAfter !== seenStaleAfter) return staleAfter - now
  return left - awake
}

// Stalled (D67): the plugin itself is stuck, a tick overdue while the
// machine was awake; never because it slept. No deadline (0) never stalls.
function stalled(staleAfter, left) {
  return staleAfter > 0 && left <= 0
}

// The stalled line's words (D67): the engine gives steps, each with the epoch
// after which its text holds ("not updated since 14:54", then "…since
// yesterday 14:54", then a date); the last one whose time has passed is the
// line. A comparison of two engine epochs, never a sum.
function staleText(steps, now) {
  var text = ""
  for (var i = 0; steps && i < steps.length; i++)
    if (now >= steps[i].after) text = steps[i].text
  return text
}

// What the hover card's disk line says under itself, or "": once the plugin
// has stalled, since when (nothing else on the line can be trusted then);
// else the gravest warning's fact, so a read-only disk or a full /boot is
// said in words where the user looks, not by a colour (M52).
function diskNote(doc, stalled, now) {
  if (!doc || doc.state !== "ok") return ""
  if (stalled && doc.glance) return staleText(doc.glance.stale_steps, now)
  var first = doc.warnings && doc.warnings.length > 0 ? doc.warnings[0] : null
  return first && first.fact ? first.fact : ""
}

// Whether the drive glyph sits beside the mark: from Low on (the engine's
// level ids, never a number), and whenever the engine names a warning whose
// What now a click opens, whatever the level: a read-only disk at Fine must
// not look like nothing (M52).
function diskShown(face, levelId) {
  if (!face) return false
  if (levelId === "low" || levelId === "critical" || levelId === "blocked")
    return true
  return typeof face.click_panel === "string" && face.click_panel !== ""
}

// When a due scan starts (M62). The 15-minute sample is cheap and never
// waits; the daily scan walks the disk, so it takes the first good moment of
// the session instead of the first tick:
//   - a scan that may not wait (the engine says so: the first ever, after
//     setup, a retry, after a cleanup, at Low or worse) starts at once;
//   - never in the first SCAN_GRACE seconds the shell is up: a login is busy;
//   - while the user is away (the session locked, or the screensaver up) it
//     starts: nobody is waiting on the machine;
//   - one that was already due when the shell started runs once the grace is
//     over: a session may be too short to ever reach the deadline;
//   - one that became due later waits for an away moment, SCAN_DEADLINE
//     seconds at most, then runs anyway (the engine lowers its priority).
// `upFor` is awake seconds since the shell started, `dueFor` awake seconds
// since the scan became due in this session.
var SCAN_GRACE = 10 * 60
var SCAN_DEADLINE = 2 * 3600
function scanStarts(due, mayWait, upFor, away, dueAtStart, dueFor) {
  if (!due) return false
  if (!mayWait) return true
  if (upFor < SCAN_GRACE) return false
  if (away || dueAtStart) return true
  return dueFor >= SCAN_DEADLINE
}

// The task the card offers where the user is (M63): a named job for the
// AI, one click away, where its data is, named as its row of the Ask page
// (M73). Time: where the time went. Space's Trend: why the disk fills up, only while the engine says it is growing
// (a steady disk has nothing to explain, M66). Cleanup from Low on (the
// engine's level ids): free up space. An app's page has its own actions;
// elsewhere, none.
function taskFor(half, spacePage, levelId, onAppPage, growing) {
  if (onAppPage) return ""
  if (half === "time") return "where-did-my-time-go"
  if (half !== "space") return ""
  if (spacePage === "trend") return growing ? "why-is-my-disk-filling-up" : ""
  var low = levelId === "low" || levelId === "critical" || levelId === "blocked"
  return spacePage === "reclaim" && low ? "free-up-space" : ""
}

// The Space pages a visit can land on; "setup" and "panel" are reached only
// through the rules below and a warning's link.
var SPACE_PAGES = ["used", "reclaim", "trend", "unused", "caches"]

// The Space page a visit lands on (M49, M65), whichever way it came: the bar,
// the Time · Space switch, a toast. Every answer is a page that paints, so
// the Space half is never blank, and it is always the disk: where sizes are
// not exact, Trend alone (free space and its history are always exact); else
// the page asked for, Usage when that is no page at all. The one-time setup
// is never where a visit lands: it is one line on Trend, for whoever wants it.
function entryPage(page, exactness) {
  if (exactness && exactness.full !== true) return exactPage(page)
  return SPACE_PAGES.indexOf(page) >= 0 ? page : "used"
}

// Where sizes are not exact, the pages that still tell the truth: Trend
// (free space and its history) and Unused apps, which judges apps by screen
// time and needs no measured folder (M53). Anything else is Trend.
function exactPage(page) {
  return page === "unused" ? "unused" : "trend"
}

// The page an open Space half moves to when what is exact changes under it:
// a setup panel that is gone gives way; Trend alone gives way to Usage once
// the first measured scan lands; a sizes page that lost its exact sizes goes
// back to the entry page. Anything else stays where the user is.
function settledPage(page, exactness, wasTrendOnly) {
  var full = !!exactness && exactness.full === true
  if (page === "setup" && !(exactness && exactness.panel))
    return entryPage("used", exactness)
  if (page === "trend" && full && wasTrendOnly) return "used"
  var sizes = page === "used" || page === "reclaim" || page === "caches"
  if (exactness && !full && sizes) return entryPage(page, exactness)
  return page
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    colourOf: colourOf,
    notePlace: notePlace,
    tickDue: tickDue,
    awakeLeft: awakeLeft,
    stalled: stalled,
    taskFor: taskFor,
    scanStarts: scanStarts,
    SCAN_GRACE: SCAN_GRACE,
    SCAN_DEADLINE: SCAN_DEADLINE,
    staleText: staleText,
    diskNote: diskNote,
    diskShown: diskShown,
    entryPage: entryPage,
    exactPage: exactPage,
    settledPage: settledPage,
  }
}
