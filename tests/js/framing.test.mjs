// Where the camera looks while a beat plays, pure: what happens is shown. My hero's walk is followed; any other
// actor (a speaking figure, a roller, a cue's figure) is framed when it is off screen; a player's own words never
// move the camera. A fight's turns are the fight's camera's (ui/fight-camera.js), and so is a camera the player moved.
import { test } from "node:test";
import assert from "node:assert/strict";
import { aimOf } from "../../web/js/ui/framing.js";

const isMine = (id) => id === "roman";
const kindOf = (by) =>
  by === "narrator" ? "narrator" : ["roman", "dottie"].includes(by) ? "player" : "figure";
const aim = (beat) => aimOf(beat, { isMine, kindOf });

test("my hero's walk is followed to its end, always", () => {
  const a = aim({
    kind: "cue",
    cue: "walk",
    who: "roman",
    path: [
      [1, 1],
      [2, 1],
      [3, 1],
    ],
  });
  assert.deepEqual(a.cell, [3, 1]);
  assert.equal(a.always, true);
  assert.ok(a.ms > 0);
});

test("another figure's walk or flight is framed at its end when off screen", () => {
  const walk = aim({
    kind: "cue",
    cue: "walk",
    who: "gorp",
    path: [
      [5, 5],
      [6, 5],
    ],
  });
  assert.deepEqual([walk.who, walk.cell, walk.always], ["gorp", [6, 5], false]);
  const flee = aim({
    kind: "cue",
    cue: "flee",
    who: "gorp",
    path: [
      [5, 5],
      [5, 6],
    ],
    exit: [5, 7],
  });
  assert.deepEqual(flee.cell, [5, 6]);
});

test("attack, hit, miss, drop and burst frame their figure", () => {
  for (const cue of [
    "attack",
    "hit",
    "miss",
    "drop",
    "burst",
    "slain",
    "rested",
    "pick_up",
    "give",
    "emote",
    "spawn",
  ]) {
    const a = aim({ kind: "cue", cue, who: "gorp" });
    assert.deepEqual([a.who, a.cell, a.always], ["gorp", null, false], cue);
  }
});

test("a roll frames who rolled", () => {
  assert.equal(aim({ kind: "roll", who: "roman", dice: [12] }).who, "roman");
});

test("a figure's line frames the speaker; a player's own words and the narrator do not move the camera", () => {
  assert.equal(aim({ kind: "line", by: "nib" }).who, "nib");
  assert.equal(aim({ kind: "line", by: "dottie" }), null);
  assert.equal(aim({ kind: "line", by: "narrator" }), null);
});

test("travel, cutscenes and states do not aim", () => {
  assert.equal(aim({ kind: "cue", cue: "travel", who: "roman" }), null);
  assert.equal(aim({ kind: "cutscene", on: true }), null);
  assert.equal(aim({ kind: "state" }), null);
});

test("figures walking together: my hero's walk is followed; else the longest walk is framed", () => {
  const moves = [
    {
      who: "nib",
      path: [
        [1, 1],
        [2, 1],
        [3, 1],
      ],
    },
    {
      who: "roman",
      path: [
        [5, 5],
        [6, 5],
      ],
    },
  ];
  const mine = aim({ kind: "cue", cue: "walk", moves });
  assert.deepEqual(mine.cell, [6, 5]);
  assert.equal(mine.who, "roman");
  assert.equal(mine.always, true);
  const theirs = aim({ kind: "cue", cue: "walk", moves: [moves[0], { who: "gorp", path: [[4, 4]] }] });
  assert.equal(theirs.who, "nib");
  assert.equal(theirs.always, false);
});

test("figures that walk out of the party's sight are not followed into the dark", () => {
  const beat = {
    kind: "cue",
    cue: "walk",
    moves: [
      {
        who: "snikk",
        path: [
          [1, 1],
          [9, 9],
        ],
      },
    ],
    state: { figures: [{ id: "roman" }] },
  };
  assert.equal(aim(beat), null);
  const seen = { ...beat, state: { figures: [{ id: "snikk" }] } };
  assert.equal(aim(seen).who, "snikk");
});

// Seen live (decisions round 1): the Mayor's ambient walk to the notice board pulled both cameras off the party.
test("ambient life (walks, emotes, chats of townsfolk and foes) never moves the camera", () => {
  const path = [
    [21, 16],
    [25, 14],
    [29, 12],
  ];
  assert.equal(aim({ kind: "cue", cue: "walk", who: "mayor", path, ambient: true }), null);
  assert.equal(aim({ kind: "cue", cue: "emote", who: "mayor", emote: "bow", ambient: true }), null);
  assert.equal(aim({ kind: "cue", cue: "chat", who: "nib", with: "gorp", ambient: true }), null);
  assert.equal(aim({ kind: "cue", cue: "emote", who: "mayor", emote: "bow" }).who, "mayor");
});

