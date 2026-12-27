// Pure JS helpers for the screen-time tracker: day keys, canonical app
// names, the ignore list, history sanitizing and retention. No Qt imports
// here so the functions stay testable in isolation.

function pad2(n) {
  n = Math.floor(n)
  return n < 10 ? "0" + n : String(n)
}

// Fold browser binaries and worker comms into one canonical app key.
// QML mirrors js/browser_aliases.json as a literal (no sync file reads);
// a test asserts the mirror matches, so update both together.
var BROWSER_ALIASES = (function () {
  if (typeof module !== "undefined" && module && module.exports)
    return require("./browser_aliases.json")
  return qmlBrowserAliases()
})()

// QML mirror of js/browser_aliases.json. Keep in sync with that file;
// tests/model.test.js fails if this lags a change.
function qmlBrowserAliases() {
  return {
    "zen-bin": "zen",
    zen_browser: "zen",
    zen: "zen",
    firefox: "firefox",
    librewolf: "librewolf",
    waterfox: "waterfox",
    "tor-browser": "tor-browser",
    "mullvad-browser": "mullvad-browser",
    "google-chrome": "google-chrome",
    chrome: "google-chrome",
    chromium: "chromium",
    brave: "brave",
    "brave-browser": "brave",
    vivaldi: "vivaldi",
    "microsoft-edge": "microsoft-edge",
    edge: "microsoft-edge",
  }
}

