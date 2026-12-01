// Which seats are mine, who is host, the party cards and the lobby cards: all read from the snapshot as it is.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mySeats, isHost, partyCards, lobbyCards, pickSeat } from "../../web/js/ui/seats.js";

const state = {
  phase: "play",
  host: "host",
  seats: [
    { id: 1, hero: "roman", owner: "host", owner_name: "Roman", online: true, played_by: "host" },
    { id: 2, hero: "nina", owner: "c-7f3a", owner_name: "Nina", online: false, played_by: "host" },
    {
      id: 3,
      hero: "krug-fernhollow",
      owner: "c-7f3a",
      owner_name: "Nina",
      online: true,
      played_by: "c-7f3a",
    },
  ],
  figures: [
    {
      id: "roman",
      name: "Roman",
      side: "hero",
      hp: 4,
      max_hp: 9,
      seat: 1,
      holds: { right: { item: "quarterstaff" } },
    },
    { id: "nina", name: "Nina", side: "hero", hp: 8, max_hp: 8, seat: 2, holds: {} },
    { id: "krug-fernhollow", name: "Krug", side: "hero", hp: 0, max_hp: 11, seat: 3, holds: {}, down: true },
    { id: "gorp", name: "Gorp", side: "foe", hp: 5, max_hp: 5, seat: null, holds: {} },
  ],
  fight: null,
};

test("my seats are the ones I play, owner or not", () => {
  assert.deepEqual(
    mySeats(state, "host").map((s) => s.id),
    [1, 2],
  );
  assert.deepEqual(
    mySeats(state, "c-7f3a").map((s) => s.id),
    [3],
  );
  assert.deepEqual(mySeats(state, "nobody"), []);
  assert.deepEqual(mySeats(null, "host"), []);
});

test("the host is the snapshot's host", () => {
  assert.equal(isHost(state, "host"), true);
  assert.equal(isHost(state, "c-7f3a"), false);
});

test("party cards: one per seat, in seat order, with health, holdings and who plays it", () => {
  const cards = partyCards(state, "host");
  assert.deepEqual(
    cards.map((c) => [c.id, c.mine, c.owner, c.health, c.away]),
    [
      ["roman", true, "Roman", 4 / 9, false],
      ["nina", true, "Nina", 1, true],
      ["krug-fernhollow", false, "Nina", 0, false],
    ],
  );
  assert.deepEqual(cards[0].holds, ["quarterstaff"]);
  assert.equal(cards[0].portrait, "/art/portraits/runaway-bestiary/roman.jpg");
  assert.equal(cards[2].down, true);
});

test("a seat whose hero is not on this zone still gets a card, without health", () => {
  const away = { ...state, figures: state.figures.filter((f) => f.id !== "nina") };
  const nina = partyCards(away, "host").find((c) => c.id === "nina");
  assert.equal(nina.name, "nina");
  assert.equal(nina.health, null);
});

test("lobby cards show who took a hero and which seat is mine to leave", () => {
  const lobby = {
    phase: "lobby",
    host: "host",
    seats: [{ id: 1, hero: "roman", owner: "host", owner_name: "Roman", online: true, played_by: "host" }],
    ready: [
      { id: "roman", name: "Roman", species: "Human", class: "Wizard", taken_by: "Roman" },
      { id: "nina", name: "Nina", species: "Elf", class: "Rogue", taken_by: null },
    ],
  };
  const forHost = lobbyCards(lobby, "host");
  assert.deepEqual(
    forHost.map((c) => [c.id, c.taken_by, c.mySeat]),
    [
      ["roman", "Roman", 1],
      ["nina", null, null],
    ],
  );
  assert.equal(forHost[1].line, "Elf Rogue");
  assert.equal(lobbyCards(lobby, "c-7f3a")[0].mySeat, null);
});

test("the seat to act with: the current fighter when it is mine, else the chosen one, else my first", () => {
  const fight = { ...state, fight: { order: ["gorp", "nina"], at: 1, current: "nina" } };
  assert.equal(pickSeat(fight, "host", 1), 2);
  assert.equal(pickSeat(state, "host", 2), 2);
  assert.equal(pickSeat(state, "host", 3), 1);
  assert.equal(pickSeat(state, "host", null), 1);
  assert.equal(pickSeat(state, "nobody", null), null);
});
