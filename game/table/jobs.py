"""The director's jobs (docs/integration.md section 4): what the game does by itself after a command.

Each job takes a `Work` (game/table/director.py: the working copy, publish, busy, answer, tell) and its arguments:

    open_game                  the prologue and the opening by the narrator, then the `start` cutscene
    player_says(hero, text)    a plain walk or pass sorted from the words is done at once with no DM line
                               (game/table/sorting.py: the walk then as after_move, the pass as after_turn);
                               else the line is judged (game/table/patience_step.py: the DM's patience, a
                               mishap), the DM answers the hero (game/dm/turn.py), the people in it feel about it
                               (game/table/feelings.py); then settle (or arrive after a travel)
    after_attack(hero, result) the DM tells what the dice did in one line; then settle
    after_steal(hero, result)  the DM tells the steal's true outcome (game/table/stealing.py); then as after_move
    after_move(hero, struck)   the foes' opportunity attacks on the walk (`struck`) told; a group noticed the party
                               (a fight, those who saw acting first, the heroes first in a rematch, or their talk
                               first), a meeting cutscene, else the people the hero meets who never spoke speak first
                               (game/table/greeting.py); settle. A fight
                               whose first turn is a creature's is told with its first blows, in one tell
    after_turn                 the creature turns, then settle
    arrive                     the arrival cutscene of the new zone, or one DM line of what the party finds;
                               then a hostile that sees a hero notices the party
    play_scene(scene_id)       a cutscene a restart cut short (or never began), from its start
    life_noticed               after a life round (game/table/life.py) a hostile group sees a hero: the party is
                               noticed exactly as after a hero's move

`settle` runs after any job step on a hero's turn: the action is marked used, the turn ends when End turn was
pressed (end_pending), the DM sent end_turn, or nothing is left; then the creatures go; outside a fight the open
quests whose rule holds are done (game/table/stage_quests.py), the act's people a done quest moves go
(game/table/stage_story_moves.py), zones that open by pages, a zone entered or a quest
done open, the heroes whose milestone level is due level up (game/table/stage_level.py) and a due cutscene plays.
"""

from game.rules import defeat, fight, notice, quests, turn_left, watch
from game.rules.grid import distance
from game.table import (
    creatures,
    cutscenes,
    feelings,
    greeting,
    patience_step,
    sorting,
    stage_level,
    stage_quests,
    stage_story_moves,
    stealing,
    telling,
    triggers,
)


def open_game(work) -> None:
    _intro(work)
    work.publish()
    scene = triggers.due(work.game, work.content, "begin")
    if scene is not None:
        cutscenes.play(work, scene)
    settle(work, None)


def _intro(work) -> None:
    """The prologue and the opening, told by the narrator; with the act's `intro` stills, inside a cutscene that
    shows the prologue's still and turns to the opening's (owner, 2026-11-22: "it should be cinematic")."""
    act = work.content.act
    intro = act.intro or {}
    shown = False
    for text, still in ((act.prologue, intro.get("prologue")), (act.opening, intro.get("opening"))):
        if not text:
            continue
        if still:
            title = intro.get("title", act.name)
            work.stage.record("cutscene", on=True, id="intro", title=title, backdrop=f"/{still.lstrip('/')}")
            shown = True
        work.stage.line("narrator", text)
    if shown:
        work.stage.record("cutscene", on=False, id="intro")


def player_says(work, hero: str, text: str) -> None:
    if _do_sorted(work, hero, sorting.sort(work.stage, hero, text)):
        return
    patience_step.before_answer(work, hero, text)  # the DM's patience with a player who fools around
    outcome = work.answer(hero=hero, said=text)
    patience_step.after_answer(work)
    feelings.after_answer(work, hero, text, outcome)
    if outcome.travelled:
        arrive(work)
        return
    _greeted(work, hero)  # the DM walked the hero up to people who have not spoken yet
    settle(work, hero, outcome)


def _do_sorted(work, hero: str, found) -> bool:
    """Execute a plain walk or pass sorted from the words (game/table/sorting.py), with no DM line: True."""
    if found is None:
        return False
    if found.doing == "pass":
        work.stage.end_turn()
        work.publish()
        after_turn(work)
        return True
    struck = sorting.walk(work.stage, hero, found.goal)
    if struck is None:
        return False  # a refused walk: the DM answers the words
    work.publish()
    after_move(work, hero, struck)
    return True


def after_attack(work, hero: str, result: dict) -> None:
    ask, plain = telling.after_blow(work.game, result, defeat.mode(work.content), defeat.own_words(work.content))
    if not creatures.finish_if_over(work, ask, plain):
        work.tell(ask, plain)
    settle(work, hero)


def after_steal(work, hero: str, result: dict) -> None:
    """The DM tells the steal's true outcome (game/table/stealing.py); then as after a move (the walk up beside the
    target may have been seen)."""
    work.tell(*stealing.told(work.game, result))
    after_move(work, hero)


