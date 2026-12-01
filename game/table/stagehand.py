"""The stagehand: the only writer of a working copy of the game (docs/integration.md section 2).

Every method changes the copy through game/rules/ and records events in order; the director numbers them and
publishes them as beats (docs/contracts.md section 3). An event has the beat fields of its kind (no seq, v, audio
or ms: those are given at publish time) and, when it changed the board, `state`: the snapshot of the copy at that
moment, so every beat shows the board as it was then. A method that cannot be done raises Refused with a sentence
the player or the DM can act on, and changes nothing. take() returns the events and clears them.

The order inside an attack, and why a burst's state is the first without the creature: game/table/stage_attack.py.
"""

import copy

from game.content.model import Content, Cutscene
from game.rules import ammo, defeat, fight, sight, spell_effects, travel, walk, watch
from game.rules.board import standing
from game.state.model import Game, Line
from game.state.view import snapshot
from game.table import (
    stage_attack,
    stage_check,
    stage_defeat,
    stage_doors,
    stage_gear,
    stage_moves,
    stage_opportunity,
    stage_quests,
    stage_steal,
    stage_things,
    stage_turn_moves,
)
from game.table.cue_names import check_cue, check_quiet
from game.table.refusal import Refused, refuse_if

DM_FLOOR = {"open": False, "why": "The DM is thinking.", "busy": "dm"}
LOG_KEEP = 100  # lines kept in game.log
# the emotes the board plays (web/js/board/figures/emote-moves.js)
EMOTES = tuple("laugh cheer clap wave bow dance yes wow think sing cry angry scared jump".split())


def plain_view(content: Content):
    """The snapshot of a working copy with the DM's floor and nobody online (the table passes its own)."""

    def view(game: Game) -> dict:
        return snapshot(game, content, dict(DM_FLOOR), ())

    return view


