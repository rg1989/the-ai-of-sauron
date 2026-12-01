"""What the engine did, in words: the facts the DM is asked to narrate, and the plain lines code writes when the
brain fails (docs/integration.md section 4). Pure: reads the game after the change.
"""

from game.rules import defeat
from game.state.model import Game

NO_ACTIONS = "The game has done it: send say steps only, no do step (no walk, flee, fight or end_turn)."
READY = (
    "This blow opened the fight: these foes beat the heroes last time, but the heroes are ready for them this time "
    "and act first. Never say whose turn it is or who acts first (the screen shows it)."
)


def names(items: list[str]) -> str:
    """ "Nib", "Nib and Gorp", "Nib, Gorp and Snikk"."""
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def _attack_name(game: Game, result: dict) -> str:
    if result.get("made") is not None:
        return result["made"].name
    me = game.figures[result["by"]]
    found = next((a for a in me.attacks if a.id == result["attack"]), None)
    return found.name if found else result["attack"]


def _dropped(game: Game, result: dict) -> list[str]:
    ids = [event[1] for event in result.get("events", ()) if event[0] == "drop"]
    lying = {g.id: g.item for g in game.ground}
    return [lying.get(gid, "something") for gid in ids]


def blow(game: Game, result: dict, mode: str = "catch", owns: dict | None = None) -> tuple[str, str]:
    """(the fact for the DM, a plain line) of an attack, a spell or a heal the rules resolved. `mode`: the act's
    defeat mode (game/rules/defeat.py), for the words of a hero down."""
    me = game.figures[result["by"]].name
    them = game.figures[result["target"]].name
    what = _attack_name(game, result)
    whats = [event[0] for event in result.get("events", ())]
    if result.get("strikes") is not None:
        return result["fact"], f"{me} casts {what}."  # a spell of the catalogue says itself (game/rules/spell_words.py)
    if "heal" in whats or result.get("healed"):
        amount = result.get("healed", 0)
        return f"{me}'s {what} healed {them} for {amount} hit points.", f"{me} heals {them}."
    if result.get("fact"):
        return result["fact"], f"{me} uses {what}."
    notes = "".join(f" {note}." for note in result.get("notes") or [])
    if not result.get("hit"):
        return f"{me}'s {what} missed {them}.{notes}" + _landed(game, result), f"{me} misses {them}."
    crit = " (a critical hit)" if result.get("crit") else ""
    dealt = f"for {result['damage']} damage" if result.get("damage") else "but did no damage"
    fact = f"{me}'s {what} hit {them} {dealt}{crit}.{notes}"
    plain = f"{me} hits {them}."
    dropped = _dropped(game, result)
    if dropped:
        fact += f" {them} dropped {names([f'a {item}' for item in dropped])} on the ground."
    for ended in (what for what in whats if what in defeat.GONE):
        words = defeat.said(ended, defeat.own_of(owns, result["target"], ended))
        fact += " " + words["fact"].format(name=them)
        plain += " " + words["plain"].format(name=them)
    if "down" in whats:
        fact += f" {them} is down, {defeat.words(mode)['down']} until the fight ends."
    return fact + _landed(game, result), plain


def _landed(game: Game, result: dict) -> str:
    """A thrown weapon lies where it landed (the target's square), hit or miss."""
    ids = [event[1] for event in result.get("events", ()) if event[0] == "thrown"]
    lying = {g.id: g.item for g in game.ground}
    return "".join(f" The {lying.get(gid, 'weapon')} lies on the ground where it landed." for gid in ids)


def after_blow(game: Game, result: dict, mode: str = "catch", owns: dict | None = None) -> tuple[str, list[str]]:
    """The DM's ask after a hero's blow, and the plain line. A blow that opened a rematch (`result["rematch"]`,
    game/table/stage_attack.py) says the heroes are ready for these foes this time, as `noticed` does."""
    fact, plain = blow(game, result, mode, owns)
    if result.get("rematch"):
        fact += f" {READY}"
    ask = f"{fact} Tell what the dice did in one short line (a word from the one hit is allowed). {NO_ACTIONS}"
    return ask, [plain]


def opportunity(game: Game, struck: list[dict], mode: str = "catch", owns: dict | None = None) -> tuple[str, list[str]]:
    """The DM's ask and the plain lines when foes struck a hero who walked out of their reach (opportunity
    attacks, game/rules/opportunity.py)."""
    told = [blow(game, result, mode, owns) for result in struck]
    hero = game.figures[struck[0]["target"]].name
    facts = " ".join(fact for fact, _ in told)
    ask = (
        f"As {hero} walked away, the foes beside {hero} took a free swing: {facts} Tell what the dice did in one short "
        f"line. {NO_ACTIONS}"
    )
    return ask, [line for _, line in told]


