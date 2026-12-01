# Contracts: the exact shapes

Every agent and every module works from these shapes. `docs/SPEC.md` says why. When code and this file disagree,
fix one of them in the same change.

Cells: a cell name is the column letters then the row number: `A1` is x=0, y=0; `Z1` is x=25; `AA1` is x=26;
`J26` is x=9, y=25. In JSON, a position is `[x, y]` (0-based ints). 1 square = 5 ft = 1 world unit on the board.

## 1. Content

### 1.1 `content/worlds/<world>/world.json`

```json
{
  "id": "dappled-downs",
  "name": "The Dappled Downs",
  "acts": ["runaway-bestiary"],
  "narrator": {"voice": "narrator"},
  "credits": {"title": "...", "author": "...", "license": "..."}
}
```

### 1.2 `content/worlds/<world>/acts/<act>.json`

```json
{
  "id": "runaway-bestiary",
  "name": "The Runaway Bestiary",
  "overview": "...", "tone": "...", "cover": "art/cutscenes/runaway-bestiary/great-sneeze.jpg", "intensity": "gentle",
  "prologue": "...", "opening": "...",
  "house_rules": ["Nobody dies in the Dappled Downs. A creature at 0 HP is caught: ...", "..."],
  "public_facts": ["..."],
  "zones": [
    {"zone": "thimblewick", "opens": "start", "start": true},
    {"zone": "underburrow", "opens": "start"},
    {"zone": "glimmerwood", "opens": {"quest": "..."}, "built": false}
  ],
  "levels": [{"level": 2, "pages": 1}, {"level": 3, "pages": 5}, {"level": 4, "enter": "snoozeberry-peak"}],
  "people": [
    {
      "id": "nib", "name": "Nib", "kind": "kobold", "model": "runaway-bestiary/nib",
      "zone": "thimblewick", "cell": "K23", "facing": 0, "side": "foe", "group": "pie-thieves",
      "posted": false, "talks": false,
      "holds": {"right": {"item": "pie"}, "left": {"item": "pie"}},
      "wears": {},
      "persona": "Head of Pie Acquisitions. Self-important, fast, squeaky.",
      "knows": ["..."], "secrets": ["..."],
      "ways": {"beat": "...", "befriend": "...", "trick": "..."},
      "flees": {"when": "alone", "to": "J24", "exit": "J26", "then": {"zone": "underburrow", "cell": "G9"}},
      "voice": "nib",
      "stats": {"hp": 5, "ac": 12, "speed": 6, "init": 2,
                "attacks": [{"id": "claws", "name": "claws", "to_hit": 4, "damage": "1d4+2", "reach": 1, "use": "claws"}]}
    }
  ],
  "companion": "folio",
  "quests": [{"id": "pie-panic", "name": "Pie Panic", "summary": "...", "giver": "maple", "hidden": false}],
  "defeat": "catch",
  "refuge": null,
  "cutscenes": [
    {
      "id": "toll-gate", "title": "The Toll-Bridge Company", "when": {"enter": "underburrow"},
      "backdrop": "art/cutscenes/runaway-bestiary/toll-gate.jpg",
      "stage": [{"who": "snikk", "cell": "E11"}, {"who": "fizzwick", "cell": "F11"}],
      "after": [{"who": "snikk", "walk": "V20", "why": "they hurry back to work their bridge"}],
      "lines": [{"by": "snikk", "mood": "fast-talking, salesy", "text": "..."}],
      "beat": "..."
    }
  ],
  "ready_heroes": ["roman", "nina", "dottie-ironmuffin", "..."]
}
```

- `cover`: the story card's painting, a file under the project root; the content check asks every act for one and
  refuses a cover that names a missing file (`game/content/check_cards.py`; `new world` and `new act` leave it to
  fill in). The story selector shows it at `/<cover>`.