var CHROMIUM_WEB_APP_RE =
  /^((?:chrome|chromium|brave|msedge|vivaldi)-([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?))(__.*-(?:Default|Profile_[0-9]+))?$/i

// Map any app name to its canonical tracking key. Unknown names pass
// through unchanged so non-browser apps keep their own identity.
function canonicalApp(name) {
  if (!name) return ""
  var key = String(name)
  if (
    BROWSER_ALIASES &&
    Object.prototype.hasOwnProperty.call(BROWSER_ALIASES, key)
  )
    return BROWSER_ALIASES[key]
  var webApp = key.match(CHROMIUM_WEB_APP_RE)
  if (webApp && webApp[3]) return webApp[1]
  return key
}

// Display label: Chromium windows fold to hostname, reverse-DNS IDs to the
// last segment, binaries pass through. Steam classes arrive pre-resolved
// by python/resolve_app.py. Never touches the filesystem.
function displayName(app) {
  if (!app) return ""
  var s = String(app)

  var webApp = s.match(CHROMIUM_WEB_APP_RE)
  if (webApp) return webApp[2].toLowerCase()

  if (!/^(?:[a-z][a-z0-9-]*\.){2,}[a-z0-9_-]+$/i.test(s)) return s.toLowerCase()
  var last = s.split(".").pop()
  if (!last) return s.toLowerCase()
  return last.charAt(0).toLowerCase() + last.slice(1).toLowerCase()
}

// Ignore list: an array or a comma string, lowercased and deduped.
function parseIgnoredApps(value) {
  var raw = []
  if (Array.isArray(value)) raw = value
  else if (typeof value === "string") raw = value.split(",")
  var list = []
  for (var i = 0; i < raw.length; i++) {
    var app = String(raw[i] || "")
      .trim()
      .toLowerCase()
    if (app && list.indexOf(app) === -1) list.push(app)
  }
  return list
}

// True when name matches the ignore list as raw, canonical or display
// name, so "zen-bin" is caught by an entry for "zen" and vice versa.
function isIgnoredApp(name, ignoredList) {
  if (!name || !ignoredList || ignoredList.length === 0) return false
  var candidates = [
    String(name).trim().toLowerCase(),
    String(canonicalApp(name)).toLowerCase(),
    String(displayName(name)).toLowerCase(),
  ]
  for (var i = 0; i < candidates.length; i++) {
    if (candidates[i] && ignoredList.indexOf(candidates[i]) !== -1) return true
  }
  return false
}

// The engine's card schema this plugin paints (python/screen_time.py SCHEMA).
var CARD_SCHEMA = 13

// One engine run's stdout -> the card to show. Only a JSON object on the last
// line, with this schema, a state and a today object, is a card; anything
// else keeps the last good card (TD14), so a bad run never blanks the card.
function acceptCard(prev, raw) {
  var text = String(raw === undefined || raw === null ? "" : raw).trim()
  var lines = text.split("\n")
  var doc = null
  try {
    doc = JSON.parse(lines[lines.length - 1])
  } catch (e) {
    doc = null
  }
  var ok =
    isPlainObject(doc) &&
    doc.schema === CARD_SCHEMA &&
    typeof doc.state === "string" &&
    isPlainObject(doc.today)
  if (ok) return { card: doc, ok: true, error: "" }
  var error =
    text === ""
      ? "the engine printed nothing"
      : "the engine printed no card it could read"
  return { card: prev || null, ok: false, error: error }
}

// M253: the Time half says when it has stopped. The card on show is the
// last good one (acceptCard), so runs that print none leave it standing
// with nothing to say it is old; ticks with no answer leave today's
// figures at the last answer's; a save that failed was only in the log.
// Three in a row of any of them is said: one is a busy moment.
// - "unsaved": three saves in a row failed. First, card or not: what is
//   not saved is lost if the shell stops.
// - "stuck": there is a card, and three runs in a row gave none, or the
//   ledger has answered in this shell (today is the ledger's from then
//   on, withLedger) and three ticks in a row have not. Before its first
//   answer the tracker's own count carries the card: nothing is stuck.
// A count that is no number says nothing: a Service kept loaded from
// before an update has none.
var TROUBLE_AFTER = 3
function inARow(count) {
  return typeof count === "number" && count >= TROUBLE_AFTER
}
function timeTrouble(
  hasCard,
  engineFailures,
  ledgerRan,
  ledgerFailures,
  savesFailed,
) {
  if (inARow(savesFailed)) return "unsaved"
  if (hasCard !== true) return ""
  if (inARow(engineFailures)) return "stuck"
  return ledgerRan === true && inARow(ledgerFailures) ? "stuck" : ""
}

// The one line for each, where the Time card's notices stand. Only the
// tracker knows them (no run is left to say so), so the words are its
// own, like FRESH_NOTICE.
var TROUBLE_LINES = {
  stuck: "Screen time isn't updating",
  unsaved: "Not saving history right now",
}
function troubleLine(kind) {
  return Object.prototype.hasOwnProperty.call(TROUBLE_LINES, kind)
    ? TROUBLE_LINES[kind]
    : ""
}

// Distinct app keys stored across days ({ key: { apps } }), for the status IPC.
function storedKeyCount(days) {
  var seen = {}
  var n = 0
  for (var d in days || {}) {
    var apps = days[d] && isPlainObject(days[d].apps) ? days[d].apps : {}
    for (var k in apps) {
      if (!Object.prototype.hasOwnProperty.call(seen, k)) {
        seen[k] = true
        n++
      }
    }
  }
  return n
}

// Next ignore state from one names.json event. kind is "loaded" (text is
// the file), "missing" (no file: no ignores) or "failed" (unreadable).
// A file that cannot be read or parsed keeps the last good list, so an
// editor's half-written save never starts counting an ignored app, and it
// warns once per failure streak, not on every reload.
function applyNamesFile(prev, kind, text) {
  var last = prev && Array.isArray(prev.ignore) ? prev.ignore : []
  var warned = !!(prev && prev.warned)
  if (kind === "missing") return { ignore: [], warned: false, warn: "" }
  var problem = ""
  var doc = null
  if (kind === "loaded") {
    try {
      doc = JSON.parse(String(text))
    } catch (e) {
      problem = "is not valid JSON"
    }
    if (!problem && !isPlainObject(doc)) problem = "is not a JSON object"
    if (!problem && doc.ignore !== undefined && !Array.isArray(doc.ignore))
      problem = '"ignore" is not a list'
  } else {
    problem = "could not be read"
  }
  if (!problem) {
    var list = doc.ignore === undefined ? [] : parseIgnoredApps(doc.ignore)
    return { ignore: list, warned: false, warn: "" }
  }
  var warn = warned
    ? ""
    : "names.json " + problem + "; keeping the last good ignore list"
  return { ignore: last, warned: true, warn: warn }
}

// Parse a day key into a local Date, or null when malformed or rolled
// over ("2026-02-30" is not a date). Every key reader below funnels
// through here instead of trusting the Date constructor's rollover.
function keyToDate(key) {
  var p = String(key || "").split("-")
  if (p.length !== 3) return null
  var y = Number(p[0])
  var m = Number(p[1])
  var d = Number(p[2])
  if (!isFinite(y) || !isFinite(m) || !isFinite(d)) return null
  var dt = new Date(y, m - 1, d)
  if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d)
    return null
  return dt
}

// True for real padded calendar days ("2026-08-19"). Rolled-over
// overflow ("2026-02-30", "2026-13-01") and garbage fail, so unpadded
// keys never mis-compare against padded ones downstream.
function isDayKey(key) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(key || ""))) return false
  var p = String(key).split("-")
  var y = Number(p[0])
  var m = Number(p[1])
  var d = Number(p[2])
  if (m < 1 || m > 12 || d < 1 || d > 31) return false
  var dt = new Date(y, m - 1, d)
  return dt.getFullYear() === y && dt.getMonth() === m - 1 && dt.getDate() === d
}

