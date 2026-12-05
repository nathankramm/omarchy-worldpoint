// The line a Time chart stands on (M144): solid where the time was lived,
// a ringed point at now, dotted for what is to come, nothing before the
// first tracked day. Pixels only: where each stretch starts and ends, from
// the engine's bars (their `x` 0..1 and `state`) and the chart's own width.
//
//   bars       the engine's bars: {x, state}; state "before", "future",
//              "today" or "current" (now), anything else a lived slot
//   width      the plot's width in pixels
//   slotWidth  one slot's width
//   gap        the pixels between two slots

// What is to come is dots; the average across the chart is dashes four
// times as long, so neither reads as the other.
var FUTURE_DASH = [1, 3]
var MEAN_DASH = [4, 3]
// the point at now, and the room the dotted line leaves beside it
var POINT_RADIUS = 3
var POINT_ROOM = 5

function isNow(state) {
  return state === "today" || state === "current"
}

// {solid: [[from, to]…], dotted: [[from, to]…], now: x or -1}
function spans(bars, width, slotWidth, gap) {
  var out = { solid: [], dotted: [], now: -1 }
  if (!bars || !(width > 0) || !(slotWidth > 0)) return out
  var half = (Number(gap) || 0) / 2
  for (var i = 0; i < bars.length; i++) {
    var bar = bars[i]
    if (!bar || bar.state === "before") continue
    var left = (Number(bar.x) || 0) * (width - slotWidth)
    // a stretch runs to the middle of the gap, so two meet with no hole
    var from = left - (i > 0 ? half : 0)
    var to = left + slotWidth + (i < bars.length - 1 ? half : 0)
    var middle = left + slotWidth / 2
    if (isNow(bar.state)) {
      out.now = middle
      out.solid.push([from, middle])
      if (middle + POINT_ROOM < to) out.dotted.push([middle + POINT_ROOM, to])
    } else if (bar.state === "future") {
      out.dotted.push([from, to])
    } else {
      out.solid.push([from, to])
    }
  }
  return out
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    FUTURE_DASH: FUTURE_DASH,
    MEAN_DASH: MEAN_DASH,
    POINT_RADIUS: POINT_RADIUS,
    POINT_ROOM: POINT_ROOM,
    spans: spans,
  }
}
