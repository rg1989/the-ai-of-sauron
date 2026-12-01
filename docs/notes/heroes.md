# Heroes (server): notes of rounds 1, 2 and 3

## Changed during the fix round

- 2026-11-16: the sheet's `gear.pack` gives one entry a thing and look, with `count`; its `name` reads "Javelin x8"
  when there are more than one (the figure's own `pack` stays one entry a thing). Kits by the book: javelins,
  daggers, and `arrow` (a new item) for every bow.
- 2026-11-16: a bow (`stats.ammo`) is offered only while its arrows are carried; each shot spends one; the quiet
  `fight_over` beat may carry `notes` (["Krug Fernhollow finds 2 of the 5 arrows shot."]).
- 2026-11-16: the fight's first `turn` cue may carry `notes`: what changed an initiative roll ("Tansy Tumbletoe:
  Luck: a 1 for initiative, rolled again", "Roman: initiative with disadvantage (untrained in the chain mail)").
  There is no initiative roll beat.
- 2026-11-16: a roll's `notes` may say a damage type met a defence: "Fire: Huffington is immune", "Poison: Crumpet
  resists (4 damage, not 9)"; a hit for 0 says "Nib takes no damage" (its `hit` cue still plays, `damage: 0`).
- 2026-11-16: Aid on a hero at 0 hit points: after its `feature` cue a `heal` cue with `rose: true`, amount 5.
- 2026-11-16: a pick-up in a fight uses the turn's free object interaction, else the action, else is refused
  ("Roman has handled a thing this turn already, and the action is spent."). A second long rest before a fight or
  travel is refused: "The party has only just rested."
- 2026-11-16: refusal words: "Answer each choice of the level-up.", "That is not a choice of this level-up.",
  "Expertise: sleight of hand is not one of the choices.", "Choose each prepared spell once.", "A thing goes in the
  right hand, the left hand or on the body.", "Choose a thing first.", "A slot is a spell level: choose 1, 2 or
  higher.", "Choose who the spell is for.", "Roman is too far for the touch of the longstrider.", "Scorching Ray is both a savant pick and a spellbook pick:
  choose another for one of them.", "Krug Fernhollow has no arrows left for the longbow."
- State only (not in the snapshot): `Game.rested`, `Fight.frosted` (Ray of Frost apart from the Slow mastery),
  `Fight.shot` (arrows shot this fight).

## Fix round (2026-11-16): what changed, decisions, not done

- Fixed (with a test each): Heavy (A7), damage may be 0 (A8), initiative a Dexterity check (A9), Sneak Attack when
  advantage and disadvantage cancel (A10), Steady Aim's Speed 0 (no Dash) (A11), Slow, Sap, Ray of Frost and Guiding
  Bolt end at the setter's place in the order when its turn is passed over (A12, spells 8), masteries not in play
  tagged and Nick in play (A13), pick-up is the free interaction (A14), kits and arrows (A15), one long rest until a
  fight or travel (A16), Stealth in chain mail (A6); spells audit 1 to 11 (damage types; the tiefling "1"; a spell
  of a minute or ten cast outside a fight ends on travel; Longstrider's extra touches; Magic Weapon cast again ends
  the first; a thrown javelin opens the smite window; Blur against Blindsight; lapses of a passed-over caster; Ray
  of Frost and Slow add up; Aid wakes a hero at 0; savant and book picks may not name one spell twice).
- Decisions: the wizard's Arcane Focus is the quarterstaff of the sage's kit, so a wizard carries one staff (the
  book's option A of both gives two; the second does nothing on the board). Arrows that lie on the ground are drawn
  with the `staff` build (`arrow-wood`, a short stick): no arrow model exists. A shot spends an arrow from the pack
  first, then a hand. Arrows found after a fight: half of those shot, round down, back into the pack. A bow without
  arrows is not offered on the turn bar and refused in words. Initiative notes ride on the first `turn` cue (no roll
  beat for initiative). A hostile spell at a neutral outside a fight starts a fight with it, as a weapon blow does
  (docs/notes/rules-and-state.md); in a fight one at a non-foe is refused ("Maple Crumbsworth is not Nina's foe.").
  Hunter's Mark (a buff aimed at a foe) cast outside a fight opens the fight, as before. Steady Aim's "has not moved"
  is still read as "all the movement left" (a slowed hero is not a case on this board: only creatures are slowed).
- Not done: none of the two audits' findings is left open.

## Contract changes

### Round 3 (spells)

Additions to docs/heroes.md; the shapes there are kept, with these extra fields and one rule changed (the first).

- **The catalogue also holds spells the board cannot run, with `"play": false`.** docs/heroes.md (and the task)
  say a spell the board cannot run is not in the catalogue, but then no cleric could have its three cantrips and no
  ranger its five prepared spells at level 4 (most of their SRD lists are utility spells). So those spells are in
  `content/rules/spells.json` with `play: false`: on the sheet with `play: false` (the page tags them "not in play
  yet"), never on the turn bar, never cast. Only the spells the heroes need, or might pick, are there (63 spells, 29
  in play).
- **A spell on the sheet** (`spellcasting.cantrips/prepared/known[]`) has, besides docs/heroes.md's fields, `play`,
  `concentration`, `always` (always prepared: a feature's, the feat's, a species'), `source` (`class` | `feature` |
  `initiate` | `species`), `ability`, `free` (`null` | `{"left", "max"}`: casts with no slot). `spellcasting` has
  `ability_name` and `concentrating` too; `changes` is `"long"` (wizard, cleric), `"one"` (paladin, ranger: one
  spell a long rest) or `"level"` (bard: one at a level-up).
- **Turn bar spell entries** have `slots` (the slot levels it can be cast with now) and `free` (its casts with no
  slot left); `left` = slots that can cast it + `free`; a cantrip `left: null`. `roll` stays one of attack, save,
  auto, heal, buff (a smite is `auto` with `aim: "foe"`).
- **`POST /api/attack`** takes `slot` (an integer) and `targets` (ids, for Bless, Bane, Aid, rays and darts).
- **New command `POST /api/prepare {seat, spells}`**, answered by the new quiet state beat `{"what": "prepared",
  "who"}` (added to the `quiet` list of `web/js/board/figures/cues.json`).
- **The save roll beat** (docs/heroes.md section 4): `{"what": "save", "who": <who saves>, "by": <caster>, "target",
  "attack": <spell id>, "label", "ability", "ability_name", "dice", "bonus", "total", "against": "DC 13", "dc",
  "ok": saved, "damage", "half", "notes"?}`. Every spell roll carries `slot` when a slot was spent.
- **A spell that lasts lands as the existing `feature` cue** (`"feature": <spell id>`, `"name": "Bless"`), so no
  new cue was needed. The page agent's `feature` handler draws it.
- **A Concentration save** is a roll beat `{"what": "save", "label": "Roman loses Concentration on Bless",
  "concentration": <spell id>, ...}`, after the `hit` cue, with the state when the spell ended.
- **Every figure carries `effects`** (`[{"spell", "name", "by", "kind"}]`) and **`concentrating`** (spell id |
  null).
- **The rest state beat** may carry `notes` (`["Roman: Arcane Recovery: a level 1 slot back"]`).
- **Content shapes**: a hero's `spells` `{"cantrips", "book"?, "prepared", "initiate"?: {"list", "ability",
  "cantrips", "spell"}}`; `classes.json` `<class>.spellcasting`; a feature's `spells` and `free`; a species
  option's or trait's `spells` `{"<level>": [...]}` and `free`; a background's `list`; a kind's `type` and `saves`
  (docs/contracts.md 1.5 and 1.5b). The old spell entries in a hero's `attacks` are gone.
- **State**: `Attack.spell`, `Attack.level`; `Figure.effects`, `Figure.concentrating`; `Fight.slotted`,
  `Fight.smite`; in the sheet `spent.slots`, `spent.free`, `spent.rested`. `Content.rules["spells"]`.
- **The DM's board text** gives each hero a line "Can cast (attack id): fire-bolt (cantrip), magic-missile (level
  1), ...; spell slots left: level 1: 2." (the user message, not the system prompt: the prompt length is unchanged).

### Round 2 (levels, class features, the bonus action, weapon masteries, rests)

Small additions to docs/heroes.md; no shape there is changed except where marked.

- **`cost` may be `"free"`** (docs/heroes.md lists action | bonus): Action Surge costs neither.
- **Feature entries** in the turn bar's `attacks`: `second-wind`, `action-surge`, `lay-on-hands`,
  `bardic-inspiration`, `steady-aim`, with `group: "feature"`, `kind: "feature"`, `use: "feature"`, `roll: "heal"`
  (Second Wind, Lay on Hands) or `"buff"`, `aim` `self` or `friend`, `uses: 0`, and `left` the uses the sheet has
  not spent (Lay on Hands: the hit points left in its pool). They are attacks by id: `POST /api/attack {seat,
  attack: "second-wind", target: <the hero itself>}`.
- **The extra attack of a second Light weapon**: attack id `<item>-offhand`, named "Dagger (off hand)", `cost:
  "bonus"`, `group: "weapon"`, offered while a Light weapon is in each hand, refused in words until a Light weapon
  attacked this turn with the action. The sheet's attack rows list it too (notes "bonus action").
- **`sheet.subclass`**: null, then `{"id": "champion", "name": "Champion"}` (as `class`). The sheet in the state
  keeps the id (`Game.sheets[hero]["subclass"]`).
- **Every figure carries `"inspired"`**: the sides of the Bardic Inspiration die it holds (6), 0 for none.
- **New cue `feature`** (in web/js/board/figures/cues.json): `{"who": <the figure it is used on>, "by", "feature",
  "name", "text", "state"}` for Bardic Inspiration, Action Surge and Steady Aim; no attack cue before it. Second
  Wind and Lay on Hands are a heal `roll` and a `heal` cue (no attack cue).
- **`level_up`** as designed (`who`, `level`, `gains`, `picks`, `state`); picks answered are the new quiet state beat
  `{"what": "level_picks", "who"}`. **`rest`** is a quiet name too (`{"what": "rest", "rest": kind | null}`). Both
  quiet names are in cues.json.
- **Rest heal cues**: `{"cue": "heal", "who", "by": <the same hero>, "amount", "use": "rest", "rose"}`; a Hit Die is
  a `roll` (`what: "heal"`, label "Dottie Ironmuffin spends a Hit Die", `heal`) then its heal cue.
- **A roll's `notes`** (optional, absent when empty): the words of what a feature did ("Sneak Attack: +3 (1d6)",
  "Vex: advantage against Nib", "Graze: 3 damage on the miss", "Bardic Inspiration: +5", "Savage Attacker: rolled
  5 and 7, kept the higher", "Great Weapon Fighting: a 1 or 2 counts as 3", "Gnomish Cunning: advantage",
  "Relentless Endurance: ... drops to 1 hit point instead"). On a graze the roll is `ok: false` and a `hit` cue with
  the graze damage follows the `miss` cue.
- **Push** moves the target as a `walk` cue with `"pushed": true` (no new cue; no hero weapon has Push yet).
- **`POST /api/rest`** takes `{kind, seat?}`: with no seat, any player who owns a seat (or the host). **`POST
  /api/level`** is refused in a fight. All three new commands (rest, hit_die, level) need the floor open.
- **DM act `rest {rest}`** (the field is `rest`, short | long: `kind` is spawn's), after `travel` in the contract
  order. The prompt got one more shortening level `(320, 22, 70, 70)` to stay under 9000 with the premise.
- **State**: `Fight.bonus_used`, `Fight.once` (once-a-turn features used), `Fight.aimed`, `Fight.light` (the hand of
  the turn's Light attack), `Fight.vex` {attacker: [target, set this turn]}, `Fight.sapped` / `Fight.slowed`
  {target: attacker}; `Figure.inspired`; `Attack.free`, `.feature`, `.aim`; `Game.rest`; `Act.levels`;
  `Zone.long_rest`. In the sheet: `level`, `subclass`, `pending`, `features` (grows), `feats` (a style pick),
  `expertise` / `skills` (picks), `abilities` (the ASI), `mastery` (written out at a mastery pick, defaults first),
  `spent.features {id: n}` and `spent.hit_dice`.

### Round 1

Small additions to docs/heroes.md; no shape there is changed.

- **`Fight.handled: bool`** (state only, not in the snapshot): the turn's one free object interaction (a draw or
  a stow) is used. Reset at each turn start (`game/rules/fight.py` `begin_turn`).
- **A thrown weapon** lands as a `drop` cue `{"who": <the thrower>, "item": <ground id>, "thrown": true}` after
  the hit or miss; the ground item lies on the target's square in the cue's state.
- **A weapon drawn as part of an attack** is an `equip` cue (`who`, `text` "Roman draws the dagger.") before the
  roll, the attack's walk into reach first.
- **Attack ids**: a weapon's attack is its item id (`dagger`), its throw `<item>-thrown` named "thrown dagger",
  the Unarmed Strike `unarmed-strike` ("unarmed strike", use `unarmed`). The turn bar's `group` is `weapon`,
  `cantrip` or `spell` (no `feature` yet: the features round); `level` is 1 for a spell with uses a day, else 0.
- **`sheet.attacks[].reach`**: `"melee"`, `"N squares"` (normal range), or `"touch"`.
- **`sheet.features[].source`**: `"Wizard 1"` (class and level), the species' label (`"Elf"`), `"Origin feat"`
  or `"Fighting Style"`.
- **`gear` command**: `item` may be a slot for `stow` (`{do: "stow", item: "right"}`, or `slot: "right"` with no
  item); `equip` of a thing already in another slot moves it (the page sends that, docs/notes/hero-windows.md);
  `drop` ignores `slot` and drops the item by its id (held, worn or in the pack). Worn armour is not dropped in a
  fight.
- **`Content.rules`**: content/rules/*.json loaded by name (`{}` for a tree without the folder).
- **DM acts** `equip {who, item, slot?}` (slot a choice: right, left, body) and `stow {who, item}`, after
  `pick_up` in the contract order.

## Round 3: what is built

- Data: `content/rules/spells.json`; `classes.json` spellcasting tables (SRD 5.2.1: bard and cleric 2/3 cantrips
  and 4 to 7 prepared, wizard 3/4 cantrips, 4 to 7 prepared and a book of 6 + 2 a level, paladin and ranger 2 to 5
  prepared; slots 2, 3, 4+2, 4+3 for the full casters and 2, 2, 3, 3 for the half casters); Favored Enemy (Hunter's
  Mark always, 2 free), Paladin's Smite (Divine Smite always, 1 free), Life Domain and Oath of Devotion spells,
  Arcane Recovery's use, Evocation Savant's pick, the Thaumaturge's extra cantrip; the species' spells (elf
  lineages, gnome lineages, tiefling legacies, Otherworldly Presence); backgrounds' Magic Initiate list; the kinds'
  types and saves (from the SRD 5.2.1 stat blocks). Every caster hero has its book set (below).
- Code: `game/rules/spellbook.py` (known spells, slots, free casts, DC and attack), `spell_entries.py` (turn bar
  entries), `casting.py` (the checks, the slot, Concentration), `spell_targets.py` (range, sight, spheres, several
  targets), `spell_strikes.py` (attack, save, sure hit, heal, buff, smite, burst), `spell_words.py` (the DM's fact),
  `spell_effects.py` (lasting effects and their numbers), `concentration.py`, `saves.py` (any figure's save),
  `spell_left.py` (a bonus spell keeps the turn open), `spell_picks.py` (level-up spell picks), `spell_rest.py`
  (rests, Arcane Recovery, prepare); `game/state/spell_view.py`; `game/table/stage_spell.py`;
  `game/content/check_spells.py`. Hooks in attack.py (Bless/Bane on the d20, Guiding Bolt, Blur, Hunter's Mark,
  Divine Favor, Magic Weapon, Concentration on damage and on a fall, the smite window), fight.py (turn start and
  end), stagehand.finish_fight (effects end), rest.py, levels.py, picks.py, turn_left.py, sheets.py, view.py,
  sheet_view.py, board_text.py, commands.py (`slot`, `targets`, `prepare`), http.py.
- In play (spells): acid splash, chill touch, fire bolt, poison spray, ray of frost, shocking grasp, sacred flame,
  vicious mockery, starry wisp; magic missile, mage armor, longstrider, ice knife, cure wounds, healing word,
  guiding bolt, inflict wounds, bless, bane, shield of faith, hunter's mark, divine favor, divine smite; aid,
  scorching ray, shatter, mind spike, magic weapon, blur.
- The heroes' sets: Roman (cantrips fire bolt, ray of frost, mage hand; book magic missile, ice knife, longstrider,
  shield, sleep, detect magic, the first four prepared; Magic Initiate wizard: acid splash, prestidigitation, mage
  armor; wood elf: druidcraft), Ozzie (fire bolt, shocking grasp, mage hand; book mage armor, ice knife,
  longstrider, shield, sleep, thunderwave; MI ray of frost, light, magic missile; forest gnome: minor illusion,
  speak with animals), Pyrrick (fire bolt, acid splash, poison spray; book magic missile, ice knife, longstrider,
  shield, thunderwave, burning hands; MI ray of frost, light, mage armor), Nina (vicious mockery, starry wisp;
  healing word, cure wounds, bane, longstrider; MI cleric with Charisma: sacred flame, guidance, bless; wood elf),
  Rue (vicious mockery, minor illusion; healing word, cure wounds, bane, dissonant whispers; MI cleric: sacred
  flame, light, guiding bolt; infernal: fire bolt, thaumaturgy), Sister Marigold (sacred flame, guidance, light;
  cure wounds, healing word, guiding bolt, shield of faith; MI cleric: thaumaturgy, spare the dying, bless), Vex
  (bless, divine favor; infernal: fire bolt, thaumaturgy), Krug (cure wounds, longstrider; Hunter's Mark always).

## Round 3 decisions

- **Components are not modelled**: no Verbal, Somatic or Material check (a gagged or bound caster, a free hand, a
  focus or a component pouch). Rituals are not in play.
- **Durations, with no clock**: up to 10 minutes ends when a fight ends (or at any rest; one cast outside a fight
  lasts until the next fight ends); 1 hour ends at any rest; 8 hours at a long rest. A Concentration spell ends the
  same way. Guiding Bolt's advantage lasts to the end of the caster's next turn (counted in turns).
- **A cast with no slot is taken first** when one is left and no `slot` is sent (Favored Enemy, Paladin's Smite,
  Magic Initiate, a species' spell); a `slot` sent uses the slot.
- **Several targets** (Bless, Bane, Aid, Longstrider cast higher): the `targets` sent, else the target and the
  nearest others the spell may reach (the board chooses for the player, as it does with Bardic Inspiration). Rays
  and darts go round the `targets` sent, else all at the target; a ray whose target is caught goes on to the next
  chosen one, else the nearest foe in reach. Magic Missile's darts strike at once (no retarget).
- **A sphere** is centred on the target's square and reaches every creature within its radius (the book: allies
  too); a cast that would catch a figure who is neither friend nor foe is refused (the board has no way to make a
  neutral hostile). Saves of a sphere roll the damage once.
- **Touch spells** close in on the caster's turn as a melee blow does (and outside a fight need the target beside).
- **Mage Armor** is offered for heroes only (the board knows no Dexterity for anyone else) and not on one wearing
  armour; it ends when the hero puts armour on.
- **Magic Weapon** goes on the weapon in the target's right hand (else the left); the bonus stays with that figure
  and that item.
- **Hunter's Mark** lives on the marked creature (`effects`, `by` the ranger) and adds to every attack roll hit of
  the ranger, spell attacks too. Cast again while the mark is on nobody standing, it moves (bonus action, no slot).
- **Divine Smite** is offered right after a hit with a melee weapon or an Unarmed Strike on the hero's own turn
  (`Fight.smite`), on that creature; a critical hit doubles its dice; the +1d8 needs a fiend or undead (no kind of
  the act is one).
- **Arcane Recovery** is used by the board at the start of a short rest when a slot is spent: the highest slots
  first, up to half the wizard level (rounded up).
- **Prepare** is a command during a long rest (as docs/heroes.md says); a paladin or ranger may change one spell a
  long rest (counted against the list when the rest began); a bard is refused (the book swaps one at a level-up).
- **Level-up spell picks** (`cantrips`, `book`, `savant`, `prepared`): mandatory picks of the new count; options
  that are `play: false` say "(not in play yet)" in their text. A wizard's new prepared spell may be one of the
  book picks of the same answer (checked across the picks).
- **Creature saves** come from the SRD 5.2.1 stat blocks of the six kinds (`content/catalog/kinds.json` `saves`);
  the pseudodragon's Magic Resistance gives advantage on saves against spells. People of no kind save at +0.
- **Riders that are always true on this board**: Chill Touch's "cannot regain hit points" (foes never heal),
  Shocking Grasp's "no opportunity attacks" (none on the board), Starry Wisp's light and "not invisible" (the light
  is not drawn, nobody is invisible). Blur ignores blindsight (no kind has it on its card).
- **Vicious Mockery's disadvantage** uses the Sap book (until the caster's next turn: the same window on this
  board, where nobody attacks off its turn); Ray of Frost uses the Slow book.
- **Concentration save**: DC 10 or half the damage (30 at most), a Constitution save with Bless/Bane and Luck; the
  caster at 0 hit points loses it with no save.
- **Shatter's construct disadvantage** is not coded (no construct among the kinds).
- **The DM** sees each hero's castable spells by attack id and its slots in the board text; the attack act has no
  slot field (the prompt is at its limit): the DM's casts use the default slot.

## Round 3: not done, not good yet

- Not offered: a bard's spell swap at a level-up, a wizard's cantrip swap after a long rest, Magic Initiate's swap
  at a level-up, the Blessed Warrior and Druidic Warrior fighting styles, rituals, reactions (Shield, Hellish
  Rebuke, Feather Fall), Channel Divinity's options (Divine Spark, Turn Undead, Preserve Life, Sacred Weapon,
  Divine Sense), temporary hit points (False Life, Heroism, Adrenaline Rush), conditions (Sleep, Command, Hold
  Person, Faerie Fire, Ray of Sickness), cones, cubes and lines (Burning Hands, Thunderwave), summons (Spiritual
  Weapon), teleport (Misty Step).
- The page agent: drawing `effects` and `concentrating` on figures, the save roll card fields, the spellcasting
  block of the sheet, the prepare picker during a long rest, the `slot` choice and `targets` for several.
- Nothing was looked at on a screen (server only; no browser started).
- `tests/table/test_commands.py::test_end_turn_while_the_dm_answers_that_hero_is_pending_and_ends_the_turn_after`
  failed in three full runs of this round under load and passed alone every time and in the last full runs (a
  timing race in the director, as round 2 noted).

## Round 2: what is built

- Data: `content/rules/classes.json` has levels 2 to 4 and the SRD's one subclass (level 3) for fighter, rogue,
  wizard, cleric, bard, paladin and ranger, each feature's rule in short words; `pick` on an entry is a level-up
  choice, `grow` an entry that only changes a feature the hero has (a card line); values that grow by level are
  `{"1": .., "4": ..}` (Second Wind's uses, Sneak Attack's dice). The act has `levels` (2 at 1 page: the pie thieves
  are both kobolds, one page; 3 at 5 pages; 4 on entering snoozeberry-peak); Thimblewick has `long_rest: true`.
- `game/rules/features.py` (feature data, uses, rests give back, `IN_PLAY`), `levels.py` (milestones, one level),
  `picks.py` (the picks and their answers), `feature_use.py` (the features used from the turn bar), `riders.py`
  (roll-time features), `masteries.py`, `turn_cost.py` (action / bonus / free, the Light extra attack),
  `turn_left.py` (a turn ends by itself only when no bonus action could still do something), `rest.py`.
- `game/table/stage_level.py`, `stage_rest.py`; commands `rest`, `hit_die`, `level`; the DM act `rest`;
  `jobs.settle` levels the heroes outside a fight after `_open_by_pages`; deeds (say, walk, attack, pick_up,
  travel) end a rest first. `game/content/check_levels.py` checks the milestones and the class tables.
- Coded features: Fighting Style (Archery, Defense: numbers; Great Weapon Fighting and Two-Weapon Fighting at roll
  time), Second Wind, Action Surge, Improved Critical, Sneak Attack (1d6, 2d6 from 3), Expertise (rogue 1, bard 2,
  Scholar, Deft Explorer), Cunning Action (the Dash), Steady Aim, Bardic Inspiration, Jack of All Trades, Lay on
  Hands, Colossus Slayer, Savage Attacker, Alert, Luck (halfling), Relentless Endurance (orc), Gnomish Cunning
  (saves), the College of Lore's three skills, the ASI. Masteries Graze, Vex, Sap, Slow, Push.

## Round 2 decisions

- **One level at a time**: a hero with picks waiting levels no further; answering them runs the next level when the
  milestone allows (its own cue). Level-ups happen only outside a fight, when a job settles (after the fight's end).
- **Hit points at a level-up** are added to the current hit points too (a hurt hero keeps its wound, not its
  fraction). A Constitution raise at the ASI raises both in the same way.
- **Bardic Inspiration is used by the board**: on the first failed attack roll, check or save it could turn into a
  success (never a natural 1 on an attack); a die that cannot help is kept. Any rest ends it (it lasts an hour).
  It goes to any creature of the party's side within 12 squares (the Professor and Folio too), one die at a time.
- **Action Surge** is refused until the action is used ("use it first, then surge"), so it is never wasted; only in
  a fight. **Steady Aim** only in a fight, with all the movement unspent.
- **Lay on Hands** gives what the target is missing, as much as the pool holds (the board has no amount picker).
- **Cunning Action**: the Dash takes the bonus action first, so the action stays for an attack. Disengage and Hide
  are not offered (no opportunity attacks, no hiding on the board): said in the feature's text.
- **The Light extra attack** is offered only for a weapon already in the other hand (no draw for it), melee only
  (no thrown off-hand dagger). Nick is "not in play yet", so the extra attack always takes the bonus action.
- **Sneak Attack**: advantage without disadvantage, or a standing creature of the rogue's side beside the target and
  no disadvantage. Crits double its dice and Colossus Slayer's. **Great Weapon Fighting** applies to the weapon's own
  dice (Savage Attacker's second roll too), a note only when a 1 or 2 was turned. **Savage Attacker** is once a turn,
  outside a fight always.
- **Masteries not in play** (Topple, Cleave, Nick) read "Topple (not in play yet)" in the sheet's attack notes.
- **The turn ends by itself** only when the action and the movement are used and no bonus action could still do
  something (Second Wind while hurt, Lay on Hands with a hurt friend beside, Inspiration with a friend in range
  who has no die, the Light extra attack when allowed). Otherwise the player presses End turn.
- **Rests**: a short rest anywhere outside a fight with no noticing foe about; a long rest only in a zone with
  `long_rest` (Thimblewick). What a rest gives back is given when it begins; the next deed ends it. No limit of
  one long rest a day (the game has no clock). A long rest gives all Hit Dice back (the 2024 rule).
- **Channel Divinity** (cleric 2, paladin 3), Preserve Life, Sacred Weapon, Divine Sense: on the sheet with uses,
  "not in play yet": they need saves or several targets (the spells round has the save beat).
- **Hunter's Prey** gives Colossus Slayer with no pick (Horde Breaker is not in play; the text says so).
- **ASI only**: a feat instead of the ASI is not offered (the text says "not in play yet").

## Round 2: not done, not good yet

- The spells round: spell slots, spell picks at a level (more cantrips at 4, new prepared spells, a wizard's two
  spellbook spells a level), Arcane Recovery, Potent Cantrip, Disciple of Life, Paladin's Smite, Favored Enemy,
  Evocation Savant, the domain and oath spells, Channel Divinity's options.
- Not in play: every reaction (Cutting Words), Tactical Mind, Remarkable Athlete, Fast Hands, Second-Story Work,
  Hunter's Lore, Adrenaline Rush, Breath Weapon, Topple, Cleave, Nick, Horde Breaker, Disengage, Hide.
- A Hit Die is one per command (the page may press it several times).
- Nothing was looked at on a screen (server only; no browser started). The page agent draws `level_up`, `feature`,
  the rest buttons, the level-up picker and the roll notes.
- `tests/table/test_commands.py::test_end_turn_while_the_dm_answers_that_hero_is_pending_and_ends_the_turn_after`
  failed twice under load in one run and passed on every later run: a timing race in the test's job, it seems; not
  chased further.

## Round 1

### What round 1 built

- `game/rules/sheet.py` (`numbers`): modifiers, proficiency by level, saves, 18 skills (trained, expertise, Jack of
  All Trades from the features list, a Thaumaturge's Wisdom on Arcana and Religion), passive Perception,
  initiative (Alert), speed (species and lineage pick, heavy armour without its Strength -2 squares), hit points
  (Hit Die + Con, then half + 1 + Con a level, a dwarf's +1 a level), Hit Dice (minus `spent.hit_dice`).
- `game/rules/armour.py`: AC (light + Dex, medium + Dex max 2, heavy, none 10 + Dex, barbarian + Con), a shield
  in either hand +2 only when trained, Defense +1 in armour; training (class + a cleric's order, default
  Protector); warnings in words.
- `game/rules/weapons.py`: weapon attacks of the hands and of what the pack can draw, versatile, two-handed,
  thrown, finesse, ranged, untrained (no proficiency), Archery +2, the mastery label when the hero has it.
- `game/rules/sheets.py`: `sheet_of` (Game.sheets, else the content), `gear_of_sheet` (`armor` on the body, all
  other carried things in the pack), `refresh` (the numbers onto the figure), `fill` (an old save), and
  `untrained_armour`.
- `game/rules/gear.py`: equip, stow, the price in a fight. `game/rules/hand.py`: draw at the attack, throw.
- `game/table/stage_gear.py`, `Stagehand.gear`, `game/table/commands.py` `gear` (`POST /api/gear`), DM acts
  `game/dm/acts/equip.py`, `stow.py`. `game/table/stage_check.py` (the check moved out of the stagehand, now with
  the untrained-armour disadvantage).
- `game/state/sheet_view.py` and `item_view.py`: the `sheet` block. `game/state/view.py`: the turn bar's `cost`,
  `group`, `level`, `aim`.
- `game/content/check_heroes.py`: the files' numbers equal the derivation; `check.py` also checks item icons exist.
- Give, pick up and drop refresh the numbers before their cue (a pie in the free hand makes the staff one-handed).

### Round 1 decisions

- **Two-handed, by the 2024 wording** ("only when you attack with it"): a hero may hold a greatsword with the other
  hand full (equipping into the other hand does not stow it); the greatsword attack is then not offered, and a
  try is refused in words. Equipping a two-handed weapon empties the other hand (docs/heroes.md).
- **A pack weapon is offered** when a hand is free (both hands for a two-handed one); it is drawn into the first
  free hand at the attack. That draw is part of the Attack action and does not use the free interaction. Every
  carried weapon is offered (Dottie lists greatsword, flail, javelin, thrown javelin, spear, thrown spear and the
  Unarmed Strike): that is the book; the turn bar may group them.
- **A thrown weapon** leaves the hand whether it hits or misses and lies on the target's square; the DM is told
  "The dagger lies on the ground where it landed."
- **Unarmed Strike** damage is 1 + Str (Roman: "0"); the dice keep their old floor of 1 on a hit
  (`game/rules/dice.py`), so it deals 1. Left as it is.
- **Untrained armour**: disadvantage on weapon attacks and on Strength or Dexterity checks and saves, and spells
  are refused ("Roman is not trained in the leather armor: no spells while wearing it."). An untrained shield
  gives no AC (2024 Armor Training).
- **The price in a fight**: one draw or stow a turn free; any change that needs more (a stow and a draw at once:
  equipping into a full hand) takes the action; a shield takes the action (donning or doffing a shield is an
  action in the book); armour is refused. Drop is free (dropping is not an interaction in the book).
- **`play` on features**: true only for what the derived numbers carry now: expertise, keen senses, skillful,
  skilled, versatile, dwarven toughness, unarmored defense, alert, defense, archery, divine order, and the
  fighting style when it is Defense or Archery. All else is "not in play yet" until the next rounds.
- **Hero files keep their weapon attacks** (as documentation, checked equal to the derivation: as at Begin, or
  drawn with both hands free when that weapon cannot be used at Begin). The game reads only their spells.
- **Old saves**: `setup.at_start(saved, content)` fills `Game.sheets` from the content, puts the sheet's armour on
  the body when the figure carries it nowhere (its AC counted it), then refreshes every hero's numbers.
- **The DM prompt**: the two new act lines pushed the real prompt one shortening level down and cut the act's
  premise ("sneezed"); one more level `(320, 24, 80, 80)` keeps it under 9000 characters with the premise.
- **Item icons**: weapons and armour by the old game's icons (it-dagger, it-staff for staff, spear and javelin,
  it-mace for mace and flail, sword, bow, it-leather, it-plate for the chain, it-shield); the crown it-circlet;
  pies, the button and the crank "purse".

### Round 1 content changes

- No number in content/heroes/*.json differed from the book's derivation (hp, ac, speed, init, prof, every check,
  every weapon attack's to-hit and damage).
- The thrown attacks were renamed: `dagger-thrown` "dagger" to "thrown dagger" (roman, ozzie-puddlegum,
  pyrrick-kettlescale), `javelin-thrown` "javelin" to "thrown javelin" (dottie-ironmuffin, vex-brimbuckle).
- Every item of content/catalog/items.json has an `icon`.

### Round 1: not done, not good yet

- `pick_up` (the command and the act) is still free in a fight and does not use `Fight.handled`.
- Weapon masteries, Savage Attacker, Great Weapon and Two-Weapon Fighting, Sneak Attack: shown, not in play.
- Spells stay as the files write them (spellcasting null); no rests, levels or bonus actions yet.
- The page's `equip` handler and the thrown `drop` (from the thrower to the target's square) are the page agent's;
  nothing here was looked at on a screen (this round is server only: no browser started).

## Seen by the lead in play (2026-11-16), not done

- A wizard's level-up offered few spells that can be cast. Mended the same day by cones and cubes (below): Burning
  Hands and Thunderwave are in play. Still not in play of the level 1 wizard spells: Shield (a reaction), Sleep,
  False Life (temporary hit points), Ray of Sickness (the Poisoned condition), Detect Magic, Feather Fall.
- On the play screen at 1440x900 the turn bar, now two rows with spells, covers the name plate of a companion who is
  not in the fight (Folio); the camera fit counts fighters only.

## Cones and cubes (2026-11-16)

- Burning Hands (a 15-ft cone, Dexterity, 3d6 fire) and Thunderwave (a 15-ft cube, Constitution, 2d8 thunder, a
  push of 2 squares) are in play, as docs/heroes.md section 8 says. The squares: `game/rules/shapes.py` (pure);
  who is caught: `game/rules/shape_reach.py`; the push: `game/rules/spell_push.py` (its own stepping on
  `board.end_test`, no size limit; the Push mastery is unchanged).
- Decisions: a square that blocks sight (a wall, a closed door) is never part of the area, so the page never tints
  a wall; the caught are saved in order of distance from the caster, then id (the damage is rolled once first);
  a target that ends up outside its own shape is refused ("Nib is not in the burning hands."), which cannot happen
  at size 3 but guards another size. The rules tell a spell's push as `("push", path, figure id)` (the Push
  mastery's stays `("push", path)`).
- Not done: the DM's words for the cast (`spell_words.fact`) do not say who was pushed; the walk cue shows it.

### Played by the lead on two screens (run `cones-lead1`, shots in `recordings/cones-lead/`)

- The preview: Thunderwave chosen and the pointer on Nib lit the cold 3 x 3 block beside the wizard; Burning Hands
  on Gorp lit the warm cone, with the bard's square inside it (02, 04).
- Thunderwave at Nib (failed, 6 damage, beaten): the other screen showed the save card and the gold flash of the
  cube (06). Burning Hands at Gorp with Nina in the cone: Gorp failed (8), Nina saved (4, half), the damage rolled
  once; both cards and the flash on the other screen (08). Thunderwave at Gorp: a save (3, no push), then a failed
  save (9) and a push of 2 squares, the same square on both screens, and the DM told it (11).
- Added from that play: a save beat has `"friendly": true` when the one who saves is on the caster's side, and the
  roll card then shows SAVED as the good news (it was in the bad colour for a friend caught in a friend's cone).
- Seen and left: after a push toward the bottom of the screen the pushed figure can stand under the subtitle; the
  camera does not follow a push. In the story Gorp runs for the well on his own turn once Nib is caught, so a second
  cast in the same fight needed the run's save edited.
