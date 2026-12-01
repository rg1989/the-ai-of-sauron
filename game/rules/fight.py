"""A fight: who is in it, the initiative order, whose turn it is and what that figure has left.

Ported from the old battle.start/advance and joining.join, with the turn kept as an index into the order plus a
round (the old global turn counter lost turns when someone joined). Initiative is d20 + init, highest first; on a
tie the heroes go first. The hostiles that saw a hero walk into their sight act first; a hero whose blow
opened the fight acts first instead. A rematch (a foe of the fight beat the party in its last fight: Game.bested_by,
written by finish) puts every hero before every foe, whoever saw whom. A turn ends only by end_turn: talking
spends nothing; the caller ends the turn when spent() says the action and the movement are both used. A hero may
dash on its own turn (step with dash=True, as the walk command does): a walk past its movement left, within that
plus its speed, spends the action.
"""

from game.content.model import Content
from game.rules import allies, features, initiative, marks, masteries, opportunity, spared, spell_effects
from game.rules.board import in_zone, standing
from game.rules.dice import d20
from game.rules.walk import cost_of, walk
from game.state.model import Fight, Figure, Game


def start(
    game: Game, content: Content, foe_ids, rng=None, opener: str | None = None, first=(), notes=None, surprised=()
):
    """Start a fight on the party's zone: every standing hero there and the named foes. A neutral figure named
    becomes a foe; a friend who follows the party with attacks of its own fights beside it (game/rules/allies.py),
    other friends (the companion) and a person the act spares (game/rules/spared.py) stay out. The
    hostiles in `first` (they saw a hero walk into their sight) act first, in their own initiative order, then
    everyone else by initiative. In a rematch (see rematch)
    every hero acts before every foe and `first` is ignored; the record of those foes is used up. A hero whose blow
    opened the fight (`opener`) acts before them all. Initiative is a Dexterity check (game/rules/initiative.py):
    the figures in `surprised` roll it with disadvantage; what changed a roll goes into `notes`. No hero sneaks in
    a fight (docs/sight-and-sneak.md section 2). Returns the Fight, or why not."""
    if game.fight is not None:
        return "A fight is already under way."
    foes = _named_foes(game, content, foe_ids)
    if not foes:
        return "There is nobody here to fight."
    for foe in foes:
        if foe.side == "neutral":
            foe.side = "foe"
    heroes = sorted((f for f in in_zone(game, game.zone) if f.side == "hero" and standing(f)), key=_by_seat)
    members = heroes + allies.fighters(game, content) + foes  # a friend with attacks fights beside the party
    inits = {f.id: initiative.roll(game, content, f, rng, notes, f.id in surprised) for f in members}
    ranked = [f.id for f in sorted(members, key=lambda f: _rank(f, inits[f.id]))]
    fighting = [f.id for f in foes]
    if rematch(game, fighting):
        first = [h.id for h in heroes]
        game.bested_by = [fid for fid in game.bested_by if fid not in fighting]
    order = [fid for fid in ranked if fid in first] + [fid for fid in ranked if fid not in first]
    if opener in order:
        order.remove(opener)
        order.insert(0, opener)
    game.fight = Fight(order=order, inits=inits)
    for hero in game.heroes():
        hero.sneaking = False
    game.rested = False  # a fight since the last long rest: another may be taken (game/rules/rest.py)
    begin_turn(game)
    return game.fight


def rematch(game: Game, foe_ids) -> bool:
    """A foe named beat the party in its last fight (Game.bested_by): the party is ready for it this time (the
    owner, 2026-11-15: "Yes, heroes first")."""
    return any(fid in game.bested_by for fid in foe_ids)


def _named_foes(game: Game, content: Content, foe_ids) -> list[Figure]:
    """The named figures that may fight: foes and neutrals who can act; never a person the act spares."""
    found = []
    for fid in foe_ids:
        fig = game.figures.get(fid)
        if fig and fig not in found and fig.side in ("foe", "neutral") and can_act(game, fig):
            if not spared.sentence(content, fig):
                found.append(fig)
    return found


def _by_seat(fig: Figure) -> tuple:
    return (fig.seat is None, fig.seat or 0, fig.id)


def _rank(fig: Figure, total: int) -> tuple[int, int]:
    """Sort key of the order: the higher total first; on a tie, a hero before anyone else."""
    return (-total, 0 if fig.side == "hero" else 1)


