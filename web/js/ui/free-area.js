// The free part of the screen: the board's canvas less the page parts drawn over it (the zone title, the initiative
// strip and the "The DM is thinking" pill at the top, the party cards at the left, the story log's corner, the DM's
// ready replies, the action panel and the composer at the bottom, the roll card at the right). It is measured from
// the page, never guessed: the fight's camera (ui/fight-camera.js) keeps every fighter on it. The subtitle is not a
// page part: it comes and goes with each line and a faded one keeps its text (ui/subtitles.js), so measuring it
// moved the free part's bottom with the length of the last line spoken (after-slice critic finding 4).
//
//   freeArea(size, boxes, gap, edge = 0) -> {l, t, r, b}   pure: the canvas less `edge` pixels along its sides; each
//     box that still covers the free part is cut away from the side where it costs the least of what is left (a
//     share of the free width or height), until none covers it; gap: pixels kept clear of each box. A box off the
//     canvas or of no size cuts nothing.
//   pageBoxes(doc, canvas, {ahead = true}) -> [{l, t, r, b}]   the page parts over the canvas, in CSS pixels of the
//     canvas. The initiative strip, the thinking pill and the roll card come and go: ahead, a hidden one is measured
//     as if it showed (unhidden and hidden again before the page draws), so a fighter is never framed where one of
//     them will come (the fight's camera); ahead false measures only what shows now.
//   beatArea(doc, canvas) -> {l, t, r, b}   where a beat's figure counts as on screen (ui/board-view.js): the canvas
//     less BEAT_EDGE px along its sides and the parts that show now, BEAT_GAP px from each. Review: measured ahead,
//     the hidden roll card sent the camera to a speaker at the right that nothing covered, and the old 40 px side
//     margin had gone, so a speaker cut off at the left side counted as on screen.

const PARTS = [
  "#zone",
  "#initiative",
  "#thinking",
  "#party",
  "#corner",
  "#watchers",
  "#replies",
  "#turnbar",
  "#composer",
  "#composerNote",
  "#rollcard",
  "#log",
];
const COMES_AND_GOES = new Set(["#initiative", "#thinking", "#rollcard"]);
const BEAT_GAP = 10; // px a beat's figure keeps from the page parts
const BEAT_EDGE = 40; // px it keeps from the canvas's sides

function covers(box, free) {
  return box.l < free.r && box.r > free.l && box.t < free.b && box.b > free.t;
}

// The four ways to cut one box away, each with what is left and what it costs.
function cutsOf(box, free, gap) {
  const width = free.r - free.l;
  const height = free.b - free.t;
  return [
    { side: "t", to: box.b + gap, cost: (box.b + gap - free.t) / height },
    { side: "b", to: box.t - gap, cost: (free.b - box.t + gap) / height },
    { side: "l", to: box.r + gap, cost: (box.r + gap - free.l) / width },
    { side: "r", to: box.l - gap, cost: (free.r - box.l + gap) / width },
  ];
}

function cheapestCut(boxes, free, gap) {
  let best = null;
  for (const box of boxes) {
    if (!covers(box, free)) continue;
    for (const cut of cutsOf(box, free, gap)) if (!best || cut.cost < best.cost) best = cut;
  }
  return best;
}

export function freeArea(size, boxes, gap = 0, edge = 0) {
  const real = boxes.filter((box) => box.r > box.l && box.b > box.t);
  let free = { l: edge, t: edge, r: size.w - edge, b: size.h - edge };
  for (let tries = 0; tries < 4 * real.length; tries++) {
    const cut = cheapestCut(real, free, gap);
    if (!cut) break;
    free = { ...free, [cut.side]: cut.to };
    if (free.r - free.l < 1 || free.b - free.t < 1) break; // nothing is left: the page covers it all
  }
  return free;
}

function shows(node) {
  if (!node || node.closest("[hidden]")) return false;
  const style = getComputedStyle(node);
  return style.display !== "none" && style.visibility !== "hidden";
}

function boxOf(node, origin) {
  const r = node.getBoundingClientRect();
  return {
    l: r.left - origin.left,
    t: r.top - origin.top,
    r: r.right - origin.left,
    b: r.bottom - origin.top,
  };
}

export function pageBoxes(doc, canvas, { ahead = true } = {}) {
  const origin = canvas.getBoundingClientRect();
  const nodes = PARTS.map((selector) => [selector, doc.querySelector(selector)]).filter(([, node]) => node);
  const shown = nodes.filter(([selector, node]) => ahead && COMES_AND_GOES.has(selector) && node.hidden);
  for (const [, node] of shown) node.hidden = false; // measured as if it showed; hidden again below
  const boxes = nodes.filter(([, node]) => shows(node)).map(([, node]) => boxOf(node, origin));
  for (const [, node] of shown) node.hidden = true;
  return boxes;
}

export function beatArea(doc, canvas) {
  const size = { w: canvas.clientWidth, h: canvas.clientHeight };
  return freeArea(size, pageBoxes(doc, canvas, { ahead: false }), BEAT_GAP, BEAT_EDGE);
}