def after_move(work, hero: str, struck=()) -> None:
    """`struck`: the foes' opportunity attacks on the hero's walk (game/rules/opportunity.py), told first."""
    if struck:
        ask, plain = telling.opportunity(
            work.game, list(struck), defeat.mode(work.content), defeat.own_words(work.content)
        )
        if not creatures.finish_if_over(work, ask, plain):
            work.tell(ask, plain)
    watch_now(work)
    scene = triggers.due(work.game, work.content, "move")
    if scene is not None:
        cutscenes.play(work, scene)
    else:
        _greeted(work, hero)
    settle(work, hero)


def _greeted(work, hero: str) -> None:
    """The people a hero meets who never spoke: one of them speaks first (game/table/greeting.py)."""
    found = greeting.meets(work.game, work.content, hero)
    if found is not None:
        work.tell(*telling.greeting(work.game.figures[hero].name, *found))


def watch_now(work) -> None:
    """Outside a fight, a group that sees a hero now notices the party (a fight, or its talk first)."""
    if work.game.fight is None:
        groups = notice.noticed(work.game, work.content)
        if groups:
            _noticed(work, groups[0])


def after_turn(work) -> None:
    creatures.run(work)
    settle(work, None)


def arrive(work) -> None:
    scene = triggers.due(work.game, work.content, "arrive")
    if scene is not None:
        cutscenes.play(work, scene)
    else:
        zone = work.content.zones[work.game.zone]
        ask, plain = telling.arrival(zone.name)
        work.tell(ask, plain)
    watch_now(work)  # a hostile beside the way in attacks once the arrival is told
    settle(work, None)


def play_scene(work, scene_id: str) -> None:
    scene = next(s for s in work.content.act.cutscenes if s.id == scene_id)
    cutscenes.play(work, scene)
    settle(work, None)


def settle(work, hero: str | None, outcome=None) -> None:
    """After a job step: the hero's turn ends when it should, the creatures go, a due cutscene plays."""
    game = work.game
    battle = game.fight
    if battle is not None and creatures.finish_if_over(work, already_told=outcome is not None):
        battle = None
    elif battle is not None and hero is not None and battle.current == hero:
        if outcome is not None and outcome.used_action and not battle.action_used:
            battle.action_used = True
            work.stage.record("state", what="action_used", who=hero)
        ended = work.take_end_pending() or (outcome is not None and outcome.end_turn)
        if ended or turn_left.spent(game, work.content):
            work.stage.end_turn()
            work.publish()
    if creatures.creature_now(work.game):
        creatures.run(work)
    if work.game.fight is None:
        stage_quests.finish(work.stage)
        stage_story_moves.run(work.stage)  # a person the story sends on once a quest is done
        _open_zones(work)
        stage_level.level_ups(work.stage)
        scene = triggers.due(work.game, work.content, "settle")
        if scene is not None:
            cutscenes.play(work, scene)


def _noticed(work, group: str) -> None:
    """A group noticed the party: a group that does not talk starts a fight, one that talks speaks first."""
    game = work.game
    members = watch.members_of(game, group)
    people = work.content.act.people
    talks = any(people[m.id].talks for m in members if m.id in people)
    hero = _nearest_hero(game, members)
    spotted = ([m.name for m in members], hero.name if hero else "the heroes")
    if talks:
        game.noticed.append(group)
        work.stage.record("state", what="noticed", who=members[0].id)
        work.tell(*telling.noticed(*spotted, talks=True))
        return
    again = fight.rematch(game, [m.id for m in members])
    saw = [f.id for f in watch.who_sees(game, work.content) if f in members]
    work.stage.start_fight([m.id for m in members], first=saw)
    work.publish()
    if creatures.creature_now(work.game):
        # no DM call before the dice (recordings/mine/after1 [132]-[139]): the notice is told with the blows
        creatures.run(work, opened=telling.opened(*spotted))
        return
    ready = work.game.figures[work.game.fight.current].name if again else None
    work.tell(*telling.noticed(*spotted, talks=False, ready=ready))


def _nearest_hero(game, members):
    heroes = [f for f in game.here() if f.side == "hero"]
    if not heroes or not members:
        return None
    return min(heroes, key=lambda h: min(distance(h.cell, m.cell) for m in members))


def _open_zones(work) -> None:
    """A built zone of the act whose `opens` holds now is open: enough pages home, a zone entered, a quest done
    (game/rules/quests.py progress)."""
    game = work.game
    for entry in work.content.act.zones:
        opens = entry.get("opens")
        zone = entry["zone"]
        if not isinstance(opens, dict) or zone in game.zones_open or zone not in work.content.zones:
            continue
        if quests.progress(game, opens):
            game.zones_open.append(zone)
            work.stage.record("state", what="zone_open", who=zone)


def life_noticed(work) -> None:
    watch_now(work)
    settle(work, None)


JOBS = {
    "open_game": open_game,
    "player_says": player_says,
    "after_attack": after_attack,
    "after_steal": after_steal,
    "after_move": after_move,
    "after_turn": after_turn,
    "arrive": arrive,
    "play_scene": play_scene,
    "life_noticed": life_noticed,
}
