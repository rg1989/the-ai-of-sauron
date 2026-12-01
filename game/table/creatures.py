"""Creature turns and the end of a fight (docs/integration.md section 4).

    run(work, opened=None)  while the fighter whose turn it is is a creature: its turn by rules.tactics, published
                            at once; then ONE brain call narrates the whole run (plain lines if the brain fails),
                            while the fight is still on; a fight the run ended gets its aftermath in a second call.
                            `opened`: (fact, plain line) of the notice that started this fight, told first
    finish_if_over(work)    no foe or no hero stands: the fight ends and the DM tells the aftermath

Before its plan, the decider may choose whom it goes for, or whether it runs when its flee rule fires
(creature_mind.py: one clef ask, no lock held; without it the plan is today's). A creature's plan (flee, walk,
attack) is played through the stagehand, so its cues and rolls are the same events
a hero's are. A step the stagehand refuses is logged and skipped. Nothing here calls the brain under the lock.
"""

import logging

from game.rules import defeat, fight, hide, tactics
from game.table import creature_mind, telling
from game.table.refuge import carried
from game.table.refusal import Refused

log = logging.getLogger("game.table.creatures")


def creature_now(game) -> bool:
    battle = game.fight
    return battle is not None and game.figures[battle.current].side != "hero"


def run(work, opened: tuple[str, str] | None = None) -> None:
    """`opened`: a group's notice started the fight with a creature up (game/table/jobs.py _noticed); its fact and
    plain line go first, so ONE tell says how the fight began and then what the dice really did."""
    facts: list[str] = [opened[0]] if opened else []
    plain: list[str] = [opened[1]] if opened else []
    actors: list[str] = []
    while creature_now(work.game) and not over(work.game):
        me = work.game.figures[work.game.fight.current]
        actors.append(me.id)
        work.busy("turn", f"{me.name} is taking a turn.")
        said, line = turn(work, me.id)
        facts += said
        plain += line
        if not over(work.game):
            down_turn = defeat.words(defeat.mode(work.content))["down_turn"]
            for name in work.stage.end_turn(say=False):  # told in this run's one tell, in order
                facts.append(f"{name} is down and misses the turn.")
                plain.append(down_turn.format(name=name))
        work.publish()
    if facts:  # told while the fight is still on, so the lint sees it (a standing figure is never told down)
        work.busy("dm")
        any_talks = _any_talks(work.game, work.content, actors)
        work.tell(telling.creature_turns(facts, opened=opened is not None, any_talks=any_talks), plain)
    finish_if_over(work)


def _any_talks(game, content, actors: list[str]) -> bool:
    if not actors:
        return True
    for fid in actors:
        person = content.act.people.get(fid)
        voice_of = getattr(person, "voice_of", "") if person is not None else ""
        if not voice_of:
            fig = game.figures.get(fid)
            if fig is not None:
                voice_of = str((content.kinds.get(fig.kind) or {}).get("voice_of") or "")
        if voice_of != "none":
            return True
    return False


def turn(work, cid: str) -> tuple[list[str], list[str]]:
    """Play one creature's turn; returns (facts for the DM, plain lines)."""
    game = work.game
    me = game.figures[cid]
    found = [game.figures[fid].name for fid in hide.find(game, work.content, cid)]  # it spots the hidden it sees
    facts = [f"{me.name} spotted {telling.names(found)}: no longer hidden."] if found else []
    plain = [f"{me.name} spots {telling.names(found)}!"] if found else []
    steps = _plan(work, cid)
    for step in steps:
        try:
            fact, line = _play(work, cid, step)
        except Refused as refused:
            log.warning("%s's %s was refused: %s", cid, step[0], refused.reason)
            continue
        facts.append(fact)
        plain.append(line)
        if step[0] == "walk":
            spotted = [game.figures[fid].name for fid in hide.find(game, work.content, cid)]
            if spotted:
                facts.append(f"{me.name} spotted {telling.names(spotted)}: no longer hidden.")
                plain.append(f"{me.name} spots {telling.names(spotted)}!")
    if not facts:
        facts, plain = [f"{me.name} held still."], [f"{me.name} waits."]
    return facts, plain