// True for real calendar months ("2026-08").
function isMonthKey(key) {
  return /^\d{4}-(0[1-9]|1[0-2])$/.test(String(key || ""))
}

// Malformed history sections fall back to empty; arrays are rejected.
function isPlainObject(v) {
  return !!v && typeof v === "object" && !Array.isArray(v)
}

function sanitizeHistory(days, months, years) {
  var cleanDays = isPlainObject(days) ? days : {}
  var cleanMonths = isPlainObject(months) ? months : {}
  var rebuilt = false
  var out = {}
  for (var k in cleanDays) {
    if (!Object.prototype.hasOwnProperty.call(cleanDays, k)) continue
    // Malformed keys ("junk", "__proto__", unpadded dates) never survive
    // a load; downstream lexicographic compares assume real day keys.
    if (!isDayKey(k)) {
      rebuilt = true
      continue
    }
    var fixed = sanitizeDay(cleanDays[k])
    out[k] = fixed.day
    if (fixed.changed) rebuilt = true
  }
  var mout = {}
  for (var mk in cleanMonths) {
    if (!Object.prototype.hasOwnProperty.call(cleanMonths, mk)) continue
    if (!isMonthKey(mk)) {
      rebuilt = true
      continue
    }
    mout[mk] = cleanMonths[mk]
  }
  return {
    days: rebuilt ? out : cleanDays,
    months: rebuilt ? mout : cleanMonths,
    years: sanitizeYears(years),
  }
}

// Returns { day, changed }; unchanged days keep object identity.
function sanitizeDay(d) {
  if (!isPlainObject(d)) return { day: newDay(), changed: true }
  var total = Number(d.total) || 0
  if (!isFinite(total) || total < 0) total = 0
  var apps = isPlainObject(d.apps) ? d.apps : {}
  var cleanApps = {}
  var appsChanged = apps !== d.apps
  for (var app in apps) {
    if (!Object.prototype.hasOwnProperty.call(apps, app)) continue
    if (app === "__proto__") {
      appsChanged = true
      continue
    }
    var ms = Number(apps[app])
    if (isFinite(ms) && ms >= 0) {
      cleanApps[app] = ms
      // M251: text that reads as a number is written as that number. Left
      // in a day called clean, every span was joined onto it as text
      if (ms !== apps[app]) appsChanged = true
    } else appsChanged = true
  }
  // TD42: hours are optional; malformed ones are dropped (the day stays valid)
  var hoursOk = d.hours === undefined || hoursArray(d.hours) !== null
  if (total === d.total && !appsChanged && hoursOk)
    return { day: d, changed: false }
  // #3: fields this version doesn't know (a newer version's) are kept
  var out = withoutCore(d)
  out.total = total
  out.apps = cleanApps
  var hours = hoursArray(d.hours)
  if (hours) out.hours = hours
  return { day: out, changed: true }
}

// A day's fields other than total/apps/hours (#3: kept through every rebuild).
function withoutCore(d) {
  var out = {}
  for (var k in d) {
    if (!Object.prototype.hasOwnProperty.call(d, k)) continue
    if (k === "total" || k === "apps" || k === "hours" || k === "__proto__")
      continue
    out[k] = d[k]
  }
  return out
}

// The year archive maps "YYYY" to { "YYYY-MM-DD": ms }. Returns the input
// untouched when nothing is discarded so callers can detect malformed data
// by identity; rebuilds a clean object when entries are dropped.
function sanitizeYears(years) {
  if (!isPlainObject(years)) return {}
  var rebuilt = false
  var out = {}
  for (var yk in years) {
    if (!Object.prototype.hasOwnProperty.call(years, yk)) continue
    if (!/^\d{4}$/.test(String(yk)) || !isPlainObject(years[yk])) {
      rebuilt = true
      continue
    }
    var day = {}
    var dayChanged = false
    for (var dk in years[yk]) {
      if (!Object.prototype.hasOwnProperty.call(years[yk], dk)) continue
      // Day keys must be real dates of their own year; anything else
      // (including "__proto__") is discarded, never assigned.
      if (!isDayKey(dk) || String(dk).slice(0, 4) !== String(yk)) {
        dayChanged = true
        continue
      }
      var v = Number(years[yk][dk])
      if (isFinite(v) && v >= 0) day[dk] = v
      else dayChanged = true
    }
    if (dayChanged) rebuilt = true
    out[yk] = day
  }
  if (!rebuilt) return years
  return out
}

