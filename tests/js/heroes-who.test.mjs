// Who may change a hero (docs/heroes.md section 6): everybody may look at any hero's sheet; only the screen that
// plays the hero's seat (its own player, or the host covering it) gets the controls. C and I open the hero this
// screen acts with.
import { test } from "node:test";
import assert from "node:assert/strict";
import { heroFigure, heroSeat, openerHero, partyHeroes } from "../../web/js/ui/heroes/who.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";

test("my own heroes and the one I cover have their seat; another player's hero has none", () => {
  const state = heroState();
  assert.equal(heroSeat(state, "roman", ME), 1);
  assert.equal(heroSeat(state, "nettle-quickpocket", ME), 3);
  assert.equal(heroSeat(state, "nina", ME), null);
  assert.equal(heroSeat(state, "nina", "sam"), 4);
  assert.equal(heroSeat(state, "roman", null), null);
  assert.equal(heroSeat(null, "roman", ME), null);
});

test("the hero's figure is the one with a sheet; the party in seat order", () => {
  const state = heroState();
  assert.equal(heroFigure(state, "dottie-ironmuffin").sheet.class.name, "Fighter");
  assert.equal(heroFigure(state, "nobody"), null);
  state.figures[0].sheet = undefined;
  assert.equal(heroFigure(state, "roman"), null);
  assert.deepEqual(partyHeroes(heroState()), ["roman", "dottie-ironmuffin", "nettle-quickpocket", "nina"]);
});

test("C and I open the hero of the seat I act with, else my first, else the first of the party", () => {
  const state = heroState();
  assert.equal(openerHero(state, ME, 2), "dottie-ironmuffin");
  assert.equal(openerHero(state, ME, null), "roman");
  assert.equal(openerHero(state, "watcher", null), "roman");
  assert.equal(openerHero(state, "sam", 99), "nina");
  assert.equal(openerHero({ seats: [] }, ME, null), null);
});