- `role` (optional): who tells the story and how it speaks, one to three sentences in the second person ("You are the
  Dungeon Master of ..."): the DM's system prompt begins with it, then the voice rules. Without it the DM is today's
  "gentle, funny ... warm storybook narrator" (`game/dm/prompt.py` `TELLER`); one that is there is a text and not
  empty (`game/content/check_voice.py`; docs/notes/act-voice.md).
- `patience` (optional; docs/notes/patience.md): how the teller sounds when a player fools around, `{"amused",
  "irritated", "angry", "fed_up": "<text>", "mishaps": ["<an accident that fits this world>", ...]}`, every key
  optional. Each mood's text is told to the DM after the engine's own rule for that mood
  (`game/dm/prompt_patience.py` `RULES`, which it cannot take out); `mishaps` are the examples for a jinx or a hurt
  (else the engine's `DEFAULT_MISHAPS`). Only in the PATIENCE part of the turn prompt, which a calm player never gets.
  `game/content/check_patience.py` refuses another key, a mood that is not a written text, and `mishaps` that are
  not a list of written texts.
- `brief` (optional; docs/notes/last-fixes.md): `"near"`: every turn prompt gets PEOPLE HERE
  (`game/dm/prompt_people.py`): for each person or named creature of the act within 8 squares of a hero and in sight,
  nearest first and at most 4, the whole persona, what they can hand out, what they KNOW and their SECRETS (under the
  rule of a secret), and once "What is written here is the truth of this story. Never contradict it and never add
  to it: no new family, past, name or fact." Its own length limit (7,500 characters: the farthest person goes
  whole), not counted against the system prompt's. Absent: the turn prompt as before (`game/content/check_brief.py`).
- `people[]` covers everyone the act places: people, creatures, the companion. `kind` is a key of
  `catalog/kinds.json` or `"person"`. `stats` overrides the kind's numbers.
- `voice_of` (optional, a person's or a kind's; the person's comes first): `"none"`, a beast with no words (no `say`
  at all; the narrator tells its sounds), or `"few"`, one of the dead (a `say` of at most four words). The lint
  refuses a `say` that breaks it (`game/dm/lint_voice.py`); `game/content/check_voice_of.py` refuses another value.
- `stock` (optional): what a person can hand out with `give`: an item id (as many as the story wants: Maple's pies)
  or `{"item": "<id>", "count": n}` (n in all, n of 1 or more; `game/rules/stock.py`; what was handed out is
  `Game.handed`, `"<person>:<item>"` -> n, saved). A counted stock's row on the BOARD says what is left ("hands out
  hand-mirror (1 left)"); a `give` or a steal from it is refused when none is left.
- What a person sees (docs/sight-and-sneak.md section 1, `game/rules/notice_rule.py`): `facing` (degrees, 0 north,
  180 south; 180 when not given: the way it stands when placed), `sight` (squares, else its kind's, else 4) and
  `cone` (whole degrees from 1 to 360, the width of what it sees centred on its facing; else its kind's `cone`,
  else 180; `game/content/check_sight.py`). Its kind's `blindsight` (squares) lets it notice all round, never past
  its `sight`.
- `looks` (what the model shows) comes from `catalog/figures.json`; an entry may add `"looks"` to override it.
- `levels` (optional): the milestones of a level-up (docs/heroes.md section 4, `game/rules/levels.py`): the levels
  go 2, 3, 4 in order; each is reached when that many pages are home (`pages`), the party has been in a zone of
  the act (`enter`) or a quest of the act is done (`quest`). The content check (`game/content/check_levels.py`) refuses anything else, and a ready hero's
  class without its table up to the top milestone (`content/rules/classes.json`: `levels` and `subclass.levels`).
- `cutscene.when`: `{"start": true}`, `{"enter": "<zone>"}`, `{"meet": "<person id>"}`, `{"pages": N}`,
  `{"quest": "<quest id>"}` (that quest is done). Several keys must all hold at one moment: `{"quest": "tools",
  "meet": "lord"}` plays where the lord stands, once the quest is done, when a hero comes near him
  (`game/table/triggers.py`; `game/content/check_progress.py` checks every key and value). `{"in": "<zone of the
  act>"}` holds while the party is in that zone: `{"quest": "varga-key", "meet": "sabine", "in": "churchyard"}`
  plays only there (its speakers must stand there by their place, a story move or a flee).
- `gone` (optional, a creature the act places; docs/notes/crypt-fixes.md): its own words for its end, after its name,
  for the statuses of the act's defeat mode: `"gone": {"slain": "is destroyed: she falls and fades to nothing",
  "rested": "is gone for good: she has fled the crypt and the valley"}` (a catch act: `caught`). They replace the
  mode's words (`game/rules/defeat.py`) in the DM's facts, the aftermath, the BOARD's gone row and the lint
  (`game/content/check_gone.py`: a creature of the catalogue, the mode's statuses, a few words each). In a slay act
  `"cue"` says how its rested end is shown: `"rested"` (the default: the pale light of the laid to rest) or `"fade"`
  (a plain fade with no light: one let go, or gone by a bargain; `defeat.end_cue`, docs/notes/last-look.md).
- `moves` (optional, a person; `game/rules/story_moves.py`): `[{"when": {"quest": "<quest id>"}, "zone": "<built
  zone of the act, not their own>", "cell": "<a free square there>"}]`. When the quest is done (the moments quests
  finish) the figure goes there once: out through the nearest way out when a hero sees it (a `flee` cue), else at
  once, with a quiet `story_move` beat; one already in that zone stays; the BOARD then says "went to <zone>; not
  here" (`game/content/check_moves.py`; `Game.moved` keeps "<person>:<n>").
- **The act's rules** (docs/notes/act-rules.md; each optional, today's rule the default, so an act that names none
  plays as the Dappled Downs):
  - `defeat`: `"catch"` (default: a creature at 0 HP, befriended or tricked is caught, bursts into pages, its kind's
    page is home) or `"slay"` (at 0 HP it is slain: it falls, lies a moment, fades and is gone; befriended (laid to
    rest) or tricked it is rested: a pale light rises through it and it fades; `Game.pages` is never touched). The
    DM's words for either come from one table, `game/rules/defeat.py`. A slay act's house rules never say "page"
    (`game/content/check_defeat.py`).
  - a quest's `done` (`game/rules/quests.py`), one of `{"gone": ["<figure id or kind>", ...]}` (each figure caught,
    slain or rested; a kind counts one gone figure of that kind each time it is named), `{"enter": "<zone>"}` (the
    party has been there), `{"holds": ["<item>", ...]}` (the heroes hold, wear or carry them between them),
    `{"quests": ["<quest id>", ...]}` (those are done), `{"unlocked": "<door square or name>"}` (that door's story
    lock is open for good: section 1.3), `{"told": true}` (the DM says so with the `quest` act). The
    game marks an open quest done the moment its rule holds, outside a fight, when a job settles (a quiet
    `quest_done` beat). A quest with no `done` stays open for ever. A hidden quest waits until the DM opens it.
    `game/content/check_quests.py` checks the names.
  - progress by quests: `{"quest": "<id>"}` beside `pages` and `enter` in a level milestone, a zone's `opens`
    (`{"pages": N}`, `{"enter": "<zone>"}` or `{"quest": "<id>"}`) and a cutscene's `when`.
  - `refuge`: `{"zone": "<built zone open at the start>", "place": "<a named place of it>", "line": "<one sentence
    the DM is told>"}`. A fight that ends with every hero down: each hero stands again at 1 HP, the party (heroes
    and followers) is put on free squares at the place (a `travel` cue, `"refuge": true`), `Game.defeats` + 1, no
    rematch is recorded, and the aftermath tells the defeat, where they wake, the line and the count. Without a
    refuge the beaten party lies there and comes round at half health, as before (`game/content/check_refuge.py`:
    four free squares within four squares of the place).
- `spared` (optional, a person; package G1, `game/rules/spared.py`): one sentence, in the act's voice, that a player
  reads when a blow is refused: `"spared": "He does not move, and your blow finds only cold air. He smiles as if you
  had bowed."`. Nobody can attack, shove, steal from or cast a harmful spell at that figure (each is refused with
  the sentence; an area spell that would catch them too); the DM's `fight` and `catch` name them and are refused
  ("Lord Aurel Varga cannot be harmed: ..."); they never join a fight's order; the DM's board row ends "cannot be
  harmed: <sentence>". Their side stays what the act says (and their ring its colour); a spared person is a
  `friend` or `neutral` (`game/content/check_spared.py`).
- `boss` (optional, a person; package M, `game/rules/music_mood.py`): `true` makes a fight that holds them a boss
  fight: the snapshot's `music` says `"boss"` (section 2) and the zone plays its `boss` music (section 1.3).
- a cutscene's `music` (optional; package M): `{"place": "themes", "mood": "lord"}`, the track it plays while it
  plays (its card and its lines), the folder `music/themes/lord/`; the snapshot's `music_scene` carries it.
- **A mature act** (optional; package H, docs/notes/mature.md, `game/content/mature.py`): `"rating": "mature"` (the
  only rating; absent: a story for everyone, as before), `"mature": ["<a line for the DM's mature block>", ...]`
  (only in a mature act; each a written text, told after the fixed rules, which it cannot take out), and a person's
  `romance`, only in a mature act:
  `{"draws": "<what draws them to someone>", "pace": "slow" | "steady" | "quick", "refuses": "<what they will not do
  or accept>", "jealous_of": ["<person id>", ...], "guards": ["<person id>", ...], "card": "<interlude card id>",
  "limit": "warm" | "close"}` (`limit` optional: the bond never passes it; `game/content/check_limit.py`), the card
  a painting at `art/cutscenes/<act id>/<card>.jpg`. The pace is counted in talks, never in time
  (`game/table/romance_pace.py`): a talk is a DM reply to a hero's player's words in which the person has a line
  (`Game.talks`, `"<person>:<hero>"`, saved); a bond moves up at most once in 1 (quick), 2 (steady) or 4 (slow)
  talks (the first move up is free; `Game.bond_up` keeps the count at the last); moving down is always allowed. `jealous_of`: they are jealous when a person it names
  is close or lover with a hero they are warm to themselves; `guards` (optional): they are jealous when any hero is
  close or lover with a person it names, whatever they feel for that hero (a betrothed, a bride; the BOARD's
  JEALOUSY line, `game/dm/board_bonds.py`). `game/content/check_mature.py` refuses another rating, `mature` lines or a
  `romance` in an act with no rating, an empty or missing `draws` or `refuses`, another pace, a `jealous_of` or
  `guards` that names someone who is not a person of the act or itself, and a card with no file; `check_adults.py` refuses, in a
  mature act, a person whose persona, looks, knows or romance texts say child, children, kid, boy, girl, teen(ager),
  underage, youngster (and their -ish, -like, school- forms) or an age under eighteen ("16 years", "fifteen-year-old",
  "aged 12").
- `life` (optional, townsfolk; docs/decisions.md section 2): 2 to 6 activities
  `{"do": "take a pie out of the oven", "at": "the oven", "emote": "cheer"}`. `at` (optional): a named
  place, object or door of the person's zone, or a cell, at most 10 squares from the person's `cell`; without it
  the activity is at their `cell`. `emote` (optional): one of the board's emotes (`stagehand.EMOTES`). The content
  check refuses anything else. `"life": []` opts a figure out of ambient life (the Grand Pie keeps still); a
  figure with no `life` key gets the default idle life (docs/decisions.md section 2a).
  `stage` moves figures to cells before the lines (they walk there); `after` walks them away after it.

### 1.3 `content/worlds/<world>/zones/<zone>.json`

The old battle-map format, ported: `id, name, place, width, height, light, tint, rows[] (one string per row),
legend {char: tile}, doors {cell: {name, lock?, home?, kept_by?}}, exits {cell: {to (label), zone, arrive (cell)}},
objects {cell: {name, uses[]}}, spawns {hero: [[x,y]...]}, diorama {lighting, recipe, buildings[], props, tiles3d,
models[] ({set, at:[x, z], turn, scale, tint}), rock, drop, bright, beyond}`. Blocking and rough tiles as in
`game/rules/grid.py`. `diorama.beyond` (optional): `"plain"` draws plain ground past the map's edge, the painting's
border colour darkened (`web/js/board/ground-beyond.js`); without it the painting runs on there, mirrored. Either way
the zone's own plants run on past the edge, open grass grows into wood when `props` has a `tree` list, and everything
melts into the preset's haze (`web/js/board/diorama/beyond-plants.js`, `fog.js`).
`diorama.camera` (optional): `{"yaw": 45}`, degrees the opening view is turned from north up (90: north on the
right; `web/js/board/camera.js openYaw`, checked by `game/content/check_camera.py`). A compass on the board turns
with the camera (`web/js/ui/compass.js`).

A cutscene's `after` walk of someone the same cutscene staged needs a `why`, the story's reason they leave
(`game/content/check_staged_stay.py`, owner 2026-11-22): otherwise let them stay, or play the cutscene where they
stand (`{"meet": "<id>"}`) with no stage.

`diorama.lighting` (docs/notes/last-look.md): a preset's name of `web/js/board/diorama/presets.js` (`day, dusk,
night, overcast, torch`; `"sky"`: the zone's `tint`, the story's hour, picks it), or the zone's own light over a
preset (`web/js/board/diorama/lighting.js`): `{"preset": "dusk", "sun": {"colour": "#rrggbb", "strength", "from":
[east, up, south]}, "sky": {"top", "bottom", "strength"}, "shadow", "ground": [r, g, b], "seen", "cutout", "shade",
"haze": "#rrggbb", "lamps", "indoor", "indoorFill", "figureFill", "post": {"glow", "glowFrom", "vignette",
"blur"}}`, any of them; sun, sky and post replace the preset's field by field, the rest whole; no `preset`: the
hour's. `game/content/check_lighting.py` checks each field's shape.

**Tints** (`"#rrggbb"`, multiplying a piece's own colours on its own material; left out, the piece is as before;
`game/content/check_tints.py`): a recipe's `walls.tint`, `roof.tint`, `roof.gableTint` (the painted gable and its
plaster), `doorTint` (the door painting, both faces of the leaf) and `windowTint` (the window painting with its
shutters; the lit glass is not tinted); a zone's `tiles3d` choice, `run` or `run.top` choice `tint`; a `models[]`
entry's `tint` (every part of the set it places, over the set's own part tints).
An exit may be `"closed": "<why>"` (its zone is not open or not built). `"long_rest": true` (optional): the party may
take a long rest here (a village with beds; `game/rules/rest.py`); a short rest needs no flag.
`"critters": {"<kind>": <count>}` (optional): the critters that live here (docs/decisions.md section 7); every
kind is a key of `content/catalog/critters.json`.

The music (package M; docs/notes/music.md, `game/content/check_music.py`): `"music": {"place": "village", "explore":
"grim", "danger": "dread", "fight": "combat", "boss": "<mood>"}` names a folder `music/<place>/<mood>/` for each state
of play (`place` and `explore` required; boss falls back to fight, fight to danger, danger to explore; a folder with
no track falls back too). `"ambience": "<name>"` names the zone's loop, `music/ambience/<name>/`. A named place
(`places[]`) may give its own `"music"` (a state it leaves out plays the zone's) and `"ambience"`, heard while a hero
stands inside the roofed building that holds its square; then the zone's loop is hushed and muffled.

A door's `lock` (package G1, `game/rules/doors.py`): absent (not locked); a number, today's lock (the DC to pick or
force it: it stays shut, nothing in play opens it); or a **story lock** `{"key": "<item id>"}` or `{"key": null}`
(no key: only its keeper's word opens it). `kept_by` (optional) lists the people of the act who keep the door. A
story lock opens for good in two ways: a hero who carries the key (in a hand, worn or in the pack) walks through
the door, the ordinary way of opening one (the key stays with the hero); or the DM's `unlock` (section 5), accepted
only when one of its keepers stands within 3 squares of the door or of a hero, or a hero here carries its key.
`Game.doors_unlocked` keeps `"<zone>:<first square>"` of each (saved); an unlocked door stands open
(`doors_open`), so paths, sight and the board follow; a quiet `unlock` state beat tells it (section 3).
`game/content/check_doors.py`: a key is an item of the catalogue, every keeper a person of the act, a story lock
has a key or a keeper.

```json
"AH10": {"name": "the church door", "lock": {"key": null}, "kept_by": ["emeric"]},
"H27": {"name": "a barred cottage door", "lock": 20}
```

### 1.3b `content/catalog/critters.json`

```json
{"crow": {"file": "art/vendor/<cc0-pack>/crow.glb", "size": 0.35, "moves": "fly", "on": ["grass", "dirt"]}}
```

`moves`: `fly`, `hop` or `scurry`. `on`: the ground (legend tile names) it is placed and moves on. A missing file is
an error at load. Only CC0 models (docs/CREDITS.md). Critters are drawn by each screen, never in the state.

### 1.4 `content/catalog/figures.json`

```json
{
  "runaway-bestiary/nib": {
    "file": "art/models/runaway-bestiary/nib.rigged.glb",
    "front": 270, "size": "small", "tall": 1.0, "moves": "walk",
    "clips": ["idle", "walk", "attack", "hit", "fall"],
    "bones": {"right": "R_Hand", "left": "L_Hand", "head": "Head", "back": "Spine02"},
    "hide": [],
    "looks": "a rust-red kobold with a clipboard at his hip and a quill behind his ear"
  },
  "runaway-bestiary/folio": {"file": "art/models/runaway-bestiary/folio.glb", "front": 280, "size": "small",
    "moves": "fly", "clips": [], "bones": {}, "looks": "a big, battered leather book with a gold clasp"}
}
```

`clips` lists the roles the file really has. `bones` is empty for a static model; props then sit at fixed offsets.

Any entry may have a `tint`: a colour `"#rrggbb"` that multiplies the model's own colours on the board (white
changes nothing; a held prop is not tinted). A **variant** is the same model as another entry, with its own size,
height and tint:

```json
"karnholt-vale/grave-brute": {"of": "karnholt-vale/risen-dead", "tall": 1.3, "tint": "#806a56",
  "looks": "a huge dead man, far taller than a living one, dark with grave earth ..."}
```

It gives only `of`, `size`, `tall`, `tint` and its own `looks` (required); `file`, `clips`, `bones`, `front`,
`moves`, `hide`, `emotes` and `offsets` are always the named entry's. A size, height or tint it does not give is
the named entry's too. A variant of a variant is refused. The loader (`game/content/variants.py`) and the page
(`web/js/board/figures/variants.js`) resolve a variant into a complete entry that keeps `of`; the content check
(`game/content/check_variants.py`) refuses a variant of nothing or of a variant, a field a variant may not give,
a variant without looks, a tint not written `#rrggbb`, and a `looks` still the figure tool's placeholder "LOOK AT
THE MODEL AND WRITE THIS". A figure's weapon is never in its entry: it is what the person `holds` in the act.

### 1.5 `content/catalog/kinds.json`

```json
{"kobold": {"name": "kobold", "model": "creatures/kobold", "size": "small",
            "stats": {"hp": 5, "ac": 12, "speed": 6, "init": 2,
                      "attacks": [{"id": "claws", "name": "claws", "to_hit": 4, "damage": "1d4+2", "reach": 1, "use": "claws"}]},
            "voice": "kobold", "spawnable": true, "type": "dragon",
            "saves": {"str": -2, "dex": 2, "con": -1, "int": -1, "wis": -2, "cha": -1}}}
```

- `worlds` (optional; package G1): the world ids the kind belongs to, `"worlds": ["karnholt-vale"]`; without it the
  kind belongs to every world. A campaign's content holds only its world's kinds (`game/content/load.py`
  `of_world`), so only they are offered to the DM ("Kinds you may spawn"), accepted by `spawn`, and known to the
  act's checks (a quest's `gone`, a person's `kind`). `game/content/check_kinds.py`: a list of world folders that
  exist; a person of the act whose kind is another world's is named. Every kind of the real catalogue names its
  world. A spawnable kind needs a `voice`.
- `tags` (optional): plain words a thrown thing can hurt, `"tags": ["undead"]` (an item's `thrown_at`, section 1.6;
  `game/content/check_flasks.py`). The three risen dead and the night bride carry `undead`.
- `type` is the SRD creature type (a smite's fiend or undead); `saves` the stat block's saving throw bonuses
  (`game/rules/saves.py`; a figure of no kind saves at +0). A `"magic resistance"` trait gives advantage on saves
  against spells.

### 1.5b `content/rules/spells.json` (the SRD 5.2.1 spells of levels 0 to 2, `game/rules/spellbook.py`)

```json
{"spells": {"sacred-flame": {"name": "Sacred Flame", "level": 0, "school": "evocation", "classes": ["cleric"],
  "cost": "action", "range": 12, "roll": "save", "save": "dex", "half": false, "damage": "1d8", "type": "radiant",
  "play": true, "text": "..."}}}
```

- `range`: squares, `"touch"` or `"self"`. `roll`: `attack` (with `attack`: `ranged` | `melee`; `rays` for several),
  `save` (`save` the ability, `half` on a success; `area` a sphere's radius in squares; `shape` a cone or a cube from
  the caster, `{"kind": "cone" | "cube", "size": squares}`, with `range: "self"` and `aim: "foe"`, and `push` the
  squares a creature that fails is pushed away: docs/heroes.md section 8), `auto` (sure hit: `darts`
  and `dart`; `smite: true` right after a melee weapon hit), `heal` (`heal` dice + the modifier) or `buff`.
  `effect` (`{"kind": "ac" | "mage-armor" | "speed" | "bless" | "bane" | "mark" | "favor" | "aid" | "weapon" |
  "blur", ...}`), `concentration`, `lasts` (`fight` | `rest` | `long`: no clock, docs/notes/heroes.md), `targets`
  (several), `rider` (`slow` | `sap` | `guided`), `burst` (Ice Knife), `higher` (what each slot level above adds:
  `damage`, `heal`, `darts`, `rays`, `targets`, `value`, `burst`), `aim` when not the default (harm: foe; heal and
  buff: friend; range self: self). `play: false`: on the sheet, "not in play yet", never on the turn bar.
- `content/rules/classes.json` `<class>.spellcasting`: `{"ability", "cantrips": {"1": 3, "4": 4}, "prepared":
  {"1": 4, ...}, "slots": {"1": {"1": 2}, "3": {"1": 4, "2": 2}}, "changes": "long" | "one" | "level", "book"?:
  {"1": 6, "per_level": 2}}`; a feature's `spells` are always prepared, its `free` `{spell: n}` casts with no slot a
  long rest. A species option's or trait's `spells` `{"<level>": [ids]}` and `free`. A background's `list` is its
  Magic Initiate list.
- A hero's `spells`: `{"cantrips": [...], "book"?: [...], "prepared": [...], "initiate"?: {"list", "ability",
  "cantrips": [2 ids], "spell": id}}`, held to the class tables by `game/content/check_spells.py`.

### 1.6 `content/catalog/items.json` and `skins.json`

```json
{"pie": {"name": "pie", "words": ["pie", "pies"], "slot": "hand", "use": "food", "skin": "pie-berry",
         "stats": {}},
 "quarterstaff": {"name": "quarterstaff", "words": ["staff", "quarterstaff"], "slot": "hand", "use": "staff",
                  "skin": "staff-wizard",
                  "stats": {"damage": "1d6", "versatile": "1d8", "type": "bludgeoning", "props": ["versatile"]}}}
