"""The snapshot: the public JSON of the game, the same for every screen (docs/contracts.md section 2).

Only the party's zone is sent, and of it only what the party sees (game/rules/sight.py): the figures standing on
seen squares (heroes and followers always; a caught figure leaves the list) with each hostile's sight radius, the
ground items on seen squares, its open doors and those unlocked for good, blocked squares and the fog (`map.fog`).
A figure inside a shut building is not seen, so it is not sent. A held item with no skin gets its item's default
skin. A seat (game/state/seat_view.py) carries its player's mood. No DM-only secrets are in a Game.
A hero also shows its pack and its attacks, each with the uses it has left today, its numbers and words and its
`title` (game/state/entry_numbers.py, entry_titles.py; the common moves always: game/state/move_entries.py), the
weapon entries in the order of the hero's starting kit (game/state/entry_order.py), and its
character sheet (game/state/sheet_view.py: docs/heroes.md section 2). Every figure shows its marks
(game/rules/marks.py); the snapshot carries the DM's ready replies, the quests the party knows, open or done, and
each ready hero's portrait (a URL: game/content/model.py portrait_of).
A menu (no game chosen) has no figures and no mode. The table's difficulty is its own block; a foe's `ac` is after
the level (game/rules/difficulty.py). A mature act's setting is its own block too (game/state/mature_view.py)."""

from game.content.model import Content, portrait_of
from game.rules import difficulty, doors, features, marks, music_mood, sight, spell_targets, spellbook, style
from game.rules.armed import OFFHAND, attacks_of, weapon_of
from game.rules.grid import cell_name
from game.rules.items import HANDS
from game.state.entry_numbers import numbers
from game.state.entry_order import in_kit_order
from game.state.entry_titles import title
from game.state.mature_view import mature_block, with_interlude_music
from game.state.model import Attack, Figure, Game, GroundItem, Held
from game.state.move_entries import entries as move_entries
from game.state.seat_view import seat_block
from game.state.sheet_view import sheet_block


def snapshot(game: Game, content: Content, floor: dict, online_players) -> dict:
    """The snapshot of `game`. `floor` is the table's floor ({"open", "why", "busy"}); `online_players` the ids of
    the players whose screens are connected."""
    online = set(online_players)
    shown = sight.in_sight(game, content)
    seen = sight.seen(game, content)
    return {
        "v": game.v,
        "game": game.id,
        "phase": game.phase,
        "mode": None if game.phase == "menu" else game.mode,
        "world": game.world,
        "act": game.act,
        "zone": game.zone,
        "zones_open": list(game.zones_open),
        "host": game.host,
        "seats": [seat_block(game, seat, online) for seat in game.seats],  # game/state/seat_view.py
        "figures": [_figure(game, content, f) for f in game.figures.values() if f.id in shown],
        "ground": [_ground(content, g) for g in game.ground if g.zone == game.zone and g.cell in seen],
        "fight": _fight(game),
        "floor": floor,
        "cutscene": game.cutscene,
        "pages": list(game.pages),
        "quests": _quests(game, content),
        "portraits": {hero: f"/{portrait_of(content, hero)}" for hero in content.act.ready_heroes},
        "map": _map(game, content),
        "difficulty": difficulty.block(game),
        "rest": game.rest,
        "replies": list(game.replies),  # the DM's ready replies (game/dm/replies.py)
        "mature": mature_block(game, content),  # a mature act's setting, bonds and interlude, else None
        "style": style.block(game, content),  # the DM sliders (game/rules/style.py)
        **with_interlude_music(game, content, music_mood.block(game, content, shown)),  # "music", "music_scene"
        "seq": game.seq,
    }


def _quests(game: Game, content: Content) -> list[dict]:
    """The quests the party knows (open or done), in the act's order: {id, name, summary, state}
    (game/rules/quests.py; the story drawer's quest list, web/js/ui/quest-list.js)."""
    return [
        {"id": q["id"], "name": q.get("name", q["id"]), "summary": q.get("summary", ""), "state": game.quests[q["id"]]}
        for q in content.act.quests
        if q.get("id") in game.quests
    ]


