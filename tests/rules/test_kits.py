"""Starting kits by the SRD 5.2.1 (class option A and background option A): several of a thing are carried and the
inventory shows the count ("Javelin x8"); a thrown one leaves the count. Ammunition: a bow needs arrows, each shot
spends one, after a fight half of what was shot comes back. Real content, Well Lane (Nib at K23, Gorp at M24)."""

from game.rules.armed import attacks_of, weapon_refusal
from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight
from game.state.sheet_view import sheet_block
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game, real_stage

KITS = {
    "dottie-ironmuffin": {"javelin": 8, "arrow": 20},
    "vex-brimbuckle": {"javelin": 6, "arrow": 20},
    "krug-fernhollow": {"arrow": 40},
    "tansy-tumbletoe": {"dagger": 4, "arrow": 20},
    "nettle-quickpocket": {"dagger": 4, "arrow": 20},
    "roman": {"dagger": 2},
    "nina": {"dagger": 1},
    "rue-cinderwhistle": {"dagger": 1},
}


def _pack(game, hero) -> dict:
    block = sheet_block(game, real_content(), game.figures[hero])
    return {e["item"]: e for e in block["gear"]["pack"]}


def test_the_kits_carry_the_books_counts_and_the_pack_shows_them():
    game = real_game({hero: f"B{n + 2}" for n, hero in enumerate(KITS)})
    for hero, counts in KITS.items():
        pack = _pack(game, hero)
        for item, count in counts.items():
            assert pack[item]["count"] == count, (hero, item)
    assert _pack(game, "dottie-ironmuffin")["javelin"]["name"] == "Javelin x8"
    assert (
        _pack(game, "dottie-ironmuffin")["flail"]["name"] == "Flail"
        and _pack(game, "dottie-ironmuffin")["flail"]["count"] == 1
    )


def _krug(arrows: int):
    game = real_game({"krug-fernhollow": "I19", "nina": "B2"})
    krug = game.figures["krug-fernhollow"]
    krug.pack.append(krug.holds.pop("right"))  # both hands free for the longbow
    krug.pack = [h for h in krug.pack if h.item != "arrow"] + [h for h in krug.pack if h.item == "arrow"][:arrows]
    refresh(game, real_content(), krug)
    game.fight = Fight(order=["krug-fernhollow", "nina", "nib", "gorp"], move_left=6)
    return game, real_content(), krug


def test_a_bow_shot_spends_one_arrow():
    game, content, krug = _krug(3)
    resolve(game, content, "krug-fernhollow", "gorp", "longbow", Dice(1, 1))
    assert [h.item for h in krug.pack].count("arrow") == 2 and game.fight.shot == {"krug-fernhollow": 1}


def test_with_no_arrow_the_bow_is_not_offered_and_a_shot_is_refused_in_words():
    game, content, krug = _krug(0)
    assert not any(a.id in ("longbow", "shortbow") for a in attacks_of(krug, content))
    assert weapon_refusal(krug, content, "longbow") == "Krug Fernhollow has no arrows left for the longbow."


def test_a_thrown_javelin_leaves_the_count():
    game = real_game({"dottie-ironmuffin": "L23", "nina": "B2"})
    game.fight = Fight(order=["dottie-ironmuffin", "nina", "nib", "gorp"], move_left=6)
    dottie = game.figures["dottie-ironmuffin"]
    dottie.holds.pop("right")
    refresh(game, real_content(), dottie)
    resolve(game, real_content(), "dottie-ironmuffin", "nib", "javelin-thrown", Dice(1, 1))
    assert _pack(game, "dottie-ironmuffin")["javelin"]["count"] == 7


def test_after_the_fight_half_the_arrows_shot_come_back_said_in_words():
    stage = real_stage(Dice(), {"krug-fernhollow": "I19", "nina": "B2"})
    stage.game.fight = Fight(order=["krug-fernhollow", "nina", "nib", "gorp"], move_left=6, shot={"krug-fernhollow": 5})
    krug = stage.game.figures["krug-fernhollow"]
    before = [h.item for h in krug.pack].count("arrow")
    stage.finish_fight()
    assert [h.item for h in krug.pack].count("arrow") == before + 2
    (over,) = (e for e in stage.take() if e.get("what") == "fight_over")
    assert over["notes"] == ["Krug Fernhollow finds 2 of the 5 arrows shot."]
