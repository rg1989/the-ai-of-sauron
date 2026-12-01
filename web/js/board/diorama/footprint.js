// The footprint of a set piece on the ground: a rectangle of any size, turned any way. Pure: no three.js, no DOM.
//
//   A set piece: {at: [x, z] the middle of it, size: [wide, deep] in squares, turn: degrees its front is turned
//   from south toward the east (90: the front faces east; -90: west)}
//
//   toLocal(piece, x, z) -> [across, deep]   a point on the ground, seen from the piece (before its front: deep > 0)
//   cellsUnder(piece)    -> [[x, y]]         the squares whose middle lies under it

const EDGE = 0.1; // a square counts as under a piece when its middle is this near the footprint

export function toLocal(piece, x, z) {
  const angle = ((piece.turn || 0) * Math.PI) / 180;
  const dx = x - piece.at[0];
  const dz = z - piece.at[1];
  return [dx * Math.cos(angle) - dz * Math.sin(angle), dx * Math.sin(angle) + dz * Math.cos(angle)];
}

export function cellsUnder(piece) {
  const [wide, deep] = piece.size;
  const reach = Math.hypot(wide, deep) / 2 + 1;
  const cells = [];
  for (let y = Math.floor(piece.at[1] - reach); y <= piece.at[1] + reach; y++) {
    for (let x = Math.floor(piece.at[0] - reach); x <= piece.at[0] + reach; x++) {
      const [across, along] = toLocal(piece, x + 0.5, y + 0.5);
      if (Math.abs(across) <= wide / 2 + EDGE && Math.abs(along) <= deep / 2 + EDGE) cells.push([x, y]);
    }
  }
  return cells;
}
