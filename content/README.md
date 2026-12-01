# Content

Everything the game knows about its worlds, as JSON. `game/content/load.py` reads one campaign into frozen
dataclasses, `game/content/library.py` loads every campaign, and `game/content/check.py` checks each at server start
and in the tests (`tests/content/`). The exact shapes are in `docs/contracts.md` section 1; this page says where
things are and the rules the check holds you to.

**Many campaigns.** A campaign is one act of one world, and its id is the act's id. Every folder under `worlds/`
with a `world.json` is a world; each act its `acts` lists is a campaign the story selector shows, the worlds by
folder name and each world's acts in order. Nothing in the code names a world or an act: a new world appears and
plays once its files pass the check. The catalogues, the rules, the kit and the heroes are shared by every world;
an act's `ready_heroes` are its own. An act id is unique over all worlds, and so is a zone id (the kit index names a
zone's ground painting by its id alone). Every line the check prints starts with the campaign it is about, or
"every campaign:" for a problem of shared content.

Start a world or an act with the tool: `uv run python -m game.content new world <id> [--act <act>] [--zone
<zone>]` writes the world (its SRD credits copied), one act with every key and one start zone, then prints what is
left to fill in; `new act <id> --world <world>` adds an act that starts in the world's first start zone; `new
person|zone <id> --world <world> --act <act>` writes into that act (default: the first world's first act); `new item
<id>` adds an item to the catalogue. A world's folder may be started before `new world` (its sheets below): `new
world` uses it while it holds no `world.json` and keeps every file in it.

**The campaign engine's tools** (docs/SPEC.md section 12; the order for a new campaign: docs/notes/engine-tools.md):

```
worlds/<world>/casting.json     the figures, their variants and props: uv run python -m tools.figures plan <world>
                                (paint, model, shrink, adopt; prop for a thing made from words: tools/figures/README.md)
worlds/<world>/pictures.json    the act's cover, cutscene and interlude cards and the zones' grounds:
                                uv run python -m tools.pictures plan <world> (paint, sheet: tools/pictures/README.md)
uv run python -m tools.odds --campaign <act> --foes <id,...> --all-levels    a fight's odds at every level
web/dev/board.html?zone=<zone>&world=<world>                                  a zone without a game
```

```
worlds/<world>/world.json                  the world: acts in order, the narrator's voice, the SRD credits
worlds/<world>/acts/<act>.json             one act (one campaign): story, house rules, people, quests, cutscenes,
                                           zones, heroes
worlds/<world>/zones/<zone>.json           one map: rows, legend, doors, exits, objects, spawns, the 3D diorama
catalog/figures.json                       every 3D figure: file, front, size, tall, moves, clips, bones, looks
                                           (a tint); a variant: `of` another figure's model, its own size,
                                           tall, tint and looks (docs/contracts.md 1.4)
catalog/kinds.json                         creature kinds (SRD numbers); `spawnable` ones the DM may bring in; each
                                           names its `worlds` (none: every world)
catalog/items.json, skins.json             what an item is (numbers, `use`) and how it looks (a kit model or a build);
                                           an item of one story names its `worlds` (none: every world)
