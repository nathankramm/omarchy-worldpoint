// What the card says while Service scans (M91, M103, M107): one line and the
// fill under it, read like a media player. "Scanning… 3:12 of about 8 min";
// "Scanning… 0:45" before any scan was timed; "Scanning… 9:05, longer than
// last time" past it. The engine gives the words and when the scan really
// started; the card fills in the count from its own clock. The one text the
// card puts together itself, because only the card can count seconds: the
// engine is never asked every second.
//
//   scanning   the card's `scanning`: {text, started_at, count, count_of,
//              count_late, last_seconds}; started_at 0 when not known
//   now        the card's clock, epoch seconds
//   fallback   the view's plain running line, where nothing better is known

function elapsed(started, now) {
  if (!(started > 0) || !(now >= started)) return -1
  return Math.floor(now - started)
}

// m:ss, the seconds always two digits ("0:45", "9:05", "12:00")
function clock(seconds) {
  var minutes = Math.floor(seconds / 60)
  var rest = seconds % 60
  return minutes + ":" + (rest < 10 ? "0" : "") + rest
}

function filled(words, count) {
  return words ? String(words).replace("{count}", count) : ""
}

// Whether a scan has been timed, so the count has a length to run against.
function timed(scanning) {
  return scanning.last_seconds > 0 && !!scanning.count_of
}

// The line: the engine's word alone where no start is known (never a count
// from a guessed start); the count, and against the last scan's length
// once one was timed; past that length the count goes on, said plainly.
function title(scanning, now, fallback) {
  if (!scanning || !scanning.text) return fallback || ""
  var seconds = elapsed(scanning.started_at, now)
  if (seconds < 0 || !scanning.count) return scanning.text
  var words = scanning.count
  if (timed(scanning))
    words =
      seconds > scanning.last_seconds ? scanning.count_late : scanning.count_of
  return filled(words, clock(seconds))
}

// 0..1 toward the last scan's length, full once past it; -1 (no fill at
// all) where no scan has been timed or the start is not known: a fill that
// moves by guesswork would be faked progress.
function fill(scanning, now) {
  if (!scanning || !timed(scanning)) return -1
  var seconds = elapsed(scanning.started_at, now)
  if (seconds < 0) return -1
  return Math.min(1, seconds / scanning.last_seconds)
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    elapsed: elapsed,
    clock: clock,
    title: title,
    fill: fill,
  }
}