// Local-time calendar key, e.g. "2026-08-13". Anything without a real
// calendar date yields "" rather than throwing.
function dayKey(date) {
  if (!date || typeof date.getTime !== "function" || isNaN(date.getTime()))
    return ""
  return (
    date.getFullYear() +
    "-" +
    pad2(date.getMonth() + 1) +
    "-" +
    pad2(date.getDate())
  )
}

// TD42: a new day records its hours from the start, so it can be whole.
function newDay() {
  return {
    total: 0,
    apps: {},
    hours: [
      0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    ],
  }
}

// A stored day as the live today: its total, apps and (when it has them) hours.
function copyDay(prev) {
  var out = withoutCore(prev)
  out.total = prev.total || 0
  out.apps = Object.assign({}, prev.apps || {})
  var hours = hoursArray(prev.hours)
  if (hours) out.hours = hours
  return out
}

// ---- history.json's own version (#3) ------------------------------------
// The file's `schema`: absent or 0 is the format agx 1.6.2 and Kanso 0.9
// wrote, which is schema 1's. A tracker never writes a file it can't keep
// whole: a newer schema, or top-level keys it doesn't declare (its
// JsonAdapter would drop them). New top-level data belongs in `ext`.
var HISTORY_SCHEMA = 2
var HISTORY_KEYS = ["schema", "days", "months", "years", "ext"]

// The parsed top level of history.json's text, or null.
function parseHistoryText(text) {
  try {
    var doc = JSON.parse(String(text))
    return isPlainObject(doc) ? doc : null
  } catch (e) {
    return null
  }
}

// "" when this tracker may write the file, else why not (one line).
function historyWriteBlock(doc) {
  if (!doc) return ""
  var schema = Number(doc.schema) || 0
  if (schema > HISTORY_SCHEMA)
    return "history.json is from a newer Worldpoint (schema " + schema + ")"
  var unknown = []
  for (var k in doc) {
    if (
      Object.prototype.hasOwnProperty.call(doc, k) &&
      HISTORY_KEYS.indexOf(k) < 0
    )
      unknown.push(k)
  }
  if (unknown.length)
    return (
      "history.json has fields this Worldpoint can't keep (" +
      unknown.join(", ") +
      ")"
    )
  return ""
}

// M203: whether a history.json that Quickshell says it loaded is one its
// JsonAdapter took nothing of. The adapter only warns at text it cannot
// take (no JSON, a file cut short, a byte that is no UTF-8, no object) and
// stays empty, so the first save would replace the file. `held`: the
// adapter's sections after the load. Judged by what the adapter holds,
// never by JSON.parse alone: the two parsers differ (Qt takes a
// byte-order mark and refuses a bad byte that text() has already
// replaced). A blank file, or an object with nothing in its sections, has
// nothing to lose.
function historyNotTaken(text, held) {
  for (var i = 0; i < (held || []).length; i++) {
    if (!nothingIn(held[i])) return false
  }
  var s = String(text === undefined || text === null ? "" : text)
  if (s.charCodeAt(0) === 0xfeff) s = s.slice(1)
  if (s.trim() === "") return false
  var doc = parseHistoryText(s)
  if (doc === null) return true
  return !(
    nothingIn(doc.days) &&
    nothingIn(doc.months) &&
    nothingIn(doc.years) &&
    nothingIn(doc.ext)
  )
}

// undefined, null, {} or []: a section with nothing in it
function nothingIn(v) {
  if (v === undefined || v === null) return true
  if (typeof v !== "object") return false
  for (var k in v) {
    if (Object.prototype.hasOwnProperty.call(v, k)) return false
  }
  return true
}

// Schema `from` -> HISTORY_SCHEMA, one pure step per version.
// schema 0 (agx 1.6.2, Kanso 0.9) is schema 1's format.
// Schema 2 (M154) only adds a day's optional `ledger` block, so a schema 1
// file is schema 2's as it is.
var HISTORY_MIGRATIONS = {
  1: function (doc) {
    return doc
  },
}
function migrateHistory(doc, from) {
  var v = Math.max(0, Number(from) || 0)
  var out = doc
  for (; v < HISTORY_SCHEMA; v++) {
    if (typeof HISTORY_MIGRATIONS[v] === "function")
      out = HISTORY_MIGRATIONS[v](out)
  }
  return out
}

// TD46: THE hours check. A day's hours as a plain JS array copy, or null. It
// takes a real Array or any array-like of length 24 (QML's JsonAdapter hands a
// loaded array over as a sequence, which Array.isArray rejects: the 2026-10-07
// restart dropped every day's hours that way) of finite numbers >= 0.
function hoursArray(h) {
  if (h === null || h === undefined || typeof h !== "object") return null
  if (Number(h.length) !== 24) return null
  var out = []
  for (var i = 0; i < 24; i++) {
    var v = h[i]
    if (typeof v !== "number" || !isFinite(v) || v < 0) return null
    out.push(v)
  }
  return out
}

