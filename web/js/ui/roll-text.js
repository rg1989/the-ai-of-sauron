// What a roll card says, pure: the dice, the bonus, the total, what it had to beat, the verdict and the damage.
// A saving throw (what "save": a spell such as Sacred Flame) says who saves and with which ability, the total
// against the DC, SAVED or FAILED, and the damage (half on a save where the spell says so). The words a feature
// adds to a roll (Sneak Attack, a weapon's mastery, Bardic Inspiration) come as the beat's `notes` and show as
// lines under the verdict. A sure hit (Magic Missile: what "damage") says SURE HIT, a heal HEALED and the hit points
// back; a spell cast with a slot says which. A Concentration save (`concentration`: the spell) is the caster's own:
// KEPT or LOST, and "Bless ends" when lost.
//
//   rollCard(beat) -> {title, sub, dice[], bonus, total, against, verdict, tone, damage, notes[]}
//     tone is "good", "bad" or "crit" (a save from the caster's side: FAILED is good; `friendly`, a friend caught
//     in a friend's spell: SAVED is good); bonus is null at zero;
//     sub: "Dexterity saving throw" for a save, else ""; damage is null when none was dealt

const ABILITIES = {
  str: "Strength",
  dex: "Dexterity",
  con: "Constitution",
  int: "Intelligence",
  wis: "Wisdom",
  cha: "Charisma",
};

function bonusText(bonus) {
  if (!bonus) return null;
  return bonus > 0 ? `+ ${bonus}` : `− ${Math.abs(bonus)}`;
}

const ORDINAL = { 1: "1st", 2: "2nd", 3: "3rd" };

function titled(id) {
  return String(id)
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

// A save is told from the caster's side (FAILED is good); a friend caught in a friend's spell: SAVED is good.
function saveVerdict(beat) {
  const good = beat.friendly ? beat.ok : !beat.ok;
  return { verdict: beat.ok ? "SAVED" : "FAILED", tone: good ? "good" : "bad" };
}

function verdictOf(beat) {
  if (beat.concentration)
    return beat.ok ? { verdict: "KEPT", tone: "good" } : { verdict: "LOST", tone: "bad" };
  if (beat.what === "damage") return { verdict: "SURE HIT", tone: "good" };
  if (beat.what === "heal") return { verdict: "HEALED", tone: "good" };
  if (beat.what === "attack") {
    if (beat.ok && beat.crit) return { verdict: "CRITICAL HIT", tone: "crit" };
    return beat.ok ? { verdict: "HIT", tone: "good" } : { verdict: "MISS", tone: "bad" };
  }
  if (beat.what === "save") return saveVerdict(beat);
  return beat.ok ? { verdict: "Success", tone: "good" } : { verdict: "Failure", tone: "bad" };
}

function abilityName(id) {
  return ABILITIES[id] || id || "";
}

function saveDamage(beat) {
  if (beat.attack === "shove") return beat.ok ? "Stays put" : null; // a failed one: the push shows on the board
  const damage = typeof beat.damage === "number" ? beat.damage : 0;
  if (!beat.ok) return damage ? `${damage} damage` : null;
  if (beat.half && damage) return `${damage} damage (half, for the save)`;
  return beat.half ? null : "No damage";
}

function damageOf(beat) {
  if (beat.concentration) return beat.ok ? null : `${titled(beat.concentration)} ends`;
  if (beat.what === "heal" && typeof beat.heal === "number") return `${beat.heal} hit points back`;
  if (beat.what === "damage" && typeof beat.damage === "number") return `${beat.damage} damage`;
  if (beat.what === "save") return saveDamage(beat);
  if (!beat.ok || typeof beat.damage !== "number") return null;
  return beat.damage ? `${beat.damage} damage` : "No damage";
}

function subOf(beat) {
  if (beat.what !== "save") {
    return beat.slot ? `With a ${ORDINAL[beat.slot] || `${beat.slot}th`}-level spell slot` : "";
  }
  const ability = beat.ability_name || abilityName(beat.ability);
  return ability ? `${ability} saving throw` : "Saving throw";
}

export function rollCard(beat) {
  const { verdict, tone } = verdictOf(beat);
  return {
    title: beat.label || "",
    sub: subOf(beat),
    dice: beat.dice || [],
    bonus: bonusText(beat.bonus),
    total: beat.total,
    against: beat.against || "",
    verdict,
    tone,
    damage: damageOf(beat),
    notes: (beat.notes || []).filter((note) => typeof note === "string" && note),
  };
}
