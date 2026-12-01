// A hero's portrait is a fact of the hero (docs/notes/act-voice.md): the snapshot's `portraits` ({hero id: URL},
// one for each ready hero: its own file, else today's folder) names it, and every HUD picture reads it: the party
// cards, the lobby's cards, the panel, the round strip and the hero windows (web/js/ui/seats.js portraitOf). A
// state without the block (an old server) shows today's folder.
import { test } from "node:test";
import assert from "node:assert/strict";
import { portraitOf, partyCards, lobbyCards } from "../../web/js/ui/seats.js";
import { faceOf } from "../../web/js/ui/initiative.js";
import { turnView } from "../../web/js/ui/turns.js";
import { panelView } from "../../web/js/ui/panel-view.js";

const OWN = "/art/portraits/the-invitation/mara.jpg";
const state = {
  phase: "play",
  host: "host",
  portraits: { mara: OWN, roman: "/art/portraits/runaway-bestiary/roman.jpg" },
  seats: [{ id: 1, hero: "mara", owner: "host", played_by: "host", online: true }],
  ready: [{ id: "mara", name: "Mara", species: "human", class: "fighter" }],
  figures: [{ id: "mara", name: "Mara", side: "hero", model: "heroes/mara", hp: 9, max_hp: 9, attacks: [] }],
  fight: { round: 1, order: ["mara"], at: 0, current: "mara", action_used: false, bonus_used: false },
};

test("the portrait is the one the snapshot names, else today's folder", () => {
  assert.equal(portraitOf("mara", state), OWN);
  assert.equal(portraitOf("nina", state), "/art/portraits/runaway-bestiary/nina.jpg");
  assert.equal(portraitOf("nina"), "/art/portraits/runaway-bestiary/nina.jpg");
  assert.equal(
    portraitOf("mara", { ...state, portraits: undefined }),
    "/art/portraits/runaway-bestiary/mara.jpg",
  );
});

test("the party and lobby cards show the hero's own portrait", () => {
  assert.equal(partyCards(state, "host")[0].portrait, OWN);
  assert.equal(lobbyCards(state, "host")[0].portrait, OWN);
});

test("the round strip and the panel show it too", () => {
  const strip = turnView(state, "host").strip;
  assert.equal(faceOf(strip[0]), OWN);
  assert.equal(panelView({ latest: state, meId: "host" }).hero.portrait, OWN);
});
