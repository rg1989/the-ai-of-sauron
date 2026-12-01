"""The content check of the act's rules (package C; LESSONS R7: a new kind of content comes with its check):
game/content/check_defeat.py, check_quests.py, check_progress.py, check_refuge.py and the quest milestone of
check_levels.py. Each test changes one thing of the real act and looks for its one problem; the real act is sound."""

from dataclasses import replace

from game.content import check_defeat, check_levels, check_progress, check_quests, check_refuge
from tests.table.act_rules import act_content, slay_content
from tests.table.real_world import real_content

QUEST = {"id": "q", "name": "Q", "summary": "A quest.", "giver": None, "hidden": False}
TOLD = {**QUEST, "id": "told", "done": {"told": True}}


def with_quests(*quests):
    return act_content(quests=(*real_content().act.quests, *quests))


def test_the_real_act_has_no_problem_of_these_rules():
    content = real_content()
    for check in (check_defeat, check_quests, check_progress, check_refuge, check_levels):
        assert check.problems(content) == [], check.__name__


# --- defeat ---------------------------------------------------------------------------------------------------


def test_defeat_is_one_of_the_two_words():
    assert check_defeat.problems(act_content(defeat="kill")) == [
        'act runaway-bestiary: defeat is "catch" or "slay", not \'kill\''
    ]
    assert check_defeat.problems(slay_content()) == []


def test_a_slay_act_says_nothing_of_pages_in_its_house_rules():
    found = check_defeat.problems(act_content(defeat="slay"))  # the Dappled Downs' rules speak of pages
    assert found and all("house rule" in p and "page" in p for p in found)


# --- quests that finish ------------------------------------------------------------------------------------------


def test_a_sound_done_rule_of_each_kind_passes():
    content = with_quests(
        {**QUEST, "id": "a", "done": {"gone": ["nib", "kobold"]}},
        {**QUEST, "id": "b", "done": {"enter": "underburrow"}},
        {**QUEST, "id": "c", "done": {"holds": ["pie"]}},
        {**QUEST, "id": "d", "done": {"quests": ["a", "b"]}},
        TOLD,
    )
    assert check_quests.problems(content) == []


def test_a_done_rule_is_one_known_kind():
    assert (
        "done is one of gone, enter, holds, quests, unlocked, told"
        in check_quests.problems(with_quests({**QUEST, "done": {"win": True}}))[0]
    )
    assert "done is one of" in check_quests.problems(with_quests({**QUEST, "done": {"told": True, "enter": "x"}}))[0]


def test_a_done_rule_names_things_that_exist():
    def one(done):
        return check_quests.problems(with_quests({**QUEST, "done": done}))

    assert "maple is no creature the act places nor a kind it can spawn" in one({"gone": ["maple"]})[0]
    assert "mimic" not in "".join(one({"gone": ["mimic"]}))  # a kind the act places
    assert "glimmerwood is no built zone of the act" in one({"enter": "glimmerwood"})[0]
    assert "dragon-egg is no item of the catalogue" in one({"holds": ["dragon-egg"]})[0]
    assert "nope is no other quest of the act" in one({"quests": ["nope"]})[0]
    assert "q is no other quest of the act" in one({"quests": ["q"]})[0]
    assert "told is true" in one({"told": "yes"})[0]
    assert "a list of at least one" in one({"gone": []})[0]


# --- progress: zones, milestones, cutscenes ------------------------------------------------------------------------


def test_a_zone_opens_at_the_start_by_pages_a_zone_entered_or_a_quest_done():
    def opens(value):
        zones = (*real_content().act.zones, {"zone": "moon", "opens": value, "built": False})
        return check_progress.problems(act_content(quests=(*real_content().act.quests, TOLD), zones=zones))

    assert opens({"quest": "told"}) == [] and opens({"enter": "underburrow"}) == [] and opens({"pages": 3}) == []
    assert opens({"quest": "nope"}) == ["act runaway-bestiary: zone moon opens by quest nope: no quest of the act"]
    assert "give start, pages, enter or quest" in opens({"dawn": 1})[0]
    assert "give start, pages, enter or quest" in opens({"pages": 1, "quest": "told"})[0]


def test_a_cutscene_when_names_a_known_trigger_and_things_that_exist():
    scene = real_content().act.cutscenes[0]

    def when(value):
        scenes = (replace(scene, when=value),)
        return check_progress.problems(act_content(quests=(*real_content().act.quests, TOLD), cutscenes=scenes))

    assert when({"quest": "told", "meet": "maple"}) == []
    assert "quest nope: no quest of the act" in when({"quest": "nope"})[0]
    assert "dusk is no trigger" in when({"dusk": True})[0]
    assert "meet nobody: no person of the act" in when({"meet": "nobody"})[0]


def test_a_milestone_may_be_a_quest_of_the_act():
    content = act_content(quests=(*real_content().act.quests, TOLD), levels=({"level": 2, "quest": "told"},))
    assert check_levels.problems(content) == []
    content = act_content(levels=({"level": 2, "quest": "nope"},))
    assert "nope is no quest of the act" in check_levels.problems(content)[0]


# --- the refuge -------------------------------------------------------------------------------------------------


def refuge(**changes):
    return act_content(refuge={"zone": "thimblewick", "place": "The Inkwell Tower", "line": "You wake.", **changes})


def test_a_sound_refuge_passes():
    assert check_refuge.problems(refuge()) == []
    assert check_refuge.problems(refuge(place="the bloomfest square")) == []  # any case


def test_a_refuge_names_a_built_zone_open_at_the_start_and_one_of_its_places():
    assert "zone moon is no built zone of the act" in check_refuge.problems(refuge(zone="moon"))[0]
    assert "no place 'The Moon'" in check_refuge.problems(refuge(place="The Moon"))[0]
    assert "a line for the DM" in check_refuge.problems(refuge(line=""))[0]
    zones = tuple({**z, "opens": {"pages": 1}} if z["zone"] == "underburrow" else z for z in real_content().act.zones)
    grotto = {"zone": "underburrow", "place": "The Crystal Grotto", "line": "You wake."}
    assert "does not open at the start" in check_refuge.problems(act_content(refuge=grotto, zones=zones))[0]


def test_a_refuge_has_free_squares_for_four_heroes_near_its_place():
    zone = real_content().zones["thimblewick"]
    walled = replace(zone, legend={char: "wall" for char in set("".join(zone.rows))})
    content = replace(refuge(), zones={**real_content().zones, "thimblewick": walled})
    found = check_refuge.problems(content)
    assert found and "free squares for 4 heroes" in found[0]
