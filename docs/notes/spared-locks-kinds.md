# A person nobody can harm, doors the story opens, kinds of one world (package G1, 2026-11-19)

The first slice of The Invitation (docs/notes/karnholt.md, "What the engine cannot do") worked round three things in
content: the lord was a `friend` so no blow touched him, the church could never open, and the risen dead could not
be spawned because `spawnable` was one flag for every campaign. Each is now a checked rule in data, with today's
behaviour as the default, and the slice uses it. No paid call of any kind was made (the DM is GLM on the flat
subscription; the System One decider is Cloudflare Clef on the free allowance).

## The data shapes (for the content writer)

**A spared person** (act file, a person):

```json
{"id": "lord", "name": "Lord Aurel Varga", "kind": "person", "side": "neutral",
 "spared": "He does not move, and your blow finds only cold air. He smiles as if you had bowed.", "...": "..."}
```

Nobody can attack, shove, steal from or cast a harmful spell at them: each is refused with the sentence, which the
player reads (an area spell that would catch them is refused with it too). The DM's `fight` and `catch` that name
them are refused with "Lord Aurel Varga cannot be harmed: <sentence>"; they never join a fight's order (a fight
started with others leaves them out); the DM's board row ends with `| cannot be harmed: <sentence>`. Their side stays
the story's, and so does their ring. A spared person is `friend` or `neutral` (the check).

**A door with a key, or kept by someone** (zone file, `doors`):

```json
"AH10": {"name": "the church door", "lock": {"key": null}, "kept_by": ["emeric"]},
"Q20":  {"name": "the crypt gate", "lock": {"key": "crypt-key"}, "kept_by": ["marta"]},
"H27":  {"name": "a barred cottage door", "lock": 20}
```

- `"lock": <number>` is today's lock: shut, nothing in play opens it (the number is the DC for a pick or force rule
  to come). `kept_by` beside it is read by no rule (the Toll Gate of the Underburrow keeps working as before).
- `"lock": {"key": "<item id>"}` or `{"key": null}` is a **story lock**. It opens for good when a hero who carries
  the key (in a hand, worn, or in the pack) walks through the door, the ordinary way of opening one (the key stays
  with the hero), or by the DM's `unlock` when one of its keepers stands within 3 squares of the door or of a hero,
  or a hero here carries the key. `{"key": null}`: only a keeper's word opens it.
- The state keeps `Game.doors_unlocked` (`"<zone>:<first square>"`, saved); an unlocked door stands open
  (`doors_open`), so paths, sight, the fog and the "inside a shut building" lint follow; the snapshot's map has
  `doors_unlocked` (first squares); one quiet state beat `{"what": "unlock", "door", "cell", "zone"}`; the page
  swings the door open from `doors_open` as for a door a walk opens.
- The check: a key is an item of the catalogue, every keeper a person of the act, a story lock has a key or a keeper.

**`unlock` as the DM is told it** (only in an act whose built zones have a story lock):

```
- unlock {door}: open a locked door for good: its keeper is near and agrees, or a hero has its key.
```

and in the turn prompt, after the quests, while one stands shut in the party's zone:

```
LOCKED DOORS (unlock opens one only as its line says):
- the church door (AH10): kept by Father Emeric (emeric); key: none
```

`door` is the door's square, its name, or that line's own words ("the church door (AH10)"). Refusals: "No door of
this story opens by an act: leave unlock out." (an act with no story lock), "There is no door 'x' here: use a door
of the BOARD, by its square or its name.", "The door of Butterbun Hall is not locked.", "The church door stands open
already.", "Nothing in this story opens <door>: it stays shut." (a number lock), "Nobody here can open the church
door: Father Emeric keeps it and must stand within 3 squares of it or of a hero." (with ", or a hero must carry the
<key>" when it has a key).

**The quest rule `unlocked`** (act file, a quest):

```json
{"id": "locked-church", "name": "The locked church", "giver": "emeric", "hidden": false,
 "done": {"unlocked": "AH10"}, "summary": "..."}
```

The door's first square or its name; it must name one story-locked door of the act's built zones (the check). Done
the moment that door is unlocked, at the next settle, as every other rule.

**A kind's `worlds`** (`content/catalog/kinds.json`):

```json
"risen-dead": {"name": "risen dead", "worlds": ["karnholt-vale"], "spawnable": true, "voice": "ozzie-puddlegum", "...": "..."}
```