```

```json
{"pie-berry": {"model": "made/pie.glb", "length": 0.3, "grip": 0.5, "rest": "flat"},
 "staff-wizard": {"model": "made/staff-wizard.glb", "turn": [0, 0, -2], "length": 1.0, "grip": 0.45,
                  "rest": "up", "hand": "right"}}
```

- `stats.thrown_at` (optional; `game/rules/flasks.py`): what the thing does thrown at a figure, `{"tags": ["fiend",
  "undead"], "damage": "2d8", "type": "radiant", "range": 4}` (holy water, SRD 5.2.1). A hero who holds it or carries
  it has the attack `<item>` (the item's own id; ranged, Dexterity and proficiency, to `range` squares); the damage
  lands only on a figure whose kind carries one of the tags, and the thing is used up, hit or miss.
- `worlds` (optional, as a kind's): the world ids the item belongs to, `"worlds": ["dappled-downs"]`; without it
  the item belongs to every world (the heroes' weapons and gear name none: the same heroes play every campaign). A
  campaign's content holds only its world's items (`game/content/load.py` `of_world`), so the DM is offered ("Items
  you may give") and every rule reads only those. `game/content/check_item_worlds.py`: a list of world folders that
  exist; a person of the act who holds, wears or stocks, or a ready hero who holds, wears or carries, an item of
  another world is named. The first story's things name `dappled-downs`, the gothic story's `karnholt-vale`.

A skin's `turn` (optional, degrees about the fixed x, then y, then z, before its `lean`) stands a generated model
that came lying or tip down: after it the model's long axis is +Y with the handle at the bottom and its flat side
+Z (`web/js/board/figures/props.js`); the content check wants three numbers. `hand` is the hand it is meant for
(a bow and a shield in the left); only the weapons dev page reads it: in play the server puts a drawn thing into
the first free hand, right first, and a weapon readied for an attack into the right hand (`game/rules/hand.py`,
`readying.py`), so a bow can be in the right hand. An item is no focus by itself: a hero's file may carry
`"focus": "<item id>"` (the wizards: `"quarterstaff"`, an item the hero starts with), and that hero's spell readies it
from the pack (section 2). The starter weapons (`docs/weapons.md`) are `made/<skin>.glb`.

An owned or held item is `{"item": "<id>", "skin": "<id>"?}`; no skin means the item's default; a hero's own skin
(the bard's dagger, `dagger-bard`; the cleric's shield, `shield-cleric`) is written on its `holds` and `inventory`
entries and kept through equip, drop, pick up and give. `use` picks the attack move and clip (`staff` chops,
`blade` slashes, `dagger` stabs, `spear` thrusts (a spear, and a javelin used in melee), `axe` hacks (a mace, a
flail, the greataxe, the handaxe), `bow` shoots, `thrown` throws, `claws` swipes, `food` throws).
Every item has an `icon`: a picture in `web/icons/<icon>.jpg` (the sheet and the inventory show it; the content
check fails on a missing one). `stats` hold the book's numbers: a weapon's `damage`, `type`, `cat`, `kind`,
`props`, `mastery`, `range` (normal and long, in squares), `versatile`, `ammo` (a bow's: the item it shoots,
`arrow`); an armour's `ac`, `cat` (light, medium, heavy, shield), `str`, `stealth`. `slot` is `hand` or `body`.
A kind (1.5) may carry `immune` and `resist` (damage types of its SRD stat block), `blindsight` (squares) and `cone`
(degrees, 1.2).

The rules of the SRD 5.2.1 are `content/rules/` (`classes`, `species`, `backgrounds`, `feats`, `combat`), loaded as
`Content.rules`. A ready hero's file (`content/heroes/<id>.json`) is the character: its `hp`, `ac`, `speed`,
`init`, `prof`, `checks` and weapon attacks must equal the derivation (`game/rules/sheet.py`;
`game/content/check_heroes.py`); its `armor` is worn on the body at Begin, every other carried thing not held is
in the pack. An `inventory` entry may carry `count` (`{"item": "javelin", "count": 8}`: the kit's 8 javelins, one
held or packed thing each); a hero with a bow carries its ammunition (`game/content/check_gear.py`). Its `portrait`
(optional) is the HUD picture, a file under the project root (`"art/portraits/the-invitation/mara.jpg"`); without one
it is `art/portraits/runaway-bestiary/<id>.jpg`. The check makes sure the file of every ready hero exists
(`game/content/check_cards.py`); the snapshot's `portraits` names it.

### 1.7 `content/catalog/voices.json`

```json
{"narrator": {"kokoro": {"voice": "bm_george", "lang": "en-gb", "speed": 0.86}},
 "nib": {"kokoro": {"voice": "bm_daniel", "lang": "en-gb", "speed": 1.08}}}
