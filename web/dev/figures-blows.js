// Blows on the figures' dev page (web/dev/figures.html): an attack and its hit or miss as the server sends them
// (game/table/stage_attack.py: the attack cue, then hit or miss, then a thrown weapon's drop on the target's
// square), on any figure, with any weapon put in its hand.
//   USES                                   every use a blow can have, a button row each
//   makeBlows(figs) -> {blow(who, o) -> Promise, arm(who, item, slot), armFor(who, use)}
//     o: {target, use, outcome: "hit" | "miss", crit, damage, arm}; the target defaults to the nearest figure; the
//     use's weapon (ITEM_OF) goes into the hand first when the hands hold none of that use (arm: false keeps them)
//   blowRows(parent, figs, chosen, log)    a row of "hit" and "miss" buttons for each use
// A catalogue without the use's own weapon (the fixtures have no longsword, spear, mace or shield) shows the use
// with any item of that use it has, or with what the hands hold.

/* global document */

export const USES = [
  "blade",
  "dagger",
  "spear",
  "staff",
  "axe",
  "bow",
  "thrown",
  "food",
  "shield",
  "unarmed",
  "claws",
  "bite",
  "slam",
  "spell",
];

// The item each use is shown with when the figure's hands hold none of that use (null: the hands stay as they are).
export const ITEM_OF = {
  blade: "longsword",
  dagger: "dagger",
  spear: "spear",
  staff: "quarterstaff",
  axe: "mace",
  bow: "shortbow",
  thrown: "dagger",
  food: "pie",
  shield: "shield",
};

const SLOT_OF = { bow: "left", shield: "left" };

function nearest(state, who) {
  const me = state.figures.find((f) => f.id === who);
  const others = state.figures.filter((f) => f.id !== who);
  const far = (f) => Math.abs(f.cell[0] - me.cell[0]) + Math.abs(f.cell[1] - me.cell[1]);
  return others.sort((a, b) => far(a) - far(b))[0].id;
}

const ofUse = (it, use) => it?.use === use || (use === "thrown" && it?.stats?.props?.includes("thrown"));

// The item that shows the use in this catalogue, or null.
function itemFor(items, use) {
  if (items[ITEM_OF[use]]) return ITEM_OF[use];
  if (!ITEM_OF[use]) return null;
  return Object.keys(items).find((id) => ofUse(items[id], use)) || null;
}

// Put the use's weapon in the hand when the hands hold none of that use.
async function armFor(figs, who, use) {
  const item = itemFor(figs.catalog.items, use);
  const me = figs.state.figures.find((f) => f.id === who);
  const holds = Object.values(me.holds || {}).map((h) => figs.catalog.items[h.item]);
  const has = holds.some((it) => ofUse(it, use));
  if (item && !has) await figs.play("equip", who, { slot: SLOT_OF[use] || "right", item });
  const now = figs.state.figures.find((f) => f.id === who); // a bow is drawn with the right hand free
  if (use === "bow" && now.holds.right) await figs.play("equip", who, { slot: "right", item: null });
}

export function makeBlows(figs) {
  const arm = (who, item, slot = "right") => figs.play("equip", who, { slot, item });
  async function blow(who, o = {}) {
    const target = o.target || nearest(figs.state, who);
    if (o.use && o.arm !== false) await armFor(figs, who, o.use);
    const attack = await figs.play("attack", who, { target, use: o.use });
    const use = attack.use;
    const outcome = o.outcome || "hit";
    const extra = { by: who, use, crit: o.crit, damage: o.damage ?? 2 };
    await figs.play(outcome, target, extra);
    const me = figs.state.figures.find((f) => f.id === who);
    if (use === "thrown" && me.side === "hero") await figs.play("drop", who, { thrown: true, target });
    return { who, target, use, outcome };
  }
  return { blow, arm, armFor: (who, use) => armFor(figs, who, use) };
}

export function blowRows(parent, figs, chosen, log) {
  const box = document.getElementById(parent);
  for (const use of USES) {
    const row = document.createElement("div");
    row.textContent = `${use} `;
    for (const outcome of ["hit", "miss"]) {
      const b = document.createElement("button");
      b.textContent = outcome;
      b.onclick = () => figs.blow(chosen(), { use, outcome }).catch((e) => log(`error: ${e.message}`));
      row.appendChild(b);
    }
    box.appendChild(row);
  }
}
