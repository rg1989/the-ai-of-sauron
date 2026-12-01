# Heroes: the sheet, the inventory, levels, spells and rests

The owner's words (2026-11-16): "do we have a level system with progression spells and skill trees? Did you
implement an inventory? The ability to switch items? Did you implement a character sheet where we could see our
stats?" and then: "Please build this adhering to the D and D rulebook. Please try to move as fast as possible.
Don't overplan it when not necessary."

The rulebook is the SRD 5.2.1 (the free part of the 2024 rules, CC BY 4.0; `content/rules/LICENSE.md`). The model
for every window is the old game (`archive/old-project/code/`: `web/js/play/sheet.js`, `inventory.js`, `items.js`,
`levelup.js`, `web/css/play/sheet.css`, `dm/rules/hero.py`, `items.py`, `leveling.py`, `spellcast.py`,
`dm/game/inventory.py`, `levels.py`; icons in `archive/old-project/web/icons/`).

## The one principle

**Whatever a hero can do in the game works as the book says. What the board cannot do yet is not offered, or is
shown on the sheet marked "not in play yet". Nothing works differently from the book.** D&D has no skill tree: a
hero grows by the class table, with the book's choices at a level-up (spells, expertise, a fighting style, the
ability score improvement at level 4). The subclass at level 3 is the SRD's one subclass for the class.

Levels 1 to 4 (the old world's milestones stopped at 4). Classes: fighter, rogue, wizard, cleric, bard, paladin,
ranger (the eleven ready heroes). Everything is data in `content/rules/` so later levels are data plus mechanics.

## 1. State

- `Game.sheets: dict[hero id, dict]`: the character. A deep copy of `content/heroes/<id>.json` at Begin for every
  hero on the board; saved with the game; an old save without it takes the sheets from the content at load.
  It holds what the book calls the character: species, class, subclass, background, level, abilities, skill and
  save training, expertise, feats, picks (style, mastery, order), spells (`{"cantrips", "book", "prepared"}`), what
  is spent (`{"slots": {"1": 1}, "features": {id: n}, "hit_dice": n, "free": {spell id: n}}`) and `pending`
  (level-up choices not answered yet).
- Where things are stays on the figure: `Figure.holds` (right, left), `Figure.wears` (body, and the other wear
  slots the catalogue has), `Figure.pack` (now **every** carried thing that is not held or worn, not only weapons).
- `game/rules/sheet.py` derives every number from the sheet and what is held and worn, by the book: ability
  modifiers, proficiency bonus by level, saves, the 18 skills (trained, expertise, Jack of All Trades), passive
  Perception, initiative, AC (armour, shield, Dexterity and its cap, Defense, a spell such as mage armour), speed,
  maximum hit points and Hit Dice, the weapon attacks of what is in the hands (Strength, or Dexterity for finesse and
  ranged; the proficiency bonus only when trained; versatile in two hands when the other hand is free; thrown;
  two-handed needs both hands), spell save DC and spell attack bonus, spell slots. The derived numbers are written
  onto the figure (`max_hp`, `ac`, `speed`, `init`, `checks`, `attacks`) after every change: Begin, gear, a
  level-up, a rest, a load. The numbers in `content/heroes/*.json` must equal the derivation (a content check).
- Armour a hero is not trained in may still be worn, with the book's price (disadvantage on Strength and Dexterity
  rolls, no spells); heavy armour needs its Strength or costs 2 squares of speed. The sheet warns in words.
- `Fight.bonus_used: bool`: a turn has an action and a bonus action, as in the book.
- `Game.rest: None | "short" | "long"`: the party is resting (section 5).

## 2. The snapshot

