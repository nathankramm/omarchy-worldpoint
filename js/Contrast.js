// One copy for both halves (Screen Time wrote it; Disk Space added labelOn).
// WCAG contrast for painting (pure; Node- and QML-importable). The card's
// derived colours must stay readable on any Omarchy theme, light or dark:
// Qt.darker() turned "muted" text LOUDER than the text on light themes.
// Colours are {r, g, b} in 0..1 (a QML color has the same fields).

function channel(c) {
  return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
}

// WCAG 2.2 relative luminance and contrast ratio.
function luminance(c) {
  return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b)
}

function ratio(a, b) {
  var la = luminance(a)
  var lb = luminance(b)
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

// f of a over (1 - f) of b, in sRGB, as alpha blending paints it.
function mix(a, b, f) {
  return {
    r: a.r * f + b.r * (1 - f),
    g: a.g * f + b.g * (1 - f),
    b: a.b * f + b.b * (1 - f),
  }
}

// The dimmest mix of fg toward bg, from `from` up, that still reads at
// minRatio against bg; fg itself when nothing dimmer does. Mixing toward the
// background only lowers contrast, so the result never outshouts fg.
function readableMix(fg, bg, minRatio, from) {
  for (var step = Math.round(from * 100); step < 100; step++) {
    var c = mix(fg, bg, step / 100)
    if (ratio(c, bg) >= minRatio) return c
  }
  return mix(fg, bg, 1)
}

// The colour a screen paints: each channel rounded to 8 bits.
function painted(c) {
  return {
    r: Math.round(c.r * 255) / 255,
    g: Math.round(c.g * 255) / 255,
    b: Math.round(c.b * 255) / 255,
  }
}

// readableMix as painted (Worldpoint): the first mix whose 8-bit colour still
// reads at minRatio. A mix at 4.50:1 in floats can paint at 4.49:1 (Ethereal's
// muted text did), so the check is on what the screen shows.
function readablePainted(fg, bg, minRatio, from) {
  for (var step = Math.round(from * 100); step < 100; step++) {
    var c = painted(mix(fg, bg, step / 100))
    if (ratio(c, bg) >= minRatio) return c
  }
  return painted(mix(fg, bg, 1))
}

// A colour as text (Worldpoint): c itself where it reads at minRatio against bg,
// else c moved toward `toward` (the text colour) by the least whole step that
// does. An accent or a level colour meant for graphics (3:1) stays itself
// wherever it already reads as text, and only ever moves toward the text.
function readableToward(c, toward, bg, minRatio) {
  for (var step = 0; step <= 100; step++) {
    var m = painted(mix(toward, c, step / 100))
    if (ratio(m, bg) >= minRatio) return m
  }
  return toward
}

// APCA-W3 0.0.98G-4g: the Lc of text on bg, signed (dark text on light is
// positive). WCAG's ratio overstates dim text on a dark surface: a grey at
// 4.5:1 there is only Lc 30 to 43. APCA is in no standard, so it is the
// second floor and never the only one (docs/design-system.md).
function apcaY(c) {
  var y =
    0.2126729 * Math.pow(c.r, 2.4) +
    0.7151522 * Math.pow(c.g, 2.4) +
    0.072175 * Math.pow(c.b, 2.4)
  return y < 0.022 ? y + Math.pow(0.022 - y, 1.414) : y
}

function apca(text, bg) {
  var yt = apcaY(text)
  var yb = apcaY(bg)
  if (Math.abs(yb - yt) < 0.0005) return 0
  if (yb > yt) {
    var dark = (Math.pow(yb, 0.56) - Math.pow(yt, 0.57)) * 1.14
    return dark < 0.1 ? 0 : (dark - 0.027) * 100
  }
  var light = (Math.pow(yb, 0.65) - Math.pow(yt, 0.62)) * 1.14
  return light > -0.1 ? 0 : (light + 0.027) * 100
}

// Quiet text: readablePainted with the second floor. The dimmest painted
// mix of fg toward bg that reads at minRatio (WCAG) and at minLc (APCA)
// both; fg itself when nothing dimmer does.
function readableQuiet(fg, bg, minRatio, minLc, from) {
  for (var step = Math.round(from * 100); step < 100; step++) {
    var c = painted(mix(fg, bg, step / 100))
    if (ratio(c, bg) >= minRatio && Math.abs(apca(c, bg)) >= minLc) return c
  }
  return painted(mix(fg, bg, 1))
}

// The label colour on a filled fill (the setup panel's button, D80): the
// card's surface where it reads at minRatio, else white or black, whichever
// reads better. On light themes the surface is too pale for most accents.
var WHITE = { r: 1, g: 1, b: 1 }
var BLACK = { r: 0, g: 0, b: 0 }
function labelOn(fill, surface, minRatio) {
  if (ratio(surface, fill) >= minRatio) return surface
  return ratio(WHITE, fill) >= ratio(BLACK, fill) ? WHITE : BLACK
}

if (typeof module !== "undefined" && module && module.exports) {
  module.exports = {
    luminance: luminance,
    ratio: ratio,
    mix: mix,
    readableMix: readableMix,
    readableToward: readableToward,
    readablePainted: readablePainted,
    painted: painted,
    labelOn: labelOn,
    apca: apca,
    readableQuiet: readableQuiet,
  }
}
