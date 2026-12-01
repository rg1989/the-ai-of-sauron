// What a row of the right click's menu does (web/js/ui/menu-run.js, docs/action-panel.md section 5.2): a command is
// posted (a way out asks first), the words are said, a window opens, a tile is chosen, a spell in the book pressed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { el } from "./fake-dom.mjs";
import { makeMenuRun } from "../../web/js/ui/menu-run.js";
import { makeAttackChoice } from "../../web/js/ui/attacks.js";

// Review finding 9: a click on the chosen spell in the book lets go of it; the book's Cast row never does.
test("Cast on the spell the book already rings keeps it chosen and only puts the window away", async () => {
  const log = [];
  const choice = makeAttackChoice();
  choice.pick("roman", "fire-bolt");
  const tile = el("button", "tile");
  tile.addEventListener("click", () => log.push("pressed"));
  const run = makeMenuRun({
    post: async () => ({ ok: true }),
    toast: () => {},
    confirm: async () => true,
    say: () => {},
    startWords: () => {},
    open: () => {},
    use: () => {},
    sneak: () => {},
    choice,
    closeWindow: () => log.push("closeWindow"),
    repaint: () => log.push("repaint"),
    bookTile: () => tile,
  });
  await run({ do: { press: { hero: "roman", id: "fire-bolt" } } }, { x: 1, y: 1 });
  assert.deepEqual(log, ["closeWindow", "repaint"]);
  assert.deepEqual(choice.held(), { hero: "roman", id: "fire-bolt" });
  await run({ do: { press: { hero: "roman", id: "ray-of-frost" } } }, { x: 1, y: 1 });
  assert.equal(log.at(-1), "pressed");
});

function runner(answers = {}) {
  const log = [];
  const note =
    (name) =>
    (...args) =>
      log.push([name, ...args]);
  const choice = { pick: note("pick"), pickSlot: note("pickSlot") };
  const tile = el("button", "tile");
  tile.addEventListener("click", () => log.push(["pressed"]));
  const run = makeMenuRun({
    post: async (route, body) => {
      log.push(["post", route, body]);
      return answers[route] || { ok: true };
    },
    toast: note("toast"),
    confirm: async (text) => {
      log.push(["ask", text]);
      return answers.confirm !== false;
    },
    say: note("say"),
    startWords: note("startWords"),
    open: note("open"),
    use: note("use"),
    sneak: note("sneak"),
    choice,
    closeWindow: note("closeWindow"),
    repaint: note("repaint"),
    bookTile: (hero, id) => (log.push(["find", hero, id]), tile),
  });
  return { run, log };
}

const AT = { x: 10, y: 20 };

test("a command row posts it; a refusal shows as a toast at the pointer, in the server's words", async () => {
  const fine = runner();
  await fine.run({ do: { post: "attack", body: { seat: 1, target: "nib" } } }, AT);
  assert.deepEqual(fine.log, [["post", "attack", { seat: 1, target: "nib" }]]);
  const refused = runner({ attack: { ok: false, error: "Nib is not beside Roman." } });
  await refused.run({ do: { post: "attack", body: { seat: 1, target: "nib", attack: "shove" } } }, AT);
  assert.deepEqual(refused.log.at(-1), ["toast", "Nib is not beside Roman.", { at: AT }]);
});

test("Steal posts the steal command; a refusal is the server's words at the pointer, and nothing is said", async () => {
  const refused = runner({ steal: { ok: false, error: "Folio carries nothing to steal." } });
  await refused.run({ do: { post: "steal", body: { seat: 1, target: "folio" } } }, AT);
  assert.deepEqual(refused.log, [
    ["post", "steal", { seat: 1, target: "folio" }],
    ["toast", "Folio carries nothing to steal.", { at: AT }],
  ]);
});

test("a way out asks first, as a left click does; Stay sends nothing", async () => {
  const go = runner();
  await go.run(
    { do: { post: "travel", body: { seat: 1, exit: [9, 25] }, ask: "Go down the old well?" } },
    AT,
  );
  assert.deepEqual(
    go.log.map((line) => line[0]),
    ["ask", "post"],
  );
  const stay = runner({ confirm: false });
  await stay.run({ do: { post: "travel", body: {}, ask: "Go down the old well?" } }, AT);
  assert.deepEqual(
    stay.log.map((line) => line[0]),
    ["ask"],
  );
});

test("Examine says the words; Talk starts them; a window row opens the window", async () => {
  const { run, log } = runner();
  await run({ do: { say: "I take a close look at Nib." } }, AT);
  await run({ do: { talk: "Maple, " } }, AT);
  await run({ do: { open: { hero: "roman", view: "spellbook" } } }, AT);
  assert.deepEqual(log, [
    ["say", "I take a close look at Nib."],
    ["startWords", "Maple, "],
    ["open", "roman", "spellbook"],
  ]);
});

test("Use on a tile chooses it (with its slot level), closes a window over the board and repaints", async () => {
  const { run, log } = runner();
  await run({ do: { choose: { hero: "roman", id: "magic-missile", slot: 2 } } }, AT);
  assert.deepEqual(log, [
    ["pickSlot", "roman", "magic-missile", 2],
    ["pick", "roman", "magic-missile"],
    ["closeWindow"],
    ["repaint"],
  ]);
  const plain = runner();
  await plain.run({ do: { choose: { hero: "roman", id: "dagger" } } }, AT);
  assert.deepEqual(
    plain.log.map((line) => line[0]),
    ["pick", "closeWindow", "repaint"],
  );
});

test("an entry aimed at the hero itself is used; Sneak is asked for; a spell in the book is pressed", async () => {
  const { run, log } = runner();
  await run({ do: { use: { seat: 1, attack: "second-wind" } } }, AT);
  await run({ do: { sneak: { seat: 1, on: true } } }, AT);
  await run({ do: { press: { hero: "roman", id: "magic-missile", slot: 1 } } }, AT);
  assert.deepEqual(log, [
    ["use", 1, { id: "second-wind" }],
    ["sneak", 1, true],
    ["pickSlot", "roman", "magic-missile", 1],
    ["find", "roman", "magic-missile"],
    ["pressed"],
  ]);
});
