// The plan of a zone's scenery (web/js/board/diorama/plan.js) on the slice's two zones, read from content/ (and,
// when the art is there, the files it names under art/kit/). Cases from the old thimblewick and underburrow tests.
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { recipeIds } from "../../web/js/board/diorama/kit.js";
import { scenePlan } from "../../web/js/board/diorama/plan.js";
import { isPlant } from "../../web/js/board/diorama/solids.js";
import { setsNamed } from "../../web/js/board/diorama/tile-models.js";

const ROOT = new URL("../../", import.meta.url);
const read = (path) => JSON.parse(fs.readFileSync(new URL(path, ROOT)));
const index = read("content/kit/index.json");
const zoneOf = (id) => read(`content/worlds/dappled-downs/zones/${id}.json`);

function filesFor(zone) {
  const block = zone.diorama;
  const recipes = Object.fromEntries(
    recipeIds(block).map((id) => [id, read(`content/kit/recipes/${id}.json`)]),
  );
  const ids = [...(block.models || []).map((entry) => entry.set), ...setsNamed(block.tiles3d || {})];
  const sets = new Map(ids.map((id) => [id, read(`content/kit/sets/${id}.json`)]));
  return { index, recipes, sets, placed: block.models || [] };
}

const thimblewick = zoneOf("thimblewick");
const underburrow = zoneOf("underburrow");
const plans = {
  thimblewick: scenePlan(thimblewick, filesFor(thimblewick)),
  underburrow: scenePlan(underburrow, filesFor(underburrow)),
};

test("Thimblewick's plan finds every building its block names, each with its own recipe", () => {
  const plan = plans.thimblewick;
  const named = thimblewick.diorama.buildings.map((b) => b.id).sort();
  assert.deepEqual(
    plan.plans
      .map((p) => p.building.id)
      .filter((id) => !id.startsWith("auto-"))
      .sort(),
    named,
  );
  const tower = plan.plans.find((p) => p.building.id === "inkwell-tower");
  assert.equal(tower.recipe.id, "tower");
  assert.ok(tower.building.room.length > 40, "the Inkwell Tower has a round room");
});

test("the heroes' first squares stand in the Inkwell Tower's room", () => {
  const tower = plans.thimblewick.buildings.find((b) => b.id === "inkwell-tower");
  for (const [x, y] of thimblewick.spawns.hero) assert.ok(tower.rooms.has(`${x},${y}`), `${x},${y}`);
});

test("the old well is a set whose pointer square is the well's own square, J26", () => {
  const well = plans.thimblewick.placed.find((entry) => entry.set === "well");
  assert.deepEqual(well.cell, [9, 25]);
});

test("the Underburrow has rock and a chasm, and its ladder's pointer square is D10", () => {
  const plan = plans.underburrow;
  assert.equal(plan.parts.rock.recipe.id, "cave");
  assert.equal(plan.parts.drop.recipe.id, "chasm");
  const ladder = plan.placed.find((entry) => entry.set === "well-ladder");
  assert.deepEqual(ladder.cell, [3, 9]);
  assert.ok(
    plan.singles.some((single) => single.set?.startsWith("crystal-")),
    "the pillars are crystals",
  );
});

test("every card the Underburrow scatters is a piece of the kit", () => {
  const plan = plans.underburrow;
  assert.ok(plan.cards.length > 0);
  assert.ok(plan.cards.every((card) => index.pieces[card.piece]));
});

test("every card of the slice's zones is a plant; the fences, carts, ladders, crystals and rubble are 3D", () => {
  for (const [id, plan] of Object.entries(plans)) {
    const flat = plan.cards.filter((card) => !isPlant(index.pieces[card.piece])).map((card) => card.piece);
    assert.deepEqual(flat, [], id);
    assert.ok(
      plan.pieces.every((piece) => index.pieces[piece].type !== "cutout" || isPlant(index.pieces[piece])),
    );
  }
  const gate = plans.thimblewick.singles.find((single) => single.cell.join() === "1,30");
  assert.equal(gate.model, "kenney-nature-kit/fence_gate.glb");
  assert.ok(
    plans.thimblewick.singles.some((single) => single.set === "ladder" || single.model?.includes("Cart")),
  );
  const crystals = plans.underburrow.singles.filter((s) => s.set?.startsWith("crystal-") && s.up > 0);
  assert.ok(crystals.length >= 10, "the crystals on the rim of the rock stand on its top");
});

test("a zone that puts down a piece that is neither a plant nor a 3D form is refused with its name", () => {
  const zone = structuredClone(thimblewick);
  zone.diorama.at.C16 = "chest-iron";
  assert.throws(() => scenePlan(zone, filesFor(thimblewick)), /chest-iron/);
});

test("a zone that names what the kit lacks is refused with every missing name", () => {
  const zone = structuredClone(thimblewick);
  zone.diorama.props.tree = ["tree-oak", "tree-of-gold"];
  zone.diorama.buildings[0].recipe = "castle";
  assert.throws(() => scenePlan(zone, filesFor(thimblewick)), /castle.*tree-of-gold|tree-of-gold.*castle/);
});

const ART = new URL("art/kit/", ROOT);
const haveArt = fs.existsSync(ART);

test(
  "every painting and every model the slice's zones need is a file under art/kit/",
  { skip: !haveArt },
  () => {
    const lacking = [];
    for (const [id, plan] of Object.entries(plans)) {
      for (const piece of plan.pieces) {
        if (!fs.existsSync(new URL(index.pieces[piece].file, ART))) lacking.push(`${id}: ${piece}`);
      }
      const zone = zoneOf(id);
      const sets = filesFor(zone).sets;
      for (const single of plan.singles.filter((s) => s.set && !sets.has(s.set))) {
        sets.set(single.set, read(`content/kit/sets/${single.set}.json`));
      }
      const models = [
        ...[...sets.values()].flatMap((set) => set.parts.map((p) => p.model)),
        ...plan.singles.map((s) => s.model),
      ];
      for (const model of new Set(models.filter(Boolean))) {
        if (!fs.existsSync(new URL(`models/${model}`, ART))) lacking.push(`${id}: ${model}`);
      }
      if (!fs.existsSync(new URL(index.grounds[id].file, ART))) lacking.push(`${id}: ground`);
    }
    assert.deepEqual(lacking, []);
  },
);
