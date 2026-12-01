"""`plan <world>`: what the game asks for in every zone, indoor place and state of play (tools/music/wants.py),
then every track of the sheet: adopted, made, or to adopt or make, with the price. Free: it reads the files and
sends nothing.

    run_plan(deps, world) -> 0
    track_line(roots, track, tries, asked) -> (the line, its status)
"""

from tools.figures.prices import dollars
from tools.music import sheet_file, wants
from tools.music import tries as tries_file
from tools.music.lyria import PRICE_USD
from tools.music.status import status


def run_plan(deps, world: str) -> int:
    roots = deps.roots
    sheet = sheet_file.load(roots, world)
    tries = tries_file.load(roots, world)
    shown = roots.shown(roots.sheet(world))
    deps.say(f"{world}: {len(sheet.tracks)} tracks of {shown}; the tone: {sheet.tone}")
    deps.say("What the game asks for (a state names its folder, or falls back):")
    for line in wants.lines(roots, sheet, tries):
        deps.say(line)
    deps.say("The sheet's tracks:")
    asked = wants.asked(roots, world)
    states = []
    for track in sheet.tracks.values():
        line, state = track_line(roots, track, tries, asked)
        states.append(state)
        deps.say(line)
    paid = sum(1 for state in states if state.paid)
    adopt = sum(1 for state in states if state.word == "to adopt")
    word = "track" if paid == 1 else "tracks"
    deps.say(
        f"Left to pay: {paid} {word} (about {dollars(paid * PRICE_USD)}) (one try each). Left to adopt: {adopt} (free)."
    )
    return 0


def track_line(roots, track, tries: dict, asked: set) -> tuple[str, object]:
    state = status(roots, track, tries)
    if state.word in ("adopted", "made"):
        said = f"{state.word} ({roots.shown(state.path)})"
    elif state.word == "to adopt":
        said = f"to adopt from the archive's {track.source} (free)"
    elif state.word == "to make":
        said = f"to make, {dollars(PRICE_USD)}"
    elif state.word == "failed":
        said = f"failed ({state.note}): a second try needs --again with new words, {dollars(PRICE_USD)}"
    else:
        said = f"WRONG: {state.note}"
    if track.folder not in asked:
        said += " (nothing asks for it yet)"
    return f"  {track.id:<18} {track.kind:<8} {track.folder}: {said}", state
