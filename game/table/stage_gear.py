"""The stagehand's gear: equip, stow and drop for a hero (docs/heroes.md sections 3 and 4).

    gear(stage, who, do, item, slot=None)

`equip` takes `item` from the pack into `slot` (its own slot when none), `stow` puts what a slot (or the item)
holds into the pack: each is one `equip` cue (`who`, `text`, the state with the figure's new hands, pack, AC,
attacks and sheet). `drop` lays the item (held, worn or in the pack) on the hero's square: the `drop` cue. The
rules and their price in a fight are game/rules/gear.py; a refusal raises Refused and changes nothing.
"""

from game.rules import gear as rules
from game.rules.items import new_ground_id
from game.rules.sheets import refresh
from game.state.model import GroundItem
from game.table import stage_things
from game.table.refusal import Refused, refuse_if

DOINGS = ("equip", "stow", "drop")


def gear(stage, who: str, do: str, item: str, slot: str | None = None) -> None:
    fig = stage.figure(who)
    if fig.side != "hero":
        raise Refused(f"{fig.name} is not a hero: only a hero changes gear.")
    if do not in DOINGS:
        raise Refused("Gear is equip, stow or drop.")
    if not item and not (do == "stow" and slot):
        raise Refused("Choose a thing first.")
    if do == "equip":
        done = rules.equip(stage.game, stage.content, fig, item, slot)
    elif do == "stow":
        done = rules.stow(stage.game, stage.content, fig, item or slot)
    else:
        return drop(stage, fig, item)
    refuse_if(done)
    stage.cue("equip", who=who, text=done["text"])


def drop(stage, fig, item: str) -> None:
    """Worn armour is taken off and laid down (not in a fight); anything else is stage_things.drop."""
    taken = rules.take_off_for_drop(stage.game, fig, _worn(fig, item))
    if taken is None:
        stage_things.drop(stage, fig.id, item)
        return
    refuse_if(taken)
    lying = GroundItem(id=new_ground_id(stage.game), item=taken.item, zone=fig.zone, cell=fig.cell, skin=taken.skin)
    stage.game.ground.append(lying)
    refresh(stage.game, stage.content, fig)
    stage.cue("drop", who=fig.id, item=lying.id)


def _worn(fig, item: str) -> str:
    """The body slot named by its slot or by the armour's id."""
    worn = fig.wears.get("body")
    return worn.item if worn is not None and item in ("body", worn.item) else item
