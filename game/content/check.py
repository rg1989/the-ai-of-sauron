"""The content check: every promise the content makes is one the board can keep (docs/SPEC.md section 3).

    check(content, art_root, voices_file=None) -> list[str]     one sentence per problem; [] when all is well

`art_root` is the folder that holds `art/` and `data/` (the project root): figure files and backdrops are named from
it ("art/models/..."), kit models from `art/kit/models/`, kit pieces from `art/kit/`, Kokoro's voices from
`data/kokoro/voices-v1.0.bin` unless `voices_file` names another. It checks one campaign; the server runs it on
every campaign at start (game/content/library.py check_all) and stops on any problem; a test runs it over the real
content.

This file checks that every file exists and is what it says, and that an act's texts are written; the others check
the rest: check_kit.py (the zones' sets, tile models and painted pieces), check_refs.py (every name points at
something), check_board.py (exits, squares, reachability, cutscenes, flee rules), check_words.py (no text
promises a prop nothing shows where it is read), check_items.py (no object hands out a thing, no chest, worn gear
the model draws is in its looks), check_heroes.py (a ready hero's numbers are the book's), check_levels.py (the
act's level milestones and the class tables they need), check_spells.py (a ready hero's spells are the book's
counts and lists), check_gear.py (inventory counts, ammunition, damage defences), check_sight.py (the cones of what
figures see), check_defeat.py (the act's defeat setting), check_quests.py (a quest's done rule), check_progress.py (a
zone's opens, a cutscene's when), check_refuge.py (where a beaten party wakes),
check_kinds.py (the worlds a kind belongs to), check_item_worlds.py (an item's),
check_spared.py (a person nobody can harm), check_gone.py (a creature's own words for its end),
check_moves.py (where the story moves a person), check_flasks.py (a kind's tags, a thrown flask's rule),
check_beyond.py (the ground past a zone's edge), check_camera.py (its opening view),
check_staged_stay.py (a staged person stays), check_tints.py (the tints of its pieces),
check_lighting.py (its light), check_doors.py (a door's key and keepers),
check_voice.py (the act's role), check_brief.py (the act's brief), check_voice_of.py (who has no words),
check_patience.py (the teller's words when a player fools around), check_style.py (the DM sliders it starts at),
check_cards.py (the story card's cover, the heroes' portraits), check_music.py (a zone's music folders),
check_mature.py (a mature act's rating, lines and romances; check_adults.py: nobody in it is a child;
check_limit.py: a romance's limit).
"""

import json
from pathlib import Path

from game.content import (
    check_beyond,
    check_board,
    check_brief,
    check_camera,
    check_cards,
    check_chats,
    check_critters,
    check_defeat,
    check_doors,
    check_flasks,
    check_gear,
    check_gone,
    check_heroes,
    check_item_worlds,
    check_items,
    check_kinds,
    check_kit,
    check_levels,
    check_life,
    check_lighting,
    check_limit,
    check_mature,
    check_moves,
    check_music,
    check_patience,
    check_progress,
    check_quests,
    check_refs,
    check_refuge,
    check_sight,
    check_spared,
    check_spells,
    check_staged_stay,
    check_style,
    check_tints,
    check_variants,
    check_voice,
    check_voice_of,
    check_words,
    glb,
)
from game.content.model import Content

BUILDS = {"staff", "bow", "none"}  # skins made in code by the board, or "none": the figure's own model shows it


def check(content: Content, art_root, voices_file=None) -> list[str]:
    art_root = Path(art_root)
    voices_file = Path(voices_file) if voices_file else art_root / "data" / "kokoro" / "voices-v1.0.bin"
    problems = act_texts(content)
    problems += check_voice.problems(content)
    problems += check_brief.problems(content)
    problems += check_patience.problems(content)
    problems += check_style.problems(content)
    problems += check_voice_of.problems(content)
    problems += figure_files(content, art_root)
    problems += check_variants.problems(content)
    problems += check_kit.problems(content, art_root)
    problems += skin_files(content, art_root)
    problems += backdrop_files(content, art_root)
    problems += check_cards.problems(content, art_root)
    problems += ground_files(content, art_root)
    problems += icon_files(content, art_root)
    problems += check_refs.problems(content, voices_file)
    problems += check_board.problems(content)
    problems += check_words.problems(content)
    problems += check_items.problems(content)
    problems += check_heroes.problems(content)
    problems += check_levels.problems(content)
    problems += check_spells.problems(content)
    problems += check_gear.problems(content)
    problems += check_life.problems(content)
    problems += check_chats.problems(content)
    problems += check_critters.problems(content, art_root)
    problems += check_music.problems(content, art_root)
    problems += check_sight.problems(content)
    problems += check_defeat.problems(content)
    problems += check_quests.problems(content)
    problems += check_progress.problems(content)
    problems += check_refuge.problems(content)
    problems += check_kinds.problems(content)
    problems += check_item_worlds.problems(content)
    problems += check_spared.problems(content)
    problems += check_gone.problems(content)
    problems += check_moves.problems(content)
    problems += check_flasks.problems(content)
    problems += check_beyond.problems(content)
    problems += check_camera.problems(content)
    problems += check_staged_stay.problems(content)
    problems += check_tints.problems(content)
    problems += check_lighting.problems(content)
    problems += check_doors.problems(content)
    problems += check_mature.problems(content, art_root)
    problems += check_limit.problems(content)
    return problems


