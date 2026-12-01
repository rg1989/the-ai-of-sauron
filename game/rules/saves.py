"""A saving throw of any figure against a DC (SRD 5.2.1): a hero's, a creature's, anyone's.

    bonus(game, content, fig, ability) -> int
    save(game, content, fig, ability, dc, rng, magic=True) -> {"rolls", "natural", "bonus", "total", "dc", "adv",
        "dis", "success", "ability", "notes"}

A hero's bonus is its sheet's (Figure.checks "<ability> save"); a creature's is its kind's `saves`
(content/catalog/kinds.json); anyone else's is 0. Advantage: Gnomish Cunning (Intelligence, Wisdom and Charisma
saves), Magic Resistance (a kind's trait: saves against spells). Disadvantage: armour the hero is not trained in
(Strength and Dexterity). Dodge: advantage on Dexterity saves (game/rules/marks.py). A halfling's Luck rerolls a
1; Bless adds 1d4, Bane takes 1d4; a held Bardic Inspiration die is added to a failure it can mend. A jinxed hero
(a mishap: game/rules/jinx.py) saves at a disadvantage. Each said in `notes`.
"""

from game.content.model import Content
from game.rules import features, jinx, marks, riders, spell_effects
from game.rules.dice import check as d20_check
from game.rules.sheets import untrained_armour
from game.state.model import Figure, Game

MINDS = ("int", "wis", "cha")
BODY = ("str", "dex")


def bonus(game: Game, content: Content, fig: Figure, ability: str) -> int:
    if fig.side == "hero" and f"{ability} save" in fig.checks:
        return int(fig.checks[f"{ability} save"])
    saves = content.kinds.get(fig.kind, {}).get("saves") or {}
    return int(saves.get(ability, fig.checks.get(f"{ability} save", fig.checks.get(ability, 0))))


def _edges(game: Game, content: Content, fig: Figure, ability: str, magic: bool) -> tuple[bool, bool, list[str]]:
    adv, dis, notes = False, False, []
    sheet = riders.sheet_of(game, content, fig)
    if ability in MINDS and features.has(sheet, "gnomish-cunning"):
        adv = True
        notes.append("Gnomish Cunning: advantage")
    traits = [str(t).lower() for t in content.kinds.get(fig.kind, {}).get("traits", [])]
    if magic and "magic resistance" in traits:
        adv = True
        notes.append("Magic Resistance: advantage")
    dodging = marks.save_edge(game, fig, ability)
    if dodging:
        adv = True
        notes.append(dodging)
    if ability in BODY and untrained_armour(game, content, fig):
        dis = True
        notes.append("Untrained armour: disadvantage")
    jinxed = jinx.edge(game, fig)  # a mishap of the DM's patience (game/rules/jinx.py)
    if jinxed:
        dis = True
        notes.append(jinxed)
    return adv, dis, notes


def save(game: Game, content: Content, fig: Figure, ability: str, dc: int, rng=None, magic: bool = True) -> dict:
    adv, dis, notes = _edges(game, content, fig, ability, magic)
    lucky = riders.lucky(game, content, fig)
    out = d20_check(bonus(game, content, fig, ability), int(dc), rng, adv, dis, lucky)
    jinx.spend(game, fig)
    extra, said = spell_effects.d20(fig, rng)
    if extra:
        out["total"] += extra
        out["bonus"] += extra
        out["success"] = out["total"] >= out["dc"]
        notes += said
    mended = riders.inspired_check(fig, out, rng)
    if mended:
        notes.append(mended)
    return {**out, "ability": ability, "notes": notes}
