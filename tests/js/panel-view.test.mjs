// What the action panel shows (docs/action-panel.md section 1), read from the snapshot only: on my turn in a fight
// the current hero with what is left this turn and End turn; on another's turn my hero dimmed with whose turn it
// is and nothing to click; outside a fight my selected seat's hero with its entries, calmer (no economy, no End
// turn; the common moves always show: Shove first, then the ones that need a fight, dim: docs/action-panel.md
// section 5.5); watching (no seat): no panel.
import { test } from "node:test";
import assert from "node:assert/strict";
import { panelView } from "../../web/js/ui/panel-view.js";

const move = (id, cost = "action") => ({ id, name: id, group: "common", kind: "move", cost, aim: "self" });
const staff = { id: "quarterstaff", name: "Quarterstaff", group: "weapon", cost: "action", kind: "melee" };
const bolt = {
  id: "fire-bolt",
  name: "Fire Bolt",
  group: "cantrip",
  cost: "action",
  kind: "spell",
  left: null,
};

function snapshot(fight, extra = {}) {
  return {
    v: 30,
    phase: "play",
    seats: [
      { id: 1, hero: "roman", owner: "host", played_by: "host" },
      { id: 2, hero: "dottie", owner: "host", played_by: "host" },
      { id: 3, hero: "nina", owner: "sam", played_by: "sam" },
    ],
    figures: [
      {
        id: "roman",
        name: "Roman",
        side: "hero",
        hp: 7,
        max_hp: 9,
        ac: 12,
        marks: ["dodging", "hidden"],
        attacks: fight ? [move("dodge"), staff, bolt] : [staff, bolt],
        sheet: {
          spellcasting: {
            slots: [{ level: 1, max: 2, left: 1 }],
            concentrating: "bless",
            cantrips: [],
            prepared: [{ id: "bless", name: "Bless" }],
            known: [],
          },
        },
      },
      { id: "dottie", name: "Dottie", side: "hero", hp: 12, max_hp: 12, ac: 16, attacks: [staff] },
      { id: "nina", name: "Nina", side: "hero", hp: 8, max_hp: 8, ac: 13, attacks: [] },
      { id: "gorp", name: "Gorp", side: "foe", hp: 5, max_hp: 5 },
    ],
    fight,
    floor: { open: true },
    ...extra,
  };
}

const fightAt = (current, extra = {}) => ({
  round: 2,
  order: ["roman", "gorp", "nina", "dottie"],
  at: ["roman", "gorp", "nina", "dottie"].indexOf(current),
  current,
  action_used: false,
  bonus_used: false,
  move_left: 4,
  speed: 6,
  ...extra,
});

const view = (state, seat = 1, me = "host") => panelView({ latest: state, shown: state, meId: me, seat });

test("watching (no seat of mine): no panel", () => {
  assert.equal(view(snapshot(null), 1, "nobody"), null);
  assert.equal(view(snapshot(fightAt("roman")), 1, null), null);
});

test("on my turn: the current hero, what is left this turn, the entries with the moves, End turn", () => {
  const state = snapshot(fightAt("roman", { bonus_used: true }));
  const shown = view(state, 2); // the picker says Dottie, but the turn is Roman's: the turn wins
  assert.equal(shown.mode, "turn");
  assert.equal(shown.mine, true);
  assert.equal(shown.active, true);
  assert.equal(shown.title, "Your turn: Roman");
  assert.equal(shown.hero.id, "roman");
  assert.equal(shown.hero.name, "Roman");
  assert.equal(shown.hero.portrait, "/art/portraits/runaway-bestiary/roman.jpg");
  assert.deepEqual([shown.hero.hp, shown.hero.max_hp, shown.hero.ac], [7, 9, 12]);
  assert.deepEqual(shown.economy, {
    action: "ready",
    bonus: "used",
    moves: 4,
    speed: 6,
    slots: [{ level: 1, max: 2, left: 1 }],
  });
  assert.deepEqual(
    shown.attacks.map((a) => a.id),
    ["dodge", "quarterstaff", "fire-bolt"],
  );
  assert.deepEqual(shown.endTurn, { seat: 1 });
  assert.equal(shown.current, "roman");
});