def _skin(content: Content, held: Held) -> str | None:
    if held.skin:
        return held.skin
    return content.items.get(held.item, {}).get("skin")


def _items(content: Content, slots: dict[str, Held]) -> dict:
    return {slot: {"item": held.item, "skin": _skin(content, held)} for slot, held in slots.items()}


def _figure(game: Game, content: Content, fig: Figure) -> dict:
    shown = _public(game, content, fig)
    if fig.side == "foe":
        shown["sight"] = fig.sight
    if fig.side == "hero":
        shown["sneaking"] = fig.sneaking  # walks quietly (docs/sight-and-sneak.md section 2)
        shown["pack"] = [{"item": held.item, "skin": _skin(content, held)} for held in fig.pack]
        sheet = game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}
        offered = in_kit_order(_offered(game, content, fig), content, fig.id)  # the tiles keep their places
        shown["attacks"] = [
            {
                **_attack(game, fig, attack, content, sheet),
                **numbers(game, content, fig, attack, sheet),
                "title": title(content, attack),
            }
            for attack in offered
        ] + move_entries(game, content, fig, sheet)
        shown["sheet"] = sheet_block(game, content, fig)
    return shown


def _offered(game: Game, content: Content, fig: Figure) -> list[Attack]:
    """The hero's attacks for the turn bar. Once a Light weapon attacked this turn, the extra attack is offered only
    for the other hand's weapon (the book: "a different Light weapon")."""
    fight = game.fight
    attacks = attacks_of(fig, content)
    if fight is None or fight.current != fig.id or not fight.light:
        return attacks
    other = fig.holds.get(HANDS[1 - HANDS.index(fight.light)])
    return [a for a in attacks if not a.id.endswith(OFFHAND) or (other and weapon_of(a, content) == other.item)]


def _group(attack: Attack) -> str:
    """A class feature used from the turn bar; a spell of the catalogue by its level (0: a cantrip), one of a made-up
    board with uses a day a levelled spell, one at will a cantrip; anything else is a weapon's."""
    if attack.feature:
        return "feature"
    if attack.kind != "spell":
        return "weapon"
    if attack.spell:
        return "spell" if attack.level > 0 else "cantrip"
    return "spell" if attack.uses > 0 else "cantrip"


def _cost(attack: Attack) -> str:
    if attack.free:
        return "free"
    return "bonus" if attack.bonus else "action"


def _aim(attack: Attack) -> str:
    if attack.aim:
        return attack.aim
    return "friend" if attack.roll == "heal" else "foe"


def _attack(game: Game, fig: Figure, attack: Attack, content: Content, sheet: dict) -> dict:
    """A hero's attack, spell or feature for the turn bar: `left` is the uses left today (a feature's: what its
    sheet has not spent, Lay on Hands its pool; a spell's: the slots that can cast it plus its casts with no slot),
    None when it is at will. `cost`, `group`, `level` and `aim`; a spell of level 1 or more also `slots` (the slot
    levels it can be cast with now) and `free` (its casts with no slot left); a cone or a cube also `shape` and
    `areas` (the squares it would cover aimed at each foe in reach: docs/heroes.md section 8)."""
    if attack.spell:
        return {**_spell_entry(attack, content, sheet), **_shape(game, content, fig, attack), **_shown(attack)}
    if attack.feature:
        left = features.left(content, sheet, attack.feature)
    else:
        left = None if attack.uses <= 0 else max(0, attack.uses - fig.used.get(attack.id, 0))
    group = _group(attack)
    return {
        "cost": _cost(attack),
        "group": group,
        "level": 1 if group == "spell" else 0,
        "aim": _aim(attack),
        "id": attack.id,
        "name": attack.name,
        "kind": attack.kind,
        "roll": attack.roll,
        "use": attack.use,
        "reach": attack.reach,
        "range": attack.range,
        "uses": attack.uses,
        "left": left,
        "bonus": attack.bonus,
    }