catalog/voices.json                        each speaker's Kokoro voice
heroes/<id>.json                           the ready heroes: frozen level-1 sheets (SRD 5.2.1)
rules/                                     SRD 5.2.1 data: species, classes, backgrounds, feats, combat, spells
kit/                                       scenery: sets (3D set pieces), recipes (houses), model catalogues
```

Cells are written as names (`J26`: column letters, then the row from 1) and loaded as squares (`(9, 25)`).

## The promises the check holds

- **The act is written.** Its name, overview, tone, prologue and opening are not empty, and it names its ready
  heroes (the story card and the lobby read them). It names a `cover` that exists (the story card's painting), each
  ready hero has a portrait file (its sheet's `portrait`, else `art/portraits/runaway-bestiary/<id>.jpg`), and a
  `role` it names is written.
- **Files exist.** Every figure file is a GLB with the clips and bones `figures.json` lists; every set, its part
  models, every tile model, painted piece, skin model, backdrop and ground painting exists under `art/`.
- **Names point at things.** A person's kind, model, items, skins, stock and voice; a kind's model; an item's skin;
  a hero's model, voice and gear; a quest's giver; the companion.
- **Voices.** Every voice is in Kokoro's `data/kokoro/voices-v1.0.bin`. No two speakers who can be heard in one zone
  share a base voice: the narrator, every ready hero, the companion and a spawned kobold can be anywhere.
- **The board.** Open exits link both ways; an exit to a zone that is not built says `"closed": "<why>"` in the
  story's words. Everyone stands on a square a figure can stand on, not under a set and not on an exit, and can be
  walked up to from the hero spawns; so can every object and place. A flee rule runs through an exit of its zone and
  ends on a free square. A cutscene's speakers, stage figures and walkers stand in the zone where it plays, each
  ending on a square of its own.
- **Words.** A persona names only props its figure shows (`looks`, or items it holds or wears). Every other text
  names only props the board shows where it is read: a zone's texts and its cutscenes what that zone shows (its
  people, the companion, what they can hand out, its sets), the opening the start zone, the rest any built zone.
  A ready hero's gear never counts. The prop words are `PROPS` in `game/content/check_words.py`.
- **Things.** No object hands out a thing ("Take an apple": only `give` and `pick_up` move items); no chest; worn
  gear the figure's own model draws (skin build `"none"`) has one of the item's `shows` words in the looks.

## The act's rules

An act chooses some rules of play in data; each is optional and its default is the Dappled Downs' rule, so an act
that names none plays as before (docs/contracts.md section 1.2, docs/notes/act-rules.md):

- `"defeat": "catch"` (pages, the default) or `"slay"` (a beaten creature dies; one laid to rest or tricked fades in
  a pale light). In a slay act no house rule says "page".
- A quest's `"done"`: `{"gone": [...]}`, `{"enter": "<zone>"}`, `{"holds": [...]}`, `{"quests": [...]}`,
  `{"unlocked": "<door square or name>"}` (a story lock opened: see "Writing a zone") or `{"told": true}`; the game
  marks it done. A quest with no `done` stays open for ever.
- `{"quest": "<id>"}` (that quest is done) in a level milestone, a zone's `opens` and a cutscene's `when`.
- `"refuge": {"zone", "place", "line"}`: where a beaten party wakes, at 1 HP. Without one it lies where it fell.
- `"role"`: who tells the story and how it speaks, the DM's first words ("You are the Dungeon Master of ..."). Without
  one the DM is the Dappled Downs' warm, funny storybook narrator (docs/notes/act-voice.md).

The check holds them: `defeat` is one of the two words; every `done`, `opens`, milestone and `when` names a creature,
kind, zone, item or quest that exists; a refuge's zone is built and open at the start, its place is a named place of
that zone with free squares for four heroes near it.

## A story for adults

An act for adults says `"rating": "mature"` (docs/notes/mature.md, docs/SPEC.md section 5d). Its card and lobby say
so, every player agrees in the lobby, the host chooses Veiled or Explicit scenes, and the DM is told fixed rules no
act text removes. The act may add its own lines for the DM in `"mature": ["..."]` (texts; they come after the fixed
rules). A person who can be courted has

```json
"romance": {"draws": "plain honesty and someone who makes her laugh", "pace": "steady",
            "refuses": "being pitied", "jealous_of": ["sabine"], "card": "interlude-inn-room"}
