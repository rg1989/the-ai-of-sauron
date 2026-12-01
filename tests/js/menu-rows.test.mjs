// The rows of the right click's menu on a figure of the board (web/js/ui/menu-rows.js, docs/action-panel.md section
// 5.2): one test for each line of the design's table that names somebody: a foe, a person, a hero of the party, my
// own hero. The weapon attacks, the spells and the features are groups whose rows open as a submenu (the owner,
// 2026-11-18: "group the spells and attacks (physical) into dropdowns that open on hover to make the main menu more
// lean"); a group of one row shows the row itself. The rows are built from the snapshot; a row only says what it
// would send: the server answers.
import { test } from "node:test";
import assert from "node:assert/strict";
import { FIGHT, feature, fig, inside, labels, menu, row, snapshot, spell, weapon } from "./menu-setup.mjs";

test("a foe: Attack, the weapon attacks and the spells each in a group, Shove, Steal, Examine", () => {
  const shown = menu(fig("nib"));
  assert.equal(shown.head, "Nib");
  assert.deepEqual(labels(shown), ["Attack", "Attacks", "Spells", "Shove", "Steal", "Examine"]);
  assert.deepEqual(inside(shown, "Attacks"), ["Quarterstaff Strike", "Dagger Stab", "Throw Dagger", "Punch"]);
  assert.deepEqual(inside(shown, "Spells"), [
    "# Cantrips",
    "Fire Bolt",
    "# Level 1 · 2 slots",
    "Magic Missile",
  ]);
  assert.deepEqual(row(shown, "Attack").do, { post: "attack", body: { seat: 1, target: "nib" } });
  assert.deepEqual(row(shown, "Dagger Stab").do, {
    post: "attack",
    body: { seat: 1, target: "nib", attack: "dagger" },
  });
  assert.deepEqual(row(shown, "Magic Missile").do, {
    post: "attack",
    body: { seat: 1, target: "nib", attack: "magic-missile" }, // the lowest slot: the server's default
  });
  assert.deepEqual(row(shown, "Shove").do, {
    post: "attack",
    body: { seat: 1, target: "nib", attack: "shove" },
  });
  assert.ok(shown.rows.every((one) => !one.dim));
  assert.equal(row(shown, "Attacks").do, undefined); // a group does nothing itself: it opens its rows
});

test("every row has a glyph; an entry's is its tile's, in its colour", () => {
  const shown = menu(fig("nib"));
  assert.ok(shown.rows.every((one) => typeof one.icon === "string" && one.icon));
  assert.equal(row(shown, "Attack").icon, "crossed-swords");
  assert.equal(row(shown, "Attacks").icon, "sword-array");
  assert.equal(row(shown, "Spells").icon, "magic-swirl"); // not the Spellbook row's book
  assert.equal(row(shown, "Dagger Stab").icon, "plain-dagger");
  assert.equal(row(shown, "Fire Bolt").icon, "fireball");
  assert.ok(row(shown, "Fire Bolt").tint);
  assert.equal(row(shown, "Steal").icon, "snatch");
  assert.equal(row(shown, "Examine").icon, "magnifying-glass");
});

test("Steal posts the server's steal command; Examine is the hero's own words to the DM", () => {
  const shown = menu(fig("nib"));
  assert.deepEqual(row(shown, "Steal").do, { post: "steal", body: { seat: 1, target: "nib" } });
  assert.deepEqual(row(shown, "Examine").do, { say: "I take a close look at Nib." });
  assert.deepEqual(row(menu(fig("maple")), "Steal").do, {
    post: "steal",
    body: { seat: 1, target: "maple" },
  });
});

test("in a fight Steal is dim: not in a fight", () => {
  const mine = menu(fig("nib"), snapshot({ fight: FIGHT }));
  assert.deepEqual([row(mine, "Steal").dim, row(mine, "Steal").why], [true, "Not in a fight."]);
});

test("in a fight on my turn Help is there too; once the action is used the rows that need it are dim, with why", () => {
  const mine = menu(fig("nib"), snapshot({ fight: FIGHT }));
  assert.deepEqual(labels(mine), ["Attack", "Attacks", "Spells", "Shove", "Help", "Steal", "Examine"]);
  assert.ok(mine.rows.every((one) => !one.dim || one.label === "Steal"));
  const used = menu(fig("nib"), snapshot({ fight: { ...FIGHT, action_used: true } }));
  for (const label of ["Attack", "Dagger Stab", "Fire Bolt", "Shove", "Help"]) {
    assert.deepEqual([row(used, label).dim, row(used, label).why], [true, "Action used"]);
  }
  assert.equal(row(used, "Examine").dim, undefined);
});

