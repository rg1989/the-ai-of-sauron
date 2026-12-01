"""The spells that last on a figure (SRD 5.2.1), kept in Figure.effects, and what they change.

    add(game, content, fig, effect)           an effect lands; the same spell on the same figure is replaced, not
                                              stacked ("Combining Spell Effects"); its numbers are put on the figure
    end_spell(game, content, by, sid) -> [figure ids]   every effect of that caster's spell ends
    expire(game, content, when) -> [figure ids]         "fight" (a fight ended), "travel" (the party went to
                                              another zone: a spell of a minute or ten cast outside a fight ends),
                                              "short" or "long" (a rest)
    turn_ends(game)                           the current figure's turn ends: its one-round effects lapse
    hp_bonus(fig), speed_bonus(fig), ac_bonus(fig, sheet, content)   what the effects add to the numbers
    drop_on_armour(fig, content)              Mage Armor ends when the figure wears armour
    d20(fig, rng) -> (n, [note])              Bless adds 1d4 to an attack roll or a save, Bane takes 1d4
    edges(target) -> (adv, dis, [note])       Guiding Bolt's advantage, Blur's disadvantage, against `target`
    used_guided(target)                       the next attack roll against it used Guiding Bolt's advantage
    on_hit(content, me, target, attack, roll, rng) -> [note]   Hunter's Mark, Divine Favor, Magic Weapon damage
    weapon_bonus(content, me, attack) -> int  Magic Weapon's bonus to the attack and damage rolls

An effect is {"spell", "name", "by", "kind", "lasts", "conc", ...}: kinds ac (+value), mage-armor (base AC 13 +
Dexterity), speed (+value squares), bless, bane (1d4), mark (`by` adds 1d6 to its attack roll hits), favor (the
figure's weapon hits add 1d4), aid (+value hit points), weapon (+value with `item`), blur, guided (the next attack
roll against it has advantage; it lapses at the end of `by`'s next turn). `lasts`: "fight", "rest", "long" or
"turn" (docs/notes/heroes.md: the game has no clock).
"""

from game.content.model import Content
from game.rules import armour
from game.rules.armed import weapon_of
from game.rules.dice import roll as roll_dice
from game.rules.grid import distance
from game.rules.spellbook import spell
from game.state.model import Attack, Figure, Game

ENDS = {"fight": ("fight", "travel", "short", "long"), "rest": ("short", "long"), "long": ("long",), "turn": ("fight",)}
ENDS |= {"short": ("short", "long")}


def _of(fig: Figure, kind: str) -> list[dict]:
    return [e for e in fig.effects if e.get("kind") == kind]


def hp_bonus(fig: Figure) -> int:
    return sum(int(e.get("value", 0)) for e in _of(fig, "aid"))


def speed_bonus(fig: Figure) -> int:
    return max((int(e.get("value", 0)) for e in _of(fig, "speed")), default=0)


def ac_bonus(fig: Figure, sheet: dict | None = None, content: Content | None = None) -> int:
    bonus = max((int(e.get("value", 0)) for e in _of(fig, "ac")), default=0)
    if _of(fig, "mage-armor") and not _armoured(fig, content):
        bonus += _mage_armour(sheet)
    return bonus


def _armoured(fig: Figure, content: Content | None) -> bool:
    if content is None:
        return "body" in fig.wears
    return armour.body_of(fig.wears, content) is not None


def _mage_armour(sheet: dict | None) -> int:
    """13 + Dexterity in place of 10 + Dexterity; a barbarian's Unarmored Defense already adds Constitution."""
    if sheet and "unarmored-defense" in sheet.get("features", []):
        return max(0, 3 - armour.mod(sheet["abilities"]["con"]))
    return 3


def drop_on_armour(fig: Figure, content: Content | None) -> None:
    if content is not None and _armoured(fig, content):
        fig.effects = [e for e in fig.effects if e.get("kind") != "mage-armor"]


def _numbers(fig: Figure, content: Content | None = None) -> tuple[int, int, int]:
    return ac_bonus(fig, content=content), speed_bonus(fig), hp_bonus(fig)


def _renumber(game: Game, content: Content, fig: Figure, before: tuple[int, int, int]) -> None:
    """Put the effects' numbers on the figure: a hero's are derived again, anyone else's move by the change."""
    if fig.side == "hero" and fig.id in game.sheets and content.rules:
        from game.rules.sheets import refresh  # sheets puts these numbers on a hero: it imports this file

        refresh(game, content, fig)
        return
    ac, speed, hp = _numbers(fig, content)
    fig.ac += ac - before[0]
    fig.speed += speed - before[1]
    fig.max_hp += hp - before[2]
    fig.hp = min(fig.hp, fig.max_hp)


