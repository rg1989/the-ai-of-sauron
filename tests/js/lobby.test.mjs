// The lobby on screen: hero cards from the snapshot's ready list, Take / Leave, Begin for the host only, and the
// guest's waiting line, which stays after a Take. A state that changes nothing on the cards keeps the buttons.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeLobby } from "../../web/js/ui/lobby.js";

globalThis.Image = class {
  set src(_url) {}
};

const state = (extra = {}) => ({
  phase: "lobby",
  host: "host",
  seats: [],
  ready: [
    { id: "roman", name: "Roman", species: "Human", class: "Fighter", taken_by: null },
    { id: "nina", name: "Nina", species: "Elf", class: "Wizard", taken_by: null },
  ],
  players: [
    { id: "host", name: "Roman", online: true, host: true },
    { id: "c-1", name: "Nina", online: true, host: false },
  ],
  ...extra,
});

let parts;
let posted;

function lobbyFor(meId) {
  posted = [];
  parts = {
    name: el("input"),
    heroes: el(),
    players: el(),
    wait: el(),
    note: el(),
    begin: el("button"),
    back: el("button"),
    story: el(),
    invite: el(),
  };
  const post = async (route, body) => {
    posted.push([route, body]);
    return { ok: true };
  };
  return makeLobby({ ...parts, meId: () => meId, post, copy: async () => {} });
}

beforeEach(() => installDom());

const buttons = () => parts.heroes.querySelectorAll("button");
const tick = () => new Promise((r) => setTimeout(r, 0));

test("the ready heroes show as cards with Take; Begin only for the host", () => {
  const lobby = lobbyFor("host");
  lobby.render(state());
  assert.equal(parts.heroes.querySelectorAll(".hero-card").length, 2);
  assert.deepEqual(
    buttons().map((b) => b.textContent),
    ["Take", "Take"],
  );
  assert.equal(parts.begin.hidden, false);
  lobbyFor("c-1").render(state());
  assert.equal(parts.begin.hidden, true);
});

test("a taken hero shows who took it and has no Take", () => {
  const lobby = lobbyFor("c-1");
  const taken = state();
  taken.ready[0].taken_by = "Roman";
  lobby.render(taken);
  assert.match(parts.heroes.textContent, /Taken by Roman/);
  assert.equal(buttons().length, 1);
});

test("a state that changes nothing on the cards keeps the same Take button", () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state());
  const take = buttons()[1];
  lobby.render(
    state({ players: [...state().players, { id: "c-2", name: "Ox", online: true, host: false }] }),
  );
  assert.equal(buttons()[1], take);
  take.click();
  assert.deepEqual(posted, [["claim", { hero: "nina" }]]);
});

test("the guest's waiting line stays after a successful Take", async () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state());
  buttons()[1].click();
  const after = state({
    seats: [{ id: 1, hero: "nina", owner: "c-1", owner_name: "Nina", played_by: "c-1" }],
  });
  after.ready[1].taken_by = "Nina";
  lobby.render(after);
  await tick();
  assert.equal(parts.wait.textContent, "Roman begins the game when everyone has a hero.");
  assert.equal(parts.note.textContent, "");
});

// The lobby is "Gather your party" now (docs/SPEC.md 5b): the story's name over it, Back for the host (back to the
// menu phase, every screen to its menu), the "Invite friends" box in a multiplayer lobby, and in a solo game a
// guest watches: no Take, and a line that says so.
test("the story's name stands over the lobby", () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state({ campaign: { id: "runaway-bestiary", name: "The Runaway Bestiary" } }));
  assert.equal(parts.story.textContent, "The Runaway Bestiary");
});

test("Back is the host's only and sends the menu command", async () => {
  const lobby = lobbyFor("host");
  lobby.render(state());
  assert.equal(parts.back.hidden, false);
  parts.back.click();
  await tick();
  assert.deepEqual(posted, [["menu", {}]]);
  lobbyFor("c-1").render(state());
  assert.equal(parts.back.hidden, true);
});

test("the host of a multiplayer lobby gets the invite box; a solo lobby and a guest get none", () => {
  const invite = { url: null, lan: "http://192.168.1.20:8800", here: "http://guest.localhost:8800" };
  lobbyFor("host").render(state({ mode: "multiplayer", invite }));
  assert.equal(parts.invite.hidden, false);
  assert.match(parts.invite.textContent, /Invite friends/);
  assert.match(parts.invite.textContent, /192\.168\.1\.20/);
  assert.equal(parts.wait.textContent, "", "no second invitation line under the box");
  lobbyFor("host").render(state({ mode: "solo" }));
  assert.equal(parts.invite.hidden, true);
  lobbyFor("c-1").render(state({ mode: "multiplayer", invite }));
  assert.equal(parts.invite.hidden, true);
});

test("in a solo game a guest has no Take and reads that the host plays alone", () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state({ mode: "solo" }));
  assert.equal(buttons().length, 0);
  assert.equal(parts.wait.textContent, "This is Roman's solo game. You can watch.");
  lobbyFor("host").render(state({ mode: "solo" }));
  assert.deepEqual(
    buttons().map((b) => b.textContent),
    ["Take", "Take"],
  );
});

test("a lobby with no seat taken renders without a null anywhere", () => {
  const lobby = lobbyFor("host");
  lobby.render(state({ players: [], mode: "multiplayer", invite: { url: null, lan: null, here: null } }));
  assert.doesNotMatch(parts.heroes.textContent + parts.invite.textContent, /null|undefined/);
});

test("a host with no name yet is 'the host' in the middle of a sentence, 'The host' at its start", () => {
  const players = [
    { id: "host", name: "", online: true, host: true },
    { id: "c-1", name: "Nina", online: true, host: false },
  ];
  lobbyFor("c-1").render(state({ mode: "solo", players }));
  assert.equal(parts.wait.textContent, "This is the host's solo game. You can watch.");
  lobbyFor("c-1").render(state({ mode: "multiplayer", players }));
  assert.equal(parts.wait.textContent, "The host begins the game when everyone has a hero.");
});

// Menu playtest: the host gave his name in Multiplayer's name question, and the lobby's "Your name" stayed empty.
test("an empty name field shows my name from the snapshot; a name being typed is left alone", () => {
  const lobby = lobbyFor("host");
  lobby.render(state());
  assert.equal(parts.name.value, "Roman");
  parts.name.value = "Rom";
  globalThis.document.activeElement = parts.name;
  lobby.render(state());
  assert.equal(parts.name.value, "Rom");
  globalThis.document.activeElement = null;
  const unnamed = [{ id: "host", name: "", online: true, host: true }];
  const fresh = lobbyFor("host");
  fresh.render(state({ players: unnamed }));
  assert.equal(parts.name.value, "");
});