```

An `elevenlabs` entry may carry `"direction"`: a few plain words (under 30 letters) sent as a standing direction
tag before every line of that voice, before the mood's tags (`[strong German accent] [precise] ...`); the
content check refuses anything else (docs/notes/voices-cast.md).

## 2. The snapshot (`state` in every beat, `GET /api/state`)

```json
{
  "v": 812, "game": "g-20261114-1530", "phase": "play", "mode": "multiplayer",
  "world": "dappled-downs", "act": "runaway-bestiary", "zone": "thimblewick",
  "zones_open": ["thimblewick", "underburrow"],
  "host": "host",
  "seats": [{"id": 1, "hero": "roman", "owner": "host", "owner_name": "Roman", "online": true, "played_by": "host"},
            {"id": 2, "hero": "nina", "owner": "c-7f3a", "owner_name": "Nina", "online": true, "played_by": "c-7f3a"}],
  "figures": [
    {"id": "nib", "name": "Nib", "kind": "kobold", "model": "runaway-bestiary/nib", "zone": "thimblewick",
     "cell": [10, 22], "facing": 180, "side": "foe", "hp": 5, "max_hp": 5, "ac": 7,
     "holds": {"right": {"item": "pie", "skin": "pie-berry"}, "left": {"item": "pie", "skin": "pie-berry"}},
     "wears": {}, "status": "here", "seat": null, "follows": null, "posted": false, "inspired": 0, "sight": 4}
  ],
  "ground": [{"id": "g3", "item": "pie", "skin": "pie-berry", "zone": "thimblewick", "cell": [11, 23]}],
  "fight": {"round": 1, "order": ["roman", "gorp", "nina", "nib"], "at": 0, "current": "roman",
            "action_used": false, "bonus_used": false, "move_left": 7, "speed": 7},
  "floor": {"open": false, "why": "The DM is thinking.", "busy": "dm"},
  "paused": {"by": ["Roman"]},
  "cutscene": null,
  "pages": ["kobold"],
  "quests": [{"id": "pie-panic", "name": "Pie Panic", "summary": "Side quest. Forty pies ...", "state": "open"}],
  "portraits": {"roman": "/art/portraits/runaway-bestiary/roman.jpg", "nina": "/art/portraits/runaway-bestiary/nina.jpg"},
  "map": {"zone": "thimblewick", "doors_open": ["I15"], "doors_unlocked": [], "blocked": [[9, 24]], "fog": {"seen": "00ff...", "known": "00ff..."}},
  "rest": null,
  "difficulty": {"level": "story", "levels": [
    {"id": "story", "name": "Story", "about": "Foes are easy to hit and seldom hit you."},
    {"id": "easy", "name": "Easy", "about": "Foes are a little easier than written."},
    {"id": "standard", "name": "Standard", "about": "The foes as the book has them."},
    {"id": "hard", "name": "Hard", "about": "Foes are harder to hit and hit more often."}]},
  "players": [{"id": "host", "name": "Roman", "online": true, "host": true, "watching": false}],
  "campaign": {"id": "runaway-bestiary", "name": "The Runaway Bestiary"},
  "campaigns": [{"id": "runaway-bestiary", "name": "The Runaway Bestiary", "tone": "...", "overview": "...",
                 "cover": "/art/cutscenes/runaway-bestiary/great-sneeze.jpg"}],
  "invite": null,
  "replies": ["Ask Nib where the pie went", "Back away slowly"],
  "music": "explore",
  "music_scene": null,
  "mature": null,
  "seq": 214
}
```

A mature act's block (`game/state/mature_view.py`; null in the menu and in an act with no rating):

```json
"mature": {"rating": "mature", "notice": "A story for adults: desire, nudity and sex are part of it.",
           "agreement": "I am an adult and I agree to a mature story. The host chooses ...",
           "heat": "veiled", "heats": [{"id": "veiled", "name": "Veiled", "about": "..."},
                                       {"id": "explicit", "name": "Explicit", "about": "..."}],
           "agreed": ["host"], "bonds": {"sabine": {"roman": "close"}, "dorka": {"roman": "warm"}},
           "interlude": {"hero": "roman", "with": ["sabine"], "card": "/art/cutscenes/the-invitation/interlude-sabine.jpg"}}
```

- `agreed`: the player ids who ticked the agreement in this game's lobby. `bonds`: person id -> hero id -> `warm`,
  `close` or `lover` (a `stranger` is not listed). `interlude`: the one open now (from its open beat to its close
  beat), else null; while it is open `music_scene` is `{"place": "themes", "mood": "romance"}`.
- A mature act's story card in `campaigns` also has `"rating": "mature"` and its `"notice"`; any other card has
  neither key.

- `music` (package M, `game/rules/music_mood.py`): the state of play for the music, one word: `"explore"`;
  `"danger"` when, outside a fight, a foe (side `foe`) stands among the snapshot's figures in sight (section 8a's
  rule: one the heroes cannot see does not count); `"fight"` in a fight; `"boss"` in a fight whose order holds a
  person the act marks `"boss": true`. Null in the menu. The page follows a higher word at once and a lower one only
  after it held for three shown states with a new `v` or `seq` (`web/js/play/music-mood.js`), so it never flickers.
  `music_scene`: `{"place", "mood"}` of the cutscene that plays now when it names a track, else null.

- `phase` (docs/SPEC.md section 5b): `menu` (no game chosen: `game` is `""`, `world`, `act` and `zone` are `""`,
  no figures, seats or ground, `map.fog` null, `mode` and `campaign` null), `lobby` or `play`. A fresh server starts
  in `menu`; only a game in play goes on from a save (a saved lobby loads as `menu` at its difficulty).
- `mode`: `solo` (only the host takes heroes; anyone else watches) or `multiplayer` (anyone takes a hero); null in
  the menu. A save from before the mode loads as `multiplayer`.
- `campaign`: the game's story `{id, name}`, null in the menu. `campaigns`: the story cards, one for each act of
  each world (worlds by folder name, each world's acts in order; `id` is the act's id), in every phase (the host's
  title offers New Adventure in play too): `cover` is a URL under `/art/` (null when the act names none).
- `invite` (only in a multiplayer lobby, else null): `{"url", "lan", "here"}`: the hub address (`DM_PUBLIC_URL`),
  the same-Wi-Fi address (only when `DM_HOST` listens beyond this Mac: `make play-lan`), and the second window on
  this Mac (`http://guest.localhost:<port>`; null on the hub, and null when `DM_HOST` is one address that is not
  loopback). Each is null when it does not apply
  (`game/table/invite.py`).
- `ready` (lobby only): the hero cards `[{id, name, species, class, taken_by}]`. `players`: everyone seen at the
  table (`game/table/players.py`).

- `style` (lobby and play; null in the menu; docs/notes/dm-style.md, `game/rules/style.py`): the host's DM sliders,
  `{"sliders": [{"id": "gore", "name": "Gore", "level": 3, "top": 4, "steps": ["None", "Light", "Real", "Graphic",
  "Brutal"]}, ...]}` in order: permissive, adult, evil, gore, guidance, humour, detail, crude. `steps` holds the
  names of steps 0 to `top`; the adult slider's `top` is 2 in an act not rated for adults.

