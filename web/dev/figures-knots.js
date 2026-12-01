// Figures that stand close, for the figures' dev page (web/dev/figures.html): a few named knots and a way to
// stand any figures on any squares. The figures not named go to a row far off at the back (y 1), so the knot is
// seen alone. Pure: it returns the next snapshot.
//
//   KNOTS: name -> {id: [x, y]}
//     knot    four in a 2 by 2 block
//     line    five one behind the other (the row seen along its length from yaw 0 or 180)
//     pie     the pie fight: Folio and Roman behind, Nib, Nina and Gorp in front
//     ladder  the arrival in the Underburrow: Roman, Folio and Nina by the ladder, the two thieves beside them
//     crowd   all twelve in a 4 by 3 block
//   standIn(state, cells) -> a copy of the snapshot with those figures on those squares and v one higher

const AWAY_ROW = 1;

export const KNOTS = {
  knot: { roman: [14, 7], nina: [15, 7], nib: [14, 8], gorp: [15, 8] },
  line: { roman: [14, 4], nina: [14, 5], folio: [14, 6], nib: [14, 7], gorp: [14, 8] },
  pie: { folio: [12, 6], roman: [14, 6], nib: [13, 7], nina: [14, 7], gorp: [15, 7] },
  ladder: { roman: [13, 6], folio: [13, 8], nina: [14, 7], fizzwick: [15, 6], nubbin: [15, 7] },
  crowd: crowdOf(
    ["roman", "nina", "nib", "gorp", "folio", "professor"],
    ["mayor", "maple", "snikk", "fizzwick", "nubbin", "kobold-1"],
  ),
};

function crowdOf(...rows) {
  const ids = rows.flat();
  return Object.fromEntries(ids.map((id, i) => [id, [13 + (i % 4), 6 + Math.floor(i / 4)]]));
}

export function standIn(state, cells) {
  const s = JSON.parse(JSON.stringify(state));
  const ids = new Set(s.figures.map((f) => f.id));
  for (const id of Object.keys(cells)) {
    if (!ids.has(id)) throw new Error(`no figure ${id} to stand`);
  }
  let away = 0;
  for (const f of s.figures) {
    if (cells[f.id]) f.cell = [...cells[f.id]];
    else f.cell = [2 + 2 * away++, AWAY_ROW];
  }
  s.v += 1;
  return s;
}