// Review: the server sends a turn cue only in a fight, with the fight in its state, and the fight's camera frames all
// the fighters once that state is shown; a beat aim on the cue (or a turnAim on the turn) did nothing real play used.
test("a turn cue does not aim: the fight's own camera (ui/fight-camera.js) frames all the fighters", () => {
  const state = {
    fight: { round: 1, at: 0, order: ["nib", "roman"] },
    figures: [{ id: "nib", cell: [1, 1] }],
  };
  assert.equal(aim({ kind: "cue", cue: "turn", who: "nib", state }), null);
});

// After a hand move in a fight nothing moves the camera until the next turn begins, not even a beat's aim.
test("while the player holds the camera no beat aims, not even my own walk", () => {
  const held = (beat) => aimOf(beat, { isMine, kindOf, held: true });
  assert.equal(held({ kind: "line", by: "nib" }), null);
  assert.equal(held({ kind: "roll", who: "gorp", dice: [12] }), null);
  assert.equal(held({ kind: "cue", cue: "walk", who: "roman", path: [[1, 1]] }), null);
  assert.equal(aimOf({ kind: "line", by: "nib" }, { isMine, kindOf, held: false }).who, "nib");
});

// play-3 finding 6: on my own turn my hero was off screen or under the strip while the camera stayed on the creature
// that spoke last (h07, h11, slice 07). On my turn any other aim keeps my hero in the frame.
import { keepMine } from "../../web/js/ui/framing.js";

const cells = { roman: [10, 18], gorp: [13, 22], snikk: [40, 40] };
const cellOf = (id) => cells[id] || null;

test("on my turn a speaker near my hero is framed with my hero", () => {
  const a = keepMine({ who: "gorp", cell: null, ms: 700, always: false }, "roman", isMine, cellOf);
  assert.deepEqual(a.both, ["roman", "gorp"]);
  assert.deepEqual(a.cell, [12, 20]);
  assert.equal(a.who, null);
});

test("on my turn a speaker far away does not take the camera off my hero", () => {
  const a = keepMine({ who: "snikk", cell: null, ms: 700, always: false }, "roman", isMine, cellOf);
  assert.equal(a.who, "roman");
});

test("on another seat's turn, or for my hero itself, the aim stays as it was", () => {
  const gorp = { who: "gorp", cell: null, ms: 700, always: false };
  assert.equal(keepMine(gorp, "nina", isMine, cellOf), gorp);
  assert.equal(keepMine(gorp, null, isMine, cellOf), gorp);
  const me = { who: "roman", cell: null, ms: 500, always: false };
  assert.equal(keepMine(me, "roman", isMine, cellOf), me);
  assert.equal(keepMine(null, "roman", isMine, cellOf), null);
});

// A new zone opens on my hero; a player with no hero (a guest watching a solo game) sees the party, not an empty
// corner of the board (menu playtest: the watching guest's board showed nobody).
test("a zone opens on my hero, else on the first hero at the table, else nowhere in particular", async () => {
  const { openingCell } = await import("../../web/js/ui/framing.js");
  const state = {
    seats: [{ hero: "roman" }, { hero: "nina" }],
    figures: [
      { id: "folio", cell: [3, 3] },
      { id: "roman", cell: [10, 12] },
      { id: "nina", cell: [11, 12] },
    ],
  };
  assert.deepEqual(
    openingCell(state, (id) => id === "nina"),
    [11, 12],
  );
  assert.deepEqual(
    openingCell(state, () => false),
    [10, 12],
  );
  assert.equal(
    openingCell({ seats: [], figures: state.figures }, () => false),
    null,
  );
});

// Menu critic: a new game in the same zone loaded no zone, so its opening narration played on the old fight's camera
// (an empty street, the heroes at the top edge). The camera opens on the heroes once for each game.
test("a new game opens on the heroes once, also when it keeps the zone of the game before", async () => {
  const { makeOpening } = await import("../../web/js/ui/framing.js");
  const opening = makeOpening();
  const mine = (id) => id === "roman";
  const game = (id, cell) => ({
    game: id,
    zone: "thimblewick",
    seats: [{ hero: "roman" }],
    figures: [{ id: "roman", cell }],
  });
  assert.deepEqual(opening.cellFor(game("g-1", [9, 17]), mine), [9, 17]);
  assert.equal(opening.cellFor(game("g-1", [9, 18]), mine), null, "the same game: the camera is the play's");
  assert.deepEqual(opening.cellFor(game("g-2", [9, 10]), mine), [9, 10], "a new game in the same zone");
  const empty = { game: "g-3", zone: "thimblewick", seats: [], figures: [] };
  assert.equal(opening.cellFor(empty, mine), null);
  assert.deepEqual(opening.cellFor(game("g-3", [9, 10]), mine), [9, 10], "framed once a hero stands there");
  assert.equal(opening.cellFor({ game: "", seats: [], figures: [] }, mine), null);
});
