# Many campaigns (package A, 2026-11-19)

The engine holds every campaign in `content/worlds/`. A campaign is one act of one world; its id is the act's id.
The story selector lists each act of each world, the host chooses one, and the game plays with that campaign's
content. A new world needs no code change: it appears once its files pass the check.

## The interface

```python
# game/content/load.py
load(root, world: str | None = None, act: str | None = None) -> Content
    # world: default the world whose acts name `act`, else the first world folder (with a world.json) by name
    # act: default that world's first act; an act the world does not list is a ContentError
every_campaign(root) -> list[tuple[str, str]]   # [(world, act)]: worlds by folder name, each world's acts in order
worlds(root) -> list[str]                       # the world folders with a world.json, by name
world_of(root, act) -> str                      # the world whose acts name `act`, else the first world

# game/content/library.py
load_all(root) -> tuple[dict[str, Content], list[str]]
    # {campaign id: Content} in the selector's order, and the problems: a campaign that cannot load ("vigil: ..."),
    # an act id in two worlds, a zone id in two worlds (the kit index names grounds by zone id)
check_all(contents, art_root, voices_file=None) -> list[str]
    # check.py on each campaign; each line "<campaign>: <problem>"; with two or more campaigns a problem found in
    # every one (shared catalogues) is listed once as "every campaign: <problem>"

# game/table/campaigns.py
library(content | {id: Content}) -> {id: Content}   # a Content alone is a library of its one campaign
listed(contents) -> [{id, name, tone, overview, cover}]
chosen(contents, campaign_id) -> id                 # Refused 400 "There is no such story. Choose A or B."
of(act_id, contents) -> {id, name} | None
```

**Where the table holds the content.** `Table(content, ...)` takes one `Content` or the dict of `load_all`.
`Table.contents` is every campaign by id (the story cards); `Table.content` is the content the game plays with:
the first campaign's in the menu, the chosen one's after `POST /api/new` (`game/table/choosing.py` `_change_to`
sets it), the saved game's own after a restart (`Table._load_or_new`). Every other module goes on reading
`table.content` (or the `Content` a stage or a job was given), so nothing else changed. A save in play whose act
the content no longer has is renamed `current.unknown-<time>.json`, the log says "The saved game plays the story
<id>, which this content does not have: it is kept as ..., and the table starts at the menu." (`game/table/saved.py`
`of_known_campaign`), and the table starts in the menu.

**The server** (`game/__main__.py` `build`): `load_all` and `check_all`; any problem prints "The content has N
problems:" and one line each, naming its campaign, and the server does not start. The speaker prepares the fixed
lines of every campaign; the voices catalogue is shared.

**The page.** The board fetches a zone from `/content/worlds/<world>/zones/<zone>.json`; it now takes the world
from the snapshot (`web/js/ui/board-view.js` passes `state.world` to `board.load(zoneId, world)`,
`web/js/board/index.js`). Before this it always asked for the Dappled Downs. The story selector already drew one
card for each campaign.

## The content tools

```
uv run python -m game.content check                                   every campaign; exit 1 on any problem
uv run python -m game.content new item <id>                           the shared catalogue
uv run python -m game.content new person <id> [--world W] [--act A]   into act A of world W
uv run python -m game.content new zone <id> [--world W] [--act A]     W's zones/<id>.json and its entry in A
uv run python -m game.content new world <id> [--act A] [--zone Z]     world.json (SRD credits copied from the first
                                                                      world), act A (default <id>-act-1), start zone
                                                                      Z (default <id>-start, the zone writer's room)
uv run python -m game.content new act <id> [--world W]                an act of W, last in its acts, starting in the
                                                                      start zone of W's first act
```

Defaults: `--world` the world of `--act`, else the first world (the Dappled Downs); `--act` that world's first act.
A world, act or zone id that exists is refused (act and zone ids over all worlds). After `new world` the check
lists only what is left to fill in, each line naming the new campaign:

```
- night-vigil: act night-vigil: the overview is empty: write it
- night-vigil: act night-vigil: the tone is empty: write it
- night-vigil: act night-vigil: the prologue is empty: write it
- night-vigil: act night-vigil: the opening is empty: write it
- night-vigil: act night-vigil: no ready heroes: name the heroes its lobby offers (content/heroes/)
- night-vigil: zone test-vale-start: the kit index (content/kit/index.json) names no ground painting for it
```

The first four lines and the heroes line are a new check (`game/content/check.py` `act_texts`): an act's name,
overview, tone, prologue and opening are not empty and it names its ready heroes.

## Decisions

- The writers left `game/content/__main__.py` for `game/content/writers.py` (item, person, zone) and
  `game/content/new_world.py` (world, act), so the command file stays the command line and each file stays small.
- A zone id is unique over all worlds, not only an act id: the kit index (`content/kit/index.json`) names a zone's
  ground painting by its id alone, and the board reloads only when the zone id changes.
- With one campaign every problem line names it ("runaway-bestiary: ..."); "every campaign:" is used only when
  there are two or more.
- A save of a campaign the content lacks does not stop the server: it is set aside like a save that cannot be read,
  and the table starts at the menu.
- In the menu, and after "Leave game", `Table.content` stays the last campaign's (the first one's at start): the
  menu shows no board, and a new game sets it.
- `load(root, act=...)` finds the act's world, so `load(root, act=campaign_id)` loads any campaign.

## Still to know

- `web/js/ui/seats.js` takes the hero portraits from `/art/portraits/runaway-bestiary/<hero>.jpg`. The heroes are
  shared, so a second campaign with the same heroes shows them; a hero with no portrait there shows none.
- `docs/SPEC.md` section 12 still names `new <item|person|zone>` only (outside this package's sections).
- An act with no `cover` shows an empty dark square on its story card; the check does not ask for a cover.
- A folder under `content/worlds/` counts as a world only once it has a `world.json`; from then on the server does
  not start until that world's campaigns pass the check.
- The remote test screens (`recordings/eye-remote.json`, the test machine) serve `content/` from one shared folder,
  `~/ai-dm-runner/content/`, synced with `--delete` from whichever worktree ran `go` last. A game served from
  another content root (a copy under `recordings/`) shows the remote's copy of the kit index and zones, not its own.

## Proof on screen (2026-11-19)

- `recordings/campaigns-a/`: the real content on port 8800, two seats (host page, guest by the API). The menu lists
  The Runaway Bestiary; Multiplayer, Play this story, both take a hero, Begin: Thimblewick and the Great Sneeze,
  as before.
- `recordings/campaigns-b/`: a copy of the content with `new world test-vale --act night-vigil`, filled in, a
  ground borrowed in the copy's kit index. The menu shows two cards; Night Vigil starts in "Test Vale Start" with
  both heroes on its spawns (`05-play.png`).
