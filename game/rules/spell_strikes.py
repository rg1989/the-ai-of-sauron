"""What a spell does to each figure it reaches, once it is cast (game/rules/casting.py), by the SRD 5.2.1.

    run(game, content, cast, told) -> [strike]

`cast` is a Cast (casting.py): the caster, the spell, the slot level, the figures reached. A strike is one roll on
one figure: {"target", "what": "attack" | "save" | "damage" | "heal" | "buff", "roll", "hit", "crit", "saved",
"damage", "healed", "rose", "half", "notes"}. Each strike is told as ("strike", n) before what follows from it
(("hit" | "miss", id), drops, a catch, a fall, ("heal", id), ("feature", id) for a spell that lasts).

- attack: a spell attack roll for each ray (Scorching Ray: three) against the AC; a hit deals the damage (doubled
  dice on a critical) and its rider: Ray of Frost slows, Guiding Bolt gives the next attack advantage; Ice Knife
  then bursts on the target's square (a Dexterity save each).
- save: each creature reached saves against the caster's spell save DC; the damage is rolled once: all on a failed
  save, half on a success where the spell says so, else none. Bane lands on those that fail, Vicious Mockery's
  disadvantage too. A push (Thunderwave) moves each figure that failed, after the saves (spell_push.py).
- damage: Magic Missile's darts (always hit), a smite's extra damage on the creature just hit.
- heal: the dice plus the spellcasting modifier; Disciple of Life adds 2 + the slot's level when a slot was spent.
- buff: the spell's effect lands on each figure (game/rules/spell_effects.py).
Potent Cantrip (an Evoker): a damaging cantrip that misses or is saved against still deals half its damage.
"""

from game.content.model import Content
from game.rules import attack as blows
from game.rules import difficulty, features, riders, saves, spared, spell_effects, spell_push, spell_targets
from game.rules.attack_edges import edges
from game.rules.dice import attack_roll
from game.rules.dice import roll as roll_dice
from game.rules.harm import hurt as take_damage
from game.rules.sheet import mod
from game.state.model import Figure, Game


def more(expr: str, add: str | None, times: int) -> str:
    """ "4d6" with "1d6" twice more -> "6d6" (the same die; anything else is not added)."""
    if not add or times <= 0 or not expr:
        return expr
    count, sides = expr.split("d", 1)
    plus = ""
    if "+" in sides:
        sides, plus = sides.split("+", 1)
        plus = f"+{plus}"
    add_count, add_sides = add.split("d", 1)
    if add_sides != sides:
        return expr
    return f"{int(count or 1) + int(add_count or 1) * times}d{sides}{plus}"


def _up(cast) -> int:
    return max(0, cast.slot - int(cast.entry.get("level", 0)))


def _higher(cast, key: str) -> str | None:
    return (cast.entry.get("higher") or {}).get(key)


def _strike(target: Figure, what: str, roll=None, **fields) -> dict:
    base = {"target": target.id, "what": what, "roll": roll, "hit": False, "crit": False, "saved": None}
    return {**base, "damage": 0, "healed": 0, "rose": False, "half": False, "notes": [], **fields}


def _harm(game: Game, content: Content, cast, target: Figure, strike: dict, damage: int, told, dtype=None) -> None:
    """The damage of the spell's type (or `dtype`: Ice Knife's burst) on the target, its Immunity and Resistance
    first: the strike's damage is what it took."""
    dtype = dtype or cast.entry.get("type", "")
    strike["damage"], said = take_damage(game, content, target, damage, told, cast.rng, dtype)
    strike["notes"] += said


def _potent(game: Game, content: Content, cast) -> bool:
    sheet = riders.sheet_of(game, content, cast.me)
    return int(cast.entry.get("level", 0)) == 0 and features.has(sheet, "potent-cantrip")


def _rider(game: Game, cast, target: Figure) -> None:
    rider, fight = cast.entry.get("rider"), game.fight
    if rider == "slow" and fight is not None:
        fight.frosted[target.id] = cast.me.id  # apart from the Slow mastery: the two add up
    elif rider == "sap" and fight is not None:
        fight.sapped[target.id] = cast.me.id
    elif rider == "guided":
        target.effects = [e for e in target.effects if e.get("kind") != "guided"]
        target.effects.append({"spell": cast.sid, "name": cast.entry["name"], "by": cast.me.id, "kind": "guided"})
        target.effects[-1].update({"lasts": "turn", "conc": False, "turns": 0})


