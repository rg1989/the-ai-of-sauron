"""Spells in a DM answer, from the real hero sheets (docs/heroes.md section 5): Roman's magic missile (a level 1
slot, always hits) and Nina's healing word (a bonus action and a slot, wakes a down hero)."""

from game.dm.fake import FakeBrain
from game.dm.turn import answer
from game.rules import features
from tests.dm.test_turn import ROMAN_FIRST, do, reply, say
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_stage


def test_the_heroes_cast_their_prepared_spells():
    stage = real_stage()
    roman = {a.id: a for a in stage.game.figures["roman"].attacks}
    nina = {a.id: a for a in stage.game.figures["nina"].attacks}
    missile, word = roman["magic-missile"], nina["healing-word"]
    assert (missile.roll, missile.damage, missile.range, missile.level) == ("auto", "3d4+3", 24, 1)
    assert (word.roll, word.damage, word.range, word.bonus) == ("heal", "2d4+3", 12, True)
    assert missile.use == word.use == "spell"


def test_magic_missile_always_hits_and_counts_a_use():
    stage = real_stage(Dice(*ROMAN_FIRST, 1, 2, 3))
    brain = FakeBrain(reply(do("attack", by="roman", target="gorp", attack="magic-missile")))
    out = answer(stage, real_content(), brain, "roman", "Magic missile at Gorp!")
    assert kinds_of(out.events) == ["turn", "roll", "attack", "hit", "drop", "burst"]
    assert out.events[1]["what"] == "damage" and out.events[1]["total"] == 9
    assert stage.game.sheets["roman"]["spent"]["slots"] == {"1": 1}
    snap_roman = next(f for f in out.events[-1]["state"]["figures"] if f["id"] == "roman")
    assert next(a for a in snap_roman["attacks"] if a["id"] == "magic-missile")["left"] == 1


def test_a_spent_magic_missile_is_refused_and_the_repair_casts_fire_bolt():
    # the fire bolt at disadvantage (Gorp beside Roman): 15 and 4, a 4 + 5 hits AC 7; then its damage die
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 4, 3))
    features.own(stage.game, real_content(), "roman")["spent"] = {"slots": {"1": 2}}
    brain = FakeBrain(
        reply(do("attack", by="roman", target="gorp", attack="magic-missile")),
        reply(do("attack", by="roman", target="gorp", attack="fire-bolt")),
    )
    out = answer(stage, real_content(), brain, "roman", "Magic missile at Gorp!")
    assert "Roman has no spell slot left for Magic Missile" in brain.calls[1][1]
    assert out.events[1]["label"] == "Roman casts fire bolt at Gorp"


def test_healing_word_wakes_a_down_hero():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.figures["roman"].hp = 0
    stage.game.figures["roman"].down = True
    brain = FakeBrain(
        reply(do("attack", by="nina", target="roman", attack="healing-word"), say("narrator", "Roman blinks awake."))
    )
    out = answer(stage, real_content(), brain, "nina", "Healing word on Roman!")
    assert kinds_of(out.events) == ["roll", "attack", "heal", "line"]
    assert stage.game.figures["roman"].down is False and stage.game.figures["roman"].hp == 8
    assert stage.game.sheets["nina"]["spent"]["slots"] == {"1": 1}
    assert stage.game.fight.bonus_used and not stage.game.fight.action_used  # healing word is a bonus action


# fix-3 s1 (live, after the lint for a down hero): Roman at 5 of 9, Nina "I cast healing word on Roman."; the reply
# had no attack step and said "the scratches on his hand close up". A heal told with no heal done is refused, the
# repair casts it.
def test_a_heal_told_with_no_heal_step_is_refused_and_the_repair_casts_it():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.figures["roman"].hp = 5
    told = say("narrator", "Golden light settles over Roman, and the scratches on his hand close up.")
    brain = FakeBrain(
        reply(told),
        reply(do("attack", by="nina", target="roman", attack="healing-word"), told),
    )
    out = answer(stage, real_content(), brain, "nina", "I cast healing word on Roman.")
    assert "was not healed" in brain.calls[1][1]
    assert "heal" in kinds_of(out.events) and stage.game.figures["roman"].hp > 5


def test_an_engine_ask_may_tell_the_heal_the_engine_did():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    brain = FakeBrain(reply(say("narrator", "Seven warm notes of healing hum through Roman, and his scratches close.")))
    out = answer(stage, real_content(), brain, None, None, "Nina's healing word healed Roman. Tell it.")
    assert [e["text"] for e in out.events if e["kind"] == "line"] and len(brain.calls) == 1


# fix-3 s2 (live): after the heal lint the repair said only "Nina's lute hums a soft golden chord toward Roman!", used
# the action and ended the turn: no heal again. A spell of the hero's own named with its target, on the hero's turn,
# with no attack step in the reply: the repair is told the exact step to send.
def test_a_named_spell_at_a_named_figure_with_no_attack_step_is_repaired_with_the_step():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    stage.game.figures["roman"].hp = 5
    brain = FakeBrain(
        reply(say("narrator", "Nina's lute hums a soft golden chord toward Roman!"), uses_action=True),
        reply(do("attack", by="nina", target="roman", attack="healing-word"), say("narrator", "Roman perks up.")),
    )
    out = answer(stage, real_content(), brain, "nina", "I cast healing word on Roman.")
    assert '"attack": "healing-word"' in brain.calls[1][1] and '"target": "roman"' in brain.calls[1][1]
    assert stage.game.figures["roman"].hp > 5 and "heal" in kinds_of(out.events)


def test_a_spell_only_asked_about_needs_no_attack_step():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    brain = FakeBrain(reply(say("narrator", "It would reach him, yes.")))
    answer(stage, real_content(), brain, "nina", "Can healing word reach Roman from here?")
    assert len(brain.calls) == 1


def test_the_missed_spell_step_is_asked_for_beside_a_refused_heal_line():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    stage.game.figures["roman"].hp = 5
    brain = FakeBrain(
        reply(say("narrator", "Golden light stitches Roman's scratches closed."), uses_action=True),
        reply(do("attack", by="nina", target="roman", attack="healing-word"), say("narrator", "Roman perks up.")),
    )
    answer(stage, real_content(), brain, "nina", "I cast healing word on Roman.")
    assert "was not healed" in brain.calls[1][1] and '"attack": "healing-word"' in brain.calls[1][1]


# join review g2 hand 15 (live): "I cast healing word on myself." named no figure, so no step was asked for; the
# heal lines were dropped, the action spent, Nina stayed at 1 HP. A heal on "myself" is the hero's own.
def test_a_heal_on_myself_is_repaired_with_the_step_on_the_hero():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    stage.game.figures["nina"].hp = 1
    brain = FakeBrain(
        reply(say("narrator", "Warm light gathers around Nina."), uses_action=True),
        reply(do("attack", by="nina", target="nina", attack="healing-word"), say("narrator", "Nina stands taller.")),
    )
    out = answer(stage, real_content(), brain, "nina", "I cast healing word on myself.")
    assert '"target": "nina"' in brain.calls[1][1]
    assert stage.game.figures["nina"].hp > 1 and "heal" in kinds_of(out.events)


def test_a_blow_at_myself_is_not_asked_for():
    stage = real_stage(Dice(*ROMAN_FIRST, 1, 2, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("roman")
    brain = FakeBrain(reply(say("narrator", "Roman thinks better of it."), uses_action=True))
    answer(stage, real_content(), brain, "roman", "I cast fire bolt at myself.")
    assert len(brain.calls) == 1