test("a group whose rows are all dim for one same reason is dim with that reason, and still has its rows", () => {
  const used = menu(fig("nib"), snapshot({ fight: { ...FIGHT, action_used: true } }));
  for (const group of ["Attacks", "Spells"]) {
    assert.deepEqual([row(used, group).dim, row(used, group).why], [true, "Action used"]);
  }
  assert.equal(inside(used, "Attacks").length, 4);
  const theirs = menu(fig("nib"), snapshot({ fight: { ...FIGHT, at: 1, current: "nib" } }));
  assert.deepEqual([row(theirs, "Spells").dim, row(theirs, "Spells").why], [true, "Nib's turn"]);
});

test("in a fight on another's turn every acting row is dim with whose turn it is, Examine too", () => {
  const theirs = menu(fig("nib"), snapshot({ fight: { ...FIGHT, at: 1, current: "nib" } }));
  const every = theirs.rows.flatMap((one) => [one, ...(one.rows || [])]).filter((one) => !one.head);
  assert.ok(every.length > 10);
  const acting = every.filter((one) => one.label !== "Steal");
  for (const one of acting) assert.deepEqual([one.label, one.dim, one.why], [one.label, true, "Nib's turn"]);
});

test("while the floor is closed Steal and Examine are dim with the floor's reason; a blow is not", () => {
  const shown = menu(fig("nib"), snapshot({ floor: { open: false, why: "The DM is thinking." } }));
  assert.deepEqual([row(shown, "Steal").dim, row(shown, "Steal").why], [true, "The DM is thinking."]);
  assert.equal(row(shown, "Examine").dim, true);
  assert.equal(row(shown, "Attack").dim, undefined);
});

test("a spell with none left, or a cone that cannot reach, is a dim row with its reason; its group is not dim", () => {
  const state = snapshot();
  const roman = state.figures[0];
  roman.attacks = [
    spell("magic-missile", "Magic Missile", { left: 0 }),
    spell("burning-hands", "Burning Hands", { shape: { kind: "cone", size: 3 }, areas: { gorp: [[1, 1]] } }),
  ];
  const shown = menu(fig("nib"), state);
  assert.deepEqual(labels(shown), ["Attack", "Spells", "Steal", "Examine"]);
  assert.deepEqual([row(shown, "Magic Missile").dim, row(shown, "Magic Missile").why], [true, "None left"]);
  assert.deepEqual(
    [row(shown, "Burning Hands").dim, row(shown, "Burning Hands").why],
    [true, "Out of reach"],
  );
  assert.equal(row(shown, "Spells").dim, undefined); // two reasons: the group says none
});

test("a group with one row shows that row itself; a group with none is not there", () => {
  const state = snapshot();
  state.figures[0].attacks = [
    weapon("mace", "mace", "Mace Smash"),
    spell("magic-missile", "Magic Missile"),
    feature("smite", "Smite", "foe"),
  ];
  const shown = menu(fig("nib"), state);
  assert.deepEqual(labels(shown), [
    "Attack",
    "Mace Smash",
    "Magic Missile · level 1",
    "Smite",
    "Steal",
    "Examine",
  ]);
  assert.ok(shown.rows.every((one) => !one.rows));
  state.figures[0].attacks = [];
  assert.deepEqual(labels(menu(fig("nib"), state)), ["Attack", "Steal", "Examine"]);
});

test("the features aimed at the figure have their own group", () => {
  const state = snapshot();
  state.figures[0].attacks = [
    feature("smite", "Smite", "foe"),
    feature("hex-eye", "Hex Eye", "foe", { left: 0 }),
  ];
  const shown = menu(fig("nib"), state);
  assert.deepEqual(labels(shown), ["Attack", "Features", "Steal", "Examine"]);
  assert.deepEqual(inside(shown, "Features"), ["Smite", "Hex Eye"]);
  assert.equal(row(shown, "Features").icon, "star-medal");
  assert.deepEqual([row(shown, "Hex Eye").dim, row(shown, "Hex Eye").why], [true, "None left"]);
});

test("a person who is no foe: Talk, Shove, Steal, Examine; no blow, for the server allows none on that side", () => {
  const shown = menu(fig("maple"));
  assert.equal(shown.head, "Maple");
  assert.deepEqual(labels(shown), ["Talk", "Shove", "Steal", "Examine"]);
  assert.deepEqual(row(shown, "Talk").do, { talk: "Maple, " });
  assert.equal(row(shown, "Talk").icon, "conversation");
  const fighting = menu(fig("maple"), snapshot({ fight: FIGHT }));
  assert.deepEqual(labels(fighting), ["Shove", "Steal", "Examine"]); // nobody chats in a fight
});

