"""Commands (docs/integration.md section 3): what a player asks of the table, checked and done under its lock.

    run(table, player, kind, args) -> dict      {"v": N, ...}; raises Refused with the sentence the player reads

The lobby's commands are game/table/lobby.py, new and menu game/table/choosing.py, the difficulty game/table/level.py
(a mature act's heat: game/table/heat.py). A
command never calls the brain or waits for a voice. A seat command checks the owner (game/table/seats.py, 403) and the
floor (game/table/floor.py, 409: the DM is thinking, it is Gorp's turn...), changes a deep copy through the stagehand (a
refusal changes nothing), publishes it, and hands what follows to the director as a job (game/table/jobs.py). End turn
always works on the current hero's own turn: while a job of that turn runs it is kept as `table.end_pending` (that turn)
and done when the job settles; while another job runs (creature turns that handed the turn back, a cutscene) it is
refused like any other command, with the floor's sentence.
"""

from game.rules import moves, notice, quests, turn_left
from game.rules.grid import distance
from game.table import (
    choosing,
    greeting,
    lobby,
    pausing,
    saving,
    seats,
    sneak,
    stage_gear,
    stage_level,
    stage_rest,
    stage_spell,
    stealing,
    triggers,
    walk_up,
)
from game.table.addressed import addressed
from game.table.command_kit import NOT_BEGUN, actor, cell_of, commit, owned_hero, stage_of
from game.table.director import turn_of
from game.table.errors import BAD_INPUT, NOT_NOW, NOT_YOURS, Refused
from game.table.heat import set_heat
from game.table.level import set_level
from game.table.passing import is_pass
from game.table.style_command import set_style

TEXT_CAP = 500


def run(table, player, kind: str, args: dict) -> dict:
    handler = HANDLERS.get(kind)
    if handler is None:
        raise Refused(404, "There is nothing here.")
    pausing.refuse_while_paused(table, kind)  # while a player has the game menu open (docs/SPEC.md 5b, Pause)
    extra = handler(table, player, args or {}) or {}
    pausing.after_command(table)
    return {"v": table.game.v, **extra}


# --- play ----------------------------------------------------------------------------------------------------------


