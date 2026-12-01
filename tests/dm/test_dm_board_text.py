"""The BOARD block the DM reads before every reply (docs/SPEC.md section 6)."""

import json
from dataclasses import replace

from game.content.model import Exit
from game.dm.board_text import ONLY_THESE, board_text, hp_words
from tests.dm.fixtures import CONTENT, THIMBLEWICK, fighting_game, make_game, with_ground


def line_of(text: str, start: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(start))


def test_hp_words():
    assert hp_words(9, 9, False) == "fine"
    assert hp_words(6, 9, False) == "hurt"
    assert hp_words(3, 9, False) == "badly hurt"
    assert hp_words(0, 9, False) == "down"
    assert hp_words(5, 9, True) == "down"


def test_the_block_names_the_zone_and_ends_with_the_closed_cast_line():
    text = board_text(make_game(), CONTENT)
    assert text.startswith("BOARD")
    assert "Zone: Thimblewick" in text
    assert text.rstrip().endswith(ONLY_THESE)


def test_each_hero_has_cell_hp_words_holds_wears_looks():
    text = board_text(make_game(), CONTENT)
    roman = line_of(text, "- Roman")
    assert "id roman" in roman
    assert "J16" in roman
    assert "fine" in roman
    assert "right hand: quarterstaff" in roman
    assert "back: cloak" in roman
    assert "a tall wizard" in roman


def test_numbers_players_must_not_hear_are_not_printed():
    game = make_game()
    game.figures["roman"].hp = 3
    text = board_text(game, CONTENT)
    assert "badly hurt" in line_of(text, "- Roman")
    assert "3/9" not in text
    assert "AC" not in text
    assert "hp" not in text.lower().replace("hp words", "")


def test_other_figures_have_a_row_with_distances_and_props():
    text = board_text(make_game(), CONTENT)
    nib = line_of(text, "- nib |")
    assert "| Nib | kobold | foe | K23 |" in nib
    assert "The old well" in nib
    assert "Roman 7, Nina 7" in nib
    assert "right hand: pie, left hand: pie" in nib
    assert "clipboard" in nib
    gorp = line_of(text, "- gorp |")
    assert "right hand: pie" in gorp
    assert "left hand" not in gorp


def test_posted_and_following_are_shown():
    text = board_text(make_game(), CONTENT)
    assert "follows the party" in line_of(text, "- folio |")


def test_figures_elsewhere_are_not_on_the_board():
    text = board_text(make_game(), CONTENT)
    assert "Snikk" not in text
    assert "snikk" not in text


def test_caught_figures_are_not_on_the_board():
    game = make_game()
    game.figures["gorp"].status = "caught"
    text = board_text(game, CONTENT)
    assert "- gorp |" not in text  # not among those in sight; told as gone (tests/dm/test_board_gone.py)
    assert "- Gorp (gorp): caught" in text


def test_ground_items_are_listed():
    text = board_text(with_ground(make_game()), CONTENT)
    ground = line_of(text, "- g3 |")
    assert "pie" in ground
    assert "L24" in ground


def test_no_ground_items_says_so():
    assert "Ground: nothing lies here." in board_text(make_game(), CONTENT)


def test_named_places_near_a_hero_are_listed_and_far_ones_not():
    text = board_text(make_game(), CONTENT)
    assert "The Missing Pages board (M14)" in text
    assert "the Inkwell Tower's door (I15)" in text
    assert "a cottage door" not in text.split("Exits:")[0]


def test_exits_say_open_or_closed_and_why():
    text = board_text(make_game(), CONTENT)
    assert "The Underburrow (down the old well) (J26): open" in text
    assert "The Glimmerwood (AB1): closed: The Glimmerwood is not open." in text


def test_an_exit_to_a_zone_not_open_is_closed():
    game = make_game(zones_open=["thimblewick"])
    assert "The Underburrow (down the old well) (J26): closed" in board_text(game, CONTENT)


def test_no_fight_says_nobody_has_turns():
    assert "No fight: nobody has turns." in board_text(make_game(), CONTENT)


def test_a_fight_block_has_round_order_turn_action_and_movement():
    text = board_text(fighting_game(), CONTENT)
    fight = text[text.index("FIGHT") :]
    assert "round 2" in fight
    assert "Roman, Gorp, Nina, Nib" in fight
    assert "Roman's turn (roman)" in fight
    assert "action used: yes" in fight
    assert "movement left: 4 squares" in fight


def test_the_standing_instruction_about_cells():
    assert "never say a cell" in board_text(make_game(), CONTENT).lower()


def test_a_wide_exit_is_one_line():
    road = "The North Road"
    exits = {(27, 0): Exit((27, 0), road, "glimmerwood"), (28, 0): Exit((28, 0), road, "glimmerwood")}
    content = replace(CONTENT, zones={**CONTENT.zones, "thimblewick": replace(THIMBLEWICK, exits=exits)})
    text = board_text(make_game(), content)
    assert text.count(road) == 1
    assert "The North Road (AB1, AC1): closed" in text


# Review finding 11: the zone's own description, its places and the kit sets' descriptions


def test_the_zone_about_is_told():
    text = board_text(make_game(), CONTENT)
    assert "About: A village of round doors" in text


def test_the_zones_places_are_told_with_their_descriptions():
    text = board_text(make_game(), CONTENT)
    places = text[text.index("Places of this zone") : text.index("Named places near")]
    assert "Well Lane (K24" in places
    assert "a trail of pie crumbs" in places
    assert "The Bloomfest Square" in places
    assert "ribboned maypole" in places


def test_a_place_of_the_zone_counts_as_a_named_place():
    game = make_game()
    game.figures["gorp"].cell = (10, 23)
    gorp = line_of(board_text(game, CONTENT), "- gorp |")
    assert "by Well Lane" in gorp


def test_a_set_near_the_party_is_told_with_its_kit_description(tmp_path):
    sets = tmp_path / "kit" / "sets"
    sets.mkdir(parents=True)
    kit_set = {"id": "stall-produce", "about": "A greengrocer's stall of cabbages."}
    (sets / "stall-produce.json").write_text(json.dumps(kit_set))
    content = replace(CONTENT, root=str(tmp_path))
    text = board_text(make_game(), content)
    assert "stall produce (N21): A greengrocer's stall of cabbages." in text


def test_a_far_place_of_the_zone_is_named_without_its_description():
    game = make_game()
    for hero in ("roman", "nina"):
        game.figures[hero].cell = (2, 28)
    text = board_text(game, CONTENT)
    assert "- The Bloomfest Square (U7, 22 squares from the nearest hero): Cobbles" in text
    game.figures["roman"].cell = game.figures["nina"].cell = (0, 40)
    far = line_of(board_text(game, CONTENT), "- The Bloomfest Square")
    assert "ribboned maypole" not in far