function prevKey(key) {
  var d = keyToDate(key)
  if (!d) return ""
  d.setDate(d.getDate() - 1)
  return dayKey(d)
}

// Prune past keepDays (ISO keys compare lexicographically); unchanged
// input returns by identity. Absurd windows (Infinity) prune nothing
// instead of hanging the cutoff loop.
function pruneDays(days, todayKey, keepDays) {
  if (!days || !(keepDays >= 1) || !isFinite(keepDays)) return days
  var cutoff = todayKey
  for (var i = 1; i < keepDays; i++) cutoff = prevKey(cutoff)
  var out = {}
  var changed = false
  for (var k in days) {
    if (k >= cutoff) out[k] = days[k]
    else changed = true
  }
  return changed ? out : days
}

// ---- TD20: per-app detail kept forever ---------------------------------------
// history.json (rewritten every few seconds) holds the keepDays window only.
// Older days, apps and all, go to archive/<year>.json through
// python/archive_days.py, and leave history.json only once the archive has
// confirmed them: a crash at any point leaves a day in history.json, in the
// archive, or in both (readers count it once), never in neither.

// {keep, out}: `out` is every valid day older than the window, with its apps.
function rolloutDays(days, todayKey, keepDays) {
  var keep = pruneDays(days, todayKey, keepDays)
  var out = {}
  if (keep !== days) {
    for (var k in days) {
      if (
        Object.prototype.hasOwnProperty.call(days, k) &&
        !Object.prototype.hasOwnProperty.call(keep, k) &&
        isDayKey(k)
      )
        out[k] = days[k]
    }
  }
  return { keep: keep, out: out }
}

// Whether this save should start the archiver: only when days have rolled
// out, no archive run is in flight, and none failed earlier today (a failure
// waits for the next day or the next start, never a retry every save).
function shouldArchive(out, inFlight, failedOn, todayKey) {
  if (inFlight || failedOn === todayKey) return false
  for (var k in out) {
    if (Object.prototype.hasOwnProperty.call(out, k)) return true
  }
  return false
}

// The day keys archive_days.py confirmed (its last stdout line), or [].
function parseArchived(text) {
  var lines = String(text || "")
    .trim()
    .split("\n")
  try {
    var doc = JSON.parse(lines[lines.length - 1])
    var keys = doc && doc.archived
    return Array.isArray(keys) ? keys.filter(isDayKey) : []
  } catch (e) {
    return []
  }
}

// days without the confirmed keys (a fresh object; untouched when none match).
function confirmArchived(days, keys) {
  var out = {}
  var changed = false
  var gone = {}
  for (var i = 0; i < keys.length; i++) gone[keys[i]] = true
  for (var k in days) {
    if (!Object.prototype.hasOwnProperty.call(days, k)) continue
    if (gone[k]) changed = true
    else out[k] = days[k]
  }
  return changed ? out : days
}

// ---- the ledger's tick (M154) ------------------------------------------
// What the tracker has in front this moment: today's apps and the open
// bucket's time so far (a copy; nothing mutated).
function frontNow(today, activeApp, activeStart, now) {
  var out = Object.assign({}, (today && today.apps) || {})
  if (activeApp && activeStart > 0 && now > activeStart)
    out[activeApp] = (Number(out[activeApp]) || 0) + (now - activeStart)
  return out
}

// Each app's time in front since the last tick, in ms. A time that went
// down (a new day, a restart) counts from zero.
function frontDeltas(prev, cur) {
  var out = {}
  for (var k in cur) {
    if (!Object.prototype.hasOwnProperty.call(cur, k) || k === "__proto__")
      continue
    var c = Number(cur[k]) || 0
    var p = Number((prev || {})[k]) || 0
    var d = c >= p ? c - p : c
    if (d > 0) out[k] = Math.round(d)
  }
  return out
}

// M246: whether what a hand-over holds was seen in a paused stretch, by
// the tick's own rule (minute_ledger.seen_paused; both are held to
// tests/fixtures/pause_rule.json). `pause` is pause.json's document, `inp` the tick
// input a stopping shell leaves: what it saw since its last tick, which the
// next shell's tick puts in the minute it stopped in (the one before, for a
// tick still out). Pause on in any of that time, and that tick keeps none
// of it.
function seenPaused(pause, inp) {
  var kinds = { number: true, boolean: true }
  if (!pause || !kinds[typeof pause.since]) return false
  if (!inp || typeof inp.at !== "number") return false
  var minute = Math.floor(inp.at / 60000) * 60
  if (inp.stopped !== true) minute -= 60
  var last = inp.state && inp.state.last ? Number(inp.state.last.wall) : NaN
  var from = last < minute ? last : minute
  if (!(Number(pause.since) < minute + 60)) return false
  return !kinds[typeof pause.until] || Number(pause.until) > from
}

