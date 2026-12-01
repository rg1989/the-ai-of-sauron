"""A fight won by the hero's own words (play-3 slice [177]-[185]): the reply already told the catch, so the aftermath
ask does not have it told again; it asks for one line that ends on a choice."""

from game.state.model import Fight
from tests.table.tables import HOST, Echo, close, do, make_table, reply, say
from tests.table.test_director import in_play

CAUGHT = reply(
    say("gorp", "Plan, plan! Oh no."),
    do("catch", who="gorp", how="trick"),
    say("narrator", "Gorp drops his pie and bursts into pages."),
    uses_action=True,
)


def test_a_fight_won_by_words_is_not_told_twice(tmp_path):
    brain = Echo(when={"Nib's plan": CAUGHT})
    table = make_table(tmp_path, brain=brain)
    try:
        in_play(table)
        table.game.figures["nib"].status = "caught"
        table.game.fight = Fight(order=["roman", "gorp", "nina"], move_left=7)
        table.command(HOST, "say", {"seat": 1, "text": "So Nib's plan is the well, Gorp?"})
        assert table.idle(10)
        assert table.game.fight is None
        after = [user for _, user in brain.calls if "The fight is over." in user]
        assert len(after) == 1
        assert "already told" in after[0] and "one short line" in after[0]
    finally:
        close(table)


def test_a_fight_won_by_a_blow_still_gets_its_aftermath(tmp_path):
    from game.table import telling

    ask, plain = telling.aftermath(["Nib was caught: its page is home."])
    assert "two short lines" in ask and "already told" not in ask