def _plan(work, cid: str) -> list[tuple]:
    """Today's plan, or the plan with the decider's pick (creature_mind.py)."""
    want = creature_mind.prefer(work, cid)
    if want is None:
        return tactics.plan(work.game, work.content, cid)
    return tactics.plan(work.game, work.content, cid, prefer=want)


def _play(work, cid: str, step: tuple) -> tuple[str, str]:
    stage = work.stage
    me = stage.game.figures[cid]
    if step[0] == "attack":
        result = stage.attack(cid, step[1], step[2])
        fact, line = telling.blow(stage.game, result, defeat.mode(work.content), defeat.own_words(work.content))
        return fact, line
    if step[0] == "walk":
        dest = tuple(step[1][-1])
        stage.walk(cid, dest)
        foes = [
            f for f in stage.game.here() if f.status == "here" and not f.down and tactics.against(stage.game, me, f)
        ]
        if foes:
            from game.rules.grid import distance

            nearest = min(foes, key=lambda f: distance(me.cell, f.cell))
            return f"{me.name} closed in toward {nearest.name}.", f"{me.name} moves closer."
        return f"{me.name} moved up.", f"{me.name} moves closer."
    zone = work.content.zones[me.zone]
    stage.flee(cid, step[1])
    if me.zone == stage.game.zone:
        return f"{me.name} ran for the way out.", f"{me.name} runs for it."
    way = zone.exits.get(tuple(step[2]))
    label = way.label if way else "the way out"
    return f"{me.name} fled and got away: {label}.", f"{me.name} gets away: {label}."


def over(game) -> bool:
    battle = game.fight
    if battle is None:
        return False
    return not fight.foes_left(game) or not fight.heroes_left(game)


def close_fight(work, already_told: bool = False) -> tuple[str, list[str]]:
    """End the fight (one side has nobody standing): (the DM's ask for the aftermath, its plain lines). When every
    hero is down, the foes that have a flee route run off with what they hold (play-1: they stayed beside the
    heroes, and the next blow started the same fight again); an act with a refuge carries the party there instead
    (game/table/refuge.py: its foes run off only when the refuge is in the fight's own zone)."""
    game = work.game
    words = defeat.words(defeat.mode(work.content))
    how = _how_it_went(game, defeat.own_words(work.content))
    beaten = not fight.heroes_left(game)
    refuge = work.content.act.refuge if beaten else None
    foes = [fid for fid in game.fight.order if game.figures[fid].side == "foe"]
    work.stage.finish_fight(refuge=bool(refuge))
    if beaten and (not refuge or refuge["zone"] == game.zone):
        how += _run_off(work, foes)
    if refuge:
        how += carried(work.stage)
    elif beaten:
        how.append(words["beaten"])
    work.clear_end_pending()
    work.publish()
    return telling.aftermath(how, already_told)


def _run_off(work, foes: list[str]) -> list[str]:
    ran = []
    for fid in foes:
        fig = work.game.figures[fid]
        if fig.status != "here" or fig.zone != work.game.zone:
            continue
        try:
            work.stage.flee(fid)
        except Refused as refused:
            log.info("%s stays after the fight: %s", fid, refused.reason)
            continue
        ran.append(fig.name)
    if not ran:
        return []
    return [f"While the heroes were down, {telling.names(ran)} ran off with what they held, out of sight."]


def finish_if_over(work, told: str = "", plain=(), already_told: bool = False) -> bool:
    """End the fight when one side has nobody standing, and tell the aftermath in one brain call with `told`
    (what just happened, to narrate first). `already_told`: the DM's last answer told the ending. True when it
    ended."""
    if not over(work.game):
        return False
    ask, last = close_fight(work, already_told)
    work.busy("dm")
    work.tell(f"{told}\n{ask}" if told else ask, [*plain, *last])
    return True


def _how_it_went(game, owns: dict | None = None) -> list[str]:
    """What became of each creature of the fight: caught, slain or at rest (game/rules/defeat.py), or got away."""
    out = []
    for fid in game.fight.order:
        fig = game.figures.get(fid)
        if fig is None or fig.side == "hero":
            continue
        if defeat.gone(fig):
            out.append(defeat.said(fig.status, defeat.own_of(owns, fid, fig.status))["how"].format(name=fig.name))
        elif fig.zone != game.zone or fig.status == "gone":
            out.append(f"{fig.name} got away.")
    return out
