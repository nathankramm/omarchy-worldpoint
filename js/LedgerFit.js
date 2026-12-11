// How many of the Ledger page's app rows its free height holds (M168). A
// row whose name and tags do not fit side by side, sideGap apart, takes two
// lines, its tags on the second, so the name is never cut to fit them; the
// engine's words under the list ("and 4 more") take one more line whenever
// a row is left out. Pure: the page measures its texts, this only counts.
// Every string stays the engine's: `more` is its list of words by count.

// whether a row's name and tags need two lines
function wraps(nameWidth, tagsWidth, width, gap) {
  return nameWidth + gap + tagsWidth > width
}

// {shown, wrapped}: the most rows from the top whose lines, with the words
// under them when any row is left out, fit `room` px; `rows` is
// [[nameWidth, tagsWidth]], `count` every row there is (more than `rows`
// when the engine sent only the first of them)
function fit(rows, count, width, gap, lineHeight, room) {
  var wrapped = []
  var heights = []
  var i
  rows = rows || []
  for (i = 0; i < rows.length; i++) {
    wrapped.push(wraps(rows[i][0], rows[i][1], width, gap))
    heights.push(wrapped[i] ? 2 * lineHeight : lineHeight)
  }
  var shown = 0
  var used = 0
  for (i = 0; i < rows.length; i++) {
    var left = count > i + 1
    if (used + heights[i] + (left ? lineHeight : 0) > room) break
    used += heights[i]
    shown = i + 1
  }
  return { shown: shown, wrapped: wrapped }
}

if (typeof module !== "undefined" && module && module.exports) {
  module.exports = { wraps: wraps, fit: fit }
}
