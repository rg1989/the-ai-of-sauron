// The rows of the right click's menu on a thing of the board (web/js/ui/menu-rows.js, docs/action-panel.md section
// 5.2): a thing on the ground, a door, a way out, a named object, bare ground; a figure that is gone; a watcher.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fig, labels, menu, row, snapshot } from "./menu-setup.mjs";

test("a thing on the ground: Pick up, Examine", () => {
  const shown = menu({ kind: "item", id: "g1", name: "berry pie" });
  assert.equal(shown.head, "Berry pie");
  assert.deepEqual(labels(shown), ["Pick up", "Examine"]);
  assert.deepEqual(row(shown, "Pick up").do, { post: "pick_up", body: { seat: 1, item: "g1" } });
  assert.deepEqual(row(shown, "Examine").do, { say: "I take a close look at the berry pie." });
  assert.equal(menu({ kind: "item", id: "gone", name: "pie" }), null); // picked up meanwhile
});

test("a door, a way out: its default action, then Examine; a named object: Look alone", () => {
  const door = {
    kind: "door",
    name: "The Inkwell Tower's door",
    hint: "Open the Inkwell Tower's door",
    cell: [8, 14],
  };
  const shut = menu(door);
  assert.equal(shut.head, "The Inkwell Tower's door");
  assert.deepEqual(labels(shut), ["Open", "Examine"]);
  assert.deepEqual(row(shut, "Open").do, { post: "walk", body: { seat: 1, cell: [8, 14] } });
  assert.deepEqual(row(shut, "Examine").do, { say: "I take a close look at the Inkwell Tower's door." });
  assert.deepEqual(labels(menu({ ...door, hint: "Go in through the Inkwell Tower's door" })), [
    "Go in",
    "Examine",
  ]);
  assert.deepEqual(labels(menu({ ...door, hint: "Try the cellar door (it is locked)" })), [
    "Try it",
    "Examine",
  ]);

  const well = {
    kind: "exit",
    name: "The old well",
    hint: "Go down the old well to the Underburrow",
    cell: [9, 25],
  };
  const way = menu(well);
  assert.deepEqual(labels(way), ["Go down", "Examine"]);
  assert.deepEqual(row(way, "Go down").do, {
    post: "travel",
    body: { seat: 1, exit: [9, 25] },
    ask: "Go down the old well? The whole party goes.",
  });
  const road = { kind: "exit", name: "The North Road", hint: "Follow the North Road", cell: [9, 25] };
  assert.deepEqual(labels(menu(road)), ["Go", "Examine"]);

  const board = {
    kind: "object",
    name: "The Missing Pages board",
    hint: "Look at the Missing Pages board",
    cell: [6, 9],
  };
  assert.deepEqual(labels(menu(board)), ["Look"]); // Look and Examine would be two rows for one thing (the critic)
  assert.equal(row(menu(board), "Look").do.post, "walk");
});

test("bare ground: Walk here when it can be walked; nothing when it cannot", () => {
  const shown = menu({ kind: "ground", cell: [5, 6], walkable: true });
  assert.equal(shown.head, "");
  assert.deepEqual(labels(shown), ["Walk here"]);
  assert.deepEqual(shown.rows[0].do, { post: "walk", body: { seat: 1, cell: [5, 6] } });
  assert.equal(menu({ kind: "ground", cell: [5, 6], walkable: false }), null);
  assert.equal(menu(null), null);
});

test("a figure that has left the board has no menu", () => {
  assert.equal(menu(fig("gone")), null);
});

test("watching (no seat): only a hero's character sheet", () => {
  assert.deepEqual(labels(menu(fig("roman"), snapshot(), "watcher")), ["Character sheet"]);
  assert.equal(menu(fig("nib"), snapshot(), "watcher"), null);
  assert.equal(menu({ kind: "ground", cell: [5, 6], walkable: true }, snapshot(), "watcher"), null);
});

test("Examine on a door, a way out or an object adds no 'the' to a name; a thing on the ground keeps it", () => {
  const said = (target) => row(menu({ hint: "", cell: [3, 3], ...target }), "Examine").do.say;
  const unplaced = (name) => row(menu({ kind: "object", name, hint: "" }), "Examine").do.say; // no Look row
  assert.equal(unplaced("Dorrin Puffcap's diary"), "I take a close look at Dorrin Puffcap's diary.");
  assert.equal(
    said({ kind: "door", name: "Buttons & Bobbins" }),
    "I take a close look at Buttons & Bobbins.",
  );
  assert.equal(said({ kind: "door", name: "A door" }), "I take a close look at a door.");
  assert.equal(
    said({ kind: "exit", name: "The Glimmerwood (the mine mouth)" }),
    "I take a close look at the Glimmerwood.",
  );
  assert.equal(unplaced("The old well"), "I take a close look at the old well.");
  const pie = menu({ kind: "item", id: "g1", name: "pie" });
  assert.equal(row(pie, "Examine").do.say, "I take a close look at the pie.");
});