test("the hero's marks: its moves' marks and what it concentrates on, in words", () => {
  const shown = view(snapshot(fightAt("roman")));
  assert.deepEqual(
    shown.hero.marks.map((m) => m.text),
    ["Dodging", "Hidden", "Concentrating on Bless"],
  );
});

test("on another's turn: my selected hero dimmed, whose turn it is, no economy, no End turn, nothing to click", () => {
  const shown = view(snapshot(fightAt("gorp")), 2);
  assert.equal(shown.mode, "wait");
  assert.equal(shown.mine, false);
  assert.equal(shown.active, false);
  assert.equal(shown.title, "Gorp's turn");
  assert.equal(shown.hero.id, "dottie");
  assert.equal(shown.economy, null);
  assert.equal(shown.endTurn, null);
  assert.deepEqual(
    shown.attacks.map((a) => a.id),
    ["quarterstaff"],
  );
});

test("while the screen still plays another fighter's turn, my new turn waits with that one's name", () => {
  const latest = snapshot(fightAt("roman"));
  const seen = snapshot(fightAt("gorp"));
  const shown = panelView({ latest, shown: seen, meId: "host", seat: 1 });
  assert.equal(shown.mode, "wait");
  assert.equal(shown.title, "Gorp's turn");
  assert.equal(shown.endTurn, null);
});

test("outside a fight: my selected seat's hero with its entries, calm: no economy, no End turn", () => {
  const state = snapshot(null);
  const shown = view(state, 1);
  assert.equal(shown.mode, "calm");
  assert.equal(shown.active, true);
  assert.equal(shown.title, "");
  assert.equal(shown.economy, null);
  assert.equal(shown.endTurn, null);
  assert.deepEqual(
    shown.attacks.map((a) => [a.id, a.spent]),
    [
      ["quarterstaff", false],
      ["fire-bolt", false],
    ],
  );
  assert.equal(view(state, 2).hero.id, "dottie");
  assert.equal(view(state, 99).hero.id, "roman"); // a seat that is not mine: my first
});

test("outside a fight the common moves always show: Shove usable and first, the fight's four dim with why", () => {
  const state = snapshot(null);
  const calm = (id, works, aim = "self") => ({ ...move(id), aim, calm: works });
  state.figures[0].attacks.push(
    calm("dash", false),
    calm("disengage", false),
    calm("dodge", false),
    calm("help", false, "foe"),
    calm("shove", true, "foe"),
  );
  const shown = view(state, 1);
  const common = shown.attacks.filter((a) => a.group === "common");
  assert.deepEqual(
    common.map((a) => [a.id, a.spent, a.why]),
    [
      ["shove", false, ""],
      ["dash", true, "Only in a fight"],
      ["disengage", true, "Only in a fight"],
      ["dodge", true, "Only in a fight"],
      ["help", true, "Only in a fight"],
    ],
  );
  assert.deepEqual(
    shown.attacks.filter((a) => a.group !== "common").map((a) => a.id),
    ["quarterstaff", "fire-bolt"],
  );
});

test("in a fight the common moves keep the server's order and are spent only by the turn", () => {
  const state = snapshot(fightAt("roman"));
  state.figures[0].attacks = [
    { ...move("dash"), calm: false },
    { ...move("shove"), aim: "foe", calm: true },
    staff,
  ];
  const shown = view(state, 1);
  assert.deepEqual(
    shown.attacks.map((a) => [a.id, a.spent]),
    [
      ["dash", false],
      ["shove", false],
      ["quarterstaff", false],
    ],
  );
});

test("a rogue's walk-past-the-movement Dash shows as before until the server sends Cunning Action moves", () => {
  const state = snapshot(fightAt("roman"));
  state.figures[0].sheet.features = [{ id: "cunning-action" }];
  assert.deepEqual(view(state).dash, { squares: 6, spent: false });
  state.figures[0].attacks.push(move("cunning-dash", "bonus"));
  assert.equal(view(state).dash, null);
});

test("an old snapshot with no marks and no ac still makes a panel", () => {
  const state = snapshot(null);
  delete state.figures[1].ac;
  const shown = view(state, 2);
  assert.deepEqual(shown.hero.marks, []);
  assert.equal(shown.hero.ac, null);
});
