// A guest who joins a multiplayer lobby with no name is asked for one (menu critic, 2026-11-15: the guest's "Your
// name" field was empty and nothing asked for it, so both screens read "someone (watching)").
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeLobby } from "../../web/js/ui/lobby.js";

globalThis.Image = class {
  set src(_url) {}
};

const state = (guestName, mode = "multiplayer") => ({
  phase: "lobby",
  mode,
  host: "host",
  seats: [],
  ready: [{ id: "nina", name: "Nina", species: "Elf", class: "Bard", taken_by: null }],
  players: [
    { id: "host", name: "Roman", online: true, host: true },
    { id: "c-1", name: guestName, online: true, host: false },
  ],
});

let parts;
let focused;

function lobbyFor(meId) {
  focused = 0;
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
  parts.name.focus = () => focused++;
  const post = async () => ({ ok: true });
  return makeLobby({ ...parts, meId: () => meId, post, copy: async () => {} });
}

beforeEach(() => installDom());

test("a nameless guest in a multiplayer lobby is asked for a name, once, in the field", () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state(""));
  assert.equal(parts.name.placeholder, "Type your name");
  assert.ok(parts.name.classList.contains("ask"));
  assert.match(parts.wait.textContent, /Type your name/);
  assert.equal(focused, 1, "the field has the focus");
  lobby.render(state(""));
  assert.equal(focused, 1, "a later snapshot does not take the focus again");
});

test("once the guest has a name the ask goes and the waiting line is back", () => {
  const lobby = lobbyFor("c-1");
  lobby.render(state(""));
  lobby.render(state("Nina"));
  assert.equal(parts.name.classList.contains("ask"), false);
  assert.equal(parts.name.value, "Nina");
  assert.equal(parts.wait.textContent, "Roman begins the game when everyone has a hero.");
});

test("the host, a named guest and a guest of a solo game are not asked", () => {
  for (const [me, s] of [
    ["host", state("")],
    ["c-1", state("Nina")],
    ["c-1", state("", "solo")],
  ]) {
    const lobby = lobbyFor(me);
    lobby.render(s);
    assert.equal(parts.name.classList.contains("ask"), false, `${me} ${s.mode}`);
    assert.equal(focused, 0);
  }
});