- `difficulty` (lobby and play; docs/SPEC.md section 5a, `game/rules/difficulty.py`): the table's level and every
  level in order. A level adds its number (story -5, easy -2, standard 0, hard +2) to a foe's to-hit and to a foe's
  AC at the moment of a roll; heroes, friends and neutrals keep theirs. A figure's `ac` is the AC a roll against it
  must reach now: for a foe, after the level (Nib's book AC 12 shows as 7 at story); for anyone else, its own.

- `map.fog` is `{"seen": "<hex>", "known": "<hex>"}`: one bit a square, row by row from the top-left, the first
  square in the highest bit of the first byte; `seen`: in the party's sight now; `known`: seen at some time.
- `fight` is `null` outside a fight. No other field speaks of turns.
- A hero figure also carries `pack` (`[{item, skin}]`, one entry a thing: 20 arrows are 20 entries; the sheet's
  `gear.pack` gives one entry a thing and look with its `count`, its `name` "Javelin x8" when more than one), `attacks` (the turn bar's: `{id, name, kind, roll, use,
  reach, range, uses, left, bonus, cost: "action" | "bonus" | "free", group: "weapon" | "cantrip" | "spell" |
  "feature" | "common", level, aim: "foe" | "friend" | "self", title}`, only what the hero can make now: a weapon
  held, one in the pack it can ready (below), the extra attack of a second Light weapon (`<item>-offhand`, a bonus action, offered while
  a Light weapon is in each hand and refused in words until a Light weapon attacked this turn), its spells, the
  class features it uses (`second-wind`, `action-surge` (cost `free`), `lay-on-hands`, `bardic-inspiration`,
  `steady-aim`: kind `feature`, `left` the feature's uses left, Lay on Hands its pool of hit points;
  `game/rules/feature_use.py`), the Unarmed Strike) and `sheet`: the character sheet, exactly as docs/heroes.md
  section 2 shows it (`game/state/sheet_view.py`; `subclass` is null, then `{id, name}` from level 3; `pending` is
  the level-up's picks not made yet; `waiting` the hint "Level 3 is waiting: make your level 2 choices first" when
  the next level is due and held back by them, else null: the sheet shows it and the screen that plays the hero
  shows it once as a calm note, `web/js/ui/heroes/level-wait.js`). A hero's `ac`, `max_hp` and attacks are derived by the book from its sheet,
  what it holds and wears, and the spells that last on it.
- A spell entry of `attacks` (its id is the spell's): `group` `cantrip` (level 0, `left` null) or `spell`
  (`level` 1 or 2, `left` the slots that can cast it plus its casts with no slot, `slots` the slot levels it can be
  cast with now, `free` its casts with no slot left); `roll` `attack` | `save` | `auto` | `heal` | `buff`; `cost`
  `action` | `bonus`; `aim` `foe` (harm, Hunter's Mark, Bane, a smite) | `friend` | `self`.
  A cone or a cube (Burning Hands, Thunderwave) also has `"shape": {"kind": "cone" | "cube", "size": 3}` and
  `"areas": {"<foe id>": [[x, y], ...]}`: for each standing foe it can be aimed at now (in range and in the caster's
  sight), the squares it would cover (on the map, in the caster's sight). The page tints them while the pointer is
  on that foe with the spell chosen; it never computes a shape.
- **The numbers of an entry** (docs/action-panel.md section 2; `game/state/entry_numbers.py`, `weapon_words.py`):
  every entry of `attacks` also has `to_hit` (the attack roll's bonus, null with no attack roll), `damage` (the dice
  the sheet shows: "1d8+3", "3d4+3" for magic missile, "3 x 2d6" for rays, a heal's healing, "" for none), `type`
  (the damage type or ""), `save` (`{"ability": "dex", "dc": 13}` for an entry the target saves against, else
  null; Shove's is `{"ability": "str", "or": "dex", "dc": 9}`: the foe saves with its better one), `math` (the parts
  the server adds, in the book's order, `[label, number | null]`, a dice part null: `{"to_hit": [["Strength", 3],
  ["Proficiency", 2]], "damage": [["1d8", null], ["Strength", 3]]}`; a save's DC is `"dc": [["Base", 8],
  ["Proficiency", 2], ["Charisma", 3]]`; a key with no parts is left out, `{}` for none) and `about` (what it does:
  a spell's catalogue `text`, a weapon's kind, properties and mastery, a feature's `text`, a move's rule; never
  empty). A weapon's `to_hit` and `damage` include Magic Weapon's bonus while it lasts.
- **`title`** (every entry; `game/state/entry_titles.py`): what the tile, its card and the menus call it. A
  weapon's is an action by its use: "Quarterstaff Strike", "Dagger Stab", "Throw Dagger", "Longsword Slash",
  "Shortsword Stab", "Greataxe Chop", "Mace Smash", "Spear Thrust", "Shortbow Shot", "Punch" (the Unarmed Strike),
  "Dagger Stab (off hand)". A spell's is its catalogue name ("Fire Bolt"), a feature's and a move's its `name`.
  `name` is unchanged ("thrown dagger", "fire bolt"): the DM, the rolls and the log use it.
- **The weapon in the hand follows the attack** (docs/action-panel.md section 5.5; `game/rules/readying.py`,
  `hand.py`): a hero's weapon attack with a weapon in the pack readies it as part of the attack: the things in the
  hands go into the pack (a pie too), the weapon into the right hand (a two-handed one takes both), with the
  `equip` cue before the roll. A shield stays on the arm; a two-handed weapon with a shield on is not offered and
  refused ("Roman needs both hands free to draw the greataxe."). A Light weapon readied while a Light weapon is held
  goes into the empty other hand (the `-offhand` attack stays). A weapon already in a hand and a Punch change
  nothing. A pack weapon is offered whenever it can be readied, with the numbers it will have (a versatile weapon
  alone in the hands: its bigger die). A hero's spell readies the hero's own `focus` (its file's key, the wizards'
  quarterstaff; a hero with none changes nothing) from the pack when it is not in a hand, the same way, its `equip`
  cue before the cast's cues; not for a spell on a held weapon (Magic Weapon: the hands stay).
- **The common moves** (after the hero's other entries; `game/state/move_entries.py`,
  `game/rules/moves.py`): `dash`, `disengage`, `dodge`, `hide`, `help`, `shove` (cost `action`), and for a rogue with
  Cunning Action `cunning-dash`, `cunning-disengage`, `cunning-hide` (cost `bonus`, `name` "Cunning Action: Dash");
  `group: "common"`, `kind: "move"`, `roll: "move"`, `level` 0, `left` null, `uses` 0, `aim` `self` (`reach` 0) or
  `foe` for Help and Shove (`reach` 1), `use` `feature` (Shove: `unarmed`), `to_hit` null, `damage` "", `type` "",
  `title` the name, and `calm`: `true` for Shove only (it works outside a fight: it starts one with the target's
  group as a blow does, the same targets and refusals, the hero first, the shove its action), `false` for the rest.
  Outside a fight they are sent too, except `hide` and the Cunning Action three; Dash, Disengage, Dodge and Help
  are refused there with "Only in a fight.".
- Every figure carries `marks`: `"dodging"`, `"disengaged"`, `"hidden"`, `"helped"` (a foe some hero's Help is
  on), in that order; `[]` outside a fight (`game/rules/marks.py`).
- `replies` (top level): the DM's ready replies, 0 to 4 lines of at most 60 characters (`game/dm/replies.py`). A
  new DM answer replaces the list (none: empty; a brain failure: empty); a fight's start and every turn change in a
  fight empty it (`game/rules/fight.py` begin_turn). Saved with the game; an old save loads `[]`.
- `sheet.spellcasting` (null for a hero with no spell): `{"ability", "ability_name", "dc", "attack", "slots":
  [{"level", "max", "left"}], "cantrips": [spell], "prepared": [spell], "known": [spell], "can_prepare",
  "changes": "long" | "one" | "level", "concentrating": spell id | null}`; a spell `{"id", "name", "level",
  "school", "cost", "range": "24 squares" | "touch" | "self", "roll", "text", "play", "concentration", "always",
  "source": "class" | "feature" | "initiate" | "species", "ability", "free": null | {"left", "max"}}`. `prepared`
  holds the always-prepared spells too (`always: true`); `known` is what it could prepare and has not.
- Every figure carries `feels`: `null` (no view yet) or 0..4, how it feels about the party (0 hates, 1 dislikes,
  2 neutral, 3 likes, 4 loves; docs/decisions.md section 5). Heroes keep `null`.
- `paused`: `null`, or `{"by": [names]}` in play while those players have the game menu open (docs/SPEC.md
  5b, Pause); every screen then holds its beats, voice, timers, board and sounds. Names only, never a client id.
- Every figure carries `inspired`: the sides of a Bardic Inspiration die it holds (6), 0 for none; `effects`: the
  spells that last on it, `[{"spell", "name", "by", "kind"}]` (an aura or a mark for the board to draw), and
  `concentrating`: the spell it holds Concentration on, or null.
- `fight.bonus_used`: the turn's bonus action is used. `rest` (top level): `null`, `"short"` or `"long"` while the
  party rests (the next walk, words, attack, pick-up or travel ends it).
- Not in the snapshot: `Game.sheets` (hero id -> the character, saved with the game; an old save takes them from
  the content; what is spent: `spent.features {id: n}`, `spent.hit_dice`), `Fight.handled` (the turn's free object
  interaction is used), `Fight.once` (the once-a-turn features used this turn: Sneak Attack, Savage Attacker,
  Colossus Slayer), `Fight.dodging`, `Fight.disengaged`, `Fight.hidden` (lists of ids), `Fight.helped` {foe: helper},
`Fight.reacted` (the foes whose reaction is used this round; `Fight.reacting` is set only during an opportunity
attack) (the basic moves: shown as `marks`; an old save loads them empty), `Fight.aimed` (Steady Aim), `Fight.light` (the hand whose Light weapon attacked this turn),
  `Fight.vex` {attacker: [target, set this turn]}, `Fight.sapped` and `Fight.slowed` {target: attacker} (weapon
  masteries, `game/rules/masteries.py`; Vicious Mockery and Ray of Frost use them too), `Fight.slotted` (a spell slot
  was spent this turn: one a turn), `Fight.smite` (`{target, crit}`: the melee weapon hit a smite may follow now).
  In the sheet: `spent.slots {"1": n}`, `spent.free {spell: n}`, `spent.rested` (the prepared list when the long
  rest began). On a figure: the whole effect (`lasts`, `conc`, its numbers).
- `figures` lists the figures of the party's zone that the party sees (game/rules/sight.py: on a seen square;
  heroes and followers always); others are not sent, so a figure inside a shut building is simply not there. A
  caught figure leaves the list after its burst beat (a slain one with its `slain` beat, a rested one with its
  `rested` beat: `status` "caught" | "slain" | "rested" is gone for good, game/rules/defeat.py).
- `quests`: the quests the party knows, open or done, in the act's order: `{"id", "name", "summary", "state": "open"
  | "done"}` (a hidden quest the DM has not opened is not listed; game/state/view.py). The story drawer lists them,
  open first, done ones stamped (`web/js/ui/quest-list.js`); a `quest_open` or `quest_done` beat brings a calm note
  on every screen, "New quest: <name>" or "Quest done: <name>" (`web/js/ui/quest-note.js`).
- `portraits`: each ready hero's portrait, a URL under `/art/` (the hero's own `portrait`, else
  `/art/portraits/runaway-bestiary/<id>.jpg`; game/content/model.py `portrait_of`); every HUD picture of a hero reads
  it (`web/js/ui/seats.js` `portraitOf`). Not in the snapshot:
  `Game.defeats`, how often the party was carried to the act's refuge (saved; an old save loads 0). `sight` (hostiles only): the squares within which it sees a
  hero in its cone (docs/SPEC.md section 8a; the cone itself and what it notices are read with `GET /api/watch`).
- A hero figure carries `sneaking` (true while the hero sneaks: `POST /api/sneak`; false in a fight, and in a save
  from before it). Not in the snapshot: a figure's `cone` and `blindsight` (saved; an old save loads 180 and 0) and
  `Fight.unseen` (`{"by", "target"}`: the opening blow from an unnoticed square has advantage until it is rolled or
  the turn ends, `game/rules/opening.py`; an old save loads `{}`). `ground` lists only the things on seen squares.
- A screen's own seats: `seats.filter(s => s.played_by === me.id)`.
- Each seat carries `mood` and `jinx` (docs/notes/patience.md, `game/state/seat_view.py`): `mood` is the DM's
  patience with that seat's player, `calm` | `amused` | `irritated` | `angry` | `fed_up` (never its count: the
  points stay in the save, `Game.patience`); `jinx` the d20 rolls its hero still makes at a disadvantage after a
  mishap (0: none). Every screen draws the mood as a small mark by the player's name on the party card (none at
  calm, `web/js/ui/moods.js`) and a jinx as a "Bad luck" mark. Not in the snapshot: `Game.patience` (hero ->
  points), `Game.mishaps` (hero -> mishaps had) and `Game.judged` (the line the DM answers now); an old save loads
  them empty, every player calm.
- `floor.who` (only while `busy` is `"dm"` and the DM answers someone): the figure id it answers, the person the
  player's words named or the one who last spoke close by (`game/table/addressed.py`); every screen shows a typing
  bubble with its name and dots on its plate (`web/js/ui/thinking.js`), and "The DM" when there is no `who`.
- `floor.waiting` (only while `busy` is `"screens"`): the ids of the players whose screens have not played the
  reply's last beat yet. A screen whose own id is listed says "The answer is still playing." instead of `why`.

## 3. Beats (Server-Sent Events)

`GET /events` sends `event: hello` once (`{"me": {...}, "state": {...}, "log": [last 40 lines]}`), then
`event: beat` for each beat, and a `: ping` comment every 15 s.

```json
{"seq": 215, "v": 813, "kind": "line", "by": "nib", "name": "Nib", "text": "Unhand that crust!",
 "mood": "squeaky, outraged", "audio": "/audio/g-20261114-1530/215.wav", "clips": ["/audio/g-20261114-1530/215.wav"],
 "ms": 2300, "state": {...}}
{"seq": 216, "v": 813, "kind": "roll", "who": "roman", "what": "attack", "label": "Roman attacks Nib",
 "dice": [14], "bonus": 5, "total": 19, "against": "AC 7", "ok": true, "crit": false, "damage": 6}
{"seq": 217, "v": 814, "kind": "cue", "cue": "hit", "who": "nib", "by": "roman", "use": "staff", "damage": 4, "state": {...}}
{"seq": 218, "v": 815, "kind": "cue", "cue": "drop", "who": "nib", "item": "g3", "state": {...}}
{"seq": 219, "v": 816, "kind": "cue", "cue": "burst", "who": "nib", "state": {...}}
{"seq": 220, "v": 817, "kind": "cue", "cue": "walk", "who": "gorp", "path": [[12,23],[11,23],[10,23]], "state": {...}}
{"seq": 221, "v": 818, "kind": "cue", "cue": "flee", "who": "gorp", "path": [...], "exit": [9, 25], "state": {...}}
{"seq": 226, "v": 822, "kind": "cue", "cue": "chat", "who": "nib", "with": "gorp", "ambient": true,
 "lines": ["Twelve pies before breakfast, Gorp.", "Can I have one?", "No."], "state": {...}}
{"seq": 222, "v": 819, "kind": "cutscene", "on": true, "id": "toll-gate", "title": "...", "backdrop": "/art/...jpg"}
{"seq": 230, "v": 830, "kind": "state", "state": {...}}
```

- Cues: `walk, attack, hit, miss, heal, rise, down, drop, pick_up, give, equip, flee, burst, slain, rested, fade,
  spawn, travel, emote, join_party, leave_party, turn, level_up, feature, chat`. `slain` (`{"who", "how": "beat"}`, an act
  whose defeat is slay): the creature drops what it holds, plays its fall clip (no clip: it slumps or tips, as
  `down`), lies about a second, fades out and is gone (`web/js/board/figures/cue-end.js`). `rested` (`{"who", "how":
  "befriend" | "trick"}`): it drops what it holds, a pale light rises through it (`rest-looks.js`), it fades out and
  is gone. `fade` (the same fields, sent in place of `rested` when the creature's `gone` says `"cue": "fade"`): it
  drops what it holds, stands a moment, fades out where it stands with no light, and is gone. Each state is the first without the creature. A beaten party carried to the act's refuge is one `travel`
  cue `{"who": [ids], "to": "<zone>", "refuge": true}` (no `exit`). A cue with `"ambient": true` (the world's own life,
  docs/decisions.md section 2) does not hold the beat queue and never moves the camera. The one list is `web/js/board/figures/cues.json` (each cue with what the board shows); the
  server sends no other cue (`game/table/cue_names.py`, `tests/table/test_cue_names.py`) and the board has a handler
  for each (`tests/js/figures-cue-names.test.mjs`). A `walk` of several figures at once carries
  `"moves": [{"who", "path"}, ...]` instead of `who` and `path`: they walk together. A sneaking hero's walk (its
  own `who`/`path`, or its entry of `moves`) carries `"sneak": true`: the board plays it slower. A follower's
  entry of `moves` carries `"follows": "<hero id>"`: its path runs along the path that hero just walked
  (`game/rules/walk.py` `follow`), and the board starts it a beat after the hero, at the hero's pace.
- `chat` (ambient life, docs/decisions.md section 2a): `who` and `with` face each other and their written
  exchange plays line by line in speech bubbles (`lines[0]` by `who`, then turn about); no voice. When the
  partner turned the invite down: `by` (optional) names the speaker of each line, `emote` (optional) is `who`'s
  emote with its last line, and with no `with` every line is `who`'s and nobody turns (a snub said to nobody):
  `{"cue": "chat", "who": "nib", "with": "gorp", "lines": ["Gorp. Status?", "Busy. Busy!", "Rude."],
  "by": ["nib", "gorp", "nib"], "emote": "angry", "ambient": true}`. A chat has at least one line.
  Act people's `chats`: `[{"with": "<person id>" | "anyone", "lines": [2 to 4 lines of at most 60 characters]}]`;
  `brushoffs` and `snubbed`: lists of single lines (at most 60 characters) said when it turns a chat down, and
  when its own chat is turned down or its partner walks off.
- A recorded `state` beat with a `what` is allowed only for that file's `quiet` names (`action_used`, `fight_over`,
  `noticed`, `zone_open`, `level_picks`, `rest`, `prepared`, `mood` and `mishap` (below), `face` (a townsperson turned to a hero: only
  its `facing` changed), `feels` (a figure's `feels` changed), `quest_open` and `quest_done` (`{"what":
  "quest_done", "quest": "<id>", "name", "state"}`: the snapshot's `quests` reads it), `unlock` (`{"what": "unlock",
  "door": "<name>", "cell": "<first square>", "zone"}`: a story lock opened for good; the door swings open from the
  snapshot's `doors_open`), `story_move` (`{"what": "story_move", "who", "zone", "cell"}`: a person the story sent on;
  seen, its `flee` cue came first), `bond` and `interlude` (a mature act, below); anything a player sees happen
  to a figure is a cue); the table's own state beat
  (`Table.publish_state`) only for `game/table/cue_names.py` `TABLE`: `difficulty`, `sneak`, `heat`, `agree`, `style`
  (`tests/table/test_cue_names.py`).
- A mature act (docs/notes/mature.md): the host's level, `{"kind": "state", "what": "heat", "level": "explicit",
  "state"}` (every screen's calm note "Scenes: Explicit"); a player's agreement in the lobby, `{"what": "agree",
  "player": "<id>", "yes": true}`; a bond moved, `{"what": "bond", "hero", "person", "bond": "warm", "notes":
  ["Dorka warms to Roman"], "state"}` (the note shows as the beat plays: "<person> warms to <hero>", "grows close to",
  "<person> and <hero> are lovers", "cools toward"); an interlude, `{"what": "interlude", "on": true, "hero",
  "people": [...], "card": "<card id>", "state"}` before its lines and `{"what": "interlude", "on": false, "state"}`
  after the reply's last step. The page shows the card full screen while the shown state's `mature.interlude` is
  set (`web/js/ui/interlude.js`).
- The DM's patience (docs/notes/patience.md): a player's mood changed, `{"kind": "state", "what": "mood", "hero",
  "mood": "irritated", "state"}` (quiet: only the party card's mark reads it); a mishap landed, `{"kind": "state",
  "what": "mishap", "hero", "mishap": "cold" | "jinx" | "hurt", "notes": ["Roman's mishap: bad luck on the next 3
  rolls"], "state"}` (the note shows on every screen as the beat plays). A hurt comes first as its own `hit` cue
  `{"cue": "hit", "who", "use": "unarmed", "damage": 1, "mishap": true}`; a cooling as `feels` beats. Both come
  before the DM's lines that tell them. A jinxed hero's roll (attack, check, save, Hide) carries the note
  "Bad luck: disadvantage (a mishap)".
- A hero sneaks or stops: `{"kind": "state", "what": "sneak", "who": "roman", "on": true, "state"}` (the table's
  own state beat, `game/table/sneak.py`; no figure moves, the hero's `sneaking` in the state is the new one). No DM
  call; when a hostile on watch notices the hero once it walks normally, the notice follows as after a walk.
- The opening blow from a square the foe does not notice (docs/sight-and-sneak.md section 3): the fight's first
  `turn` cue carries `"notes": ["Nib: surprised, initiative with disadvantage", "Gorp: surprised, ..."]` (the foes
  of that watch), and the blow's `roll` starts its `notes` with "Unseen: advantage".
- The host moved a DM slider: `{"seq", "v", "kind": "state", "what": "style", "slider": "gore", "level": 3,
  "state"}` (`game/table/style_command.py`); the DM is told from its next answer, the patience judge from the next
  line. In a mature act the adult slider's Veiled and Explicit are `mature.heat`.
- The host changed the difficulty: `{"seq", "v", "kind": "state", "what": "difficulty", "level": "easy", "state"}`
  (the table's own state beat, `game/table/level.py`; no figure moves, a foe's `ac` in the state is the new one).
  Every screen shows a calm note "Difficulty: Easy". The DM is told nothing.
- A `roll` of an attack shows the numbers it was made with: `bonus` is the attacker's to-hit after the level (a
  foe's moves, a hero's never) and `against` is "AC N" with the target's AC after the level (the example: a +5
  against Nib at story, the book's AC 12 - 5).
- `hit` carries `damage` (a red "-N" floats over the head) and `"crit": true` on a critical hit (the board draws the
  blow's cartoon bigger, docs/weapons.md section 4; absent otherwise). `heal`: `{"cue": "heal", "who": <healed>, "by": <healer>,
  "amount": N, "use": <the attack's use>, "rose": true when the healed figure was down and stands again, "state"}`,
  after the healer's `attack` cue; a gold-green light rises over the healed figure, a green "+N" floats up, its
  health arc fills, a downed figure gets up. `rise`: `{"who", "amount": N, "state"}`, one for each figure that comes
  round at the fight's end (`Stagehand.finish_fight`, before the quiet `fight_over` beat, which may carry `notes`:
  ["Krug Fernhollow finds 2 of the 5 arrows shot."]; N is the hit points it
  comes round with: 1, or half its health for a hero of a beaten party; the cue's state has only that figure newly
  up, the ones that rise after it are still down in it): it gets up, a green "+N", no light. `down`: `{"who"}`, a hero at 0 HP falls. `join_party`: `{"who", "side"}`
  (its new side); `leave_party`: `{"who"}`.
- `level_up`: `{"who", "level": 2, "gains": ["Level 2", "+9 hit points", "One more Hit Die (d10)", "New: Action
  Surge. ..."], "picks": true when choices wait on the sheet's `pending`, "state"}`: one level of one hero, one cue
  each, after the job that reached the act's milestone settles (outside a fight); its state has that hero's new
  numbers (hit points gained are added to its hit points) and the heroes after it not yet levelled. Picks answered
  (`POST /api/level`) are the quiet `{"what": "level_picks", "who"}`, then the next `level_up` when one more is due.
- `feature`: `{"who": <the figure it is used on>, "by": <the hero>, "feature": "bardic-inspiration" | "action-surge" |
  "steady-aim", "name", "text": "Nina gave Roman a Bardic Inspiration die (d6) to add to a failed roll.", "state"}`:
  no attack cue before it. Second Wind and Lay on Hands are a `roll` (`what: "heal"`, Lay on Hands with no dice) and
  a `heal` cue instead.
- A basic move (`game/table/stage_turn_moves.py`): Dash, Disengage, Dodge and a Hide that worked are a `feature`
  cue on the hero (`"feature": "dodge"`, `"name": "Dodge"`, `"text"`: the fact), Help a `feature` cue on the foe
  (`by` the hero); Hide first rolls its Stealth (`{"what": "check", "who", "attack": "hide", "label": "Roman:
  stealth (hide)", "against": "DC 15", "ok", ...}`), a failed one then the quiet `action_used`; Shove is the foe's
  save beat (as a spell's: `"what": "save"`, `"attack": "shove"`, `"label": "Nib saves against Roman's shove"`),
  the `attack` cue (`use: "unarmed"`) and, on a failure with the square free, the foe's `walk` with
  `"pushed": true`. The DM then tells it (`after_attack`). Outside a fight a move is refused: "Only in a fight.".
- An opportunity attack (`game/table/stage_opportunity.py`, `game/rules/opportunity.py`): a hero's walk in a fight
  that leaves a standing foe's melee reach is cut there: the `walk` cue up to the last square in reach, the foe's
  blow as any blow (`roll`, `attack`, `hit` | `miss`, drops, `down`), then the `walk` of the rest (none when the
  hero dropped: it stops there and its turn is spent). Once a round a foe; not after Disengage; not at a hidden
  hero; a push is no walk. Heroes make no opportunity attacks (not yet). The DM is told the swings
  (`telling.opportunity`). An attack or a touch spell whose closing-in path would leave a foe's reach is refused
  ("Walking to Gorp takes Roman out of Nib's reach: walk first, or Disengage.").
- A spell (`game/table/stage_spell.py`): a touch spell's `walk` into reach; for each strike its `roll`, after the
  first one the cast (the `attack` cue, `use: "spell"`; a cone or a cube adds `"area": [[x, y], ...]`, the squares
  it covered, for every screen to flash), then what followed from that strike (`hit` | `miss`,
  drops, `burst`, `down`, `heal`). A spell attack roll is the attack roll beat (`label` "Roman casts fire bolt at
  Nib"); a sure hit is `what: "damage"` ("Roman's magic missile strikes Gorp"); a heal `what: "heal"`. Every spell
  roll beat carries `attack` (the spell id) and `slot` when a slot was spent. A save:
  `{"kind": "roll", "what": "save", "who": <who saves>, "by": <the caster>, "target": <who saves>, "attack": spell
  id, "label": "Nib saves against Sister Marigold Sunbeam's sacred flame", "ability": "dex", "ability_name":
  "Dexterity", "dice", "bonus", "total", "against": "DC 13", "dc": 13, "ok": saved, "crit": false, "damage": N |
  null (a spell with no damage), "half": true when a save halved it, "friendly": true when the one who saves is on
  the caster's side (a friend caught in a cone: the card shows its save as the good news), "notes"?}`; a sphere is one save beat per
  creature, the damage rolled once. A spell that lasts lands, after the cast, as a `feature` cue on each figure it reaches
  (`"feature": <spell id>`, `"name": "Bless"`, `"text": "Sister Marigold Sunbeam cast Bless on Nina."`), with no
  roll; Bane's lands on each that failed its save. A figure that holds Concentration and takes damage makes a
  Constitution save, a roll beat of its own after the `hit`: `{"what": "save", "who", "label": "Roman loses
  Concentration on Bless", "ability": "con", "against": "DC 10", "dc", "ok", "concentration": spell id}`, with the
  `state` when the spell ended (its effects gone from every figure). A lasting spell ends with no beat of its own at
  a fight's end (`fight_over`), a rest (`rest`), or a fall (`down`): their states show it gone.
- A rest: `{"kind": "state", "what": "rest", "rest": "short" | "long" | null, "notes"?: ["Roman: Arcane Recovery: a
  level 1 slot back"], "state"}` when it begins and when the
  next deed ends it; a long rest then gives each hero its hit points back in a `heal` cue of its own (`"by"` the hero
  itself, `"use": "rest"`). A Hit Die spent: a `roll` (`what: "heal"`, `label` "Dottie spends a Hit Die", `heal`)
  and a `heal` cue.
- A `roll` may carry `notes`: what a feature did at roll time, in words the roll card shows (`["Sneak Attack: +4
  (1d6)", "Vex: advantage against Nib", "Bardic Inspiration: +3", "Graze: 3 damage on the miss", "Savage Attacker:
  rolled 5 and 7, kept the higher", "Relentless Endurance: Krug drops to 1 hit point instead"]`); absent when there
  are none. Its `damage` is the total with what the features added; a graze shows `ok: false` and the `hit` cue
  that follows carries the graze damage. A creature pushed back (Push, or Thunderwave after every save, the
  farthest first) walks its path: a `walk` cue with `"pushed": true` (`who` the pushed creature).
- `equip`: `{"who", "text": "Roman draws the dagger.", "state"}`: a hero drew, took up, put on or put away a thing
  (the gear command, the DM's equip and stow acts, or a weapon readied from the pack as part of an attack: then it
  comes before the roll; or a focus readied for a spell: before the cast's cues, "Roman draws the quarterstaff."); the state has that figure's new `holds`, `wears`, `pack`, `ac`, `attacks` and `sheet`,
  and the model shows the new thing at the cue, not before. A thrown weapon lands on the target's square after
  the hit or miss: a `drop` with `"who": <the thrower>, "thrown": true` (the ground item lies at the target).
- A beat carries `state` (the snapshot after it) when the state changed. The board shows the state of the beat it
  is playing; the floor and End turn read the newest state received.
- A `line` with `by: "narrator"` has no figure. `by` is always a figure id on the board or `narrator`.
- A voiced `line` comes as sentence clips (`game/voice/clips.py`: split after `. ! ? …` and a space, short pieces
  joined until a clip has 60 characters or more): `"clips": ["/audio/<game>/215.wav", "/audio/<game>/215-1.wav"]`,
  made in that order; `audio` is the first clip; `ms` is the sum of the clips' estimates. A screen plays the clips
  back to back (`web/js/play/clips.js`, on the Web Audio clock, a 0.25 s sentence pause between); a later clip that
  is late or lost shows no fault, and the line ends when its last scheduled clip has ended (at once when that clip
  ended before a later one was lost). A line of one clip has `clips: [audio]`; a line with no voice has `audio: null` and no `clips`.

## 4. HTTP

All POST bodies are JSON; replies are `{"ok": true, "v": N}` or `{"error": "<reason shown to the player>"}` with
HTTP 400 (bad input), 403 (not your seat), 409 (not now: the floor is closed, not your turn).

| Route | Body | What |
|---|---|---|
| `GET /api/me` | | `{"id", "name"}` |
| `GET /api/state` | | the snapshot |
| `GET /events` | `?client=<id>` | SSE |
| `GET /audio/<game>/<seq>.wav`, `/audio/<game>/<seq>-<n>.wav` | | a line's first clip, its clip n; waits up to 20 s for the file |
| `POST /api/name` | `{name}` | |
| `POST /api/claim` | `{hero}` | take a ready hero (a seat); in a solo game only the host (403 "This is a solo game: only the host takes heroes. You can watch."); 409 in the menu |
| `POST /api/unclaim` | `{seat}` | |
| `POST /api/begin` | `{}` | host only |
| `POST /api/new` | `{campaign, mode}` | host only (403): a fresh lobby of that campaign (an id of `campaigns`) in that mode (`solo` or `multiplayer`); an unknown or missing one is 400; from the menu, a lobby or a game in play; it keeps the table's difficulty and host |
| `POST /api/menu` | `{}` | host only (403): from a lobby back to the menu (no seats, no figures; the difficulty stays); 409 in play; nothing in the menu |
| `POST /api/heat` | `{level}` | a mature act's scenes: host only (403 "Only the host can do that."); `level` `veiled` or `explicit` (else 400 "There is no such level: Veiled or Explicit."); an act with no rating 400 "This story has no intimate scenes to set."; in the lobby and in play, also while paused; the same level again does nothing |
| `POST /api/hero_name` | `{seat, name}` | the lobby: the seat's owner names its hero (a character of its own, with its own saves); `""` gives the hero's own name back; Begin names the hero so. No agreement is asked of a mature act (the owner, 2026-11-22) |
| `POST /api/save` | `{}` | host only (403), in play (409): a copy of the game in `<saves>/slots/<id>.json`, named `"<story> - <zone> - <YYYY-MM-DD HH:MM:SS>"`, kept under each hero's name; answers `{slot: {id, name, story, zone, characters, saved_at}}`; works while paused |
| `POST /api/saves` | `{}` | `{groups: [{character, saves: [slot]}]}`: newest group first, newest save first |
| `POST /api/load` | `{slot}` | host only (403); an unknown slot 400: the game in play is kept as a save, then the saved game is the table's (a solo game's seats are the host's); a scene it was in plays again. A `new` over a game in play keeps it as a save the same way |
| `POST /api/style` | `{slider, level}` | a DM slider (docs/notes/dm-style.md): host only (403); no story chosen 409; `slider` one of permissive, adult, evil, gore, guidance, humour, detail, crude (else 400 "There is no such slider: ..."); `level` a whole step 0 to the slider's top (else 400 "Gore goes from 0 to 4."); at any time of a game, in a fight, while paused; the same step again does nothing |
| `POST /api/difficulty` | `{level}` | host only (403 "Only the host can do that."); `level` one of `story`, `easy`, `standard`, `hard` (else 400 with the names); at any time, in the lobby and in play, in a fight, while the floor is closed; holds from the next roll |
| `POST /api/say` | `{seat, text}` | the hero says or does something |
| `POST /api/walk` | `{seat, cell}` | `cell` is `[x, y]` |
| `POST /api/attack` | `{seat, target, attack?, slot?, targets?}` | a basic move too (`attack: "dodge"`, `target` the hero itself for one aimed at `self`, the foe beside it for `help` and `shove`; 409 in words: "Roman has already used the action this turn.", "A foe can see Roman: nowhere to hide.", "Nib is not beside Roman.", "Only in a fight."); a feature too (`attack: "second-wind"`, `target` the hero itself for one aimed at `self`); a friend is a target only for a heal or a feature aimed at a friend, which opens no fight. In a fight a `bonus` entry needs the bonus action ("Roman has already used the bonus action this turn."), a `free` one neither. A spell (`attack` its id): `slot` a higher slot level (an integer; default: a cast with no slot when one is left, else the lowest slot that can), `targets` the figure ids a spell for several reaches (Bless, Bane, Aid; rays and darts go round them; default: the target and the nearest it may reach). 409 in words: no slot left ("Roman has no spell slot left for Magic Missile: slots come back with a long rest."), a second slot this turn, a smite with no melee hit just made, a sphere that would catch a figure who is no foe, out of range or sight, untrained armour |
| `POST /api/travel` | `{seat, exit}` | `exit` is a cell `[x, y]` |
| `POST /api/pick_up` | `{seat, item}` | a ground item id beside the hero (outside a fight: walked up to first); in a fight the turn's free object interaction (shared with a draw or a stow), else the action, else refused |
| `POST /api/steal` | `{seat, target}` | the seat's hero lifts one thing off `target`, a figure that is no hero and is standing (docs/action-panel.md section 5.2; `game/table/stage_steal.py`, the same rule as the DM's `steal` act): only outside a fight; a hero farther than 1 square walks up beside it first. What it takes, in this order: a thing in its pack, one of its `stock`, a thing in its hand that is no weapon and no shield. The roll beat (Dexterity (Sleight of Hand), label "Roman: sleight of hand (steal from Maple Crumbsworth)") against its passive Perception (10 + its Perception bonus, else its Wisdom's; 15 for a figure with neither: every person and creature today); a success is the `give` cue into the hero's pack; a failure moves nothing. Then the DM is told the outcome (an engine ask: say steps only): "Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed: it is in Roman's pack now." or "Maple Crumbsworth catches Roman with a hand reaching for the gooseberry pie: nothing was taken."; the server opens no fight. 409 in words, before any roll: "Not in a fight.", "Folio carries nothing to steal.", "Roman cannot steal from Nina, a hero of the party.", "Maple Crumbsworth is down.", "Roman is too far from Maple Crumbsworth to steal anything." (the walk up cannot bring him beside); 400 "Steal from whom? The target is missing." |
| `POST /api/gear` | `{seat, do, item, slot?}` | `do`: `equip` (from the pack into `slot`, else the item's own: a hand, the body for armour; what was there goes to the pack, a two-handed weapon empties the other hand), `stow` (`item` is a slot or an item id held or worn: into the pack), `drop` (held, worn or in the pack: onto the hero's square). No DM call. In a fight only on the hero's turn: one draw or stow a turn is free, more take the action, a shield takes the action, armour is refused (409 "Armour takes minutes to change: not in a fight.") |
| `POST /api/rest` | `{kind, seat?}` | `short` or `long`: any player with a seat (or the host), the floor open; no DM call. 409 in a fight ("Not in a fight: rest once it is over."), while a foe that noticed the party is about, for a long rest where the zone has no `long_rest`, when already resting so, or for a second long rest before the party has fought or travelled to another zone ("The party has only just rested.") |
| `POST /api/hit_die` | `{seat}` | during a short rest: one Hit Die, the die + Con (1 at least); 409 otherwise, or with none left, or not hurt |
| `POST /api/prepare` | `{seat, spells}` | during a long rest: the hero's prepared spells, exactly the class table's count, from its spellbook (a wizard) or its class's list of the levels it has slots for, no always-prepared one; a paladin or a ranger changes one spell a long rest; a bard none (409). Answered by the quiet `{"what": "prepared", "who"}`; the floor open; no DM call |
| `POST /api/level` | `{seat, picks}` | the hero's pending picks, all at once: `{"asi": {"int": 2}}` (points, `most` each) or `{"<pick id>": ["option", ...]}` (exactly `count`); 409 with the reason in words, nothing changed; not in a fight |
| `POST /api/end_turn` | `{seat}` | |
| `POST /api/sneak` | `{seat, on}` | the seat's hero sneaks (`on: true`) or walks normally (`false`), the owner's seat with the floor open; 400 "Sneak is on or off: true or false."; 409 in a fight ("Not in a fight: a fight is no time to sneak."); no DM call (docs/sight-and-sneak.md section 2) |
| `GET /api/watch` | `?id=<figure>` | any player with a seat, or the host (403): what a non-hero figure the party sees now watches, on the party's zone: `{"id", "facing", "cone", "sight", "speed", "sees": [[x, y], ...], "sneak": [...], "walks": [...]}` (`sees`: the squares a hero walking normally would be noticed on; `sneak`: a sneaking one; `walks`: where it can walk in one turn's movement, round walls, locked doors and figures; only known squares, row by row, its own left out; `game/rules/watch_area.py`); 404 "Not in sight." for anyone else (docs/sight-and-sneak.md section 4) |
| `POST /api/heard` | `{seq}` | this screen finished playing beat `seq` |
| `POST /api/pause` | `{on, all?}` | `{"ok", "v", "paused"}`; in play only (elsewhere a no-op, `paused: null`): `on: true` adds this player to those pausing (a seat's owner or the host; anyone else 403 "Only a player at the table can pause the game."), `on: false` takes them out; the host's `{on: false, all: true}` resumes for everyone (403 for anyone else); 400 "Pause is on or off: true or false.". Allowed with the floor closed. While anyone pauses, every other command but `heard`, `name`, `difficulty`, `heat` and the host's `new` (a new game ends the pause) is refused (409, "Roman paused the game.", "Roman and Nina paused the game."). Not saved: a restart is never paused |
| `POST /api/talk` | raw audio, `?seat=N&ext=webm` | `{"text"}` (speech to text into the draft) |
| `GET /api/settings` | | the host: the settings object's view (`{"host": true, "brain": {...}, "voice": {...}}`, docs/SPEC.md section 5b); anyone else `{"host": false}`; with no settings object the host reads `{"host": true}` |
| `POST /api/settings` | `{"brain"?: {...}, "voice"?: {...}}` | host only (403): `{"ok": true, ...the new view}`; 404 with no settings object |
| `POST /api/settings_test` | `{what, id}` | host only (403): the object's answer as it is, `{"ok": true, "seconds"}` or `{"ok": false, "why"}`; 404 with no settings object |
| `GET /api/usage` | | host only (403): `{"decisions": {"used", "cap", "free", "unit": "neurons", "resets"} or {"off": "<why>"}, "voice": {"used", "limit", "unit": "characters", "resets", "plan"} or {"off": "<why>"}, "gemini": {"today", "month", "unit": "USD", "counted": true, "calls", "link"}}` (`resets` an ISO time in UTC or, for the voice, null; `gemini.calls`: the Gemini answers counted this UTC month; `today`, `month` in dollars, UTC day and month); 403 "Only the host can do that." for anyone else, 404 with no usage object; never a key (game/usage/) |

Identity headers: `X-Client` (browser id) on every request; behind the hub `X-Gate-Key`, `X-Gate-User-Id`,
`X-Gate-User-Name`. A sent `X-Client` of `host` or one that starts with `gate:` is nobody: only this Mac is `host`,
only the gate makes `gate:` ids.

## 5. The DM's reply (one JSON object)

```json
{
  "steps": [
    {"say": {"by": "narrator", "text": "A crash and a squeal from Well Lane.", "mood": "bright, quick"}},
    {"do": {"act": "walk", "who": "nib", "to": "J24"}},
    {"say": {"by": "nib", "text": "Nobody saw anything!", "mood": "squeaky, guilty"}},
    {"do": {"act": "check", "who": "nina", "skill": "persuasion", "dc": 12, "why": "talk Nib into giving the pie back"}}
  ],
  "uses_action": true,
  "replies": ["Ask Nib where the pie went", "Back away slowly"]
}
```

`replies` (optional): 2 to 4 short lines (at most 60 characters) any hero could say or do next, in the first person
or as a short imperative. Each is checked against the board after the steps (`game/dm/replies.py`: the narration
lint, and no name of a person, kind or thing the board does not show): a refused one is dropped, never repaired,
never voiced; the rest become the snapshot's `replies`.

Actions and their fields:

| act | fields | rule |
|---|---|---|
| `walk` | `who, to` (figure id, place name, or cell) | not a posted figure; a hero only when their player asked |
| `spawn` | `kind, name, near, side, holds?` | kind spawnable; name new in the act; at most 2 per reply |
| `give` | `item, from, to` | `from` holds it, or `from: "ground"` with a ground item id |
| `drop` | `who, item` | `who` holds it |
| `pick_up` | `who, item` | a ground item within 1 square |
| `equip` | `who, item, slot?` (`right` / `left` / `body`) | a hero whose player spoke: from the pack into a hand, or armour on |
| `stow` | `who, item` (an item id or a slot) | a hero whose player spoke: a hand's thing or the armour into the pack |
| `attack` | `by, target, attack?` | the acting hero, or a creature on its own turn |
| `move` | `who, move, target?` | `move` one of `dash, disengage, dodge, hide, help, shove, cunning-dash, cunning-disengage, cunning-hide`; only the hero whose player said it, in a fight; `shove` outside a fight too (it opens one, as a blow does), only when the player's words say they shove or push; `target` the foe beside it for help and shove; the same rule code as the panel's tile |
| `check` | `who, skill, dc, why` | a hero; ends the steps; the DM is asked again with the result |
| `steal` | `who, from, item?` | the hero whose player spoke lifts one thing off `from` (the rule of `POST /api/steal`; `item` one of what it may take, else the first); counts as one of the answer's checks; ends the steps: the DM is asked again with the RESULT, the roll and what really happened: "Roman sleight of hand 21 vs DC 15: success. Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed: it is in Roman's pack now." / "... failure. Maple Crumbsworth catches Roman with a hand reaching for the gooseberry pie: nothing was taken." Refused with the command's words, and "Maple Crumbsworth has no pie to steal: there is gooseberry-pie.", "Only a hero steals."; after it a second steal or a Sleight of Hand check in that answer: "The steal is rolled: tell its RESULT, with no second roll for it." |
| `fight` | `with` (figure ids) | not in a fight; never a person the act spares ("Lord Aurel Varga cannot be harmed: <sentence>") |
| `catch` | `who, how` (`beat` / `befriend` / `trick`) | a creature here; `beat` is refused (it is the attack's). The DM reads it in the act's defeat words: "befriend or trick" (catch), "lay it to rest (by its name and what it left undone: how befriend) or trick it" (slay) |
| `flee` | `who` | a creature with a flee rule, or to the nearest exit |
| `join_party` / `leave_party` | `who` | a person or creature here |
| `travel` | `exit` (its name or cell) | the player named it; not in a fight |
| `unlock` | `door` (its square or name) | only in an act with a story lock (a built zone's door `"lock": {"key": ...}`; elsewhere refused, "No door of this story opens by an act: leave unlock out.", and not in the prompt); a door of the party's zone; accepted when one of its keepers stands within 3 squares of the door or of a hero, or a hero here carries its key; refused with the reason: "There is no door 'x' here: ...", "The door of Butterbun Hall is not locked.", "... stands open already.", "Nothing in this story opens <door>: it stays shut." (a DC lock), "Nobody here can open the church door: Father Emeric keeps it and must stand within 3 squares of it or of a hero." The turn prompt lists the zone's story locks that stand shut: `LOCKED DOORS (unlock opens one only as its line says):` / `- the church door (AH10): kept by Father Emeric (emeric); key: none` |
| `rest` | `rest` (`short` / `long`) | a player asked; not in a fight nor with a noticing foe about; long only where the zone allows |
| `quest` | `id, state` (`open` / `done`) | only in an act whose quests finish (some quest has `done`; elsewhere refused and not in the prompt); `open` a hidden quest not open yet; `done` an open quest whose rule is `{"told": true}`; anything else refused with the reason ("... is not yours to finish: the game marks it done itself when its goal is reached."). Not in an engine ask |
| `bond` | `hero, person, to` (`stranger` / `warm` / `close` / `lover`) | only in a mature act (elsewhere refused, "Bonds belong to a mature story: leave bond out.", and not in the prompt); `person` has a `romance`; one step up or down; the two in the same zone; not in a fight; a move up keeps the person's pace in talks and the romance's `limit` ("Ilona Dragan warms slowly: the bond with Krug Fernhollow moves up again only after 3 more talks between them. Keep it warm and let it show in words.", "Ilona Dragan goes no further than close in this story: leave bond out, and let the answer show in words."). Refused: "A bond moves one step at a time: Dorka is a stranger to Roman; use warm.", "Dorka is warm with Roman already: leave bond out.", "Abram Voss has no romance in this story: ...", "Dorka and Roman are not in the same place: a bond moves face to face.", "Not in a fight: bonds move once it is over." |
| `interlude` | `hero, with` (a list of person ids), `card?` | only in a mature act ("An interlude belongs to a mature story: leave interlude out."); outside a fight; `hero` is the hero whose player spoke; each of `with` stands in the party's zone, has a `romance`, is not a hero and is `lover` with the hero ("Dorka is only close with Roman: an interlude needs lover (bond first)."); `card` one of the act's romance cards (none: the first person's own); refused when the player's words say no or stop ("The player said no: open no interlude; end the scene at once, without comment."); one at a time. The lines after it play over the card; it closes after the reply's last step. Inside it the narration lint lets words of undress and of a bed pass (`game/dm/lint_undress.py`) |
| `emote` | `who, emote` | an emote the figure can play |
| `end_turn` | | the current hero's player said they are done |

What the DM gets back after a check: `RESULT: Nina persuasion 15 vs DC 12: success.` and it continues the reply.
What it gets after refusals: `REFUSED: <step n>: <reason>` lines, and it sends the whole reply again.
