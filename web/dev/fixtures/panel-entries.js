// The action panel's fixtures (docs/action-panel.md section 2): each hero's `attacks` with the numbers and words the
// server gives (to_hit, damage, type, save, math, about), the common moves in a fight (a rogue's Cunning Action
// ones too), and the DM's ready replies. Numbers by the SRD 5.2.1 for these level 1 sheets; Roman is lifted to
// level 3 here so that the Level 2 group shows.
//
//   entriesOf(heroId, fight) -> [attack]      fight: the common moves come first; else none
//   ROMAN_SLOTS                               Roman's slots for the panel scenes (level 1 and 2)
//   REPLIES                                   three ready replies

import { dc, move } from "./panel-make.js";
import { NINA, ROMAN } from "./panel-casters.js";
import { DOTTIE, NETTLE } from "./panel-martials.js";

const COMMON = [
  move("dash", "Dash", "action", "self", "Your movement grows by your speed for the rest of this turn."),
  move("disengage", "Disengage", "action", "self", "Your walk provokes no opportunity attack this turn."),
  move(
    "dodge",
    "Dodge",
    "action",
    "self",
    "Until your next turn, attack rolls against you have disadvantage and your Dexterity saves advantage.",
  ),
  move(
    "hide",
    "Hide",
    "action",
    "self",
    "Only while no standing foe can see you: a Dexterity (Stealth) check, DC 15. On a success you are Hidden.",
  ),
  move(
    "help",
    "Help",
    "action",
    "foe",
    "A foe beside you: the next attack roll an ally makes against it has advantage, until your next turn.",
  ),
];

const shove = (str) =>
  move(
    "shove",
    "Shove",
    "action",
    "foe",
    "A foe beside you makes a Strength or Dexterity save (its better one); on a failure it is pushed 1 square away.",
    { save: { ability: "str", dc: 10 + str }, math: { dc: dc("Strength", str) } },
  );

const CUNNING = ["Dash", "Disengage", "Hide"].map((what) =>
  move(
    `cunning-${what.toLowerCase()}`,
    `Cunning Action: ${what}`,
    "bonus",
    "self",
    `The ${what} move for your bonus action (Cunning Action).`,
  ),
);

const OWN = { "roman": ROMAN, "dottie-ironmuffin": DOTTIE, "nettle-quickpocket": NETTLE, "nina": NINA };
const STRENGTH = { "roman": 0, "dottie-ironmuffin": 3, "nettle-quickpocket": 0, "nina": 0 };

export const ROMAN_SLOTS = [
  { level: 1, max: 4, left: 3 },
  { level: 2, max: 2, left: 2 },
];

export const REPLIES = ["Ask Nib where the pie went", "Draw my sword", "Back away slowly"];

export function entriesOf(heroId, fight) {
  const own = OWN[heroId] || [];
  if (!fight) return own;
  const rogue = heroId === "nettle-quickpocket" ? CUNNING : [];
  return [...COMMON, shove(STRENGTH[heroId] || 0), ...rogue, ...own];
}
