"""How people feel about the party (docs/decisions.md section 5): after a player_says answer the people who spoke in
it or whom the player's words name are asked, one score each; a view moves one step at most (null counts as 2)."""

from game.table.feelings import CRITERIA
from tests.table.sorting_tables import BY_MAPLE, OTHER, Sorts, close, heard, says, score, sorting_table
from tests.table.tables import Echo, reply, say


def maple_says(*lines) -> Echo:
    return Echo(reply(*[say("maple", text, "warm") for text in lines]))


def feels_beats(beats) -> list[dict]:
    return [b for b in beats if b["kind"] == "state" and b.get("what") == "feels"]


def test_a_person_who_spoke_in_the_answer_is_asked_and_moves_one_step(tmp_path):
    decider = Sorts(OTHER, then=[{"maple": score(3.6)}])
    table, _, q = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=maple_says("Oh, hello dears!"))
    try:
        says(table, "Good morning! Your bread smells wonderful.")
        model, state, questions = decider.calls[1]
        assert model == "clef"
        assert list(questions) == ["maple"]
        assert questions["maple"]["type"] == "score"
        assert questions["maple"]["criteria"] == CRITERIA
        assert "Your bread smells wonderful" in state and "Oh, hello dears!" in state
        assert table.game.figures["maple"].feels == 3  # null counts as 2: one step up, not straight to 4
        beat = feels_beats(heard(q))
        assert beat and beat[0]["who"] == "maple" and beat[0]["feels"] == 3
        snap = next(f for f in beat[0]["state"]["figures"] if f["id"] == "maple")
        assert snap["feels"] == 3
    finally:
        close(table)


def test_a_person_the_players_words_name_is_asked_though_only_the_narrator_answers(tmp_path):
    decider = Sorts(OTHER, then=[{"maple": score(1.0)}])
    table, _, _ = sorting_table(tmp_path, decider, heroes=BY_MAPLE)
    try:
        says(table, "I tell Maple her pies are dry")
        assert list(decider.calls[1][2]) == ["maple"]
        assert table.game.figures["maple"].feels == 1
    finally:
        close(table)


def test_one_sentence_never_turns_hate_into_love(tmp_path):
    decider = Sorts(OTHER, then=[{"maple": score(4.0)}])
    table, _, _ = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=maple_says("Hmph. Well. Thank you."))
    try:
        table.game.figures["maple"].feels = 0
        says(table, "Maple, you are the finest baker in the land")
        assert table.game.figures["maple"].feels == 1
    finally:
        close(table)


def test_no_change_no_beat_and_heroes_and_the_narrator_are_never_asked(tmp_path):
    decider = Sorts(OTHER, then=[{"maple": score(3.2)}])
    table, _, q = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=maple_says("Hello again."))
    try:
        table.game.figures["maple"].feels = 3
        says(table, "Hello Maple, Nina says hello too")
        assert list(decider.calls[1][2]) == ["maple"]  # not Nina, not Roman
        assert table.game.figures["maple"].feels == 3
        assert feels_beats(heard(q)) == []
    finally:
        close(table)


def test_nobody_speaking_or_named_means_no_feelings_ask(tmp_path):
    decider = Sorts(OTHER)
    table, _, _ = sorting_table(tmp_path, decider, heroes=BY_MAPLE)
    try:
        says(table, "I look up at the sky")
        assert len(decider.calls) == 1  # the sorting ask only
    finally:
        close(table)


def test_a_failed_ask_changes_nothing(tmp_path):
    decider = Sorts(OTHER)  # nothing scripted after the sorting: the feelings ask is None
    table, _, q = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=maple_says("Hello!"))
    try:
        says(table, "Hello Maple")
        assert len(decider.calls) == 2
        assert table.game.figures["maple"].feels is None
        assert feels_beats(heard(q)) == []
    finally:
        close(table)


def test_a_first_view_of_neutral_is_still_a_view(tmp_path):
    decider = Sorts(OTHER, then=[{"maple": score(2.2)}])
    table, _, q = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=maple_says("Mm."))
    try:
        says(table, "Hello Maple")
        assert table.game.figures["maple"].feels == 2
        assert feels_beats(heard(q))
    finally:
        close(table)
