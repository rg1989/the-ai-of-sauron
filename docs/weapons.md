# Starter weapons: their models, their moves and their hit effects

The owner's words (2026-11-16): "Create starter weapons for each class in the game. Make it unique, appropriate
to the class, generated using our model generation API key, and make sure they fit well in the hands of the
characters and properly animated for attack. Please make them look nice and have proper attack effects. So if it's
a crossbow or a bow, when they shoot, you should have some short animation and then when the arrow hits the target,
it should be animated. We can animate this easily using two-dimensional animations, like a blood splatter, like a
dust cloud, like in cartoons when shots or things are thrown or hit things. Make it like a beautiful
two-dimensional graphics on top of the three-dimensional weapon models to look premium, yet be cheap and fast to
generate."

Before this change 12 weapons shared 6 looks (one bronze sword at three sizes, an axe for the mace and the flail,
a pole, a bow), every rigged hero played one slash clip for every weapon, the three static heroes only lunged, and
a thrown dagger flew as a brown lump.

## 1. The models (paid: Tripo, job "weapons", cap $8.50)

One generated model for each starting weapon. Each class's main weapon is its own and is seen on no other class.
Method, price and shrink recipe: `docs/notes/pie.md` (Tripo v3 text to model, 30 credits, $0.30 a try). 17 first
tries are $5.10; at most 6 more tries ($1.80). Stop at $7.00 (raised to $8.50 on 2026-11-17: the owner's "Yes, $1.50 more", 5 more tries, only to
replace a weak model; `docs/spend.md` has the words). Every call gets its line in `docs/spend.md` before the
call and its real price after. The arrow stays a shape built in code (free).

Style for every prompt: one storybook fantasy game prop, hand-painted colours, thick readable shapes, a single
object, a plain background, no hand and no figure.

| skin | item | whose | look |
|---|---|---|---|
| `staff-wizard` | quarterstaff | wizard | a gnarled wooden staff, a blue crystal held in its roots at the top |
| `dagger-steel` | dagger | wizard, rogue | a plain steel dagger with a leather grip |
| `dagger-bard` | dagger | bard | a slim showy stiletto, a gold hilt, a red ribbon on the pommel |
| `shortsword-rogue` | shortsword | rogue | a dark steel short blade, a black wrapped grip |
| `longsword-paladin` | longsword | paladin | a knight's sword, a gold cross-guard, a pale blue gem |
| `greatsword-fighter` | greatsword | fighter | a big two-handed iron blade, worn leather on the grip |
| `scimitar-ranger` | scimitar | ranger | a curved blade, a hilt wrapped in green cord |
| `mace-cleric` | mace | cleric | a flanged mace, its head sun-gold |
| `flail-fighter` | flail | fighter | a spiked iron ball on a short chain, a wooden handle |
| `spear-leaf` | spear | fighter, paladin, ranger | a wooden spear with a leaf-shaped steel head |
| `javelin-light` | javelin | fighter, paladin | a thin light throwing javelin |
| `shortbow-rogue` | shortbow | rogue and the others | a small dark recurve bow with its string |
| `longbow-ranger` | longbow | ranger | a tall pale longbow with carved leaves, with its string |
| `shield-paladin` | shield | paladin | a heater shield, blue, a gold sun on it |
| `shield-cleric` | shield | cleric | a round wooden shield with a brass sun boss |
| `greataxe-barbarian` | greataxe | barbarian | a two-bladed great axe, fur round the haft |
| `handaxe-hatchet` | handaxe | barbarian | a small hatchet |

- Files: `art/kit/models/made/<skin>.glb` (shrunk as the pie was), the raw download in `art/kit/raw/made/`, a line
  for each in `art/kit/models/made/README.txt`, `content/kit/models/made.json` and `docs/CREDITS.md`.
- The item's default skin is its row here. The bard's dagger and the cleric's shield are the hero's own skin:
  `{"item": "dagger", "skin": "dagger-bard"}` in the hero's file, kept through every change of hands.
- New items by the SRD 5.2.1: greataxe (1d12 slashing, heavy, two-handed, mastery cleave, use `axe`) and handaxe
  (1d6 slashing, light, thrown 4/12 squares, mastery vex, use `axe`). No hero is a barbarian today: they show on the
  weapons dev page. A mastery the rules do not play is tagged "not in play yet" as the others are.
- A spear thrusts: the spear's `use` and a javelin used in melee become `spear` (it was `staff`, a chop).
- The old skins (`blade-bronze`, `greatsword-bronze`, `dagger-bronze`, `mace-bronze`, `shield-wooden`, `bow-wood`,
  `staff-crystal`, `spear-wood`) go when nothing names them any more. Sets that use `props/Shield_Wooden.gltf` keep
  it.

