"""The picture sheet, content/worlds/<world>/pictures.json: its act, its style and its cards, read and checked, and
the text a card is painted from."""

import pytest
from picture_fakes import GROUND_STYLE, SHEET, STYLE, write_sheet

from tools.pictures import sheet_file
from tools.pictures.sheet_file import PicturesError


def test_a_card_is_painted_from_the_sheets_style_a_space_and_its_text(proots):
    sheet = sheet_file.load(proots, "vale")
    assert sheet.act == "the-call"
    assert sheet_file.text_of(sheet, sheet.cards["rockfall"]) == STYLE + " " + "Rocks fall on a road."


def test_a_card_with_a_style_of_its_own_is_painted_from_that_style(proots):
    sheet = sheet_file.load(proots, "vale")
    assert sheet_file.text_of(sheet, sheet.cards["ground-hamlet"]) == GROUND_STYLE + " Frozen earth."


def test_a_ground_cards_zone_is_its_id_after_ground(proots):
    sheet = sheet_file.load(proots, "vale")
    assert sheet.cards["ground-hamlet"].zone == "hamlet"
    assert sheet.cards["cover"].zone is None


def test_every_wrong_card_is_named_in_one_sentence(proots):
    bad = {
        "act": "the-call",
        "style": STYLE,
        "cards": {
            "a": {"kind": "poster", "aspect": "16:9", "text": "x"},
            "b": {"kind": "cutscene", "aspect": "7:5", "text": "x"},
            "c": {"kind": "cutscene", "aspect": "16:9", "text": ""},
            "d": {"kind": "ground", "aspect": "4:3", "text": "x"},
        },
    }
    write_sheet(proots, bad)
    with pytest.raises(PicturesError) as error:
        sheet_file.load(proots, "vale")
    text = str(error.value)
    assert "a: kind 'poster'" in text
    assert "b: aspect '7:5'" in text
    assert "c: no text" in text
    assert "d: a ground card's id is ground-<zone>" in text


def test_a_scene_card_needs_the_sheets_act(proots):
    write_sheet(proots, {"style": STYLE, "cards": {"cover": SHEET["cards"]["cover"]}})
    with pytest.raises(PicturesError, match="no act"):
        sheet_file.load(proots, "vale")


def test_a_world_without_a_sheet_and_an_unknown_card_are_plain_sentences(proots):
    with pytest.raises(PicturesError, match="no picture sheet"):
        sheet_file.load(proots, "elsewhere")
    sheet = sheet_file.load(proots, "vale")
    with pytest.raises(PicturesError, match="has no nope"):
        sheet_file.pick(sheet, ["nope"])
    assert [card.id for card in sheet_file.pick(sheet, [])] == list(SHEET["cards"])
