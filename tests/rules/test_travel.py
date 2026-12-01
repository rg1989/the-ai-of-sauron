from game.rules import notice
from game.rules.grid import parse_cell
from game.rules.travel import party_travel
from game.state.model import Fight
from tests.rules.boards import cell, content, figure, game, way, zone
from tests.table.real_world import real_content, real_game

VILLAGE = [
    "........",
    "........",
    "........",
    "....>...",
]
BURROW = [
    "......",
    ".>....",
    "......",
]


def world(*extra, burrow_exits=None, village_exit=None, zones_open=("village", "burrow")):
    village = zone(
        VILLAGE,
        zone_id="village",
        exits={"E4": village_exit or way("burrow", "The Burrow (down the well)", at="E4")},
        under_sets=["E4"],
    )
    burrow = zone(
        BURROW,
        zone_id="burrow",
        exits=burrow_exits if burrow_exits is not None else {"B2": way("village", "Up the ladder", at="B2")},
        under_sets=["B2"],
    )
    figures = [
        figure("roman", "A1", zone_id="village"),
        figure("nina", "H1", zone_id="village"),
        figure("folio", "B1", side="friend", follows="party", zone_id="village"),
        figure("maple", "C1", side="neutral", zone_id="village"),
        *extra,
    ]
    g = game(figures, zone_id="village", zones_open=zones_open)
    return g, content(village, burrow)


def test_every_hero_and_the_follower_go_through_together():
    g, c = world()
    moved = party_travel(g, c, cell("E4"))
    assert moved == [("roman", cell("B1")), ("nina", cell("A2")), ("folio", cell("C2"))]
    assert g.zone == "burrow"
    for fid in ("roman", "nina", "folio"):
        assert g.figures[fid].zone == "burrow"
    assert g.figures["maple"].zone == "village"


def test_they_never_arrive_on_the_way_back_or_on_someone():
    snikk = figure("snikk", "B1", side="neutral", zone_id="burrow")
    g, c = world(snikk)
    moved = party_travel(g, c, cell("E4"))
    cells = [where for _, where in moved]
    assert cell("B2") not in cells and cell("B1") not in cells
    assert len(set(cells)) == 3
    assert cells == [cell("A2"), cell("C2"), cell("B3")]


def test_a_hero_elsewhere_stays_where_they_are():
    g, c = world(figure("dottie", "A1", zone_id="cellar"))
    moved = party_travel(g, c, cell("E4"))
    assert "dottie" not in [fid for fid, _ in moved]
    assert g.figures["dottie"].zone == "cellar"


def test_without_a_way_back_they_arrive_where_the_exit_says():
    village_exit = way("burrow", "The Burrow", arrive="E2", at="E4")
    g, c = world(burrow_exits={}, village_exit=village_exit)
    moved = party_travel(g, c, cell("E4"))
    assert moved[0] == ("roman", cell("E2"))


def test_no_travel_in_a_fight():
    g, c = world()
    g.fight = Fight(order=["roman"])
    assert party_travel(g, c, cell("E4")) == "Not while a fight is on."
    assert g.zone == "village"


def test_a_closed_exit_says_why():
    village_exit = way("burrow", "The Burrow", closed="The well is boarded up.", at="E4")
    g, c = world(village_exit=village_exit)
    assert party_travel(g, c, cell("E4")) == "The well is boarded up."


def test_a_zone_that_is_not_open_yet_refuses():
    g, c = world(zones_open=("village",))
    assert party_travel(g, c, cell("E4")) == "The way to The Burrow (down the well) is not open yet."
    assert g.figures["roman"].zone == "village"


def test_only_an_exit_leads_anywhere():
    g, c = world()
    assert party_travel(g, c, cell("A4")) == "There is no way out there."
    assert party_travel(g, c, "E4")[0][0] == "roman"  # a cell name works too


def test_a_zone_with_no_way_in_refuses_instead_of_the_corner():
    g, c = world(burrow_exits={})
    assert not c.zones["burrow"].spawns
    assert "no way into" in party_travel(g, c, cell("E4"))
    assert g.zone == "village"


def test_a_new_zone_is_watched_afresh():
    """play-1: Nib and Gorp fled to the Underburrow; their group had noticed the party in Thimblewick, so there they
    never attacked a hero who walked up to them (the owner's rule: inside a hostile's sight it attacks first)."""
    played, world = real_game({"roman": "J25", "nina": "K25"}), real_content()
    played.noticed = ["pie-thieves"]
    nib = played.figures["nib"]
    nib.zone, nib.cell = "underburrow", parse_cell("G9")
    played.figures["gorp"].status = "caught"
    assert not isinstance(party_travel(played, world, "J26"), str)
    assert played.noticed == []
    assert notice.noticed(played, world) == ["pie-thieves"]