def _attack(game: Game, content: Content, cast, target: Figure, told) -> dict:
    variant = cast.variant
    adv, dis, notes = edges(game, content, cast.me, target, variant)
    damage = more(cast.entry["damage"], _higher(cast, "damage"), _up(cast))
    lucky = riders.lucky(game, content, cast.me)
    roll = attack_roll(cast.attack.to_hit, damage, difficulty.ac(game, target), cast.rng, adv, dis, 20, lucky)
    riders.used_edges(game, cast.me, target)
    spell_effects.used_guided(target)
    notes += blows.mend(cast.me, roll, damage, cast.rng)
    strike = _strike(target, "attack", roll, crit=roll["crit"], notes=notes)
    told(("strike", len(cast.strikes)))
    cast.strikes.append(strike)
    if roll["hit"]:
        strike["notes"] += spell_effects.on_hit(content, cast.me, target, cast.attack, roll, cast.rng)
        strike["hit"] = True
        _harm(game, content, cast, target, strike, roll["damage"]["total"], told)
        _rider(game, cast, target)
        return strike
    told(("miss", target.id))
    if _potent(game, content, cast):
        half = roll_dice(damage, cast.rng)["total"] // 2
        strike["notes"].append(f"Potent Cantrip: {half} damage on the miss")
        if half:
            _harm(game, content, cast, target, strike, half, told)
    return strike


