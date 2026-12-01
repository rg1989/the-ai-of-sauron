// Cell names, pure: "J26" is column J (x = 9) and row 26 (y = 25); "AA1" is x = 26 (docs/contracts.md).
//
//   cellOfName(name | [x, y]) -> [x, y] | null
//   nameOfCell([x, y]) -> "J26"
//   exitsOfZone(zone) -> [{cell, to, zone}]   a zone file's exits (the board's clicks ask to travel through them)

const NAME = /^([A-Z]+)(\d+)$/;

export function cellOfName(name) {
  if (Array.isArray(name)) return name;
  const match = NAME.exec(String(name || "").toUpperCase());
  if (!match) return null;
  let column = 0;
  for (const letter of match[1]) column = column * 26 + (letter.charCodeAt(0) - 64);
  return [column - 1, Number(match[2]) - 1];
}

export function nameOfCell([x, y]) {
  let column = "";
  for (let n = x + 1; n > 0; n = Math.floor((n - 1) / 26))
    column = String.fromCharCode(65 + ((n - 1) % 26)) + column;
  return `${column}${y + 1}`;
}

export function exitsOfZone(zone) {
  if (!zone || !zone.exits) return [];
  return Object.entries(zone.exits).map(([name, exit]) => ({
    cell: cellOfName(name),
    to: exit.to,
    zone: exit.zone,
    closed: exit.closed || null, // why it does not open now (ui/clicks.js shutWhy)
  }));
}