test("a friend of the party who is no hero: Talk, the heals and buffs, Steal, Examine", () => {
  const shown = menu(fig("folio"));
  assert.deepEqual(labels(shown), ["Talk", "Mage Armor · level 1", "Steal", "Examine"]);
  assert.deepEqual(row(shown, "Mage Armor · level 1").do, {
    post: "attack",
    body: { seat: 1, target: "folio", attack: "mage-armor" },
  });
});

test("a hero of the party that is not mine: the heals and buffs, Open character sheet, Examine", () => {
  const shown = menu(fig("nina"));
  assert.equal(shown.head, "Nina");
  assert.deepEqual(labels(shown), ["Mage Armor · level 1", "Open character sheet", "Examine"]);
  assert.deepEqual(row(shown, "Open character sheet").do, { open: { hero: "nina", view: "sheet" } });
  assert.deepEqual(row(shown, "Examine").do, { say: "I take a close look at Nina." });
});

test("my own hero: what it can use on itself (in its group), then Character sheet, Inventory, Spellbook", () => {
  const shown = menu(fig("roman"));
  assert.equal(shown.head, "Roman");
  assert.deepEqual(labels(shown), ["Spells", "Character sheet", "Inventory", "Spellbook"]);
  assert.deepEqual(inside(shown, "Spells"), ["# Level 1 · 2 slots", "Mage Armor", "False Life"]);
  assert.deepEqual(row(shown, "False Life").do, { use: { seat: 1, attack: "false-life" } });
  assert.deepEqual(row(shown, "Mage Armor").do, {
    post: "attack",
    body: { seat: 1, target: "roman", attack: "mage-armor" },
  });
  assert.deepEqual(row(shown, "Inventory").do, { open: { hero: "roman", view: "inventory" } });
  assert.deepEqual(row(shown, "Spellbook").do, { open: { hero: "roman", view: "spellbook" } });
  assert.deepEqual(menu({ kind: "hero", id: "roman" }), shown); // the panel's portrait, the party card
});

test("a healer's menu on a hero of the party: the spells in one group, the features in another", () => {
  const state = snapshot();
  state.figures[0].attacks = [
    spell("cure-wounds", "Cure Wounds", { aim: "friend", roll: "heal" }),
    spell("bless", "Bless", { aim: "friend", roll: "buff" }),
    feature("lay-on-hands", "Lay on Hands", "friend"),
    feature("bardic-inspiration", "Bardic Inspiration", "friend"),
  ];
  const shown = menu(fig("nina"), state);
  assert.deepEqual(labels(shown), ["Spells", "Features", "Open character sheet", "Examine"]);
  assert.deepEqual(inside(shown, "Features"), ["Lay on Hands", "Bardic Inspiration"]);
  assert.deepEqual(row(shown, "Lay on Hands").do, {
    post: "attack",
    body: { seat: 1, target: "nina", attack: "lay-on-hands" },
  });
});

test("my own hero's rows leave out what is spent, and a hero who casts nothing has no Spellbook", () => {
  const state = snapshot();
  state.figures[0].attacks = [spell("false-life", "False Life", { aim: "self", left: 0 })];
  delete state.figures[0].sheet.spellcasting;
  assert.deepEqual(labels(menu(fig("roman"), state)), ["Character sheet", "Inventory"]);
});

test("a hero I also play, while another of mine acts: its windows, and the acting hero's heals", () => {
  const state = snapshot();
  state.seats[1] = { ...state.seats[1], played_by: "host" };
  state.figures[1].sheet = { spellcasting: { slots: [] } };
  const shown = menu(fig("nina"), state);
  assert.deepEqual(labels(shown), ["Mage Armor · level 1", "Character sheet", "Inventory", "Spellbook"]);
});

// Review finding 10: the table of section 5.2 lists every usable entry aimed at the hero itself, the common moves too.
test("my own hero in a fight on my turn: the common moves aimed at itself (Dash) after its groups; not outside", () => {
  const shown = menu(fig("roman"), snapshot({ fight: FIGHT }));
  assert.deepEqual(labels(shown), ["Spells", "Dash", "Character sheet", "Inventory", "Spellbook"]);
  assert.deepEqual(row(shown, "Dash").do, { use: { seat: 1, attack: "dash" } });
  assert.equal(row(shown, "Dash").dim, undefined);
  assert.equal(row(menu(fig("roman")), "Dash"), undefined); // outside a fight Dash is "Only in a fight"
});
