---
name: writing-world-content
description: Use when you add or change anything in content/: a world, an act, its people, quests, cutscenes, a zone's texts, an item, a kind or a hero.
---

# Writing world content

Everything a campaign is, is data in `content/`; no code changes for content. The exact shapes are in
`docs/contracts.md` section 1, the rules the check holds you to in `content/README.md`. One gate:
`uv run python -m game.content check` (also at server start and in the tests). A text that names something the board
cannot show is a bug (LESSONS O1, O2).

## Where things go

| What | File |
|---|---|
| a world, its acts in order, narrator, SRD credits | `content/worlds/<world>/world.json` (a campaign is one act; its id is the act's id, unique over all worlds) |
| one act: prologue, opening, house rules, public facts, zones and when they open, people, quests, cutscenes | `content/worlds/<world>/acts/<act>.json` |
| a map and its texts (`about`, `places`, `objects[cell].finds`) | `content/worlds/<world>/zones/<zone>.json` |
| creature kinds (SRD numbers; `spawnable` ones the DM may bring in; `worlds` they belong to) | `content/catalog/kinds.json` |
| items (numbers, `use`, `words`, `worlds` for one story's things) and skins (the look) | `content/catalog/items.json`, `skins.json` |
| figures and voices | `content/catalog/figures.json`, `voices.json` (skill `adding-a-figure`) |
| ready heroes (frozen level-1 sheets) | `content/heroes/<id>.json` |
| SRD 5.2.1 rules data | `content/rules/` |

## Steps

1. Start an entry with the tool, never by hand from memory:
   ```
   uv run python -m game.content new world <id> --act <act> [--zone <start zone>]   # a new campaign
   uv run python -m game.content new act <id> --world <world>                      # another act of a world
   uv run python -m game.content new item <id>                                     # shared by every world
   uv run python -m game.content new person <id> --world <world> --act <act>
   uv run python -m game.content new zone <id> --world <world> --act <act>
   ```
   Without `--world` and `--act` a person or a zone goes into the first world's first act (the Dappled Downs).
   It writes a starting entry and prints what is left to fill in (a model, a voice, a place on the map; for a
   world or an act: its texts, its ready heroes, the start zone's ground painting). A new world needs no code: it
   is in the story selector once the check passes. The catalogues, rules, kit and heroes are shared; zone ids and
   act ids are unique over all worlds.
   The world's folder may hold its `casting.json` and `pictures.json` before `new world`: it is used while it has
   no `world.json`, and its files are kept. The act's pictures (cover, cutscene and interlude cards, the zones'
   grounds) are cards of `content/worlds/<world>/pictures.json` (an `act`, a `style`, and per card `kind`,
   `aspect`, `text`, an optional own `style`): `uv run python -m tools.pictures plan <world>` (free) says which are
   painted; `paint <world> <card...> --yes "<the owner's words>" --cap '$0.30'` paints the rest (Gemini, about $0.06
   a card, one try), into `art/cutscenes/<act>/<card>.jpg` (name it in the act's `cover` or a cutscene's
   `backdrop`) or a ground into `art/kit/grounds/` with its kit index entry; `sheet <world>` is the page for the
   owner's look.
2. Fill it in. For a person: `kind`, `model`, `zone`, `cell` (a name such as `K23`), `side`, `group`, `posted`,
   `talks`, `holds` (props on hand bones), `wears`, `stock` (what they can hand out), `persona` (who they are and one
   trait, never props), `knows`, `secrets`, `ways` (beat, befriend, trick) for a creature, `flees` (`when`, `to`,
   `exit`, `then`) if it runs, `voice`, `stats`. Someone nobody may harm (the lord before his hour) says
   `"spared": "<one sentence in the act's voice>"` and keeps the story's side (`neutral` or `friend`): never make a
   person a `friend` only to keep blows off them. The act's last foe, whose fight should sound like one, says
   `"boss": true` (its fight plays the zone's `boss` music). A creature may give its own words for its end
   (`"gone": {"slain": "...", "rested": "...", "cue": "fade"}`: a bargain and a trick are both `rested` in a slay act;
   `"cue": "fade"` shows a creature let go as a plain fade, not the pale light of the laid to rest); a person the
   story sends elsewhere when a quest is done says `"moves": [{"when": {"quest": "q"}, "zone", "cell"}]` (never a
   house rule that asks the DM to `flee` them); a person who may join the party and has `attacks` fights beside it.
   A thing thrown that harms only some kinds: the item's `stats.thrown_at` and the kinds' `tags`
   (docs/notes/crypt-fixes.md). The act's `style` is where the DM's sliders start (docs/notes/dm-style.md:
   `{"permissive": 2, "adult": 3, "evil": 3, "gore": 3, "guidance": 3, "humour": 1, "detail": 2, "crude": 2}`, each a
   step 0 to 4, adult past 2 only in an act rated for adults); set it to fit the tone, the host moves them in play.
   Every person who is not a `foe`, has a voice and does not follow the party speaks
   first the first time a hero comes near (everyone in sight inside the building the hero steps into): the DM is
   asked for a greeting and something to talk about (`game/table/greeting.py`). So write each one's `persona`,
   `knows` and `secrets` with a worry, an errand or a lead worth opening with. A person a cutscene's `stage` walks
   on waits for that cutscene.
3. Words follow the models: a persona or any text names only what a figure holds, wears or its `looks` show. The
   prop words are `PROPS` in `game/content/check_words.py`; a new prop word goes there.
4. A cutscene: `when` (`start`, `enter`, `meet`, `pages`, `quest`, `in`; several keys must all hold, so `{"quest":
   "q", "meet": "lord"}` plays where the lord stands, and `"in": "<zone>"` keeps it to that zone), `stage` (who walks where first), `lines` (by figures who
   stand in that zone), `beat` (what the DM plays), `after`. Every speaker stands on the board when it plays.
   `"music": {"place": "themes", "mood": "lord"}` plays that track through the cutscene (a track of the world's
   music sheet, `content/worlds/<world>/music.json`; `uv run python -m tools.music plan <world>` lists it).
5. A quest has a `giver` who exists and an end the act can reach. Hidden ones say `"hidden": true` (the DM opens
   them with its `quest` act). A quest that finishes says how in `"done"`: `{"gone": ["<figure id or kind>"]}`,
   `{"enter": "<zone>"}`, `{"holds": ["<item>"]}`, `{"quests": ["<quest id>"]}`, `{"unlocked": "<door square or
   name>"}` or `{"told": true}` (the DM says so); the game marks it done. Levels, a zone's `opens` and a cutscene's `when` may wait for `{"quest": "<id>"}`.
5a. The act's rules, only when the story needs other ones than the Dappled Downs' (docs/notes/act-rules.md):
   `"defeat": "slay"` (a beaten creature dies, none bursts into pages: no house rule may say "page") and
   `"refuge": {"zone", "place", "line"}` (where a beaten party wakes: a named place of a zone open at the start).
   Never write a rule into code for one story: add an act setting with its check (CLAUDE.md, the campaign engine).
5a'. A door the story opens has a story lock in its zone: `"lock": {"key": "<item id>"}` or `{"key": null}`, and
   `"kept_by": ["<person id>"]` (a hero with the key walks through; the DM's `unlock` opens it when a keeper stands
   near). `"lock": 18` stays shut for good. A kind of one world says `"worlds": ["<world id>"]`; a spawnable kind
   needs a `voice` no speaker of that world's zones uses (docs/notes/spared-locks-kinds.md). So does an item only
   one story uses (a stake, a key, a pie): `"worlds": ["<world id>"]`, else every campaign's DM is offered it and the
   first campaign's prompt grows; the heroes' weapons and gear name none (docs/notes/loose-ends.md).
5b. The act's voice (docs/notes/act-voice.md): `"role"`, who tells the story and how it speaks, one to three
   sentences in the second person ("You are the Dungeon Master of a grave gothic tale ..."): the DM's prompt begins
   with it. Without it the DM is the Dappled Downs' warm, funny storybook narrator. Every act names a `cover` (the
   story card's painting, a file that exists), and every ready hero has a portrait: its sheet's `"portrait"`
   (`"art/portraits/<act>/<hero>.jpg"`), else `art/portraits/runaway-bestiary/<hero>.jpg`.
5c. A story for adults (docs/notes/mature.md): `"rating": "mature"`, the act's own DM lines in `"mature": [...]`,
   and a courted person's `"romance": {"draws", "pace": "slow" | "steady" | "quick", "refuses", "jealous_of": [ids],
   "guards": [ids], "card": "<id>"}` (`guards`: jealous whenever any hero grows close to one of them, a betrothed or
   a bride) with its painting at `art/cutscenes/<act>/<card>.jpg`. Every character is an adult: never "girl",
   "boy", "kid" or an age under eighteen in a persona, looks, knows or romance (the check refuses them). Sensual,
   not graphic: the level is the host's, the words the DM's. A romance may say `"limit": "warm" | "close"` (the
   bond never passes it); the pace is counted in talks (quick 1, steady 2, slow 4: game/table/romance_pace.py); an
   interlude needs lover.
5d. What the DM keeps (docs/notes/last-fixes.md): `"brief": "near"` on the act sends each near person's whole
   persona, knows and secrets every turn (game/dm/prompt_people.py). A figure with no words says
   `"voice_of": "none"` (a beast), one of few `"few"` (four words at most), on the kind or the person: the lint
   refuses the rest. A stock entry `{"item": "hand-mirror", "count": 1}` is handed out that many times in all.
5e. The DM's patience (docs/notes/patience.md): `"patience": {"amused", "irritated", "angry", "fed_up": "<how the
   teller sounds at that mood>", "mishaps": ["<an accident that fits this world>", ...]}`. Write the moods in the
   act's own voice, each plainly harder than the one before (The Runaway Bestiary: a tired, kind teacher; The
   Invitation: cold and cutting); the engine's rule for each mood is told first and stays. `mishaps` are small,
   ridiculous accidents of the body or the ground ("a twisted ankle on a loose cobble"): name no person, creature or
   prop that may not stand on the board, or the lint refuses the telling. Left out: the engine's words.
6. Edit JSON with exact text edits and run the check after each one; keep the file's own indent.
7. Run:
   ```
   uv run python -m game.content check          # "The content is sound." or one line per problem, each starting
                                                # with its campaign (or "every campaign:"), exit 1
   uv run pytest -q tests/content
   ```
8. A fight: count it before and after a change of its numbers:
   `uv run python -m tools.odds --campaign <act> --foes <figure id,...> --all-levels` (every pair of the act's ready
   heroes against its placed foes, blow and saw openings, plain and best play, 2000 fights a line).
9. Play what you wrote on two seats (skill `playing-two-screens`): content that only passed the check is not done.
10. New art or music is not in git: a public clone gets it from the release archive. When the work added or
    replaced a file under `art/` or `music/`, run `uv run python -m tools.assets pack` (it packs both folders and
    proves that a fresh clone can start with the archive) and tell the owner that a new release is due. Only the
    owner says when the archive is attached to a release.

## Good looks like

The check says "The content is sound."; every person can be walked up to from the hero spawns; every exit links
both ways or says why it is closed (`"closed": "<why>"`); a creature has its three ways and, if it flees, a real
path; a fight for two level-1 heroes is fair after the bots played it several times (R10).

## Mistakes already made

- O2: personas promised sunglasses and stacks of pies the models did not show. Write `looks` by looking.
- O5: numbers said in text drifted from the data. Numbers live in `stats`, counts in code.
- The Professor's opening said his hat turned into a pigeon; his model wears the hat. Text changed, not the board.
- R7: a new kind of content without its check let a broken set through. Add the check with the content.
- R20: a flee rule ran in the wrong zone. Rules about places belong to their zone.
- R39: a saved game keeps the stats it was made with. A saved lobby is made anew at server start; a game in play
  is not: after you change numbers, say that a game in play needs New game.
- Lesson 51: the DM never saw `knows` or `secrets`, and made up and contradicted facts all through The Invitation.
  Read the prompt the act really gets; a fact the DM must keep goes where it is sent (`"brief": "near"`).
- Lesson 52: a cutscene staged the lord on the inn's door square and he walked through the inn. Stage a figure that
  must stay outside on an open square whose path does not cross a door, with an `after` walk back.
- A zone's text cannot know the state: "chained until Old Marta unchains it" stayed true in the text after she had
  opened it, and the DM repeated it. Name the gate, not its chain; the state lives on the board.
- R28: a fight's numbers were feared too hard after two runs. Count with `tools.odds` before and after; change
  only the foes' own `stats` in the act (`ac`, `to_hit`), never the dice or the rules.

## A staged person stays

A cutscene that brings someone beside the heroes (`stage`) leaves them there. If the story needs them to leave, the
`after` walk says `why` (`game/content/check_staged_stay.py`). Better still: no stage, and `{"meet": "<id>"}` plays
the cutscene when the heroes reach that person where they stand.

