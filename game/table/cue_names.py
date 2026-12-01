"""The one list of cue names both sides read: web/js/board/figures/cues.json (docs/contracts.md section 3).

`cues` are the cues the board plays, each with what it shows. `quiet` are the only names a plain state beat may
carry as its "what" (something that changed while nothing happens to a figure on the board), each with its reason.
The stagehand refuses to record any other name (game/table/stagehand.py), so nothing can happen without a picture.
`TABLE` are the names the table's own state beat (Table.publish_state, not a board event) may carry: a setting of
the table changed, and no figure on the board moves (tests/table/test_cue_names.py scans for them).

    CUES, QUIET                     the names, as frozensets
    TABLE                           the table's own state beats: "difficulty" (game/table/level.py), "sneak"
                                    (game/table/sneak.py), "heat" (game/table/heat.py); "agree" only in old logs
    load(path) -> (cues, quiet)     the two dicts of the file
    check_cue(name)                 ValueError for a cue the board does not play
    check_quiet(what)               ValueError for a state beat outside the quiet list
"""

import json
from pathlib import Path

LIST = Path(__file__).resolve().parents[2] / "web" / "js" / "board" / "figures" / "cues.json"


def load(path: Path = LIST) -> tuple[dict, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return dict(data["cues"]), dict(data["quiet"])


_cues, _quiet = load()
CUES = frozenset(_cues)
QUIET = frozenset(_quiet)
# the level changed (a foe's ac reads it), a hero sneaks or not, a mature act's heat (game/table/heat.py): nobody
# moves; "agree" is the agreement the lobby asked for before 2026-11-22, kept so an old log still reads
TABLE = frozenset({"difficulty", "sneak", "heat", "agree", "style"})


def check_cue(name: str) -> None:
    if name not in CUES:
        raise ValueError(f'the board plays no cue "{name}": add it to {LIST.name} with its handler first')


def check_quiet(what) -> None:
    if what not in QUIET:
        raise ValueError(f'a state beat "{what}" shows nothing: give it a cue, or a reason in the quiet list')
