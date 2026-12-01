"""The creature-turn ask names what each blow is made with (play-2 finding 17: Gorp's claws were told as his ladle)."""

from game.table.telling import creature_turns


def test_the_creature_turn_ask_says_a_blow_is_made_with_what_its_fact_names():
    ask = creature_turns(["Gorp's claws hit Roman for 2 damage."])
    assert "Gorp's claws hit Roman" in ask
    assert "claws are claws" in ask


def test_a_fight_that_starts_asks_for_no_question_or_offer():
    # play-3 hand [51]: "Unless you have a better offer, this pie is a strategic asset!", then Nib attacked at once
    from game.table import telling

    ask, _ = telling.noticed(["Nib", "Gorp"], "Roman", talks=False)
    assert "no question" in ask and "offer" in ask


def test_a_fight_the_creatures_open_asks_for_no_question_or_offer_and_tells_the_start_first():
    # the lead's run [132]-[135]: the notice is told with the first blows, in one ask
    from game.table import telling

    fact, plain = telling.opened(["Nib", "Gorp"], "Nina")
    ask = creature_turns([fact, "Gorp's claws missed Nina."], opened=True)
    assert ask.index("Nib and Gorp noticed Nina") < ask.index("Gorp's claws missed Nina")
    assert "first fact is how the fight began" in ask
    assert "no question" in ask and "offer" in ask
    assert plain == "Nib and Gorp spot Nina. A fight!"


def test_a_fight_that_starts_on_a_heroes_turn_tells_no_blow():
    # the lead's run [134]-[135]: "They strike at once" was told as a hit and Nina down before any die
    from game.table import telling

    ask, plain = telling.noticed(["Gorp"], "Nina", talks=False)
    assert "strike at once" not in ask and "before the blows" not in ask
    assert "Nobody has struck yet" in ask
    assert "no blow, no hit, no miss and nobody down" in ask
    assert plain == ["Gorp spot Nina. A fight!"]


def test_creature_turns_with_no_opening_are_told_as_before():
    ask = creature_turns(["Gorp's claws hit Roman for 2 damage."])
    assert ask.startswith("These creature turns just happened")
    assert "how the fight began" not in ask