def add(game: Game, content: Content, fig: Figure, effect: dict) -> None:
    before = _numbers(fig, content)
    fig.effects = [e for e in fig.effects if e.get("spell") != effect["spell"]] + [dict(effect)]
    _renumber(game, content, fig, before)
    if effect.get("kind") == "aid":
        fig.hp = min(fig.max_hp, fig.hp + int(effect.get("value", 0)))


def _drop(game: Game, content: Content, keep) -> list[str]:
    changed = []
    for fig in game.figures.values():
        kept = [e for e in fig.effects if keep(e)]
        if len(kept) != len(fig.effects):
            before = _numbers(fig, content)
            fig.effects = kept
            _renumber(game, content, fig, before)
            changed.append(fig.id)
    return changed


def end_spell(game: Game, content: Content, by: str, sid: str) -> list[str]:
    caster = game.figures.get(by)
    if caster is not None and caster.concentrating == sid:
        caster.concentrating = ""
    return _drop(game, content, lambda e: not (e.get("by") == by and e.get("spell") == sid))


def expire(game: Game, content: Content, when: str) -> list[str]:
    """Effects whose time is up: `when` is "fight", "short" or "long". A spell held by Concentration ends when its
    time is up too, with every effect it keeps."""
    changed = _drop(game, content, lambda e: when not in ENDS.get(e.get("lasts", "fight"), ()))
    for fig in game.figures.values():
        lasts = spell(content, fig.concentrating).get("lasts", "fight") if fig.concentrating else None
        if lasts and when in ENDS.get(lasts, ()):
            changed += end_spell(game, content, fig.id, fig.concentrating) or [fig.id]
    return changed


def turn_ends(game: Game) -> None:
    """Guiding Bolt lasts until the end of its caster's next turn: the turn it was cast on, then one more (it
    changes no number, so it simply goes)."""
    now = game.fight.current
    for fig in game.figures.values():
        for effect in _of(fig, "guided"):
            if effect.get("by") == now:
                effect["turns"] = int(effect.get("turns", 0)) + 1
        fig.effects = [e for e in fig.effects if not (e.get("kind") == "guided" and int(e.get("turns", 0)) >= 2)]


def d20(fig: Figure, rng) -> tuple[int, list[str]]:
    total, notes = 0, []
    for kind, sign, name in (("bless", 1, "Bless"), ("bane", -1, "Bane")):
        if _of(fig, kind):
            n = roll_dice(_of(fig, kind)[0].get("die", "1d4"), rng)["total"]
            total += sign * n
            notes.append(f"{name}: {'+' if sign > 0 else '-'}{n}")
    return total, notes


def edges(game: Game, content: Content, me: Figure, target: Figure) -> tuple[bool, bool, list[str]]:
    """Guiding Bolt's advantage, Blur's disadvantage (not for an attacker whose Blindsight reaches the target)."""
    adv, dis, notes = False, False, []
    if _of(target, "guided"):
        adv = True
        notes.append(f"Guiding Bolt: advantage against {target.name}")
    sees = int((content.kinds.get(me.kind) or {}).get("blindsight", 0)) >= distance(me.cell, target.cell)
    if _of(target, "blur") and not sees:
        dis = True
        notes.append(f"Blur: disadvantage against {target.name}")
    return adv, dis, notes


def used_guided(target: Figure) -> None:
    target.effects = [e for e in target.effects if e.get("kind") != "guided"]


def weapon_bonus(content: Content, me: Figure, attack: Attack) -> int:
    item = weapon_of(attack, content)
    return max((int(e.get("value", 0)) for e in _of(me, "weapon") if item and e.get("item") == item), default=0)


def on_hit(content: Content, me: Figure, target: Figure, attack: Attack, roll: dict, rng) -> list[str]:
    """What the spells on the attacker and the target add to a hit's damage (roll["damage"]), said in words."""
    notes, extra = [], 0
    crit = bool(roll.get("crit"))
    by_attack_roll = attack.roll == "attack"
    for effect in _of(target, "mark"):
        if effect.get("by") == me.id and by_attack_roll:
            got = roll_dice(effect.get("damage", "1d6"), rng, crit=crit)["total"]
            extra += got
            notes.append(f"Hunter's Mark: +{got} force")
    weapon = weapon_of(attack, content) is not None
    for effect in _of(me, "favor"):
        if weapon:
            got = roll_dice(effect.get("damage", "1d4"), rng, crit=crit)["total"]
            extra += got
            notes.append(f"Divine Favor: +{got} radiant")
    magic = weapon_bonus(content, me, attack)
    if magic:
        extra += magic
        notes.append(f"Magic Weapon: +{magic}")
    if extra:
        roll["damage"] = {**roll["damage"], "total": roll["damage"]["total"] + extra}
    return notes
