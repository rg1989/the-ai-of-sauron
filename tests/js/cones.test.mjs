// Cones and cubes on the page (docs/heroes.md section 8): a shape spell's entry carries its shape and the squares
// it would cover for each foe it can be aimed at; the page lights those squares while the pointer is on that foe,
// says a foe not among them is out of reach, words the tile's card, and flashes the squares a cast covered.
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems } from "../../web/js/ui/attacks.js";
import { AREA_COLOURS, flashOf, previewArea, shapeWords } from "../../web/js/ui/area-preview.js";
import { hoverText } from "../../web/js/ui/hover-text.js";
import { actionOf } from "../../web/js/ui/cursors.js";
import { tipOf } from "../../web/js/ui/panel-tip.js";
import { playCue } from "../../web/js/ui/board-cue.js";

const coneCells = [
  [11, 20],
  [12, 19],
  [12, 20],
];
const roman = {
  id: "roman",
  attacks: [
    { id: "quarterstaff", name: "Quarterstaff", group: "weapon", cost: "action" },
    {
      id: "burning-hands",
      name: "Burning Hands",
      group: "spell",
      level: 1,
      left: 2,
      aim: "foe",
      shape: { kind: "cone", size: 3 },
      areas: { nib: coneCells },
    },
    {
      id: "thunderwave",
      name: "Thunderwave",
      group: "spell",
      level: 1,
      left: 2,
      aim: "foe",
      shape: { kind: "cube", size: 3 },
      areas: { nib: [[11, 21]] },
    },
  ],
};
const items = attackItems(roman);
const [staff, hands, wave] = items;

const state = () => ({
  seats: [{ id: 1, hero: "roman", played_by: "host" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [10, 20] },
    { id: "nina", name: "Nina", side: "hero", cell: [12, 20] },
    { id: "nib", name: "Nib", side: "foe", cell: [12, 20] },
    { id: "gorp", name: "Gorp", side: "foe", cell: [30, 30] },
  ],
  ground: [],
  fight: { current: "roman", order: ["roman", "nib", "gorp", "nina"] },
});
const figure = (id, name) => ({ kind: "figure", id, name });

test("a shape spell's item carries its shape and its areas; any other item has none", () => {
  assert.deepEqual(hands.shape, { kind: "cone", size: 3 });
  assert.deepEqual(hands.areas, { nib: coneCells });
  assert.equal(staff.shape, null);
  assert.equal(staff.areas, null);
});

test("the preview lights the pointed foe's squares, warm for a cone and cold for a cube", () => {
  assert.deepEqual(previewArea(figure("nib", "Nib"), hands), { cells: coneCells, colour: AREA_COLOURS.cone });
  assert.deepEqual(previewArea(figure("nib", "Nib"), wave), { cells: [[11, 21]], colour: AREA_COLOURS.cube });
  assert.notEqual(AREA_COLOURS.cone, AREA_COLOURS.cube);
});

test("no preview for a foe out of reach, a friend, the ground, nothing, another attack or a spent spell", () => {
  assert.equal(previewArea(figure("gorp", "Gorp"), hands), null);
  assert.equal(previewArea(figure("nina", "Nina"), hands), null);
  assert.equal(previewArea({ kind: "ground", cell: [11, 20], walkable: true }, hands), null);
  assert.equal(previewArea(null, hands), null);
  assert.equal(previewArea(figure("nib", "Nib"), staff), null);
  assert.equal(previewArea(figure("nib", "Nib"), null), null);
  assert.equal(previewArea(figure("nib", "Nib"), { ...hands, spent: true }), null);
});

test("a shape is said in feet: 3 squares are 15 ft", () => {
  assert.equal(shapeWords({ kind: "cone", size: 3 }), "15-ft cone");
  assert.equal(shapeWords({ kind: "cube", size: 3 }), "15-ft cube");
});

test("a foe out of the chosen shape's reach says so, and the click is barred; one in reach is its target", () => {
  const out = hoverText(figure("gorp", "Gorp"), { state: state(), seat: 1, attack: hands });
  assert.equal(out.hint, "Out of reach of Burning Hands");
  assert.equal(out.action, "no");
  const inside = hoverText(figure("nib", "Nib"), { state: state(), seat: 1, attack: hands });
  assert.equal(inside.hint, "Burning Hands on Nib"); // the chosen entry by name (docs/action-panel.md 5.1)
  assert.equal(actionOf(figure("nib", "Nib"), { state: state(), seat: 1, attack: hands }), "cast");
  assert.equal(
    hoverText(figure("gorp", "Gorp"), { state: state(), seat: 1, attack: staff }).hint,
    "Quarterstaff on Gorp",
  );
  assert.equal(hoverText(figure("gorp", "Gorp"), { state: state(), seat: 1 }).hint, "Attack Gorp");
});

test("the flash takes its squares from a spell's attack cue, and nothing else flashes", () => {
  const cue = { kind: "cue", cue: "attack", who: "roman", use: "spell", area: coneCells };
  assert.deepEqual(flashOf(cue).cells, coneCells);
  assert.equal(typeof flashOf(cue).colour, "string");
  assert.equal(flashOf({ ...cue, area: [] }), null);
  assert.equal(flashOf({ ...cue, area: undefined }), null);
  assert.equal(flashOf({ ...cue, use: "staff" }), null);
  assert.equal(flashOf({ ...cue, cue: "hit" }), null);
  assert.equal(flashOf({ kind: "line", area: coneCells }), null);
});

test("a spell's attack cue with an area flashes it on the board as the figures play it; a blow flashes nothing", () => {
  const flashes = [];
  const played = [];
  const live = {
    board: { flashArea: (cells, colour) => flashes.push({ cells, colour }) },
    figures: { cue: (beat) => played.push(beat.cue) },
  };
  playCue(live, { kind: "cue", cue: "attack", who: "roman", use: "spell", area: coneCells });
  playCue(live, { kind: "cue", cue: "attack", who: "roman", use: "staff" });
  assert.deepEqual(
    flashes.map((f) => f.cells),
    [coneCells],
  );
  assert.deepEqual(played, ["attack", "attack"]);
});

test("the tile's card of a shape spell says its shape and that friends are caught too", () => {
  const line = (item, key) => tipOf(item).lines.find((one) => one.key === key);
  assert.equal(
    line(hands, "area").text,
    "15-ft cone from you: everyone in the lit squares is caught, friends too",
  );
  assert.equal(
    line(wave, "area").text,
    "15-ft cube from you: everyone in the lit squares is caught, friends too",
  );
  assert.equal(line(hands, "aim").text, "Click it, then click a foe");
  assert.equal(line(staff, "area"), undefined);
});