TEXTS = ("name", "overview", "tone", "prologue", "opening")  # what the story card and the start of play read


def act_texts(content: Content) -> list[str]:
    """An act's card and opening texts are written and its lobby offers heroes (`new world` and `new act` leave
    them to fill in)."""
    act = content.act
    out = [f"act {act.id}: the {key} is empty: write it" for key in TEXTS if not str(getattr(act, key)).strip()]
    if not act.ready_heroes:
        out.append(f"act {act.id}: no ready heroes: name the heroes its lobby offers (content/heroes/)")
    return out


def figure_files(content: Content, art_root: Path) -> list[str]:
    """Each figure's file is a model with the clips and bones the catalogue says it has."""
    out = []
    for key, figure in content.figures.items():
        path = art_root / figure.get("file", "")
        if not path.is_file():
            out.append(f"figure {key}: file {figure.get('file')} is missing")
            continue
        try:
            doc = glb.model_json(path)
        except (ValueError, OSError) as bad:
            out.append(f"figure {key}: {figure['file']}: {bad}")
            continue
        out += _clips_and_bones(key, figure, doc)
    return out


def _clips_and_bones(key: str, figure: dict, doc: dict) -> list[str]:
    out = []
    have = glb.roles(doc)
    for clip in figure.get("clips", []):
        if clip not in have:
            out.append(f"figure {key}: clip {clip} is not in {figure['file']} (it has {sorted(have)})")
    nodes = glb.node_names(doc)
    for place, bone in figure.get("bones", {}).items():
        if bone not in nodes:
            out.append(f"figure {key}: {place} bone {bone} is not in {figure['file']}")
    return out


def skin_files(content: Content, art_root: Path) -> list[str]:
    out = []
    for key, skin in content.skins.items():
        if "model" in skin:
            out += check_kit.model_problem(f"skin {key}", skin["model"], art_root)
        elif skin.get("build") not in BUILDS:
            out.append(f"skin {key}: needs a kit model or a build ({', '.join(sorted(BUILDS))})")
    return out


def backdrop_files(content: Content, art_root: Path) -> list[str]:
    out = []
    for scene in content.act.cutscenes:
        if not (art_root / scene.backdrop).is_file():
            out.append(f"cutscene {scene.id}: backdrop {scene.backdrop} is missing")
    for part in ("prologue", "opening"):  # the opening's stills (act `intro`, game/table/jobs.py)
        still = (content.act.intro or {}).get(part)
        if still and not (art_root / still).is_file():
            out.append(f"intro: the {part}'s still {still} is missing")
    return out


def ground_files(content: Content, art_root: Path) -> list[str]:
    """The ground painting the board loads for each zone: the file content/kit/index.json names under grounds
    (web/js/board/diorama/kit-files.js groundUrl), under art/kit/ (LESSONS R7: the check covers what the board
    loads, not a file named after the zone)."""
    index_file = Path(content.root) / "kit" / "index.json"
    grounds = json.loads(index_file.read_text()).get("grounds", {}) if index_file.is_file() else {}
    out = []
    for zone in content.zones.values():
        file = (grounds.get(zone.id) or {}).get("file")
        if not file:
            out.append(f"zone {zone.id}: the kit index (content/kit/index.json) names no ground painting for it")
        elif not (art_root / "art" / "kit" / file).is_file():
            out.append(f"zone {zone.id}: ground painting art/kit/{file} is missing")
    return out


def icon_files(content: Content, art_root: Path) -> list[str]:
    """An item's `icon` is a picture the sheet and the inventory show: web/icons/<icon>.jpg (docs/heroes.md 2)."""
    out = []
    for key, item in content.items.items():
        icon = item.get("icon")
        if icon and not (art_root / "web" / "icons" / f"{icon}.jpg").is_file():
            out.append(f"item {key}: icon web/icons/{icon}.jpg is missing")
    return out