def creature_turns(facts: list[str], opened: bool = False, any_talks: bool = True) -> str:
    """The ask for a run of creature turns. `opened`: the first fact is how the fight began (a group noticed a hero
    and its creatures were up at once), so the notice is told with the blows the dice made, never before them."""
    listed = "\n".join(f"- {fact}" for fact in facts)
    if opened:
        head = (
            f"A fight just began, and these creature turns followed, in this order:\n{listed}\n"
            "The first fact is how the fight began: tell it in one short line, with no question and no offer to "
            "talk (the blows came before anyone could answer). Then narrate the turns: "
        )
    else:
        head = f"These creature turns just happened, in this order:\n{listed}\nNarrate them: "
    talk_note = (
        "; a line of the creature's own talk is allowed. "
        if any_talks
        else "; these creatures have no words (narrator only). "
    )
    return (
        f"{head}one short line each, in this order{talk_note}"
        "Each blow is made with what its fact names (claws are claws, not a ladle). Tell a hit, a miss or anyone "
        f"down only as its fact says. Do not say numbers. Never reuse a line of LAST LINES: say it anew. {NO_ACTIONS}"
    )


def opened(group_names: list[str], hero: str) -> tuple[str, str]:
    """(the fact for the DM, the plain line) of a fight a group's notice started with its creatures up first: told
    first in the creature run's one ask (game/table/creatures.py run)."""
    who = names(group_names)
    return f"{who} noticed {hero}: the fight started where everyone stands.", f"{who} spot {hero}. A fight!"


def noticed(group_names: list[str], hero: str, talks: bool, ready: str | None = None) -> tuple[str, list[str]]:
    """The DM's ask and the plain line when a group notices the party and a hero is up (with a creature up the
    notice is told with the blows: see `opened`). `ready`: the name of the hero who is up in a rematch (these foes
    beat the party last time; the heroes act first now, game/rules/fight.py rematch)."""
    who = names(group_names)
    if talks:
        ask = f"{who} notice {hero}. Let them speak first: one or two lines of their own talk. {NO_ACTIONS}"
        return ask, [f"{who} notice {hero}."]
    if ready:
        return _rematch(who, hero, ready)
    ask = (
        f"{who} notice {hero}. The fight starts where everyone stands: say it in one short line. Nobody has struck "
        "yet: tell no blow, no hit, no miss and nobody down; no question and no offer to talk; never say whose "
        f"turn it is (the screen shows it). {NO_ACTIONS}"
    )
    return ask, [f"{who} spot {hero}. A fight!"]


def _rematch(who: str, hero: str, ready: str) -> tuple[str, list[str]]:
    ask = (
        f"{who} notice {hero}. The fight starts where everyone stands. They beat the heroes last time, but the "
        f"heroes are ready for them this time and act first: {ready} is up. Say it in one short line; never say "
        f"whose turn it is or who acts first (the screen shows it), and no question or offer to talk. {NO_ACTIONS}"
    )
    return ask, [f"{who} spot {hero}. This time the heroes are ready!"]


def aftermath(how: list[str], already_told: bool = False) -> tuple[str, list[str]]:
    """The DM's ask when a fight ends. `already_told`: the hero's own answer just told how it ended (a catch by
    words), so the ask has nothing told again (play-3 slice [177]-[185]: the catch and Folio's line twice)."""
    told = " ".join(how) or "Nobody is left to fight."
    if already_told:
        ask = (
            f"The fight is over. {told} LAST LINES already told it: never tell it again or echo a line of them. "
            "Say one short line that ends on a choice for the heroes."
        )
    else:
        ask = f"The fight is over. {told} Tell the aftermath in two short lines and end on a choice for the heroes."
    return f"{ask} {NO_ACTIONS}", ["The fight is over.", "What will you do now?"]


def greeting(hero: str, place: str, people: list[str]) -> tuple[str, list[str]]:
    """A hero meets people who have not spoken yet (game/table/greeting.py): one of them speaks first."""
    names = ", ".join(people)
    where = f"stepped into {place}, where {names} are" if place else f"come up to {names}"
    ask = (
        f"{hero} has just {where}. In one short line tell what {hero} notices first. Then the one of them with most "
        f"reason to speak to {hero} (who keeps this place, or whose worry, errand or secret touches the heroes) "
        f"speaks to {hero} first, in character: a greeting and something to talk about (a worry, a warning, an "
        f"offer or a question). End on something {hero} can answer. {NO_ACTIONS}"
    )
    return ask, []


def arrival(zone_name: str) -> tuple[str, list[str]]:
    ask = (
        f"The whole party has just arrived in {zone_name}. Tell in one or two lines what they find here, "
        f"and end on a choice. {NO_ACTIONS}"
    )
    return ask, [f"The party arrives in {zone_name}."]
