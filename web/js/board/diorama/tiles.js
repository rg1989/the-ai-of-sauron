// What the squares of a zone are made of. Pure: no three.js, no DOM.
//
//   tileAt(zone, x, y)  -> the tile name, or null outside the zone
//   waterBytes(zone)    -> 4 bytes per square, row by row from the north; byte 0 is 255 on water (it shimmers)
//   cellXY(name)        -> [x, y] of a cell name ("A1" is [0, 0], "AB1" is [27, 0], "J26" is [9, 25]), or null
//   cellsOfNames(dict)  -> [[x, y]] of the keys of a {cellName: ...} dict (a zone's doors, exits or objects)

const WATER = new Set(["water-deep", "water-shallow"]);

export function tileAt(map, x, y) {
  return (map.legend || {})[(map.rows[y] || "")[x]] || null;
}

export function waterBytes(map) {
  const bytes = new Uint8Array(map.width * map.height * 4);
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      const i = (y * map.width + x) * 4;
      bytes[i] = WATER.has(tileAt(map, x, y)) ? 255 : 0;
      bytes[i + 3] = 255;
    }
  }
  return bytes;
}

export function cellXY(name) {
  const match = /^([A-Z]+)([1-9][0-9]*)$/.exec(String(name));
  if (!match) return null;
  let x = 0;
  for (const letter of match[1]) x = x * 26 + (letter.charCodeAt(0) - 64);
  return [x - 1, Number(match[2]) - 1];
}

export function cellsOfNames(dict) {
  return Object.keys(dict || {})
    .map(cellXY)
    .filter(Boolean);
}
