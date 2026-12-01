"""Chats with words (docs/decisions.md section 2a): short written exchanges, picked by the decider, played by the
`chat` cue over both speakers; never voiced, never offered again within ten minutes, never without a partner."""

from game.decide.fake import FakeDecider
from game.rules.grid import facing, parse_cell
from game.table import life_chats
from tests.table.life_tables import SQUARE, WELL_LANE_NORTH, choice, cues, life_table
from tests.table.real_world import real_content
from tests.table.tables import close

PEOPLE = real_content().act.people


def chat_options(questions: dict, who: str) -> dict:
    """Option id -> words of the chat options a question offers."""
    criteria = questions[who]["criteria"]
    return {option: words for option, words in criteria.items() if words.startswith("chat with ")}


def rounds(fake) -> list[dict]:
    """The questions of each round's first ask (a round with an invite asks the partner again)."""
    return [questions for _, _, questions in fake.calls if not any(q.endswith(".reply") for q in questions)]


def first_chat(questions: dict, who: str) -> str:
    return next(iter(chat_options(questions, who)))


def test_an_exchange_is_offered_with_its_partner_near_and_seen(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        offered = chat_options(fake.calls[0][2], "nib")
        first = PEOPLE["nib"].chats[0]["lines"][0]
        assert f"chat with Gorp: '{first}'" in offered.values()
        assert 1 <= len(offered) <= life_chats.OFFERED
        assert not [q for q in fake.calls[0][2] if q.endswith(".mood")]  # no mood question any more
    finally:
        close(table)


def test_no_exchange_when_the_partner_is_too_far_or_out_of_sight(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        with table.lock:
            table.game.figures["gorp"].cell = parse_cell("Q24")  # 6 squares from Nib
        table.life.round()
        assert chat_options(fake.calls[0][2], "nib") == {}
        table.clock.advance(50)
        with table.lock:
            table.game.figures["gorp"].cell = parse_cell("M24")
            table.game.figures["gorp"].status = "gone"  # not on the board: not living, not seen
        table.life.round()
        assert chat_options(fake.calls[1][2], "nib") == {}
    finally:
        close(table)


def test_the_pick_plays_the_chat_with_its_lines_over_both_speakers(tmp_path):
    fake = FakeDecider()
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        with table.lock:
            plan = table.life.prepare()
        option = first_chat(plan.questions, "nib")
        index = int(option[1:])
        exchange = plan.options["nib"][index]
        assert table.life.apply(plan, {"nib": choice(option), "gorp": choice("a0")})
        (chat,) = cues(screens)
        assert chat == {**chat, "cue": "chat", "who": "nib", "with": "gorp", "ambient": True}
        assert chat["lines"] == list(exchange.lines) and "mood" not in chat
        nib, gorp = table.game.figures["nib"], table.game.figures["gorp"]
        assert nib.facing == facing(nib.cell, gorp.cell) and gorp.facing == facing(gorp.cell, nib.cell)
        assert "line" not in {b["kind"] for b in screens.beats["host"]}  # written, never voiced
        assert table.life.until["gorp"] >= table.clock() + life_chats.chat_seconds(exchange.lines)
    finally:
        close(table)


def test_an_exchange_is_not_offered_again_within_ten_minutes(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        with table.lock:
            plan = table.life.prepare()
        option = first_chat(plan.questions, "nib")
        played = plan.questions["nib"]["criteria"][option]
        table.life.apply(plan, {"nib": choice(option), "gorp": choice("a0")})
        table.clock.advance(50)
        table.life.round()
        assert played not in chat_options(rounds(fake)[-1], "nib").values()
        table.clock.advance(life_chats.AGAIN)
        table.life.round()
        assert played in chat_options(rounds(fake)[-1], "nib").values()
    finally:
        close(table)


def test_an_anyone_exchange_fits_a_townsperson_near_but_not_a_foe(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, SQUARE)
    try:
        with table.lock:
            table.game.figures["maple"].cell = parse_cell("W18")
        table.life.round()
        offered = chat_options(fake.calls[0][2], "mayor")
        assert offered and all(words.startswith("chat with Maple Crumbsworth: '") for words in offered.values())
        table.clock.advance(50)
        with table.lock:
            table.game.figures["maple"].cell = parse_cell("X24")
            table.game.figures["nib"].cell = parse_cell("W18")  # a pie thief: the Mayor does not chat with him
        table.life.round()
        assert chat_options(rounds(fake)[-1], "mayor") == {}
    finally:
        close(table)


def test_a_figure_with_no_fitting_exchange_has_no_chat_option(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, ({"roman": "AK16", "nina": "AL16"}, "AK17"))
    try:
        with table.lock:
            table.game.figures["maple"].cell = parse_cell("AO17")  # beside Sprocket, who has no exchanges
        table.life.round()
        questions = fake.calls[0][2]
        assert chat_options(questions, "sprocket") == {}
    finally:
        close(table)


def test_a_chat_lasts_by_the_length_of_its_lines():
    short = life_chats.chat_seconds(["Hm.", "Hm."])
    long = life_chats.chat_seconds(["x" * 60, "y" * 60, "z" * 60, "w" * 60])
    assert 3 <= short < long <= 22