// M246: the hand-over a stopping shell writes: the tick input it would
// have sent next (`text`), with nothing it saw of a paused stretch. While
// paused only that is kept, and the hand-over stays on disk after use.
// `pauseText` is pause.json as it is at the stop ("" when there is none).
function handOver(text, pauseText) {
  var pause = null
  var inp = null
  try {
    pause = JSON.parse(pauseText)
    inp = JSON.parse(text)
  } catch (e) {
    return text
  }
  if (!seenPaused(pause, inp)) return text
  inp.front = {}
  inp.playing = {}
  inp.open = []
  inp.steam = []
  return JSON.stringify(inp)
}

// Milliseconds to half a second past the next wall-clock minute: the
// ledger's tick runs once a minute, just after it turns.
function msToNextMinute(now) {
  return 60000 - (now % 60000) + 500
}

// {player: since} for the players playing now: one already playing keeps
// its `since`; a new one starts now. `players`: [{key, playing}].
// The apps with a window open (M162): every window's app id, on any
// workspace, shown or not, as the tracker keys it, one key per app, added to
// the ones already seen this minute. Left out: no id, the screensaver, a
// portal, an ignored app, and a Steam game's raw id (only the engine can name
// it: steamWindows hands it over, M165).
function openKeys(appIds, ignored, seen) {
  // no prototype: a window whose id is "__proto__" is only a name
  var keys = Object.create(null)
  var i
  for (i = 0; seen && i < seen.length; i++) keys[seen[i]] = true
  for (i = 0; appIds && i < appIds.length; i++) {
    var id = appIds[i] ? String(appIds[i]) : ""
    var low = id.toLowerCase()
    if (!id || low === "org.omarchy.screensaver") continue
    if (low.indexOf("xdg-desktop-portal") === 0) continue
    if (low.indexOf("steam_app_") === 0) continue
    if (isIgnoredApp(id, ignored || [])) continue
    var key = canonicalApp(id)
    if (key && !isIgnoredApp(key, ignored || [])) keys[key] = true
  }
  return Object.keys(keys).sort()
}

// A Steam game's windows (M165), every one the compositor lists, by id alone:
// [id, ""] pairs, added to the ones already seen this minute, one per id. The
// tick names each as the game in front is named (its manifest's name, else
// the id), so a game is open whenever it has a window, not only in front. The
// second place stays empty: it held the window's title, which is never read
// (M198), and the pair is the form the tick has always taken. A raw id that
// is ignored is left out here; the name, by the tick.
function steamWindows(appIds, ignored, seen) {
  var out = []
  var have = Object.create(null)
  var i
  function add(cls) {
    if (have[cls]) return
    have[cls] = true
    out.push([cls, ""])
  }
  for (i = 0; seen && i < seen.length; i++) add(String(seen[i][0]))
  for (i = 0; appIds && i < appIds.length; i++) {
    var cls = appIds[i] ? String(appIds[i]) : ""
    if (cls.toLowerCase().indexOf("steam_app_") !== 0) continue
    if (isIgnoredApp(cls, ignored || [])) continue
    add(cls)
  }
  return out.sort()
}

// A Quickshell object model's items (its `values`), or a plain list's (the
// tests' fake window list): never undefined.
function modelValues(model) {
  if (!model) return []
  if (Array.isArray(model)) return model
  var values = model.values
  return values && typeof values.length === "number" ? values : []
}

// The watcher's line: "true" or "false", then when its round began, in
// microseconds (M289). Whether the session is locked by it, or null for a
// round that began before the bar's last word (`barWordAt`, ms; 0 for
// none): that round read the lock before the bar spoke, so it is the
// older word whenever it arrives, and is not taken. Only a round begun
// within STALE_ROUND_MS before the bar's word is left out: no round is
// out for longer, and a clock set back must not silence the watcher, the
// one source for another locker. A line with no time is taken as it is.
var STALE_ROUND_MS = 10000
function watcherWord(line, barWordAt) {
  var parts = String(line).trim().split(/\s+/)
  var began = Number(parts[1]) / 1000
  var bar = Number(barWordAt) || 0
  if (
    parts.length > 1 &&
    began > 0 &&
    bar > began &&
    bar - began < STALE_ROUND_MS
  )
    return null
  return parts[0] === "true"
}

