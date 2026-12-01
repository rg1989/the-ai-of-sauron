"""The kinds of a campaign are its world's (package G1, rule 3), on the real content: the Dappled Downs is offered
and may spawn the kobold, never the risen dead; Karnholt Vale is offered and may spawn the risen dead, never the
kobold. Every kind of the real catalogue names its worlds.

The play tests read a copy of the real content whose kinds catalogue holds only the kinds they name (KINDS, the
real catalogue's own entries), so a kind added to the real catalogue (the wolves, 2026-11-19) cannot change what
they see (docs/notes/loose-ends.md, piece 2)."""

import json
import shutil

import pytest

from game.content.load import load
from game.dm.prompt import system_prompt
from game.rules.grid import parse_cell
from game.state.model import Game, Seat
from game.table.cast import figure_of_hero, figure_of_person
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.table.real_world import ROOT, WELL_LANE

RISEN = ("grave-brute", "risen-dead", "risen-pale")
KINDS = ("kobold", *RISEN)  # the only kinds these tests' catalogue holds: the Downs' spawnable kind, the risen dead


@pytest.fixture(scope="module")
def named_root(tmp_path_factory):
    """The real content, its kinds catalogue cut to KINDS."""
    root = tmp_path_factory.mktemp("named-kinds") / "content"
    shutil.copytree(ROOT, root)
    kinds_file = root / "catalog" / "kinds.json"
    kinds = json.loads(kinds_file.read_text())
    kinds_file.write_text(json.dumps({key: kinds[key] for key in KINDS}))
    return root


def stage_of(root, act: str, zone: str, heroes: dict[str, str]) -> Stagehand:
    content = load(root, act=act)
    figures = {p.id: figure_of_person(p) for p in content.act.people.values()}
    seats = []
    for n, (hero, at) in enumerate(heroes.items(), start=1):
        figures[hero] = figure_of_hero(content.heroes[hero], n, zone, parse_cell(at), content)
        seats.append(Seat(id=n, hero=hero, owner="host" if n == 1 else f"p{n}"))
    game = Game(
        id="g",
        world=content.world["id"],
        act=content.act.id,
        zone=zone,
        phase="play",
        zones_open=[zone],
        seats=seats,
        figures=figures,
    )
    return Stagehand(game, content)


def karnholt_stage() -> Stagehand:
    """Roman at X30 in Karnholt, on the real content (tests/table/test_invitation_rules.py)."""
    return stage_of(ROOT, "the-invitation", "karnholt", {"roman": "X30"})


def test_every_kind_of_the_real_catalogue_names_its_worlds():
    kinds = json.loads((ROOT / "catalog" / "kinds.json").read_text())
    assert all(kind.get("worlds") for kind in kinds.values())
    assert all(kinds[key]["worlds"] == ["karnholt-vale"] for key in RISEN)
    assert kinds["kobold"]["worlds"] == ["dappled-downs"]


def test_the_dappled_downs_knows_only_its_own_kinds(named_root):
    content = load(named_root, act="runaway-bestiary")
    assert set(content.kinds) == {"kobold"}
    assert "Kinds you may spawn: kobold." in system_prompt(content)


def test_karnholt_knows_only_the_risen_dead(named_root):
    content = load(named_root, act="the-invitation")
    assert set(content.kinds) == set(RISEN)
    assert "Kinds you may spawn: grave-brute, risen-dead, risen-pale." in system_prompt(content)


def test_the_dappled_downs_cannot_spawn_a_risen_dead(named_root):
    stage = stage_of(named_root, "runaway-bestiary", "thimblewick", WELL_LANE)
    with pytest.raises(Refused, match="'risen-dead' is not a kind you may spawn: use kobold."):
        stage.spawn("risen-dead", "Old Bones", "roman", "foe")


def test_karnholt_spawns_a_risen_dead_but_no_kobold(named_root):
    stage = stage_of(named_root, "the-invitation", "karnholt", {"roman": "X30"})
    fid = stage.spawn("risen-dead", "Old Jakob", "roman", "foe")
    assert stage.game.figures[fid].kind == "risen-dead"
    with pytest.raises(Refused, match="'kobold' is not a kind you may spawn: use grave-brute, risen-dead, risen-pale."):
        stage.spawn("kobold", "Scratch", "roman", "foe")
