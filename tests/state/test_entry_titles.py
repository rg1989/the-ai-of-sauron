"""Attacks, not weapons (docs/action-panel.md section 5.5): every entry of a hero's `attacks` has a `title`, what the
tile, its card and the menus call it. A weapon's is an action by its use ("Dagger Stab", "Throw Dagger", "Punch"); a
spell's, a feature's and a move's is its name. `name` stays as it was (the DM, the rolls and the log use it)."""

from game.rules.weapons import weapon_attacks
from game.state.entry_titles import title
from game.state.model import Attack, Held
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def shown(game, hero: str) -> dict:
    state = snapshot(game, real_content(), FLOOR, ())
    figure = next(f for f in state["figures"] if f["id"] == hero)
    return {entry["id"]: entry for entry in figure["attacks"]}


def titled(item_id: str, attack_id: str | None = None) -> str:
    content = real_content()
    sheet = content.heroes["roman"]
    found = weapon_attacks(sheet, {}, [Held(item_id), Held("arrow")], content, 2)
    entry = next(a for a in found if a["id"] == (attack_id or item_id))
    return title(content, Attack(**{k: entry[k] for k in ("id", "name", "to_hit", "damage", "kind", "use")}))


def test_roman_s_entries_have_titles_and_keep_their_names():
    entries = shown(real_game(), "roman")
    assert entries["quarterstaff"]["title"] == "Quarterstaff Strike"
    assert entries["quarterstaff"]["name"] == "quarterstaff"
    assert entries["dagger"]["title"] == "Dagger Stab"
    assert entries["dagger-thrown"]["title"] == "Throw Dagger"
    assert entries["dagger-thrown"]["name"] == "thrown dagger"
    assert entries["unarmed-strike"]["title"] == "Punch"
    assert entries["fire-bolt"]["title"] == "Fire Bolt" and entries["fire-bolt"]["name"] == "fire bolt"
    assert entries["magic-missile"]["title"] == "Magic Missile"
    assert entries["shove"]["title"] == "Shove"
    assert all(entry["title"] for entry in entries.values())


def test_a_weapon_s_title_is_an_action_by_its_use():
    assert titled("longsword") == "Longsword Slash"
    assert titled("greatsword") == "Greatsword Slash"
    assert titled("shortsword") == "Shortsword Stab"
    assert titled("greataxe") == "Greataxe Chop"
    assert titled("handaxe") == "Handaxe Chop"
    assert titled("mace") == "Mace Smash"
    assert titled("flail") == "Flail Smash"
    assert titled("spear") == "Spear Thrust"
    assert titled("javelin") == "Javelin Thrust"
    assert titled("javelin", "javelin-thrown") == "Throw Javelin"
    assert titled("shortbow") == "Shortbow Shot"
    assert titled("longbow") == "Longbow Shot"


def test_the_off_hand_attack_is_named_for_its_hand():
    content = real_content()
    offhand = Attack(id="dagger-offhand", name="dagger (off hand)", to_hit=4, damage="1d4", use="dagger")
    assert title(content, offhand) == "Dagger Stab (off hand)"


def test_an_attack_of_no_catalogue_weapon_is_titled_by_its_name():
    content = real_content()
    assert title(content, Attack(id="claws", name="claws", to_hit=3, damage="1d4")) == "claws"
    feature = Attack(id="second-wind", name="Second Wind", to_hit=0, damage="1d10+1", feature="second-wind")
    assert title(content, feature) == "Second Wind"