// The screensaver's own window is among the windows: the tracker's sign
// that the screensaver is up where the shell's idle service is out of a
// plugin's reach (Omarchy starts it as org.omarchy.screensaver). Read
// through modelValues (M254): the scan took the model for a list, whose
// `length` a model does not have, and was never true on a real session.
function screensaverUp(model) {
  var list = modelValues(model)
  for (var i = 0; i < list.length; i++) {
    var id = list[i] && list[i].appId
    if (id && String(id).toLowerCase() === "org.omarchy.screensaver")
      return true
  }
  return false
}

function playingNow(prev, players, now) {
  var out = {}
  for (var i = 0; i < players.length; i++) {
    var p = players[i]
    if (!p || !p.playing || !p.key) continue
    out[p.key] = prev && prev[p.key] > 0 ? prev[p.key] : now
  }
  return out
}

// The days as history.json gets them: the ledger's records over the
// tracker's (history = ledger, M154). While the ledger runs, today is the
// ledger's or, until its first record, an empty day; before it ever ran,
// the tracker's.
function withLedger(days, today, todayKey, records, running) {
  var out = Object.assign({}, days)
  out[todayKey] = running ? Object.assign(newDay(), dayExtras(today)) : today
  for (var k in records || {}) {
    if (Object.prototype.hasOwnProperty.call(records, k) && isDayKey(k))
      out[k] = Object.assign(dayExtras(out[k]), records[k])
  }
  return out
}

// A day's fields the ledger does not own (a newer version's, a user's):
// kept through every save, as the tracker always kept them.
var LEDGER_OWNS = { total: true, apps: true, hours: true, ledger: true }
function dayExtras(day) {
  var out = {}
  if (!isPlainObject(day)) return out
  for (var f in day) {
    if (Object.prototype.hasOwnProperty.call(day, f) && !LEDGER_OWNS[f])
      out[f] = day[f]
  }
  return out
}

// The records worth keeping in memory: today's and the two days before.
function keepRecords(records, fresh, todayKey) {
  var out = {}
  var floor = prevKey(prevKey(todayKey))
  var all = [records || {}, fresh || {}]
  for (var i = 0; i < all.length; i++) {
    for (var k in all[i]) {
      if (!Object.prototype.hasOwnProperty.call(all[i], k)) continue
      if (isDayKey(k) && k >= floor && isPlainObject(all[i][k]))
        out[k] = all[i][k]
    }
  }
  return out
}

// The records history.json takes (M8, M202). A tick's answer says when
// they are worth a write (`asked`: a run closed or was checkpointed, an
// app's time changed, a day was derived again); until then the file keeps
// the ones it took last, so a minute that only adds an idle minute writes
// nothing. A day with no record taken yet is taken at once (a shell's
// first answer, a day's first): never an empty day in its place.
function recordsToSave(saved, live, asked) {
  if (asked || !isPlainObject(saved)) return live
  var out = {}
  for (var k in live || {}) {
    if (!Object.prototype.hasOwnProperty.call(live, k)) continue
    out[k] = isPlainObject(saved[k]) ? saved[k] : live[k]
  }
  return out
}

// A record for a day before those kept in memory goes into the days at
// once (M180): an update's or a rebuild's re-derived day is handed back
// once, whatever its date, and keepRecords would drop it before any save.
// Only a day the history holds: one that went to the archive stays there.
// The same object back when there is none.
function takeOlder(days, fresh, todayKey) {
  var floor = prevKey(prevKey(todayKey))
  var out = null
  for (var k in fresh || {}) {
    if (!Object.prototype.hasOwnProperty.call(fresh, k)) continue
    if (!isDayKey(k) || k >= floor || !isPlainObject(fresh[k])) continue
    if (!isPlainObject(days) || !isPlainObject(days[k])) continue
    if (out === null) out = Object.assign({}, days)
    out[k] = Object.assign(dayExtras(out[k]), fresh[k])
  }
  return out === null ? days : out
}

// M155: Time starts fresh at the ledger's first day. python/fresh_start.py
// runs at the tracker's start, before history.json loads, sets aside every
// day before that day in before-ledger/ and answers which ones it holds
// now. The tracker lets go of exactly those, and takes the first day's
// record made again from the ledger alone. An answer that is not ok (or
// none at all) changes nothing: the engine hides those days anyway.
var FRESH_NOTICE =
  "Time from before this version could not be set aside; it stays hidden."