def can_act(game: Game, fig: Figure) -> bool:
    """Standing on the fight's zone: not caught, gone, fled to another zone or down."""
    return standing(fig) and fig.zone == game.zone


def begin_turn(game: Game) -> None:
    """The current figure's turn starts: all its movement, its action and its bonus action (less what a Slow took);
    what it set on others until its next turn lapses (game/rules/masteries.py)."""
    fight = game.fight
    fight.move_left = game.figures[fight.current].speed
    fight.moved = False
    fight.action_used = False
    fight.bonus_used = False
    fight.end_pending = False
    fight.handled = False
    fight.once = []
    fight.aimed = False
    fight.light = ""
    fight.slotted = False
    fight.smite = {}
    fight.unseen = {}  # the opening blow's advantage lasts the opener's turn at most (game/rules/opening.py)
    game.replies = []  # the DM's ready replies were for the turn before (docs/action-panel.md section 2)
    masteries.turn_begins(game)
    marks.turn_begins(game)


def end_turn(game: Game, passed: list[str] | None = None) -> Figure | None:
    """End the current turn: the next figure in the order that can act begins its turn (round + 1 on a wrap).
    Returns that figure, or None when nobody can act. `passed` gets the ids of the down figures passed over."""
    fight = game.fight
    if 0 <= fight.at < len(fight.order):
        masteries.turn_ends(game)
        spell_effects.turn_ends(game)
    for _ in range(len(fight.order)):
        fight.at += 1
        if fight.at >= len(fight.order):
            fight.at = 0
            fight.round += 1
        fig = game.figures.get(fight.current)
        if fig is not None and can_act(game, fig):
            begin_turn(game)
            return fig
        _passed_over(game)
        if fig is not None and fig.down and passed is not None:
            passed.append(fig.id)
    return None


def _passed_over(game: Game) -> None:
    """A figure that cannot act (down, gone) is passed over; what it set until its next turn still ends here, at
    its place in the order (SRD 5.2.1: Slow, Sap, Ray of Frost, Guiding Bolt)."""
    masteries.lapse(game, game.fight.current)
    marks.lapse(game, game.fight.current)
    spell_effects.turn_ends(game)


def use_action(game: Game) -> None:
    """The current figure has used its action (an attack, or a talk or trick that did something)."""
    game.fight.action_used = True


def spent(game: Game) -> bool:
    """Nothing is left of the current turn: the action is used and no movement is left."""
    return game.fight.action_used and game.fight.move_left <= 0


def foes_left(game: Game) -> list[str]:
    """The foes of the fight still standing on its zone."""
    figs = (game.figures.get(fid) for fid in game.fight.order)
    return [f.id for f in figs if f is not None and f.side == "foe" and can_act(game, f)]


def heroes_left(game: Game) -> list[str]:
    """The heroes of the fight still standing on its zone. None left: the caller ends the fight (finish)."""
    figs = (game.figures.get(fid) for fid in game.fight.order)
    return [f.id for f in figs if f is not None and f.side == "hero" and can_act(game, f)]


