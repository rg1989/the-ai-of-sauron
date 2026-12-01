// The thin lines that tie a name plate to its figure when the plate had to move away from it (plate-crowd.js):
// one SVG under the plates, a short line in the figure's side colour over a dark edge, with a small dot at the
// figure's base or head. The line's ends come from plate-ease.js tieLine.
//
//   makeTies(layer) -> {show(id, line, colour, opacity), hide(id), remove(id)}
//     line: {x1, y1, x2, y2, covered} | null (null hides it); covered: the figure's point is behind a nearer
//     figure, so the line is dashed and has no dot (a dot there would sit on that other figure)

const NS = "http://www.w3.org/2000/svg";

function svgOf(layer) {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "fig-ties");
  svg.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;z-index:0";
  layer.prepend(svg);
  return svg;
}

function part(svg, name, attrs) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  svg.appendChild(node);
  return node;
}

function tieOf(svg) {
  const g = part(svg, "g", {});
  const under = { "stroke": "rgba(10, 8, 6, 0.7)", "stroke-width": "3.4", "stroke-linecap": "round" };
  return {
    g,
    shade: part(g, "line", under),
    line: part(g, "line", { "stroke-width": "1.6", "stroke-linecap": "round" }),
    dot: part(g, "circle", { "r": "2.6", "stroke": "rgba(10, 8, 6, 0.7)", "stroke-width": "1" }),
  };
}

function setLine(node, line) {
  node.setAttribute("x1", line.x1.toFixed(1));
  node.setAttribute("y1", line.y1.toFixed(1));
  node.setAttribute("x2", line.x2.toFixed(1));
  node.setAttribute("y2", line.y2.toFixed(1));
}

export function makeTies(layer) {
  const svg = svgOf(layer);
  const ties = new Map();

  function show(id, line, colour, opacity) {
    if (!line) return hide(id);
    if (!ties.has(id)) ties.set(id, tieOf(svg));
    const tie = ties.get(id);
    showGroup(tie, true, opacity);
    setLine(tie.shade, line);
    setLine(tie.line, line);
    tie.line.setAttribute("stroke", colour);
    tie.dot.setAttribute("fill", colour);
    tie.dot.style.display = line.covered ? "none" : "";
    for (const part of [tie.shade, tie.line])
      part.setAttribute("stroke-dasharray", line.covered ? "3 3" : "none");
    tie.dot.setAttribute("cx", line.x1.toFixed(1));
    tie.dot.setAttribute("cy", line.y1.toFixed(1));
  }

  function showGroup(tie, shown, opacity = 1) {
    tie.g.style.display = shown ? "" : "none";
    tie.g.setAttribute("opacity", String(opacity));
  }

  function hide(id) {
    const tie = ties.get(id);
    if (tie) showGroup(tie, false);
  }

  function remove(id) {
    ties.get(id)?.g.remove();
    ties.delete(id);
  }

  return { show, hide, remove };
}