Every hero figure carries `"sheet"` (public: any player may open any hero's sheet, as in the old game). Existing
fields stay (`holds`, `wears`, `pack`, `attacks`, `hp`, `max_hp`, `ac`).

```json
"sheet": {
  "level": 1, "class": {"id": "wizard", "name": "Wizard"}, "subclass": null,
  "species": "Half-elf", "background": "Sage", "prof": 2,
  "abilities": [{"id": "str", "name": "Strength", "score": 8, "mod": -1, "save": -1, "trained": false}],
  "skills": [{"id": "arcana", "name": "Arcana", "ability": "int", "bonus": 5, "trained": "yes"}],
  "passive": 13, "init": 1, "speed": 7, "ac": 11, "ac_from": "no armour",
  "hp": 8, "max_hp": 8, "hit_dice": {"die": 6, "left": 1, "max": 1},
  "warnings": [],
  "attacks": [{"id": "quarterstaff", "name": "Quarterstaff", "to_hit": 1, "damage": "1d8-1",
               "type": "bludgeoning", "reach": "melee", "notes": "two hands · Topple"}],
  "spellcasting": null,
  "features": [{"id": "arcane-recovery", "name": "Arcane Recovery", "source": "Wizard 1", "text": "...",
                "uses": null, "play": true}],
  "gear": {
    "slots": [{"slot": "right", "name": "Right hand", "item": {"...": "an item, below"}},
              {"slot": "left", "name": "Left hand", "item": null},
              {"slot": "body", "name": "Armour", "item": null}],
    "pack": [{"...": "items"}]
  },
  "pending": null
}
```

- `skills[].trained`: `"no" | "yes" | "expertise"`. `features[].uses`: `null | {"left", "max", "back": "short" |
  "long"}`. `features[].play`: false when the board does not run it yet (the sheet tags it "not in play yet").
- An item, wherever it appears: `{"item": "dagger", "skin": "dagger-steel", "name": "Dagger", "kind": "weapon" |
  "armour" | "shield" | "thing", "icon": "it-dagger", "lines": ["1d4 piercing", "Simple melee weapon",
  "Finesse · Light · Thrown (4/12) · Nick"], "weight": 1, "slots": ["right", "left"]}`. `slots` is where this hero
  may put it now (`[]`: nowhere); `icon` is a file name in `web/icons/` without `.jpg`.
- `spellcasting` (a caster): `{"ability": "int", "dc": 13, "attack": 5, "slots": [{"level": 1, "max": 2, "left":
  2}], "cantrips": [spell], "prepared": [spell], "known": [spell], "can_prepare": 4, "changes": "long"}`.
  `known` is what the hero could prepare and has not (a wizard's spellbook; a cleric's class list). A spell:
  `{"id", "name", "level", "school", "cost": "action" | "bonus", "range": "24 squares" | "touch" | "self",
  "roll": "attack" | "save" | "auto" | "heal" | "buff", "text": "..."}`.
- `pending` (a level-up waiting for picks): `{"level": 4, "picks": [pick]}`. A pick is `{"id": "spells", "label":
  "Two spells for the spellbook", "text": "...", "count": 2, "options": [{"id", "name", "text"}]}` or, for points,
  `{"id": "asi", "label": "Ability Score Improvement", "text": "...", "points": 2, "options": [{"id": "int", "name":
  "Intelligence", "text": "17", "most": 2}]}`.
- The turn bar's `figure.attacks[]` entries gain `"cost": "action" | "bonus"`, `"group": "weapon" | "cantrip" |
  "spell" | "feature"`, `"level"` (a spell's level, else 0), `"aim": "foe" | "friend" | "self"`; `left` is the
  slots that can cast it, or the feature's uses, or null. `fight` gains `"bonus_used"`.
- Top level: `"rest": null | "short" | "long"`.

## 3. Commands (`POST /api/<kind>`, refused with a sentence a player can read)

| Command | Body | Rule |
|---|---|---|
| `gear` | `{seat, do: "equip" \| "stow" \| "drop", item, slot?}` | `equip`: from the pack into `slot` (what was there goes to the pack; a two-handed weapon empties the other hand). `stow`: the slot's item into the pack. `drop`: from the pack or a slot onto the hero's square. Outside a fight: free. In a fight: only on the hero's turn; one weapon drawn or stowed a turn is free, a second needs the action; a shield takes the action; body armour is refused ("Armour takes minutes to change: not in a fight."). |
| `attack` | `{seat, attack, target, slot?}` | As today; a spell or a feature is an `attack` id. `slot`: cast with a higher slot (default: the lowest slot that can). |
| `rest` | `{kind: "short" \| "long"}` | Any seated player. Refused in a fight and while a foe has noticed the party. A long rest only where the zone allows it. |
| `hit_die` | `{seat}` | During a short rest: spend one Hit Die (the die plus the Constitution modifier, 1 at least). |
| `prepare` | `{seat, spells: [ids]}` | During a long rest: the hero's prepared spells (count and list by the class). |
| `level` | `{seat, picks: {"asi": {"int": 2}, "spells": ["a", "b"]}}` | Answers the hero's `pending` picks, all at once. |

The DM gets acts for the same things said in words ("I draw my dagger", "we rest"): `equip`, `stow`, `rest`.

## 4. Beats

- Gear: the cue `equip` (`who`, `text`, `state` with only that figure's changed `holds`, `wears`, `pack`, `ac`,
  `attacks`, `sheet`): the model shows the new thing in the hand at the cue, not before.
- A level-up: the cue `level_up` (`who`, `level`, `gains`: the lines of the card, `picks`: true when choices wait)
  with the state. Milestones are in the act file (`"levels": [{"level": 2, "pages": N}, {"level": 3, "pages": 5},
  {"level": 4, "enter": "snoozeberry-peak"}]`); level 2 comes when the pie thieves' pages are home, so the slice
  shows one. One level at a time, each with its own card.
- A rest: the state beat `{"kind": "state", "what": "rest", "rest": ...}`; hit points given back are `heal` cues.
- A saving-throw spell is a roll beat the roll card can read: who saves, the ability, the total, the DC, saved or
  not, the damage (half on a save where the spell says so).

## 5. Levels, spells and rests by the book

- **A level**: hit points (the fixed value: half the Hit Die plus one, plus the Constitution modifier), one more Hit
  Die, the proficiency bonus, the class table's features, slots and prepared-spell count; the picks the book gives.
- **Spells**: `content/rules/spells.json` holds the SRD spells of levels 0 to 2 for these classes that the board
  can run: one target or a sphere, by attack roll, saving throw, sure hit, healing, or a plain buff with no
  concentration. Slots, cantrips known and prepared counts by the class tables; a wizard's spellbook; the spells a
  feature keeps always prepared; a feat's free cast. The ready heroes get the book's full set with sensible picks.
- **Coded features** (must work by the book): Fighting Style, Second Wind, Action Surge, Improved Critical; Sneak
  Attack, Expertise, Cunning Action (Dash, Disengage); Arcane Recovery, Potent Cantrip; Disciple of Life; Bardic
  Inspiration, Jack of All Trades; Lay on Hands, Paladin's Smite; Favored Enemy (hunter's mark, if the board can
  hold its mark, else not in play), Colossus Slayer; the origin feats and species traits that change a number.
  Weapon masteries that fit the board (Graze, Vex, Sap, Slow, Push) work; the others are "not in play yet", as is
  every reaction (the game has no reactions yet).
- **A short rest**: features that come back on a short rest do; while `rest` is `"short"` each hero may spend Hit
  Dice. **A long rest**: all hit points, slots, features and Hit Dice back, a hero who was down stands; while
  `rest` is `"long"` a hero may change prepared spells. The next thing anyone does (a walk, words to the DM, an
  attack, travel) ends the rest.

## 6. The windows (the old game's, on the new page)

- **Character sheet** (key C, and a click on a party card): the numbers, the six abilities with saves, the skills,
  the attacks, the spells and slots, the features with their uses, the equipment and the bag.
- **Inventory** (key I): the hero in the middle, the slots on both sides, the bag beside it; drag and drop between
  slots and the bag, a click for the menu (Equip, Stow, Drop), hover for the item's card.
- **Level-up**: a pillar of light on the figure, then a card with the new level and what it gives; when picks
  wait, the card asks for them (and the sheet shows a "Level up" button until they are made).
- **Rest**: a button in the game menu and on the sheet; while resting, the sheet shows "Spend a Hit Die" (short) or
  the prepared-spell picker (long).
- Both keys can be rebound in Settings, Keys. Only a hero's own player (or the host covering) can change anything;
  everybody can look.

## 7. Where the build differs

The real shapes, field by field, are at the top of `docs/notes/heroes.md` (server) and `docs/notes/hero-windows.md`
(page), under "Contract changes". The differences that matter:

- The spell catalogue also holds spells the board cannot run, with `"play": false`: they show on the sheet tagged
  "not in play yet" and are never offered on the turn bar. Without them a cleric or a ranger could not have the
  book's count of spells.
- Level 2 comes at one page home (`"levels": [{"level": 2, "pages": 1}, ...]`).
- `cost` may be `"free"` (Action Surge). Class features on the turn bar are `attack` ids with `group: "feature"`.
- Every figure carries `effects`, `concentrating` and `inspired`; `POST /api/attack` also takes `targets`.
- With no clock: a spell of up to 10 minutes ends with the fight or at any rest, 1 hour at any rest, 8 hours at a
  long rest.

## 8. Cones and cubes (Burning Hands, Thunderwave)

A spell entry of `content/rules/spells.json` may carry `"shape": {"kind": "cone" | "cube", "size": 3}` (squares:
15 ft). Such a spell has `"range": "self"` and `"aim": "foe"`. The player chooses the spell and clicks a foe: the
shape starts at the caster and points at that foe.

**The squares** (`game/rules/shapes.py`, pure: `cells(kind, size, origin, toward) -> [cell]`, never the origin):

- Cone: every cell `c` with `distance(origin, c) <= size` whose centre is inside the cone about the line from the
  origin to `toward`. The book's cone is as wide as it is long. With `v = c - origin` and `d = toward - origin`:
  `dot(v, d) > 0` and `2 * abs(cross(v, d)) <= dot(v, d)` (whole numbers only). Aimed east at size 3 it is
  `(1,0) (2,-1) (2,0) (2,1) (3,-1) (3,0) (3,1)`: 7 cells; aimed along a diagonal, 9 cells.
- Cube: the direction snaps to one of eight. `sx = sign(dx) if 2 * abs(dx) >= abs(dy) else 0`, `sy` the same way
  round. Straight (`sx, 0`): the `size` columns in front of the caster, one row to each side (3 x 3, the caster
  beside the middle of its near face). Diagonal: the 3 x 3 block that touches the caster's corner. Every cell
  within 3 squares of the caster is inside the cube aimed at it.

**Who is caught**: every figure in the caster's zone, `here` and not down, on one of those cells, that the caster
has a clear line to (`line_of_sight`: a wall is total cover). Friends too. A figure that is neither friend nor foe
in it refuses the cast, as a sphere does. The clicked foe must be inside: farther than `size` squares, or out of
sight, is refused with a sentence. Each caught figure saves; the damage is rolled once for all.

**Thunderwave** has `"push": 2`: each figure that fails its save is pushed 2 squares straight away from the caster
(the farthest first, so one does not block another); no size limit. The rules tell `("push", path)` and the stage
makes the `walk` cue with `pushed: true`, as for the Push mastery.

**What the screens get**:

- A hero's turn-bar entry of such a spell has `"shape": {"kind", "size"}` and
  `"areas": {"<foe id>": [[x, y], ...]}`: for every foe the spell can be aimed at now, the cells it would cover
  (on the map, in the caster's sight). The page tints those squares while the pointer is on that foe with the spell
  chosen. The page never computes a shape.
- The cast's `attack` cue (use "spell") carries `"area": [[x, y], ...]`, so every screen flashes the squares the
  spell covered.
- The sheet's spell words say "15-ft cone" and "15-ft cube".
- A save's roll beat has `"friendly": true` when the one who saves is on the caster's side (a friend caught in the
  cone): the roll card then shows SAVED as the good news.
