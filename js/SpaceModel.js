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

// Where the forecast's date goes (pixels, its top left), so it is never on
// its own dotted line: right of the dot, where the line never is; or,
// where the chart ends too soon for that, at the right edge and above the
// line's highest point over the label and the gap beside it. Geometry only.
function datePlace(fromX, fromY, dotX, dotY, labelW, labelH, width, gap) {
  if (dotX + 2 * gap + labelW <= width)
    return { x: dotX + 2 * gap, y: Math.max(0, dotY - labelH / 2) }
  var x = Math.max(0, width - labelW)
  var top = Math.min(
    forecastY(fromX, fromY, dotX, dotY, x - gap),
    forecastY(fromX, fromY, dotX, dotY, x + labelW),
  )
  return { x: x, y: Math.max(0, top - labelH - gap) }
}

// The forecast line's y at a pixel x, held to the line's own ends.
function forecastY(fromX, fromY, dotX, dotY, x) {
  if (!(dotX > fromX)) return Math.min(fromY, dotY)
  var at = Math.max(fromX, Math.min(dotX, x))
  return fromY + ((dotY - fromY) * (at - fromX)) / (dotX - fromX)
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

// An action does it here and the page stays: Scan now, Rescan, Keep, Copy,
// Not now. It is told by its underline in the action colour and carries no
// "›", which is for a link that leaves (docs/design-system.md). By the
// engine's verb, never by the words.
var ACTION_VERBS = ["scan", "rescan", "keep", "copy", "not-now"]
function isAction(verb) {
  return ACTION_VERBS.indexOf(verb) >= 0
}

// A link that asks for a scan (M312), by the engine's verb. While a scan
// runs no page offers one: the scan's own line stands in its place.
var SCAN_VERBS = ["scan", "rescan"]
function asksScan(verb) {
  return SCAN_VERBS.indexOf(verb) >= 0
}

// Whether a scan is a warning's remedy: one of its links asks for one. While
// a scan runs that warning says so where the link was.
function healedByScan(warning) {
  var links = warning && warning.links ? warning.links : []
  for (var i = 0; i < links.length; i++)
    if (asksScan(links[i].verb)) return true
  return false
}

// Whether a page's warnings say the running scan themselves: the page then
// has no second line for it.
function warningSaysScan(warnings) {
  for (var i = 0; warnings && i < warnings.length; i++)
    if (healedByScan(warnings[i])) return true
  return false
}

// Whether the hover's note gives way to the scan going on: the warning it
// would quote is one a scan is the remedy of, or the engine's own word that
// one runs. A graver warning's fact stays, and so does a stall's.
function noteIsScan(doc, stalled, scanning) {
  if (!scanning || stalled || !doc || doc.state !== "ok") return false
  var first = doc.warnings && doc.warnings.length ? doc.warnings[0] : null
  return first !== null && (first.id === "measuring" || healedByScan(first))
}

// A folder's link is a command read from a stored file (M218). The card
// runs it only as Disktree's own on one absolute path: those two words and
// no third, whatever the file holds.
function opensDisktree(argv) {
  if (!argv || argv.length !== 2) return false
  if (argv[0] !== "disktree" || typeof argv[1] !== "string") return false
  return argv[1].charAt(0) === "/"
}

// Whether that line is told as urgent: once stalled, or when the warning it
// quotes is one the engine colours urgent (a read-only disk, Critical). Any
// other warning's fact is plain text, as on the Space page: "Measuring…"
// in red said something was wrong when nothing was.
function diskNoteUrgent(doc, stalled) {
  if (!doc || doc.state !== "ok") return false
  if (stalled && doc.glance) return true
  var quoted = doc.warnings && doc.warnings.length ? doc.warnings[0] : null
  return quoted !== null && quoted.colour === "urgent"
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
    datePlace: datePlace,
    tickDue: tickDue,
    awakeLeft: awakeLeft,
    stalled: stalled,
    taskFor: taskFor,
    scanStarts: scanStarts,
    SCAN_GRACE: SCAN_GRACE,
    SCAN_DEADLINE: SCAN_DEADLINE,
    staleText: staleText,
    diskNote: diskNote,
    isAction: isAction,
    ACTION_VERBS: ACTION_VERBS,
    opensDisktree: opensDisktree,
    asksScan: asksScan,
    healedByScan: healedByScan,
    warningSaysScan: warningSaysScan,
    noteIsScan: noteIsScan,
    diskNoteUrgent: diskNoteUrgent,
    diskShown: diskShown,
    entryPage: entryPage,
    exactPage: exactPage,
    settledPage: settledPage,
  }
}
