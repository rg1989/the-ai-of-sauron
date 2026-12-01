// The turn bar and the initiative strip read only the server's snapshot: no fight, no turns on screen; in a fight
// the current figure decides, and only its seat's player (played_by) sees "Your turn" and End turn.
import { test } from "node:test";
import assert from "node:assert/strict";
import { barView, currentOf, turnView } from "../../web/js/ui/turns.js";

function snapshot(fight, floor = { open: true, why: "", busy: null }) {
  return {
    v: 30,
    phase: "play",
    seats: [
      { id: 1, hero: "roman", owner: "host", owner_name: "Roman", online: true, played_by: "host" },
      { id: 2, hero: "nina", owner: "c-7f3a", owner_name: "Nina", online: true, played_by: "c-7f3a" },
    ],
    figures: [
      { id: "roman", name: "Roman", side: "hero", hp: 9, max_hp: 9, seat: 1 },
      { id: "nina", name: "Nina", side: "hero", hp: 8, max_hp: 8, seat: 2 },
      { id: "gorp", name: "Gorp", side: "foe", hp: 5, max_hp: 5, seat: null },
    ],
    fight,
    floor,
  };
}

const fightAt = (current, extra = {}) => ({
  round: 2,
  order: ["roman", "gorp", "nina"],
  at: ["roman", "gorp", "nina"].indexOf(current),
  current,
  action_used: false,
  move_left: 6,
  speed: 6,
  ...extra,
});

test("outside a fight nothing speaks of turns", () => {
  assert.equal(turnView(snapshot(null), "host"), null);
});

test("on my hero's turn: Your turn, the action, the squares left and End turn", () => {
  const view = turnView(snapshot(fightAt("roman")), "host");
  assert.equal(view.mine, true);
  assert.equal(view.title, "Your turn: Roman");
  assert.equal(view.action, "ready");
  assert.equal(view.moves, 6);
  assert.equal(view.speed, 6);
  assert.deepEqual(view.endTurn, { seat: 1 });
});

test("End turn stays after the action is used and every square is spent", () => {
  const view = turnView(snapshot(fightAt("roman", { action_used: true, move_left: 0 })), "host");
  assert.equal(view.action, "used");
  assert.equal(view.moves, 0);
  assert.deepEqual(view.endTurn, { seat: 1 });
});

test("a closed floor changes nothing in the turn bar: End turn is the server's to judge", () => {
  const fight = fightAt("roman");
  const open = turnView(snapshot(fight), "host");
  for (const busy of ["dm", "screens", "turn", "cutscene"]) {
    const closed = { open: false, why: "Wait.", busy };
    assert.deepEqual(turnView(snapshot(fight, closed), "host"), open);
  }
});

test("currentOf reads fight.current, else the order at 'at'", () => {
  assert.equal(currentOf({ current: "gorp", order: ["roman", "gorp"], at: 0 }), "gorp");
  assert.equal(currentOf({ order: ["roman", "gorp"], at: 1 }), "gorp");
});

test("another player's hero: '<Name>'s turn' and no End turn", () => {
  const view = turnView(snapshot(fightAt("nina")), "host");
  assert.equal(view.mine, false);
  assert.equal(view.title, "Nina's turn");
  assert.equal(view.endTurn, null);
});

test("a creature's turn reads the same on every screen", () => {
  const forHost = turnView(snapshot(fightAt("gorp")), "host");
  const forGuest = turnView(snapshot(fightAt("gorp")), "c-7f3a");
  assert.equal(forHost.title, "Gorp's turn");
  assert.equal(forGuest.title, forHost.title);
  assert.equal(forGuest.endTurn, null);
  const marks = (view) => view.strip.map((s) => [s.id, s.current]);
  assert.deepEqual(marks(forHost), marks(forGuest));
});

test("the host playing an away player's seat gets that turn (played_by decides, not owner)", () => {
  const state = snapshot(fightAt("nina"));
  state.seats[1].online = false;
  state.seats[1].played_by = "host";
  assert.equal(turnView(state, "host").title, "Your turn: Nina");
  assert.equal(turnView(state, "c-7f3a").mine, false);
});

test("the strip lists the order with names and sides and marks the current one", () => {
  const view = turnView(snapshot(fightAt("gorp")), "host");
  assert.equal(view.round, 2);
  assert.deepEqual(
    view.strip.map((s) => [s.id, s.name, s.side, s.current, s.mine, s.hero]),
    [
      ["roman", "Roman", "hero", false, true, true],
      ["gorp", "Gorp", "foe", true, false, false],
      ["nina", "Nina", "hero", false, false, true],
    ],
  );
  assert.equal(
    view.strip[1].model,
    snapshot(fightAt("gorp")).figures.find((f) => f.id === "gorp").model ?? null,
  );
});

test("a figure that already left the board keeps its place in the strip by id", () => {
  const state = snapshot(fightAt("roman"));
  state.fight.order = ["roman", "nib", "nina"];
  const view = turnView(state, "host");
  assert.equal(view.strip[1].name, "Nib");
  assert.equal(view.strip[1].gone, true);
});

// play-2 finding 4: the bar read the newest state while the screen still played a cutscene with no fight (slice
// [118]-[122] "Your turn: Nina"), and while the strip showed Nib's turn the bar said "Your turn: Roman".
test("the bar shows no turn while the shown state has no fight, even when the newest has one", () => {
  assert.equal(barView(snapshot(fightAt("nina")), snapshot(null), "c-7f3a"), null);
});

test("the bar is the newest turn when the shown state is on the same fighter", () => {
  const view = barView(snapshot(fightAt("roman", { action_used: true })), snapshot(fightAt("roman")), "host");
  assert.equal(view.title, "Your turn: Roman");
  assert.equal(view.action, "used");
  assert.deepEqual(view.endTurn, { seat: 1 });
});

test("while the screen still plays another fighter's turn the bar names that one, with no controls", () => {
  const view = barView(snapshot(fightAt("roman")), snapshot(fightAt("nina")), "host");
  assert.equal(view.title, "Nina's turn");
  assert.equal(view.mine, false);
  assert.equal(view.endTurn, null);
  const back = barView(snapshot(fightAt("gorp")), snapshot(fightAt("roman")), "host");
  assert.equal(back.title, "Roman's turn");
  assert.equal(back.endTurn, null);
});

test("no newest fight: no bar", () => {
  assert.equal(barView(snapshot(null), snapshot(fightAt("roman")), "host"), null);
});

test("a rogue's Cunning Action shows on the bar as the Dash: the bonus action, spent once it is used", () => {
  const state = snapshot(fightAt("roman"));
  state.figures[0].sheet = { features: [{ id: "cunning-action", name: "Cunning Action", play: true }] };
  const view = turnView(state, "host");
  assert.deepEqual(view.dash, { squares: 6, spent: false });
  const used = snapshot(fightAt("roman", { bonus_used: true }));
  used.figures[0].sheet = state.figures[0].sheet;
  assert.equal(turnView(used, "host").dash.spent, true);
  assert.equal(turnView(snapshot(fightAt("roman")), "host").dash, null);
});