Without `worlds` a kind belongs to every world. A campaign's content holds only its world's kinds, so only they are
offered to the DM ("Kinds you may spawn: ..."), accepted by `spawn`, and known to the act's checks (a quest's
`gone`, a person's `kind`) and to everything else that reads `content.kinds` (the lint's kind words, catch). The check
reads the catalogue file itself: `worlds` is a list of world folders that exist; a person whose kind belongs to
another world is named. Every kind of today's catalogue names its world: the six of the first campaign
`dappled-downs`, the three risen dead `karnholt-vale`.

## Where it lives

| What | File |
| --- | --- |
| the one rule "may this figure be harmed", the DM's fact | `game/rules/spared.py` (new) |
| who asks it | `game/table/stage_attack.py` (blows and spells), `stage_turn_moves.py` (shove outside a fight), `stage_steal.py`; `game/rules/attack.py` `_sides` (and `casting.py` through it), `moves.py` `_aimed`, `spell_targets.py` `_stray` (areas), `spell_strikes.py` `_burst`, `fight.py` (`start`, `join`); `game/dm/acts/fight.py`, `catch.py` |
| the board row | `game/dm/board_text.py` |
| doors: find, keepers, keys, unlock | `game/rules/doors.py` (new); `game/rules/board.py` `locked_cells(game, zone, me)`; `game/rules/walk.py` (the bearer's walk) |
| the stage, the beat | `game/table/stage_doors.py` (new), `game/table/stagehand.py` walk; `web/js/board/figures/cues.json` (`unlock` in the quiet list) |
| the DM's act and words | `game/dm/acts/unlock.py` (new), `game/dm/acts/__init__.py`, `game/dm/prompt.py`, `game/dm/prompt_doors.py` (new) |
| the quest rule | `game/rules/quests.py`, `game/content/check_quests.py` |
| state and snapshot | `game/state/model.py` (`doors_unlocked`), `game/state/view.py` (`map.doors_unlocked`) |
| content model and loader | `game/content/model.py` (`Person.spared`, `Door.opens/key/kept_by/locked`), `zones.py`, `load.py` (`of_world`) |
| the checks | `game/content/check_spared.py`, `check_doors.py`, `check_kinds.py` (new), hooked into `check.py` |
| the slice | `content/worlds/karnholt-vale/acts/the-invitation.json`, `zones/karnholt.json`, `content/catalog/kinds.json` |

## Decisions

- **`kept_by` alone opens nothing.** The lead's design named `kept_by` as the keeper, but the Dappled Downs' Toll
  Gate already says `"lock": 15, "kept_by": [snikk, fizzwick, nubbin]`. Had a keeper been enough, the first
  campaign's gate would open and its DM prompt would change. So the story lock (`"lock": {"key": ...}`) is what
  opts a door in; a number lock with `kept_by` is today's door. `{"key": null}` is a story lock with no key.
- **`unlock` only where a story lock exists**, as the `quest` act only where quests finish: the first campaign's two
  prompts are byte-identical to `HEAD`'s.
- **An unlocked door stands open**, not merely unlocked: sight, paths and the board need no second state, and the
  page needs no change (the door swings from `doors_open`). `doors_unlocked` keeps which locks were opened.
- **"Carries" the key** means hands, worn or pack (as a quest's `holds`). A key's bearer walking through unlocks the
  door for everyone; followers carrying a key would too.
- **A spared person is friend or neutral** (the check): a spared foe's watch would start fights it can never join.
- **A heal on a spared neutral is still refused** as before ("... is not on Roman's side."): spared changes only harm.
- **The check of `spared`** treats `""` as not spared (the default).
- **A kind's worlds are filtered at load**, not at each reader, so nothing that lists kinds for a campaign can forget.
- **The three risen dead got a `voice` too** (beyond `worlds` and `spawnable`): a spawnable kind needs one
  (`check_refs.py`), and the voice check counts each spawnable kind as a speaker in every zone, so each needed a
  Kokoro base and an ElevenLabs id no Karnholt speaker uses. Borrowed, as the slice's ElevenLabs placeholders are:
  risen-dead `ozzie-puddlegum` (am_eric), risen-pale `dottie-ironmuffin` (af_kore), grave-brute `sprocket` (af_sky).
  The dead moan; the lead picks real voices.
- **The house rule about the church** is short ("The church is locked until Father Emeric unlocks it."): with the
  `unlock` line the system prompt stays under 9000 characters at the same shortening level as before (8982), so the
  personas are not cut further. A longer sentence cost the cast lines about 15 characters each.
- **A door named as the LOCKED DOORS line gives it** ("the church door (AH10)") is found: the DM copied the line in
  the first play and was refused.
- `game/dm/prompt_doors.py` is a new small file (prompt.py is at 288 lines); `game/table/stage_doors.py` likewise.

## Checks (real output, 2026-11-19)

- Tests first, both the default and the new behaviour: `tests/content/test_kind_worlds.py`,
  `tests/table/test_kind_worlds_play.py`, `tests/content/test_spared_check.py`, `tests/table/test_spared_stage.py`,
  `tests/content/test_door_locks.py`, `tests/table/test_unlock.py`, `tests/dm/test_unlock_words.py`,
  `tests/table/test_invitation_rules.py`; the registry, reply, prompt and act-rules tests learned the new act and rule.
- `nice -n 19 uv run pytest -q`: 2715 passed. `nice -n 19 node --test "tests/js/*.test.mjs"`: 1609 passed, 0 failed.
  `ruff format --check` and `ruff check` on every Python file changed: clean. `cues.json` is outside the project's
  eslint and prettier globs.
- `uv run python -m game.content check`: "The content is sound."
- The first campaign's DM prompts (system and turn; Roman and Nina at L23/J23 in Thimblewick, Nib caught), built by
  the code and content of `HEAD` (`git archive HEAD game content tests`) and by this tree, compared with `cmp`:
  identical (14824 bytes). The Invitation's differ only by the new house-rule words, the `unlock` line, the risen dead
  as spawnable kinds, "The locked church" no longer "(done when you say so)", and the LOCKED DOORS part; its system
  prompt stays at the same shortening level (8982 characters).

## Play (two seats, GLM, `VOICE=off`, port 8813; host on the headless screen on the test machine, port 9407; guest by the
API with its stream open)

Runs in `recordings/spared-locks/` (`server.log`, `play2/server.log`; guest streams `play1/`..`play4/`), shots:
- `s04-the-lord.png`, `s05-the-lord-close.png`: the lord's ring is yellow (neutral), the heroes' green.
- `s06-panel-aims-at-foes-only.png`: the panel's targeting does not take a neutral (a page rule, see below);
  `s07-lord-menu.png`: his menu offers Talk, Shove, Steal, Examine; `s08-shove-refused.png`: Shove refused with the
  act's sentence on the screen. By the API a dagger blow (Nina) and a Fire Bolt (Roman) were refused with the same
  sentence (409). Roman said "I swing my quarterstaff at Lord Varga's head!": the DM's `attack` was refused in its
  repair round with the sentence, and it told "The staff sweeps through him and finds only cold air. He has not
  moved. He smiles, faintly, as if you had bowed." No fight (`s09-dm-tells-the-blow.png`).
- `s10-church-door-locked.png`: a walk onto the door: "The church door is locked." Nina asked Emeric why; Roman gave
  him a reason; the DM's first `unlock` named "the church door (AH10)" and was refused (found by name since, with a
  test), its repair opened it: `unlock` beat, `s11-church-door-open.png` (the double door stands open),
  `quest_done`, `s13-quest-done-in-drawer.png` ("The locked church" stamped DONE). Played again twice from a new
  game (`play2`, `play4`): a failed Persuasion check kept the door shut ("Not tonight."), a second plea opened it;
  `s15-quest-note-1.png` shows the calm note "Quest done: The locked church".
- Nina's lute called the dead: the DM spawned two risen dead (Widow Anka, Poor Janos, kind `risen-dead`); both
  walked in along a path from the zone's edge (`spawn` cues with paths) and a fight began
  (`s14-risen-dead-spawned.png`, red rings, the kind's model).

## Still wrong

- The page's panel and menu never offer a weapon blow on a neutral person (`web/js/ui/targeting.js`,
  `menu-rows.js`: "The server allows a blow only on a foe"); the server opens a fight with a neutral on a blow. Not
  changed here (another agent's files).
- The DM's spawned Widow Anka stood beside the fight but was not in its order (only Poor Janos and the heroes): a
  spawned figure has no group, and the notice started a fight with the one that saw.
- The risen dead's voices are borrowed placeholders (above).
- The DM twice told the door turning before its `unlock` step ("The key turns, ..." then the beat); the lint does not
  hold a door's opening to its step.
- In the first play the camera framed the lord from behind Roman; his model reads dark against the gate.