def finish(game: Game, told=None, refuge: bool = False) -> None:
    """The fight is over. Nobody dies in the Dappled Downs: whoever went down (a hero, the companion, a person)
    comes round at 1 HP. A beaten party (no hero of the fight left standing) lay there a while: its heroes come
    round at half their health, rounded up (at 1 HP the foes' next blow put them straight down again), and the
    foes of the fight not caught or gone go on the record (Game.bested_by: the party moves first against them next
    time). A won fight leaves the record as it was. `told(fig, gained)` is called the moment each one has come
    round, while the next is still down (the stagehand's rise cue: one figure gets up in each). `refuge`: the act has
    a refuge the beaten party is carried to (game/table/refuge.py): its heroes come round at 1 HP and nothing goes on
    the record."""
    beaten = not heroes_left(game) and not refuge
    if beaten:
        _record_victors(game)
    game.fight = None
    for fig in game.figures.values():
        if not (fig.down or (fig.side == "hero" and fig.hp <= 0)):
            continue
        before = max(0, fig.hp)
        rested = beaten and fig.side == "hero"
        fig.hp = max(fig.hp, (fig.max_hp + 1) // 2 if rested else 1)
        fig.down = False
        if told:
            told(fig, fig.hp - before)


def _record_victors(game: Game) -> None:
    """The foes of the fight that beat the party and are still about go on the record (once each)."""
    for fid in game.fight.order:
        fig = game.figures.get(fid)
        if fig is not None and fig.side == "foe" and fig.status == "here" and fid not in game.bested_by:
            game.bested_by.append(fid)


def join(game: Game, figure_id: str, rng=None, content: Content | None = None) -> bool:
    """A figure on the fight's zone joins it: d20 + init, slotted into the order by that total (after anyone it
    ties, heroes before others). Whoever has the turn keeps it and what it has spent: a joiner placed before them
    acts from the next round on. A neutral joiner becomes a foe; friends stay out but those who fight (allies.py).
    True when it joined."""
    fight = game.fight
    fig = game.figures.get(figure_id)
    if fight is None or fig is None or figure_id in fight.order:
        return False
    if fig.side == "friend" and not allies.fights(game, content, fig):
        return False
    if spared.sentence(content, fig):  # a person the act spares never fights
        return False
    if not can_act(game, fig):
        return False
    if fig.side == "neutral":
        fig.side = "foe"
    total = initiative.roll(game, content, fig, rng) if content is not None else d20(rng)[0] + fig.init
    fight.inits[figure_id] = total
    rank = _rank(fig, total)
    place = 0
    for i, other in enumerate(fight.order):
        if _rank(game.figures[other], fight.inits.get(other, 0)) <= rank:
            place = i + 1
    fight.order.insert(place, figure_id)
    if place <= fight.at:
        fight.at += 1
    return True


def step(game: Game, content: Content, figure_id: str, goal, dash: bool = False, rng=None, on_event=None):
    """A walk by the rules of the moment. In a fight only the current figure walks, within its movement left,
    which the walk spends; with `dash` a hero may go farther (dash_budget), spending its action. A hero who walks
    out of a foe's reach draws its opportunity attack (game/rules/opportunity.py: rolled with `rng`, its events
    told to `on_event`); one who drops stops there. Outside a fight it is a free walk (call walk.follow afterwards
    for a hero). Returns (path, cost) of the walk really made, or a reason."""
    fight = game.fight
    if fight is None:
        return walk(game, content, figure_id, goal)
    if fight.current != figure_id:
        return "It is not your turn."
    dash = dash_budget(game, figure_id) if dash else 0
    if fight.move_left <= 0 and not dash:
        return "Your movement is spent."
    found = walk(game, content, figure_id, goal, fight.move_left, apply=False) if fight.move_left > 0 else None
    if (found is None or isinstance(found, str)) and dash:
        found = walk(game, content, figure_id, goal, dash, apply=False)
        if not isinstance(found, str):
            _pay_dash(game, game.figures[figure_id])  # the dash: "You dash."
            fight.move_left += masteries.speed_of(game, game.figures[figure_id])
    if found is None:
        return "Your movement is spent."
    if isinstance(found, str):
        return found
    fight.move_left -= found[1]
    fight.smite = {}
    me = game.figures[figure_id]
    path = opportunity.walk(game, content, me, found[0], rng, on_event)
    if len(path) > 1:
        fight.moved = True
    if len(path) < len(found[0]):
        return path, cost_of(content.zones[me.zone], path)
    return found


def dash_budget(game: Game, figure_id: str) -> int:
    """The farthest a hero may walk on its own turn by dashing (movement left + speed: the dash spends the
    action, or the bonus action with Cunning Action), or 0 when it may not dash (not a hero, or nothing left to
    pay with)."""
    fight = game.fight
    fig = game.figures.get(figure_id)
    if fight is None or fig is None or fig.side != "hero" or fight.current != figure_id:
        return 0
    if fight.action_used and not _bonus_dash(game, fig):
        return 0
    if "steady-aim" in fight.once:
        return 0  # Steady Aim: Speed 0 until the end of the turn, so a Dash adds nothing
    gain = masteries.speed_of(game, fig)
    return max(0, fight.move_left) + gain if gain > 0 else 0


def _bonus_dash(game: Game, fig: Figure) -> bool:
    """Cunning Action (rogue 2): the Dash as a bonus action, while the bonus action is free."""
    return not game.fight.bonus_used and features.has(game.sheets.get(fig.id) or {}, "cunning-action")


def _pay_dash(game: Game, fig: Figure) -> None:
    """A rogue's Cunning Action pays the dash with the bonus action first (the action stays for the attack)."""
    if _bonus_dash(game, fig):
        game.fight.bonus_used = True
    else:
        game.fight.action_used = True