def _saves(game: Game, content: Content, cast, reached: list[Figure], told, spec: dict) -> list[dict]:
    """Each figure reached saves; the damage is rolled once for all of them."""
    expr = more(spec.get("damage", ""), spec.get("more"), _up(cast)) if spec.get("damage") else ""
    hurt = roll_dice(expr, cast.rng) if expr else None
    out = []
    for target in reached:
        if not target.status == "here" or target.down:
            continue
        rolled = saves.save(game, content, target, spec["save"], cast.dc, cast.rng)
        saved = rolled["success"]
        half = saved and (spec.get("half") or _potent(game, content, cast))
        damage = 0 if hurt is None else (hurt["total"] // 2 if half else (0 if saved else hurt["total"]))
        strike = _strike(target, "save", rolled, saved=saved, half=bool(half), damage=damage, dice=hurt)
        strike["notes"] = list(rolled["notes"])
        if half and _potent(game, content, cast) and not spec.get("half"):
            strike["notes"].append("Potent Cantrip: half damage on the save")
        told(("strike", len(cast.strikes)))
        cast.strikes.append(strike)
        if damage:
            strike["hit"] = True
            _harm(game, content, cast, target, strike, damage, told, spec.get("type"))
        elif hurt is not None or saved:
            told(("miss", target.id))
        if not saved and target.status == "here":
            _rider(game, cast, target)
            _lands(game, content, cast, target, told, quiet=hurt is not None)
        out.append(strike)
    return out


def _burst(game: Game, content: Content, cast, target: Figure, told) -> None:
    burst = cast.entry["burst"]
    reached = [
        f
        for f in cast.reach_around(target, int(burst.get("area", 1)))
        if not spared.sentence(content, f) and not spell_targets._neutral(cast.me, f)
    ]
    spec = {"save": burst["save"], "damage": burst["damage"], "more": _higher(cast, "burst"), "half": False}
    spec["type"] = burst.get("type")
    _saves(game, content, cast, reached, told, spec)


def _darts(game: Game, content: Content, cast, told) -> None:
    count = int(cast.entry["darts"]) + int(_higher(cast, "darts") or 0) * _up(cast)
    each = {}
    for n in range(count):
        target = cast.reached[n % len(cast.reached)]
        each[target.id] = each.get(target.id, 0) + 1
    for fid, n in each.items():
        target = game.figures[fid]
        sides, plus = cast.entry["dart"].split("+")
        hurt = roll_dice(f"{n * int(sides.split('d')[0] or 1)}d{sides.split('d')[1]}+{n * int(plus)}", cast.rng)
        _sure(game, content, cast, target, hurt, told)


def _sure(game: Game, content: Content, cast, target: Figure, hurt: dict, told, notes=()) -> None:
    strike = _strike(target, "damage", {"damage": hurt}, hit=True, notes=list(notes))
    told(("strike", len(cast.strikes)))
    cast.strikes.append(strike)
    _harm(game, content, cast, target, strike, hurt["total"], told)


def _smite(game: Game, content: Content, cast, told) -> None:
    target = cast.reached[0]
    expr = more(cast.entry["damage"], _higher(cast, "damage"), _up(cast))
    kind = content.kinds.get(target.kind, {}).get("type", "")
    if kind in ("fiend", "undead"):
        expr = more(expr, "1d8", 1)
    crit = bool(game.fight.smite.get("crit")) if game.fight else False
    hurt = roll_dice(expr, cast.rng, crit=crit)
    note = f"{cast.entry['name']}: +{hurt['total']} {cast.entry.get('type', '')}".strip()
    if game.fight is not None:
        game.fight.smite = {}
    _sure(game, content, cast, target, hurt, told, [note])


def _heal(game: Game, content: Content, cast, told) -> None:
    target = cast.reached[0]
    expr = more(cast.entry["heal"], _higher(cast, "heal"), _up(cast))
    plus = mod(cast.sheet["abilities"][cast.ability]) if cast.sheet else 0
    notes = []
    if cast.slot and not cast.free and features.has(cast.sheet, "disciple-of-life"):
        plus += 2 + cast.slot
        notes.append(f"Disciple of Life: +{2 + cast.slot}")
    rolled = roll_dice(expr, cast.rng)
    total = max(0, rolled["total"] + plus)
    rolled = {**rolled, "bonus": rolled["bonus"] + plus, "total": total}
    before, rose = max(0, target.hp), target.down
    target.hp = min(target.max_hp, max(0, target.hp) + total)
    target.down = False
    strike = _strike(target, "heal", {"damage": rolled}, hit=True, healed=target.hp - before, rose=rose, notes=notes)
    told(("strike", len(cast.strikes)))
    cast.strikes.append(strike)
    told(("heal", target.id))


def _lands(game: Game, content: Content, cast, target: Figure, told, quiet: bool = False) -> None:
    effect = dict(cast.entry.get("effect") or {})
    if not effect:
        return
    value = int(effect.get("value", 0)) + int(_higher(cast, "value") or 0) * _up(cast)
    effect.update({"spell": cast.sid, "name": cast.entry["name"], "by": cast.me.id})
    effect.update({"lasts": cast.entry.get("lasts", "fight"), "conc": bool(cast.entry.get("concentration"))})
    if "value" in effect:
        effect["value"] = value
    if effect["kind"] == "weapon":
        effect["item"] = cast.weapon_of(target, content)
        spell_effects.end_spell(game, content, cast.me.id, cast.sid)  # "ends early if you cast it again"
    spell_effects.add(game, content, target, effect)
    rose = effect["kind"] == "aid" and target.down and target.hp > 0  # Aid's hit points wake one at 0
    target.down = target.down and not rose
    if not quiet:
        cast.strikes.append(_strike(target, "buff", hit=True, rose=rose, healed=value if rose else 0))
        told(("feature", target.id))
        if rose:
            told(("heal", target.id))


def _up_still(fig: Figure) -> bool:
    return fig.status == "here" and not fig.down


def _standing(game: Game, content: Content, cast, target: Figure) -> Figure | None:
    """A ray's target, or when it fell to an earlier ray the next one still up: one the caster chose, else the
    nearest foe the spell can reach (the board aims it for the player, as it spends a Bardic Inspiration die)."""
    if _up_still(target):
        return target
    chosen = next((f for f in cast.reached if _up_still(f)), None)
    if chosen is not None:
        return chosen
    return spell_targets.nearest_foe(game, content, cast, target)


def _all_save(game: Game, content: Content, cast, told) -> None:
    """Each figure reached saves; then Thunderwave pushes away those who failed (spell_push.py)."""
    spec = {**cast.entry, "more": _higher(cast, "damage")}
    struck = _saves(game, content, cast, cast.reached, told, spec)
    if cast.entry.get("push"):
        failed = [game.figures[s["target"]] for s in struck if not s["saved"]]
        spell_push.push_back(game, content, cast.me, failed, int(cast.entry["push"]), told)


def run(game: Game, content: Content, cast, told) -> list[dict]:
    roll = cast.entry["roll"]
    if cast.entry.get("smite"):
        _smite(game, content, cast, told)
    elif roll == "attack":
        for n in range(int(cast.entry.get("rays", 1)) + int(_higher(cast, "rays") or 0) * _up(cast)):
            target = _standing(game, content, cast, cast.reached[n % len(cast.reached)])
            if target is not None:
                _attack(game, content, cast, target, told)
        if cast.entry.get("burst"):  # hit or miss, caught or not, the shard bursts where it struck
            _burst(game, content, cast, cast.reached[0], told)
    elif roll == "save":
        _all_save(game, content, cast, told)
    elif roll == "auto":
        _darts(game, content, cast, told)
    elif roll == "heal":
        _heal(game, content, cast, told)
    else:
        for target in cast.reached:
            _lands(game, content, cast, target, told)
    return cast.strikes