```

`pace` is `slow`, `steady` or `quick`; `jealous_of` names people of the act (jealous when one of them grows close to a
hero this person is warm to); `guards` (optional) names people of the act this person is jealous for, whatever they
feel for the hero (a betrothed, a bride); `card` is a painting at
`art/cutscenes/<act id>/<card>.jpg` (the interlude's card: a candle-lit room, a closed door; figures on the board stay
clothed). Write romances sensual, not graphic: the explicit level only tells the DM what it may do. Every character
of a mature act is an adult: the check refuses a person whose persona, looks, knows or romance texts say child,
kid, boy, girl, teen, underage, youngster or an age under eighteen ("16 years", "aged 15"); write "a young woman of
twenty", never "a girl". `romance` and `mature` in an act with no rating are refused. A romance's pace is counted in talks
(quick 1, steady 2, slow 4), its optional `"limit": "warm" | "close"` is as far as the bond goes, and an interlude
needs lover.

An act whose people know things the story turns on says `"brief": "near"`: the DM is then told, every turn, the
whole persona, `knows` and `secrets` of the people near the heroes, and holds them as the truth. A creature with no
words says `"voice_of": "none"` (a beast) or `"few"` (four words at most), on its kind or on itself. A zone's text
cannot know the state of the story: name a gate, not its chain.

## Writing a person

`looks` comes from the figure (`catalog/figures.json`): write it by looking at the model, and name only what the
model shows. A variant's looks is written the same way, of the tinted, resized model on the dev page. What a person carries that can change hands is `holds` (a prop on a hand bone), what they can hand out
is `stock` (an item id: as many as the story wants; `{"item": "hand-mirror", "count": 1}`: that many in all);
neither belongs in `looks`. Anything the story asks a hero to give (a shiny button, a pie) must be
held or stocked by someone. The persona is who they are and their one exaggerated trait, not a
description of props. A creature has `ways` (beat, befriend, trick); a creature that runs away has `flees`
(`when`, `to`, `exit`, `then`: the game walks it there, nobody narrates it).

A person nobody may harm says `"spared": "<one sentence>"`, in the act's voice, what a player reads when their blow
is refused (`"He does not move, and your blow finds only cold air. He smiles as if you had bowed."`). Give them the
side the story says (`neutral` or `friend`, never `foe`): the ring shows it, and no blow, shove, steal, harmful
spell or fight touches them. Do not make someone a `friend` only to keep blows off them.

A creature may say how it leaves the story in its own words, after its name, for the act's defeat mode:
`"gone": {"slain": "is destroyed: she falls and fades to nothing", "rested": "is gone for good: she has fled the crypt
and the valley", "cue": "fade"}` (a bargain or a trick in a slay act is `rested`: write words that fit both; `"cue":
"fade"` shows one who walks off or is let go as a plain fade, `"rested"`, the default, as the pale light of the laid to
rest). A person the story
sends elsewhere when a quest is done says `"moves": [{"when": {"quest": "guest-at-the-inn"}, "zone": "churchyard",
"cell": "AO8"}]`: the game moves them, so no house rule asks the DM to. A cutscene that must play only in one zone
adds `"in": "<zone>"` to its `when`. A person who follows the party and has `attacks` fights beside it on its own
turn (a hired guard, a hunter); one with none stays out of fights.

An item thrown at a figure that harms only some kinds says so in its `stats`: `"thrown_at": {"tags": ["fiend",
"undead"], "damage": "2d8", "type": "radiant", "range": 4}`, and a kind it harms says `"tags": ["undead"]`
(`catalog/kinds.json`). The thing is used up when thrown. A creature's weapon attack is named by the item it holds
(`"id": "greataxe"`): knocked from its hand, the creature strikes bare-handed. In a mature act no line may name a
child (the DM's lines are refused, as the act's texts are by the check).

## Writing a hero

`spells` holds the hero's book set: `cantrips`, `prepared` (and a wizard's `book`) by its class table, and the
Magic Initiate feat's `initiate` (`list` as its background says, `ability`, two `cantrips`, one level 1 `spell`).
`game/content/check_spells.py` holds the counts and lists to the book; a spell is in `rules/spells.json`, with
`"play": false` when the board cannot run it yet.

`wears` lists only what the model shows; `armor` names the body armour that sets the AC, seen or not (Nina's
model draws a gown, not leather armour, so she has `armor` and no `wears`). `inventory` is all the gear.

## Writing a zone

The zone files keep the old battle-map format. `objects[cell].finds` holds what a hero finds with one of the
object's `uses`; `places` names the parts of the zone for the DM. A set taller than a hero's eyes says
`"hides": true`; every set blocks its squares unless it says `"blocks": false`. `kit/README.md` is the old kit's
guide (painted pieces, recipes); its painting and paid-art parts do not apply here. Past the map's edge the ground
painting runs on, mirrored; a painting that puts a floor or a building against the edge says `"diorama": {"beyond":
"plain", ...}` for plain ground there (its border colour, darkened). The zone's plants run on past the edge too (open
grass grows into wood when `props` has a `tree` list) and all melts into the haze; a way out on the edge gets a door of
light up its road.

**The look.** `diorama.lighting` is a preset's name (`day`, `dusk`, `night`, `overcast`, `torch`; `sky`: the hour
picks one) or the zone's own light over a preset: `{"preset": "dusk", "sun": {"colour": "#8d9bb0", "strength": 1.7,
"from": [-0.9, 0.22, 0.35]}, "sky": {"top": "#6b7686"}, "haze": "#1a1e26", ...}`, any field of a preset
(`docs/contracts.md` 1.3). Every piece can be tinted with a colour `"#rrggbb"` that multiplies its own colours: a
recipe's `walls.tint`, `roof.tint`, `roof.gableTint`, `doorTint`, `windowTint` (the shutters too, not the lit glass);
a `tiles3d` choice's, run's or run top's `tint` (the tables, beds and barrels of a room); a `models` entry's `tint`
(the whole set there: a shared set darkened in one zone only). A set's part may say `"lampLight": 0.03`: it takes that
share of the lamps' light out of doors (a lamp post's iron beside its own lantern). Tint a zone's pieces in its own
data: a recipe or a set another world uses is never changed for it.

A door is `{"name": "...", "lock"?: ..., "kept_by"?: ["<person id>", ...]}`. `"lock": 18` is shut for good (nothing
in play opens it). A door the story opens has a story lock: `"lock": {"key": "<item id>"}` (a hero who carries the
key walks through it; the DM's `unlock` opens it when a keeper stands within 3 squares of it or of a hero) or
`"lock": {"key": null}` (only its keeper's word): `"AH10": {"name": "the church door", "lock": {"key": null},
"kept_by": ["emeric"]}`. The key is an item of the catalogue, a keeper a person of the act; a quest may finish
with `{"unlocked": "AH10"}`.

**Music.** A zone names the music it plays for each state of play: `"music": {"place": "village", "explore":
"grim", "danger": "dread", "fight": "combat", "boss": "..."}`, the folders `music/village/grim/`, ... of the library
(`music/<place>/<mood>/<file>.mp3`, the old game's layout; git-ignored like `art/`). The game says the state
(`explore`; `danger`: outside a fight a foe stands where the party sees it; `fight`; `boss`: a fight with a person the
act marks `"boss": true`); a state the object does not name falls back (boss to fight, fight to danger, danger to
explore), and so does a folder not made yet. A named place indoors may name its own, heard while a hero stands
inside the roofed building that holds its square: `{"name": "The Last Lantern", "at": "J12", "music": {"place":
"tavern", "explore": "calm"}, "ambience": "hearth"}`; a state the place does not name plays the zone's.
`"ambience": "winter-wind"` on a zone names its loop, `music/ambience/winter-wind/`, a second quiet layer under the
music; while the party is indoors it is hushed and muffled and the place's own loop (if it names one) plays. A
cutscene may name its track: `"music": {"place": "themes", "mood": "lord"}`, played through its card and lines.
The content check: a folder with no `.mp3` is a problem unless the world's music sheet plans a track for it, and so
is a place with music or ambience of its own outside every roofed building; an ambience name with no loop is silent
(never a problem). A zone without `music` plays none.

**The music sheet** (`content/worlds/<world>/music.json`; `docs/notes/music.md`): `{"tone": "<said in every
prompt>", "tracks": {"<id>": {"kind": "music" | "ambience", "place", "mood", "prompt", "from"?}}}`. A music track is
filed at `music/<place>/<mood>/<id>.mp3`, an ambience loop at `music/ambience/<mood or id>/<id>.mp3`; `"from":
"<archive place>/<mood>[/<file>]"` takes the old game's track instead (copied unchanged, its credits line written).
`uv run python -m tools.music plan <world>` says what every zone, place and state asks for and what is left to
make; `adopt` copies the old tracks (free); `make` is paid (Lyria, the owner's words and a cap); `sheet` writes a
page to listen.

A kind of `catalog/kinds.json` names the worlds it belongs to: `"worlds": ["karnholt-vale"]`. Only a campaign of
that world can place it, wait for it in a quest, or spawn it; a kind with no `worlds` belongs to every world. An
item of `catalog/items.json` names its worlds the same way (`"worlds": ["dappled-downs"]`): only a campaign of that
world offers it to the DM, and only its people may hold, wear or stock it. The heroes' weapons and gear name none:
they belong to every world.
