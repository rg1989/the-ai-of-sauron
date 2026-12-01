"""Wave 3 regressions: prompt_people prioritization, board_text voice_of, tidy abbreviations,
mute creature_turns, ambient life LOS/quest-gating/grim tone, romance limit_until, and campaign fixes."""

from dataclasses import replace
from pathlib import Path

from game.content.load import load
from game.dm import board_text, prompt_people, tidy
from game.rules import armed, doors
from game.state.model import Held, Seat
from game.table import life_chats, life_options, romance_pace, setup, telling
from tests.dm.fixtures import CONTENT, PEOPLE, make_game

ROOT = Path("content")


def _karnholt_game(content):
    game = setup.new_game(content, "g-test", "multiplayer")
    game.seats = [Seat(1, "roman", "host", "Roman")]
    setup.begin(game, content)
    return game


def test_prompt_people_prioritizes_addressed_npc_even_past_eight_squares():
    game = make_game()
    game.figures["quillfeather"].cell = (0, 0)  # 15 squares away, still in sight
    cast = {**CONTENT.act.people, "quillfeather": replace(PEOPLE["quillfeather"], knows=("Old ink lore.",))}
    content = replace(CONTENT, act=replace(CONTENT.act, brief="near", people=cast))
    plain = prompt_people.part(game, content)
    assert "quillfeather" not in plain
    addressed = prompt_people.part(game, content, ("roman", "Professor Quillfeather, what happened?"))
    assert "quillfeather" in addressed
    assert addressed.index("quillfeather") < addressed.index("folio")


def test_board_text_marks_mute_and_few_word_creatures():
    content = load(ROOT, "karnholt-vale", "the-invitation")
    game = _karnholt_game(content)
    game.zone = "churchyard"
    wolf = game.figures["wolf-grey"]
    hero = game.figures["roman"]
    hero.zone = "churchyard"
    hero.cell = (wolf.cell[0], wolf.cell[1] + 1)
    text = board_text.board_text(game, content)
    assert "mute (no words)" in text


def test_tidy_keeps_honorific_abbreviations_before_trailing_dash():
    assert tidy.tidy("Ask Dr. Vance about the lock —") == "Ask Dr. Vance about the lock."
    assert tidy.tidy("The door is shut. Ask Prof. Quillfeather —") == "The door is shut."


def test_creature_turns_suppresses_talk_note_when_all_creatures_are_mute():
    loud = telling.creature_turns(["Nib clawed Roman."], any_talks=True)
    mute = telling.creature_turns(["The grey wolf bit Roman."], any_talks=False)
    assert "own talk is allowed" in loud
    assert "own talk is allowed" not in mute
    assert "no words" in mute


def test_life_chats_quest_gate_and_grim_idle_emote():
    content = load(ROOT, "karnholt-vale", "the-invitation")
    game = _karnholt_game(content)
    marta = game.figures["marta"]
    dorka = game.figures["dorka"]
    dorka.cell = (marta.cell[0] - 1, marta.cell[1])
    assert life_chats.exchanges(marta, content, [dorka], game=game)
    game.quests["who-rose"] = "done"
    assert life_chats.exchanges(marta, content, [dorka], game=game) == []

    henrik = game.figures["henrik"]
    opts = life_options.options_of(henrik, content, henrik.cell, [])
    assert all(a.emote != "laugh" for a in opts)
    assert any(a.words == "watch silently" for a in opts)


def test_romance_limit_until_lifts_ilona_cap_after_varga_crypt():
    content = load(ROOT, "karnholt-vale", "the-invitation")
    game = _karnholt_game(content)
    assert romance_pace.why_not(game, content, "roman", "ilona", "lover", True) is not None
    game.quests["varga-crypt"] = "done"
    assert romance_pace.why_not(game, content, "roman", "ilona", "lover", True) is None


def test_campaign_progression_fixes_on_real_content():
    dd = load(ROOT, "dappled-downs", "runaway-bestiary")
    assert dd.act.brief == "near"
    toll = doors.find(dd.zones["underburrow"], "X20")
    assert toll is not None and toll.opens and set(toll.kept_by) == {"snikk", "fizzwick", "nubbin"}

    kv = load(ROOT, "karnholt-vale", "the-invitation")
    hidden = {q["id"] for q in kv.act.quests if q.get("hidden")}
    assert {"locked-church", "hunters-tools", "two-more-graves", "varga-key", "varga-crypt"} <= hidden
    lord_scene = next(s for s in kv.act.cutscenes if s.id == "lord-at-the-door")
    assert lord_scene.when.get("in") == "karnholt" and not lord_scene.after

    # ash-stake is now a real wieldable melee weapon
    from game.rules.gear import refresh

    game = _karnholt_game(kv)
    hero = game.figures["roman"]
    hero.holds["right"] = Held("ash-stake")
    refresh(game, kv, hero)
    assert any(a.id == "ash-stake" for a in armed.attacks_of(hero, kv))