def _spell_entry(attack: Attack, content: Content, sheet: dict) -> dict:
    found = {"cost": _cost(attack), "group": _group(attack), "level": attack.level, "aim": _aim(attack)}
    if attack.level == 0:
        return {**found, "left": None}
    slots = spellbook.slots_left(content, sheet)
    usable = sorted(lv for lv, n in slots.items() if lv >= attack.level and n > 0)
    free = spellbook.free_left(content, sheet, attack.spell)
    left = sum(slots[lv] for lv in usable) + free
    return {**found, "left": left, "slots": usable, "free": free}


def _shape(game: Game, content: Content, fig: Figure, attack: Attack) -> dict:
    entry = spellbook.spell(content, attack.spell)
    shape = entry.get("shape")
    if not shape:
        return {}
    areas = spell_targets.areas(game, content, fig, entry)
    return {"shape": {"kind": shape["kind"], "size": int(shape["size"])}, "areas": areas}


def _shown(attack: Attack) -> dict:
    return {
        "id": attack.id,
        "name": attack.name,
        "kind": attack.kind,
        "roll": attack.roll,
        "use": attack.use,
        "reach": attack.reach,
        "range": attack.range,
        "uses": attack.uses,
        "bonus": attack.bonus,
    }


def _public(game: Game, content: Content, fig: Figure) -> dict:
    return {
        "id": fig.id,
        "name": fig.name,
        "kind": fig.kind,
        "model": fig.model,
        "zone": fig.zone,
        "cell": list(fig.cell),
        "facing": fig.facing,
        "side": fig.side,
        "hp": fig.hp,
        "max_hp": fig.max_hp,
        "ac": difficulty.ac(game, fig),  # the AC a hero's roll must reach now (docs/SPEC.md section 5a)
        "holds": _items(content, fig.holds),
        "wears": _items(content, fig.wears),
        "status": fig.status,
        "seat": fig.seat,
        "follows": fig.follows,
        "posted": fig.posted,
        "inspired": fig.inspired,
        "effects": [_effect(e) for e in fig.effects],
        "concentrating": fig.concentrating or None,
        "feels": fig.feels,  # None, or 0 hates .. 4 loves the party (docs/decisions.md section 5)
        "marks": marks.of(game, fig.id),  # dodging, disengaged, hidden, helped (game/rules/marks.py)
    }


def _effect(effect: dict) -> dict:
    """A spell that lasts on the figure, as the board may show it: {"spell", "name", "by", "kind"}."""
    return {
        "spell": effect.get("spell"),
        "name": effect.get("name"),
        "by": effect.get("by"),
        "kind": effect.get("kind"),
    }


def _ground(content: Content, lying: GroundItem) -> dict:
    return {
        "id": lying.id,
        "item": lying.item,
        "skin": _skin(content, Held(lying.item, lying.skin)),
        "zone": lying.zone,
        "cell": list(lying.cell),
    }


def _fight(game: Game) -> dict | None:
    fight = game.fight
    if fight is None:
        return None
    return {
        "round": fight.round,
        "order": list(fight.order),
        "at": fight.at,
        "current": fight.current,
        "action_used": fight.action_used,
        "bonus_used": fight.bonus_used,
        "move_left": fight.move_left,
        "speed": game.figures[fight.current].speed,
    }


def _map(game: Game, content: Content) -> dict:
    zone = content.zones.get(game.zone)
    if zone is None:
        return {"zone": game.zone, "doors_open": [], "doors_unlocked": [], "blocked": [], "fog": None}
    door_cells = {cell for door in zone.doors for cell in door.cells}
    shown = sorted(doors.open_cells(game, zone.id) & door_cells, key=lambda c: (c[1], c[0]))
    return {
        "zone": zone.id,
        "doors_open": [cell_name(c) for c in shown],
        "doors_unlocked": _unlocked(game, zone.id),
        "blocked": [list(c) for c in sorted(zone.blocked, key=lambda c: (c[1], c[0]))],
        "fog": sight.fog(game, content),
    }


def _unlocked(game: Game, zone_id: str) -> list[str]:
    """The first square of each door of the zone whose lock was opened for good (game/rules/doors.py)."""
    return [key.split(":", 1)[1] for key in game.doors_unlocked if key.split(":", 1)[0] == zone_id]