## 2. The fit in the hand

- A prop file follows the rule of `web/js/board/figures/props.js`: after the skin's turn it stands on its long axis,
  the handle at the bottom, its flat side to +Z. A skin may carry `"turn": [x, y, z]` (degrees, applied before it is
  stood up) so a model that comes lying or upside down needs no mesh work; `lean` keeps working.
- Each skin's `length`, `grip`, `rest` and `hand` are set by eye on the hero who carries it: the hand closes round
  the grip, the blade does not cut the body or the ground in the idle pose, the bow is in the left hand, a shield
  on the left forearm side. Two sizes of hero carry the same skin (a dagger on Roman and on the halfling Nettle):
  check both.
- `web/dev/weapons.html` (new): every hero in a row with its kit weapon in the hand, and a rack of all the skins;
  `?hero=<id>&item=<id>&skin=<id>` shows one. This page is the fit check.

## 3. The attack: three beats on every figure

1. **Wind-up**: the weapon goes back (a blade lifts, a bow is raised and drawn, a thrown weapon goes over the
   shoulder).
2. **Strike**: the weapon comes through; an arrow or the thrown weapon itself leaves the hand.
3. **Impact**: a 2D cartoon effect on the target (section 4); then the `hit` or `miss` cue as today.

- A figure whose body has its own clip for the use plays it as today. For every other case (a static hero; a rigged
  hero that has only the slash clip but holds a bow, a thrown weapon, a dagger, a spear, a staff, a mace or an axe)
  the weapon itself moves in the hand: `weapon-moves.js` (pure) gives, for each use, the hand holder's turn and
  shift over the move, with the moment of the blow. A rigged hero does not play its slash clip for a bow or a throw.
- A bow: the left hand's bow lifts to the target's line, pulls back (a short squash), snaps forward; curved "twang"
  lines at the bow; the arrow flies flat and fast with speed lines.
- A thrown weapon (dagger, javelin, handaxe): the thing that flies is a copy of the prop in the hand (a dagger and
  a handaxe turn end over end, a javelin flies point first); the hand is empty from the release, and the `drop` cue
  that follows a throw puts the weapon on the target's square without a second fall from the hand.
- No server change is needed for the effects: the `attack`, `hit` and `miss` cues already carry `use`.

## 4. The 2D effects (drawn by the game, free)

Flat cartoon pictures that face the camera, drawn once on canvases as short strips of frames (ink outline, two
tones, a pop that overshoots and settles), played over the 3D scene with normal blending. No picture is generated
by a paid service.

| effect | when |
|---|---|
| `slash` a bold crescent swoosh | a blade or an axe hits; claws draw three |
| `stab` a thrust streak with a small star at its point | a dagger or a spear hits |
| `pow` a comic impact star | a staff, a mace, a flail, a shield or a fist hits; any hit on a crit is bigger |
| `splat` red drops thrown along the blow and a blot that fades | every hit of a blade, an axe, a dagger, a spear, an arrow, a thrown weapon, claws or a bite |
| `puff` a dust cloud of round lobes that breaks up | a miss (the dodge), an arrow or a thrown weapon that lands on the ground, a smash on the ground |
| `twang`, `whoosh` short curved lines, speed lines | the bow's release; behind an arrow or a thrown weapon |

- An arrow that hits stays in the target for about a second, then fades. One that misses flies past and stands in
  the ground with a `puff`, then fades.
- A spell keeps its glow (bolt, flash, the cone and cube flash).
- The old light sparks stay only as a small glint under the cartoon effect.
- The remote test screen draws with software GL: a frame is at most 256 px, a strip at most 2048 px wide; every
  texture is made once and every part leaves the scene when it ends.

## 5. Who builds what

- **Models and fit**: `art/`, `content/catalog/skins.json`, `content/catalog/items.json`, `content/heroes/*.json`,
  `content/kit/models/made.json`, `web/js/board/figures/props.js`, `designs.js`, `web/dev/weapons.html`,
  `game/content/check_items.py`, `game/rules/weapons.py` (the two items, the spear's use), their tests,
  `docs/spend.md`, `docs/CREDITS.md`, `docs/notes/weapons.md`.
- **Moves and effects**: every other file of `web/js/board/figures/` (`attack-moves.js`, `attack-looks.js`, `cues.js`,
  `attach.js`, `figure.js`, `motion.js`, `vfx-*.js`, new `weapon-moves.js`, `toon-*.js`), `web/dev/figures.html` and
  its helpers, `tests/js/`, `docs/notes/attack-effects.md`.
- `docs/contracts.md`: each adds only its own lines (the skin's `turn`, the use `spear`; nothing for the effects
  unless a cue changes).