function parseFreshStart(text) {
  var doc = null
  try {
    doc = JSON.parse(String(text || "").trim())
  } catch (e) {
    doc = null
  }
  if (!isPlainObject(doc) || doc.schema !== 1)
    return { ok: false, notice: FRESH_NOTICE }
  return doc
}

function freshStart(days, months, years, move) {
  var out = { days: days, months: months, years: years, changed: false }
  if (!isPlainObject(move) || move.ok !== true) return out
  var gone = listOf(move.drop)
  var records = isPlainObject(move.records) ? move.records : {}
  var nd = Object.assign({}, isPlainObject(days) ? days : {})
  for (var i = 0; i < gone.length; i++) {
    if (Object.prototype.hasOwnProperty.call(nd, gone[i])) {
      delete nd[gone[i]]
      out.changed = true
    }
  }
  for (var k in records) {
    if (!Object.prototype.hasOwnProperty.call(records, k)) continue
    if (isDayKey(k) && isPlainObject(records[k])) {
      nd[k] = Object.assign(dayExtras(nd[k]), records[k])
      out.changed = true
    }
  }
  out.days = out.changed ? nd : days
  out.months = withoutKeys(months, listOf(move.drop_months))
  out.years = yearsWithout(years, listOf(move.drop_years))
  if (out.months !== months || out.years !== years) out.changed = true
  return out
}

function listOf(v) {
  return Array.isArray(v)
    ? v.filter(function (k) {
        return typeof k === "string"
      })
    : []
}

// The same object when nothing goes, so a load with nothing to drop
// changes nothing.
function withoutKeys(obj, keys) {
  if (!isPlainObject(obj)) return obj
  var out = null
  for (var i = 0; i < keys.length; i++) {
    if (!Object.prototype.hasOwnProperty.call(obj, keys[i])) continue
    if (out === null) out = Object.assign({}, obj)
    delete out[keys[i]]
  }
  return out === null ? obj : out
}

// history.json's `years`: {year: {day: ms}}.
function yearsWithout(years, dayKeys) {
  if (!isPlainObject(years)) return years
  var out = null
  for (var y in years) {
    if (!Object.prototype.hasOwnProperty.call(years, y)) continue
    var inner = withoutKeys(years[y], dayKeys)
    if (inner === years[y]) continue
    if (out === null) out = Object.assign({}, years)
    if (Object.keys(inner).length === 0) delete out[y]
    else out[y] = inner
  }
  return out === null ? years : out
}

// Node-style exports only so `node --test` can drive these pure functions;
// QML's JS engine never defines `module`, so this guard is inert there.
if (typeof module !== "undefined" && module && module.exports) {
  module.exports = {
    pad2: pad2,
    qmlBrowserAliases: qmlBrowserAliases,
    canonicalApp: canonicalApp,
    displayName: displayName,
    parseIgnoredApps: parseIgnoredApps,
    isIgnoredApp: isIgnoredApp,
    applyNamesFile: applyNamesFile,
    acceptCard: acceptCard,
    TROUBLE_AFTER: TROUBLE_AFTER,
    timeTrouble: timeTrouble,
    troubleLine: troubleLine,
    storedKeyCount: storedKeyCount,
    CARD_SCHEMA: CARD_SCHEMA,
    isDayKey: isDayKey,
    isMonthKey: isMonthKey,
    keyToDate: keyToDate,
    sanitizeHistory: sanitizeHistory,
    sanitizeDay: sanitizeDay,
    dayKey: dayKey,
    newDay: newDay,
    copyDay: copyDay,
    HISTORY_SCHEMA: HISTORY_SCHEMA,
    parseHistoryText: parseHistoryText,
    historyWriteBlock: historyWriteBlock,
    historyNotTaken: historyNotTaken,
    migrateHistory: migrateHistory,
    hoursArray: hoursArray,
    prevKey: prevKey,
    pruneDays: pruneDays,
    rolloutDays: rolloutDays,
    shouldArchive: shouldArchive,
    parseArchived: parseArchived,
    confirmArchived: confirmArchived,
    sanitizeYears: sanitizeYears,
    frontNow: frontNow,
    frontDeltas: frontDeltas,
    msToNextMinute: msToNextMinute,
    seenPaused: seenPaused,
    handOver: handOver,
    playingNow: playingNow,
    openKeys: openKeys,
    steamWindows: steamWindows,
    modelValues: modelValues,
    watcherWord: watcherWord,
    screensaverUp: screensaverUp,
    withLedger: withLedger,
    recordsToSave: recordsToSave,
    keepRecords: keepRecords,
    takeOlder: takeOlder,
    FRESH_NOTICE: FRESH_NOTICE,
    parseFreshStart: parseFreshStart,
    freshStart: freshStart,
  }
}
