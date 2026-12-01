// A click on a party card opens that hero's character sheet (docs/heroes.md section 6), on its own card or on
// anything inside it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { renderParty } from "../../web/js/ui/party.js";
import { partyCards } from "../../web/js/ui/seats.js";
import { wirePartyClicks } from "../../web/js/ui/heroes/party-click.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";

test("a click on a card, or on its name, opens that hero", () => {
  installDom();
  const root = el();
  const opened = [];
  wirePartyClicks(root, (hero) => opened.push(hero));
  renderParty(root, partyCards(heroState(), ME), (id) => id);
  const cards = root.querySelectorAll(".pcard");
  assert.equal(cards.length, 4);
  root.dispatch("click", { target: cards[3] });
  root.dispatch("click", { target: cards[1].querySelector("b") });
  root.dispatch("click", { target: root });
  assert.deepEqual(opened, ["nina", "dottie-ironmuffin"]);
});

test("a card shows the marks of the spells on its hero, each with whose it is on hover", () => {
  installDom();
  const root = el();
  const state = heroState();
  const nina = state.figures.find((f) => f.id === "nina");
  const roman = state.figures.find((f) => f.id === "roman");
  roman.effects = [{ spell: "bless", name: "Bless", by: "nina", kind: "bless" }];
  nina.concentrating = "bless";
  renderParty(root, partyCards(state, ME), (id) => id);
  const marks = root.querySelectorAll(".mark");
  const words = marks.map((m) => [m.textContent, m.attributes.title]);
  assert.deepEqual(words, [
    ["Bless", "Bless, from Nina"],
    ["Concentrating", "Concentrating on Bless"],
  ]);
});
