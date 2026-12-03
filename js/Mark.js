// The Worldpoint mark on the bar: the light cone (W2d), drawn by qml/Mark.qml
// from what these pure functions decide (blueprint §2, "How the mark is
// drawn"; M43). At the test laptop's two scales it is hand-placed pixels, whole
// physical pixels with anti-aliasing off: h24 at 1.5, h16 at 1. At any other
// scale it is the vector, its diagonals cut flush at the bar ends (round 4,
// slot 2). The maps are the blueprint's, character for character: '#' is the
// foreground, 'o' the foreground at HALF_OPACITY, '.' nothing.

var H24 = [
  "........................",
  "........................",
  "........................",
  "....################....",
  "....################....",
  "....###..........###....",
  ".....###........###.....",
  "......###......###......",
  ".......###....###.......",
  "........#......#........",
  "..........o##o..........",
  "..........####..........",
  "..........####..........",
  "..........o##o..........",
  "........#......#........",
  ".......###....###.......",
  "......###......###......",
  ".....###........###.....",
  "....###..........###....",
  "....################....",
  "....################....",
  "........................",
  "........................",
  "........................",
]

var H16 = [
  "................",
  "................",
  "...##########...",
  "...#........#...",
  "....#......#....",
  ".....#....#.....",
  "................",
  ".......##.......",
  ".......##.......",
  "................",
  ".....#....#.....",
  "....#......#....",
  "...#........#...",
  "...##########...",
  "................",
  "................",
]

var HALF_OPACITY = 0.58

// The vector (viewBox 24), every part a fill: the two bars, the four
// diagonals cut flush with the bars' ends, and the dot where the cones meet.
// The bars are the 2-wide strokes of round 4 as rectangles, so no part needs
// a multisampled layer, which a software renderer leaves out (M46).
var BARS = "M4 3H20V5H4ZM4 19H20V21H4Z"
var FLUSH_DIAGONALS = [
  "M15.707 9.707L20 5.414L20 4L19.293 3.293L14.293 8.293Z",
  "M8.293 9.707L4 5.414L4 4L4.707 3.293L9.707 8.293Z",
  "M15.707 14.293L20 18.586L20 20L19.293 20.707L14.293 15.707Z",
  "M8.293 14.293L4 18.586L4 20L4.707 20.707L9.707 15.707Z",
]
var DOT = "M14.2 12A2.2 2.2 0 1 1 9.8 12A2.2 2.2 0 1 1 14.2 12Z"

// Which drawing a bar on an output of this scale gets. The scale is
// Hyprland's (Qt's devicePixelRatio says 2 on a 1.5 screen); 0 while unknown.
function kindFor(scale) {
  if (scale === 1.5) return "h24"
  if (scale === 1) return "h16"
  return "vector"
}

function mapFor(kind) {
  if (kind === "h24") return H24
  if (kind === "h16") return H16
  return []
}

// [{x, y, half}]: one whole physical pixel per inked cell, in map order.
function cellsOf(kind) {
  var map = mapFor(kind)
  var out = []
  for (var y = 0; y < map.length; y++) {
    for (var x = 0; x < map[y].length; x++) {
      var c = map[y].charAt(x)
      if (c === "#" || c === "o") out.push({ x: x, y: y, half: c === "o" })
    }
  }
  return out
}

// The canvas's offset from its slot, moved so that its corner lands on a whole
// physical pixel: `origin` is the slot's position in the window, `nominal` the
// centred offset, both logical. Unknown scale: the nominal offset.
function snap(origin, nominal, scale) {
  if (!(scale > 0)) return nominal
  return Math.round((origin + nominal) * scale) / scale - origin
}

if (typeof module !== "undefined" && module && module.exports) {
  module.exports = {
    H24: H24,
    H16: H16,
    HALF_OPACITY: HALF_OPACITY,
    BARS: BARS,
    FLUSH_DIAGONALS: FLUSH_DIAGONALS,
    DOT: DOT,
    kindFor: kindFor,
    mapFor: mapFor,
    cellsOf: cellsOf,
    snap: snap,
  }
}
