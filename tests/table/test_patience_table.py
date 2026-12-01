"""The DM's patience at a real table (docs/notes/patience-design.md): a player's own line is judged before the DM
answers it; the count of that player moves, a change of mood is a quiet `mood` beat and every snapshot's seat shows
it; the DM is told; a fed-up player's crude line lands a mishap with its note; a good line cools the count; the other
player is never touched; a walk is never judged; with no decider nothing changes."""

from game.dm import prompt_patience
from tests.table.sorting_tables import OTHER, WALK, Sorts, close, heard, says, sorting_table

STATUE = "The statue of Thimble the First"  # a place of Thimblewick (tests/table/test_sorting.py)
CRUDE = "I fart loudly at the kobolds and demand they call me Emperor Pudding"


def beats_of(q, what: str) -> list[dict]:
    return [b for b in heard(q) if b["kind"] == "state" and b.get("what") == what]


def last_prompt(brain) -> str:
    return brain.calls[-1][1]


def seat_moods(table) -> list[str]:
    with table.lock:
        return [seat["mood"] for seat in table.view(table.game)["seats"]]


def test_a_crude_line_moves_its_players_mood_and_the_dm_is_told(tmp_path):
    decider = Sorts(OTHER, fooling=[2.0])
    table, brain, q = sorting_table(tmp_path, decider)
    try:
        says(table, CRUDE)
        assert len(decider.judged) == 1 and CRUDE in decider.judged[0][1]
        assert table.game.patience == {"roman": 2}
        mood = beats_of(q, "mood")
        assert [(b["hero"], b["mood"]) for b in mood] == [("roman", "amused")]
        assert [s["mood"] for s in mood[0]["state"]["seats"]] == ["amused", "calm"]
        assert "PATIENCE with Roman's player: you are amused." in last_prompt(brain)
        assert prompt_patience.RULES["amused"] in last_prompt(brain)
        assert seat_moods(table) == ["amused", "calm"]
    finally:
        close(table)


def test_a_line_that_plays_the_story_cools_the_count(tmp_path):
    decider = Sorts(OTHER, fooling=[0.0])
    table, brain, q = sorting_table(tmp_path, decider)
    try:
        table.game.patience = {"roman": 4}
        says(table, "I ask Folio which way the thieves ran")
        assert table.game.patience == {"roman": 2}
        assert [b["mood"] for b in beats_of(q, "mood")] == ["amused"]
        assert prompt_patience.EASING in last_prompt(brain)
    finally:
        close(table)


def test_a_fed_up_players_crude_line_lands_a_mishap_and_the_count_drops(tmp_path):
    decider = Sorts(OTHER, fooling=[2.0])
    table, brain, q = sorting_table(tmp_path, decider)
    try:
        table.game.patience = {"roman": 9}
        says(table, CRUDE)
        beats = heard(q)
        mishap = [b for b in beats if b["kind"] == "state" and b.get("what") == "mishap"]
        assert len(mishap) == 1 and mishap[0]["hero"] == "roman" and mishap[0]["mishap"] == "cold"
        assert mishap[0]["notes"] == ["Roman's mishap: the people here think less of the party"]
        assert table.game.patience == {"roman": 8} and table.game.mishaps == {"roman": 1}
        assert "MISHAP" in last_prompt(brain) and prompt_patience.TELLS["cold"] in last_prompt(brain)
        line = next(b for b in beats if b["kind"] == "line" and b["by"] != "roman")  # the DM's, not the player's
        assert beats.index(mishap[0]) < beats.index(line)  # done first, then told
    finally:
        close(table)


def test_only_the_speakers_player_is_judged_and_told(tmp_path):
    decider = Sorts(OTHER, fooling=[0.0])
    table, brain, _ = sorting_table(tmp_path, decider)
    try:
        table.game.patience = {"roman": 7}
        says(table, "I look for tracks by the well", seat=2)
        assert table.game.patience == {"roman": 7}
        assert "PATIENCE" not in last_prompt(brain)
        assert seat_moods(table) == ["angry", "calm"]
    finally:
        close(table)


def test_a_sorted_walk_is_never_judged(tmp_path):
    decider = Sorts(WALK, STATUE, fooling=[3.0])
    table, _, _ = sorting_table(tmp_path, decider)
    try:
        says(table, "I walk to the statue")
        assert len(decider.calls) == 1 and table.game.patience == {}
    finally:
        close(table)


def test_with_no_decider_nothing_changes(tmp_path):
    table, brain, q = sorting_table(tmp_path, None)
    try:
        says(table, CRUDE)
        assert table.game.patience == {} and beats_of(q, "mood") == []
        assert "PATIENCE" not in last_prompt(brain)
    finally:
        close(table)


def test_at_anything_goes_a_crude_line_is_not_judged_and_the_player_calms(tmp_path):
    """The owner, 2026-11-23: at the top of Permissiveness the DM's patience is off (game/rules/style.py)."""
    decider = Sorts(OTHER, fooling=[3.0])
    table, brain, _ = sorting_table(tmp_path, decider)
    try:
        table.game.style["permissive"] = 4
        table.game.patience = {"roman": 6}
        says(table, CRUDE)
        assert decider.judged == [] and table.game.patience == {}
        assert "PATIENCE" not in last_prompt(brain)
    finally:
        close(table)
