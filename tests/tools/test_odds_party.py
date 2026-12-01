"""The odds of a campaign's fight for the party as it really stands there (churchyard notes: "tools.odds counts
level-1 heroes only", Sabine needed a scratch content): `--level <n>` levels the heroes with the game's own
level_up first, `--heroes <n>` counts every party of n ready heroes (a lone hero: 1), `--friends <id,...>` puts the
act's people with the party as followers who fight (game/rules/allies.py), `--moved` stands each foe where its
story move sends it, on the foe side (Lady Sabine in her crypt)."""

import pytest

from tools.odds import main
from tools.odds_campaign import campaign_of, count_campaign, prepare_campaign
from tools.odds_party import Party, parties

ACT = "the-invitation"
PAIR = ("roman", "nina")


def test_the_heroes_stand_at_the_level_asked_and_the_content_keeps_its_sheets():
    content = campaign_of(None, ACT)
    one = prepare_campaign(content, PAIR, ("henrik",), "blow").game
    three = prepare_campaign(content, PAIR, ("henrik",), "blow", party=Party(level=3)).game
    assert three.sheets["roman"]["level"] == 3 and three.figures["roman"].max_hp > one.figures["roman"].max_hp
    assert content.heroes["roman"].get("level", 1) == 1


def test_a_party_of_one_is_every_ready_hero_alone():
    content = campaign_of(None, ACT)
    alone = parties(content, "1")
    assert alone == [(hero,) for hero in content.act.ready_heroes]
    assert parties(content, "roman,nina") == [PAIR]
    with pytest.raises(SystemExit):
        parties(content, "3")


def test_sabine_moved_to_her_crypt_fights_luca_beside_the_party():
    content = campaign_of(None, ACT)
    ready = prepare_campaign(content, PAIR, ("sabine",), "saw", party=Party(level=3, friends=("luca",), moved=True))
    sabine, luca = ready.game.figures["sabine"], ready.game.figures["luca"]
    assert (sabine.zone, sabine.side) == ("churchyard", "foe") and ready.game.zone == "churchyard"
    assert (luca.zone, luca.side, luca.follows) == ("churchyard", "friend", "party")
    tally = count_campaign(content, PAIR, ("sabine",), "saw", "plain", 20, 1, party=Party(3, ("luca",), True))
    assert tally.fights == 20 and tally.stalled == 0


def test_without_moved_a_neutral_foe_is_still_refused():
    content = campaign_of(None, ACT)
    with pytest.raises(SystemExit, match="side"):
        prepare_campaign(content, PAIR, ("sabine",), "saw")


def test_the_command_line_takes_the_new_options(capsys):
    argv = ["--campaign", ACT, "--foes", "sabine", "--moved", "--level", "3", "--friends", "luca", "--heroes", "1"]
    assert main([*argv, "--fights", "2", "--opening", "saw", "--policy", "plain", "--difficulty", "story"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert any("heroes at level 3" in line and "friends luca" in line for line in out)
    rows = [line for line in out if line.startswith("story ") and "worst line" not in line]
    assert len([r for r in rows if "+" not in r.split()[1]]) == len(campaign_of(None, ACT).act.ready_heroes)