class Stagehand:
    def __init__(self, game: Game, content: Content, rng=None, view=None, level=None):
        """`view(game) -> snapshot` takes the snapshot of the copy (the table's floor and online players). A job's
        `level() -> id` is the table's difficulty now: a blow takes it into the copy just before its roll."""
        self.game = game
        self.content = content
        self.rng = rng
        self.view = view or plain_view(content)
        self.level = level
        self.decider = None  # the table's decider (game/decide/), handed over by a job's Work; None: off
        self.judge = None  # the DM's model that judges a player's line (game/table/patience_judge.py); None: off
        self.said = None  # (hero id, the player's words) while a DM answer to them runs (Work.answer); else None
        self.events: list[dict] = []

    # --- the copy and its events ---------------------------------------------------------------------------------

    def fork(self) -> "Stagehand":
        """A trial: a deep copy of the game and the events so far, sharing content, rng, view, level, decider, judge,
        said."""
        trial = Stagehand(copy.deepcopy(self.game), self.content, self.rng, self.view, self.level)
        trial.events = list(self.events)
        trial.decider = self.decider
        trial.judge = self.judge
        trial.said = self.said
        return trial

    def adopt(self, trial: "Stagehand") -> None:
        """The trial is kept: its game and its events become this stage's."""
        self.game = trial.game
        self.events = trial.events

    def take(self) -> list[dict]:
        events, self.events = self.events, []
        return events

    def record(self, kind: str, changed: bool = True, **fields) -> dict:
        if kind == "state":
            check_quiet(fields.get("what"))  # anything a player would see is a cue (cue_names.py)
        if kind == "cue":
            check_cue(fields.get("cue"))
        event = {"kind": kind, **fields}
        if changed:
            sight.remember(self.game, self.content)  # what the party sees now is known from now on
            event["state"] = self.view(self.game)
        self.events.append(event)
        return event

    def cue(self, cue: str, changed: bool = True, **fields) -> dict:
        if cue == "walk":
            fields = stage_moves.seen_walk(self, fields)
            if fields is None:
                return {}  # nobody the party sees walked, on no square it sees: nothing to show
        return self.record("cue", changed, cue=cue, **fields)

    def figure(self, fid: str):
        """A figure standing on the party's zone, or Refused."""
        fig = self.game.figures.get(fid)
        if fig is None or fig.zone != self.game.zone or fig.status != "here":
            raise Refused(f"{fig.name if fig else repr(fid)} is not on the board here.")
        return fig

    # --- words ---------------------------------------------------------------------------------------------------

    def line(self, by: str, text: str, mood: str = "") -> None:
        """A spoken line by the narrator or a figure standing here (a hero's line is its player's words)."""
        name = "Narrator" if by == "narrator" else self.figure(by).name
        shown = sight.in_sight(self.game, self.content)
        seen_by = sorted(f.id for f in self.game.here() if f.side != "hero" and standing(f) and f.id in shown)
        self.game.log.append(Line(self.game.seq, by, name, text, self.game.zone, seen_by))
        del self.game.log[:-LOG_KEEP]
        self.record("line", False, by=by, name=name, text=text, mood=mood)

    def toast(self, text: str) -> None:
        self.record("toast", False, text=text)

    def emote(self, who: str, emote: str) -> None:
        fig = self.figure(who)
        if emote not in EMOTES:
            raise Refused(f"{fig.name} cannot {emote}: an emote is one of {', '.join(EMOTES)}.")
        self.cue("emote", False, who=who, emote=emote)

    # --- moving --------------------------------------------------------------------------------------------------

    def walk(self, who: str, goal, budget: int | None = None, dash: bool = False) -> list[dict]:
        """Walk a figure to a cell, a cell name or a figure. In a fight a member walks only on its turn, within its
        movement; with `dash` a hero may go farther, spending the action (the walk command only: integration
        section 9); a hero who walks out of a foe's reach draws its opportunity attack (game/table/
        stage_opportunity.py: their results are returned). Outside a fight a hero's followers keep up."""
        fig = self.figure(who)
        if fig.side == "hero":
            self._known_goal(fig, goal)
        battle, before = self.game.fight, len(self.game.doors_unlocked)  # a key's bearer unlocks its door
        if battle is not None and who in battle.order:
            blows = stage_opportunity.walk(self, who, goal, dash and fig.side == "hero")
            stage_doors.tell_new(self, before)
            return blows
        found = walk.walk(self.game, self.content, who, goal, budget or walk.FREE_REACH)
        refuse_if(found)
        moves = [stage_moves.move_of(who, found[0], fig.sneaking)]
        if battle is None and fig.side == "hero":  # the followers keep up, walking with the hero
            moves += stage_moves.keep_up(self, who, found[0])
        stage_moves.cue_moves(self, moves)
        stage_doors.tell_new(self, before)
        return []

    def _known_goal(self, fig, goal) -> None:  # a hero walks only to a square the party has seen (SPEC 8a)
        found = walk.goal_of(self.game, fig, goal)
        if isinstance(found, tuple) and found[0] not in sight.known(self.game, self.content):
            raise Refused("You have not seen that place yet.")

    def walk_together(self, steps, budget: int | None = None, skip=None) -> list[dict]:
        """Several figures walk at the same time, in one beat (game/table/stage_moves.py walk_together)."""
        return stage_moves.walk_together(self, steps, budget, skip)

    def into_sight(self, who_list, budget: int) -> None:
        """Who is out of the party's sight walks into it, all together (a cutscene's speakers before they speak)."""
        stage_moves.into_sight(self, who_list, budget)

    def flee(self, who: str, path=None) -> None:
        """A creature with a flee rule runs out (along `path` when its tactics planned one)."""
        stage_moves.flee(self, who, path)

    def travel(self, exit_cell) -> None:
        """The whole party through an exit (a cell or a cell name)."""
        found = travel.party_travel(self.game, self.content, exit_cell)
        refuse_if(found)
        spell_effects.expire(self.game, self.content, "travel")  # a spell of a minute or ten does not last the road
        self.cue("travel", who=[fid for fid, _ in found], exit=stage_moves.cell_of(exit_cell), to=self.game.zone)

    # --- blows and dice ------------------------------------------------------------------------------------------

    def attack(self, by: str, target: str, attack_id: str | None = None, **cast) -> dict:
        """An attack or a spell, rolled by code. Outside a fight it starts one with the target's group, `by`
        opening. `cast`: a spell's `slot` and `targets`. Returns the rules result."""
        return stage_attack.attack(self, by, target, attack_id, **cast)

    def move(self, by: str, move_id: str, target: str) -> dict:
        """A basic move of a hero's turn (Dash, Disengage, Dodge, Hide, Help, Shove: game/table/stage_turn_moves.py).
        Returns the rules result (its "fact" is for the DM)."""
        return stage_turn_moves.move(self, by, move_id, target)

    def check(self, who: str, stat: str, dc: int, why: str = "") -> str:
        """A hero's check or save: a roll event (game/table/stage_check.py). Returns the RESULT text for the DM."""
        return stage_check.check(self, who, stat, dc, why)

    def catch(self, who: str, how: str) -> None:
        """A creature befriended or tricked: it drops everything and leaves as the act says (game/table/stage_defeat.py:
        its page flies home, or it is laid to rest)."""
        stage_defeat.catch(self, who, how)

    def quest(self, quest_id: str, state: str) -> None:
        """The DM opens a hidden quest or says a quest is done (game/table/stage_quests.py)."""
        stage_quests.set_state(self, quest_id, state)

    # --- things --------------------------------------------------------------------------------------------------

    def drop(self, who: str, what: str) -> None:
        stage_things.drop(self, who, what)

    def pick_up(self, who: str, ground_id: str) -> None:
        stage_things.pick_up(self, who, ground_id)

    def give(self, item: str, frm: str, to: str) -> None:
        stage_things.give(self, item, frm, to)

    def steal(self, who: str, target: str, item: str | None = None) -> dict:  # game/table/stage_steal.py
        return stage_steal.steal(self, who, target, item)

    def spawn(self, kind: str, name: str, near: str, side: str, holds: str | None = None) -> str:
        return stage_things.spawn(self, kind, name, near, side, holds)

    def gear(self, who: str, do: str, item: str, slot: str | None = None) -> None:
        """A hero equips, stows or drops a thing (game/table/stage_gear.py): the equip or drop cue."""
        stage_gear.gear(self, who, do, item, slot)

    # --- the party -----------------------------------------------------------------------------------------------

    def join_party(self, who: str) -> None:
        fig = self.figure(who)
        if fig.side == "hero":
            raise Refused(f"{fig.name} is a hero: heroes are the party already.")
        if self.game.fight is not None and who in self.game.fight.order:
            raise Refused(f"{fig.name} is in the fight.")
        fig.follows = "party"
        if fig.side in ("foe", "neutral"):
            fig.side = "friend"
        self.cue("join_party", who=who, side=fig.side)

    def leave_party(self, who: str) -> None:
        fig = self.figure(who)
        if fig.follows != "party":
            raise Refused(f"{fig.name} does not follow the party.")
        fig.follows = None
        self.cue("leave_party", who=who)

    # --- the fight -----------------------------------------------------------------------------------------------

    def start_fight(self, foes, opener: str | None = None, first=(), surprised=()) -> None:
        """A fight on the party's zone: every standing hero there and the named foes; those in `first` (they saw a
        hero) act first; those `surprised` roll initiative with disadvantage (the turn cue's notes say so)."""
        notes: list[str] = []
        started = fight.start(self.game, self.content, list(foes), self.rng, opener, tuple(first), notes, surprised)
        refuse_if(started)
        for fid in started.order:
            key = watch.key_of(self.game.figures[fid])
            if key and fid not in [h.id for h in self.game.heroes()] and key not in self.game.noticed:
                self.game.noticed.append(key)
        self.cue("turn", who=started.current, **({"notes": notes} if notes else {}))

    def end_turn(self, say: bool = True) -> list[str]:
        """The next fighter's turn; when nobody can act, the fight is over. Returns the names of the down figures
        whose turn was passed over; with `say=False` the caller tells them (a creature run, in its one tell)."""
        if self.game.fight is None:
            raise Refused("There is no fight on.")
        passed: list[str] = []
        nxt = fight.end_turn(self.game, passed)
        names = [self.game.figures[fid].name for fid in dict.fromkeys(passed)]
        for name in names if say else []:  # play-3 hand [212]: a down hero's turn passed with no sign
            self.line("narrator", defeat.words(defeat.mode(self.content))["down_turn"].format(name=name))
        if nxt is None:
            self.finish_fight()
        else:
            self.cue("turn", who=nxt.id)
        return names

    def finish_fight(self, refuge: bool = False) -> None:
        """`refuge`: a beaten party is carried to the act's refuge (game/table/refuge.py): its heroes come round at
        1 HP and no rematch is recorded."""
        if self.game.fight is None:
            raise Refused("There is no fight on.")
        here = {f.id for f in self.game.here()}

        def risen(fig, gained) -> None:  # whoever comes round gets up on the board, one in each cue
            if fig.id in here:
                self.cue("rise", who=fig.id, amount=gained)

        found = ammo.recover(self.game, self.content)  # half the arrows shot are found again
        fight.finish(self.game, risen, refuge=refuge)
        spell_effects.expire(self.game, self.content, "fight")  # a spell of a minute or ten ends with the fight
        self.record("state", what="fight_over", **({"notes": found} if found else {}))  # the quiet beat

    # --- cutscenes -----------------------------------------------------------------------------------------------

    def cutscene(self, on: bool, cs: Cutscene) -> None:
        if on:
            self.game.cutscene = cs.id
            backdrop = cs.backdrop if cs.backdrop.startswith("/") else f"/{cs.backdrop}"
            self.record("cutscene", on=True, id=cs.id, title=cs.title, backdrop=backdrop)
            return
        self.game.cutscene = None
        if cs.id not in self.game.played:
            self.game.played.append(cs.id)
        self.record("cutscene", on=False, id=cs.id)
