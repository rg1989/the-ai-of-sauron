// The rests by the book (docs/heroes.md section 5) on the screens: the note while the party rests, Spend a Hit Die
// with the die and the Constitution modifier, the prepared-spell picker for a caster whose spells change at a long
// rest; the game menu offers both rests to a screen that plays a seat.
import { test } from "node:test";
import assert from "node:assert/strict";
import { REST_KINDS, hitDieLine, preparePick, restNote } from "../../web/js/ui/heroes/rest.js";
import { gameMenuEntries } from "../../web/js/ui/views.js";
import { heroState } from "../../web/dev/fixtures/heroes.js";

const sheetOf = (state, id) => state.figures.find((f) => f.id === id).sheet;

test("no rest, no note; a short and a long rest each say what may be done", () => {
  assert.equal(restNote({ rest: null }), null);
  assert.equal(restNote(null), null);
  const short = restNote({ rest: "short" });
  assert.equal(short.title, "The party takes a short rest");
  assert.match(short.line, /Hit Dice/);
  assert.match(restNote({ rest: "long" }).line, /prepared spells/);
});

test("Spend a Hit Die names the die and the Constitution modifier, and how many are left", () => {
  const dottie = sheetOf(heroState(), "dottie-ironmuffin");
  const line = hitDieLine(dottie);
  assert.match(line.label, /^Spend a Hit Die \(d10 \+ \d\)$/);
  assert.equal(line.left, "1 of 1 left");
  assert.equal(line.can, true);
  const nettle = sheetOf(heroState(), "nettle-quickpocket");
  assert.equal(hitDieLine(nettle).can, false);
});

test("a wizard's prepared spells and spellbook are the long rest's picker, of the count", () => {
  const casting = sheetOf(heroState(), "roman").spellcasting;
  const pick = preparePick(casting);
  assert.equal(pick.count, casting.can_prepare);
  assert.equal(pick.upTo, false);
  assert.deepEqual(
    pick.chosen,
    casting.prepared.map((s) => s.id),
  );
  assert.equal(pick.options.length, casting.prepared.length + casting.known.length);
});

test("a hero whose spells change only at a new level, or no caster, has no picker", () => {
  assert.equal(preparePick(sheetOf(heroState(), "nina").spellcasting), null);
  assert.equal(preparePick(null), null);
});

test("the game menu offers a short and a long rest after Resume when this screen may rest", () => {
  const entries = gameMenuEntries({ host: false, muted: false, rest: true });
  assert.deepEqual(
    entries.slice(0, 3).map((e) => e.id),
    ["resume", "rest-short", "rest-long"],
  );
  assert.deepEqual(
    entries.slice(1, 3).map((e) => e.label),
    REST_KINDS.map((k) => k.label),
  );
  assert.ok(!gameMenuEntries({ host: false, muted: false }).some((e) => e.id.startsWith("rest")));
});

const spell = (id, extra = {}) => ({ id, name: id, level: 1, text: "", play: true, always: false, ...extra });

test("the prepared picker leaves out the always-prepared spells and asks for exactly the count (the server's rule)", () => {
  const casting = {
    changes: "long",
    can_prepare: 2,
    prepared: [
      spell("magic-missile"),
      spell("mage-armor", { always: true }),
      spell("shield", { play: false }),
    ],
    known: [spell("sleep", { play: false }), spell("ice-knife")],
  };
  const pick = preparePick(casting);
  assert.deepEqual(
    pick.options.map((o) => o.id),
    ["magic-missile", "shield", "sleep", "ice-knife"],
  );
  assert.deepEqual(pick.chosen, ["magic-missile", "shield"]);
  assert.equal(pick.upTo, false);
  assert.equal(pick.count, 2);
  assert.match(pick.options[1].text, /\(not in play yet\)$/);
});

test("a paladin or ranger swaps one spell; a bard's list changes only at a new level, said in words", async () => {
  const { prepareWords } = await import("../../web/js/ui/heroes/rest.js");
  const one = { changes: "one", can_prepare: 1, prepared: [spell("bless")], known: [spell("heroism")] };
  assert.match(preparePick(one).text, /one prepared spell/i);
  const bard = { changes: "level", can_prepare: 4, prepared: [spell("bane")], known: [] };
  assert.equal(preparePick(bard), null);
  assert.equal(
    prepareWords(bard),
    "A bard changes a prepared spell only when gaining a level, not at a rest.",
  );
  assert.equal(prepareWords(one), "");
  assert.equal(prepareWords(null), "");
});