def say(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    text = " ".join(str(args.get("text", "")).split())[:TEXT_CAP]
    if not text:
        raise Refused(BAD_INPUT, "Say something first.")
    stage = stage_of(table)
    stage_rest.end_rest(stage)
    stage.line(hero, text)
    if stage.game.fight is not None and is_pass(text):
        stage.end_turn()
        commit(table, stage, "after_turn", reason="turn")
        return
    commit(table, stage, "player_says", hero, text, who=addressed(stage.game, table.content, hero, text))


def walk(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    stage = stage_of(table)
    stage_rest.end_rest(stage)
    struck = stage.walk(hero, cell_of(args.get("cell")), dash=True)
    if struck:  # the foes' opportunity attacks are told, then as after any move
        commit(table, stage, "after_move", hero, struck)
    elif move_due(stage.game, table.content) or greeting.due(stage.game, table.content, hero):
        commit(table, stage, "after_move", hero)
    else:
        commit(table, stage)


def move_due(game, content) -> bool:
    """After a walk: a group noticed a hero, a meeting is due, a quest's rule holds now (a door its key opened: the
    job's settle finishes it at once), or the walker's turn is spent."""
    battle = game.fight
    if battle is None:
        due = notice.noticed(game, content) or quests.due(game, content)
        return bool(due) or triggers.due(game, content, "move") is not None
    return game.figures[battle.current].side == "hero" and turn_left.spent(game, content)


def attack(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    target = str(args.get("target", ""))
    chosen = args.get("attack")
    stage = stage_of(table)
    stage_rest.end_rest(stage)
    if chosen in moves.MOVES:  # a basic move: Dash, Disengage, Dodge, Hide, Help, Shove (game/rules/moves.py)
        result = stage.move(hero, str(chosen), target or hero)
    else:
        result = stage.attack(hero, target, str(chosen) if chosen else None, **stage_spell.cast_args(args))
    commit(table, stage, "after_attack", hero, result)


def pick_up(table, player, args: dict) -> None:
    """A thing lying beside the hero goes into a free hand (else the pack); outside a fight one farther away is walked
    up to first. No DM call; in a fight it is the turn's free object interaction, else the action."""
    hero = actor(table, player, args)
    stage = stage_of(table)
    stage_rest.end_rest(stage)
    lying = next((g for g in stage.game.ground if g.id == str(args.get("item")) and g.zone == stage.game.zone), None)
    if lying is None:
        raise Refused(BAD_INPUT, "There is nothing like that on the ground here.")
    if distance(stage.game.figures[hero].cell, lying.cell) > 1:
        if stage.game.fight is not None:
            raise Refused(NOT_NOW, f"The {lying.item} must lie beside you: walk next to it first.")
        stage.walk(hero, lying.cell)
    stage.pick_up(hero, lying.id)
    if move_due(stage.game, table.content):
        commit(table, stage, "after_move", hero)
    else:
        commit(table, stage)


def gear(table, player, args: dict) -> None:
    """Equip, stow or drop a thing of the hero's (docs/heroes.md section 3): no DM call, the cue is published at once;
    in a fight only on the hero's turn, at the book's price (game/rules/gear.py)."""
    hero = actor(table, player, args)
    do = str(args.get("do", ""))
    if do not in stage_gear.DOINGS:
        raise Refused(BAD_INPUT, "Gear is equip, stow or drop.")
    slot = str(args["slot"]) if args.get("slot") else None
    stage = stage_of(table)
    stage.gear(hero, do, str(args.get("item") or ""), slot)
    commit(table, stage)


def rest(table, player, args: dict) -> None:
    """The party rests, short or long (docs/heroes.md section 3): any seated player; no DM call."""
    _seated(table, player, args)
    stage = stage_of(table)
    stage_rest.rest(stage, str(args.get("kind", "")))
    commit(table, stage)


def hit_die(table, player, args: dict) -> None:
    """During a short rest the hero spends one Hit Die: its roll and its heal cue; no DM call."""
    hero = actor(table, player, args)
    stage = stage_of(table)
    stage_rest.hit_die(stage, hero)
    commit(table, stage)


def level(table, player, args: dict) -> None:
    """The hero's level-up picks, all at once (game/rules/picks.py); no DM call."""
    hero = actor(table, player, args)
    stage = stage_of(table)
    stage_level.answer(stage, hero, args.get("picks"))
    commit(table, stage)


def prepare(table, player, args: dict) -> None:
    """During a long rest the hero's prepared spells (game/rules/spell_rest.py); no DM call."""
    hero = actor(table, player, args)
    stage = stage_of(table)
    stage_rest.prepare(stage, hero, args.get("spells"))
    commit(table, stage)


def _seated(table, player, args: dict) -> None:
    """A player who has a seat (or the host) may ask for it, with the floor open."""
    if table.game.phase != "play":
        raise Refused(NOT_NOW, NOT_BEGUN)
    if args.get("seat") is not None:
        actor(table, player, args)
        return
    mine = [s for s in table.game.seats if s.owner == player.id]
    if not mine and not seats.is_host(table.game, player.id):
        raise Refused(NOT_YOURS, "Take a hero first: only a player at the table can call a rest.")
    why = table.floor.refusal(table.game, mine[0].id if mine else 0)
    if why:
        raise Refused(NOT_NOW, why)


IN_A_FIGHT = "Not while a fight is on: the party goes on together once it is over."


def travel(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    cell = cell_of(args.get("exit"))
    stage = stage_of(table)
    if stage.game.fight is not None:
        raise Refused(NOT_NOW, IN_A_FIGHT)
    stage_rest.end_rest(stage)
    if not walk_up.beside(stage.game, cell) and not walk_up.walk_up(table.content, stage, hero, cell):
        raise Refused(NOT_NOW, "Walk to the way out first: nobody of the party stands there.")
    if notice.noticed(stage.game, table.content):  # the walk up stopped where a hostile saw the hero
        commit(table, stage, "after_move", hero)
        return
    stage.travel(cell)
    commit(table, stage, "arrive")


def end_turn(table, player, args: dict) -> dict | None:
    hero = owned_hero(table, player, args)
    battle = table.game.fight
    if battle is None:
        raise Refused(NOT_NOW, "There is no fight on: nobody has turns.")
    if battle.current != hero:
        current = table.game.figures.get(battle.current)
        raise Refused(NOT_NOW, f"It is {current.name if current else battle.current}'s turn.")
    if table.director.busy():
        turn = turn_of(table.game)
        if not table.director.serves(turn):
            raise Refused(NOT_NOW, table.floor.why or "The DM is thinking.")
        table.end_pending = turn
        return {"pending": True}
    if table.floor.reason is not None:
        raise Refused(NOT_NOW, table.floor.why or "The DM is thinking.")
    stage = stage_of(table)
    stage.end_turn()
    commit(table, stage, "after_turn", reason="turn")
    return None


def heard(table, player, args: dict) -> None:
    try:
        seq = int(args.get("seq"))
    except (TypeError, ValueError):
        raise Refused(BAD_INPUT, "Which beat? The seq is missing.") from None
    if table.floor.heard(player.id, seq, table.clock()):
        table.publish_state()


HANDLERS = {
    "name": lobby.name,
    "claim": lobby.claim,
    "unclaim": lobby.unclaim,
    "begin": lobby.begin,
    "new": choosing.new,
    "menu": choosing.menu,
    "save": saving.save,  # saves kept per character (game/table/slots.py)
    "saves": saving.saves,
    "load": saving.load,
    "hero_name": lobby.hero_name,
    "say": say,
    "walk": walk,
    "attack": attack,
    "travel": travel,
    "pick_up": pick_up,
    "steal": stealing.command,
    "gear": gear,
    "rest": rest,
    "hit_die": hit_die,
    "level": level,
    "prepare": prepare,
    "end_turn": end_turn,
    "heard": heard,
    "difficulty": set_level,
    "heat": set_heat,  # a mature act's level (game/table/heat.py)
    "style": set_style,  # a DM slider (game/table/style_command.py)
    "sneak": sneak.toggle,
    "pause": pausing.pause,
}
