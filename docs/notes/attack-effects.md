# Notes: attack moves and the 2D hit effects (docs/weapons.md sections 3 and 4)

## What was built

- **Moves** (`web/js/board/figures/weapon-moves.js`, pure): each use has a weapon move (chop, cut, thrust, draw,
  throw, bash, punch, swipe) as a few key poses in time: the weapon's turn about its grip, the hand's shift (static
  figures), the arm's turn about its shoulder (rigged figures), the other arm (a bow's string hand), a squash (a
  drawn bow) and a lean of the whole body. `blowOf(name)` is the moment the blow lands (and an arrow or a thrown
  weapon leaves the hand). Poses are written for the right hand and mirrored for the left.
- **Which plays** (`attack-moves.js` `moveOf`): the use's own clip if the body has it (the dev fixtures' emote
  clips); the figure's own slash clip only for claws, a bite and a spell (never a blade: fix round below); for every other use no clip, and
  the weapon move instead. A static figure always gets the weapon move and still lunges. A bow, a throw, a pie and a
  spell do not lunge: the figure turns to face the target (`cues.js` `aim`).
- **Applying a move** (`weapon-pose.js`): after the clips each frame (`figure.js` `frameFigure`). On a rigged
  figure the upper arm (the first bone named like `upper_arm` above the hand bone; Tripo `R_Upperarm`, CC
  `CC_Base_R_Upperarm_065`) turns about its shoulder in the model's space, and the weapon's holder eases from the
  hand's own swing into the move's turn (`gripAt`). On a static figure the holder itself moves. Every holder keeps
  its place on the bone (`attach.js`, `holder.userData.base`) and is put back when the move ends. A bone no clip
  keys is put back before each frame's turn, so turns never pile up.
- **What leaves the hand** (`attack-looks.js` `strike`): a bow looses the code-built arrow (`flying-things.js`)
  from the bow's grip with a `twang` strip; a thrown weapon or a pie flies as a copy of the prop in the hand (its
  own materials, the geometry shared) and the hand's holder is hidden from the release (`weapon-pose.js`
  `hideHeld`: a hero's until the drop cue, at most 6 s; anyone else's until the arm is back). A dagger and a
  handaxe turn end over end, a javelin (a prop 0.6 of the figure's height or longer) flies point first, a pie
  spins flat. A spell keeps its glowing bolt (`spell-looks.js`, the old glow code moved there).
- **The flight** (`shot-flight.js`, `flight-path.js`, `thing-rest.js`): the attack cue does not know the outcome,
  so the flight ends the attack cue at 72% of its way; the `hit` or `miss` cue then takes the flight by its target
  (`takeFlight`) and says how it ends: a hit meets the target's chest, a miss turns from where it is (along its
  heading) on past the target into the ground. With no word for 900 ms at the target it flies past. After: an
  arrow that hit is attached to the target's nearest trunk bone (its stand if it has no bones) for 1 s and fades; one that missed stands in the ground 1 s and
  fades; a thrown weapon that hit falls to the target's feet; any thrown weapon then lies there until the drop
  cue takes it (`takeLanded`) or 6 s pass; a pie that hit is gone in its splat.
- **The drop after a throw** (`cue-thrown.js`, called from `cue-things.js` `drop` when `beat.thrown`): the real
  prop leaves the (hidden) hand holder, is put exactly where the copy lies, and slides 260 ms onto its ground
  item's place. With no copy (the throw was not seen on this screen) it starts low over the target's square. It
  never falls from the hand a second time.
- **The 2D effects** (`toon-plan.js` pure; `toon-strokes.js`, `toon-blobs.js` draw; `toon-textures.js` caches;
  `toon-parts.js` plays; `impact-looks.js` picks): strips of frames drawn once on canvases (ink outline, two
  tones), played on camera-facing quads (premultiplied, with mipmaps since the fix round), `depthTest` off, a pop that overshoots and settles.
  slash 8x256, stab 8x256, pow 6x256, splat 6x128 (blood and pie), puff 8x256, twang 6x128, whoosh 1x256,
  drop 1x64. Hit: a small glint (the old spark, additive) + slash (blade, axe) / stab (dagger, spear, a thrown
  piercing weapon) / pow (staff, shield, fist, slam, bite, any bludgeoning weapon such as a mace or flail whose use
  is `axe`) + a splat with red drops thrown along the blow (every cutting or piercing blow, arrows, bites, claws).
  Claws draw three small slashes. A crit makes every picture 1.45x and always adds a pow. Miss: a pale swish beside
  the target and a puff at the dodge; a shot or a throw puffs where it lands. A spell keeps its glow.
- **Crit**: `game/table/stage_attack.py` puts `"crit": true` on the hit cue of a critical hit (test
  `tests/table/test_stagehand_attack.py`); `docs/contracts.md` section 3 says so. No other server change.
- **Spear**: `USES.spear` (a thrust: clip `box_01`, look `stab`) in `attack-moves.js`.

## Decisions taken

- A shortsword (piercing) still draws a slash: the picture follows the use; only a bludgeoning damage type changes a
  cutting or piercing use to a pow (a mace and a flail have the use `axe`). A thrown weapon's picture follows its
  damage type (dagger and javelin stab, handaxe slashes).
- The impact sits at the front of the target's chest, but no higher than 0.75 of the attacker's height (a halfling
  stabbing a tall target hits her middle, not over her head).
- Food (a pie) flies as a copy of the pie in the hand; its hit is a pow and a cream-and-filling splat, not blood.
  The hand's pie shows again when the arm is back (the server keeps it in the hand).
- `warm-up.js` (not in the brief's list, but it imported the old `landHit`/`swing` and broke the board) now warms
  the new looks: every use's hit and miss, a puff, a twang, a whoosh, an arrow and a bolt.
- A throw with nothing in the hand rejects the attack cue (the state is still taken), never a stand-in lump.
- The dev page (`web/dev/figures.html`): Dottie (static) and Nettle (small rigged) joined the CAST; a row of hit
  and miss buttons for every use (`figures-blows.js`: the use's weapon goes into the hand first, a bow frees the
  right hand); `figs.blow(id, {target, use, outcome, crit})`, `figs.armFor(id, use)`; the fake server sends `use`
  and `crit` on hit and miss and the thrown drop. `figs.freeze` now stops the page's timers as well
  (`figures-clock.js`), so a frozen frame is one moment of a blow; a timer set while frozen runs on real time
  (the screen tool waits on one before every shot).

## Lesson for the lead (not written into docs/LESSONS.md: that file was not mine)

- **A frozen board clock with live timers showed the next cue in a "frozen" frame, and freezing all timers hung the
  screen tool.** `figs.freeze` replaced only `performance.now`; the cue chain runs on `setTimeout`, so a shot
  "frozen at the wind-up" already showed the hit. Freezing every timer then hung `tools/eye.mjs shot`, whose
  `DRAWN` wait is a page `setTimeout`. **Rule:** the dev page's clock (`web/dev/figures-clock.js`) stops the board's
  time and the timers set before the freeze; timers set while frozen run on real time.

## Where the shots are

`recordings/weapons/effects/` (git-ignored, on this Mac only):

- one PNG per blow, moment and view: `<who>-<use>-<hit|miss>-<wind|strike|fly|impact>-<front|side>.png` for Roman
  (rigged medium), Dottie (static) and Nettle (small rigged), every use, hit and miss;
- a sheet per blow `sheet-<who>-<use>-<hit|miss>.png` and overviews `overview-<who>-<hit|miss>-<first use>.png`
  (wind, strike or flight, impact from the side and the front);
- play distance: `far/<who>-<blade|axe|bow|thrown>-hit-<fly|impact>-far.png`, `far/overview-far.png`;
- the throw and its drop: `sheet-drop-after-throw.png` (900, 1250, 1700, 3500 ms: the dagger meets Nina, falls at
  her feet, and lies on her square after the drop cue);
- the fixtures' own clip: `fixtures-roman-bow-shoot-clip.png` (Roman's own `shoot` clip, the twang and the arrow).

The shots were taken with a scratch script that stands the two figures, puts the use's weapon in the hand, starts
`figs.blow` and freezes it at the moment (`figs.freeze(ms)`), then turns the camera for each view.

## Not done / still to judge

- Not played in a two-seat game: only the dev page (`figures.html`, both catalogues). The real cue order is the
  same (attack, hit or miss, then a thrown weapon's drop), but a slow `sync` between the attack and the hit cue
  makes an arrow hold at the target for up to 900 ms before it flies past.
- On the CC-rigged heroes (Nettle, Krug, Vex, Rue, Pyrrick) the arm turns are approximate: a chop's or a throw's
  wind-up sends the arm back and out more than over the head. It reads, but it is not elegant.
- The slash crescent has a fixed slant (mirrored by the blow's side on the screen); it does not follow the weapon's
  real path. Claws' three slashes overlap more than they sit side by side.
- The effects draw over everything (`depthTest` off), so a wall between the camera and the target does not hide
  them (the old glows did the same).
- A thrown weapon that misses can land where the target's body hides it from some cameras.
- The target's own hit clip (Nina doubles right over) is the model's clip, not this work.
- Long leader lines of name plates of figures off the screen cross the dev views (labels.js, not mine).

## Fix round (2026-11-17): what changed after the critic and the review

- **A blade never plays the body's slash clip** (`attack-moves.js`: `USES.blade.move` is null). On the Tripo-rigged
  heroes (Roman, Nina, Tansy) that clip bends the body double with the blade at its own feet just as the blow
  lands. A blade now always cuts in the hand (`weapon-moves.js` `cut`), on every rig; claws, a bite and a spell
  still play the slash clip. Decision: one move for every rig rather than sniffing the rig type.
- **A thrust stops at the target's front** (`weapon-reach.js`, `grip-plan.js` `slideBack`): each frame of a thrust
  the spear slides back in the hand, along itself, until its point is at the front of where the target stood when
  the attack began (hit or miss). A spear no longer steps in either (`cues.js` `STAYS`): it has the reach.
- **A drawn bow** (`bow-nock.js`): it turns a quarter about its long axis so its string faces the archer
  (`grip-plan.js` `bowYaw`; the way from the handle to the limb tips is measured from the model's vertices once
  per attack, so any bow model works); an arrow sits on the string from 160 ms to the release, from the string
  hand through the bow, or from the bow toward the target when no string hand is near (a static figure, a rig
  that leaves the hand low). The squash is deeper ([1.32, 0.88]).
- **An arrow that hit rides the target's nearest trunk bone** (`thing-rest.js` `anchorOf`: spine, chest, neck,
  hips), so it folds with the target's own flinch clip; a figure with no bones keeps it on its stand.
- **Strips are premultiplied with mipmaps** (`toon-textures.js`, `toon-parts.js` `toonQuad`/`fadeQuad`): blended
  with ONE, a fade scales colour and alpha together. The speed lines and the twang are bolder. At play distance
  (tilt 0.75, dist 13) they stay clean lines; the pow's fade is pale, no dark star.
- **Speed lines** (`flight-path.js` `trailLength`, `shot-flight.js`): they grow from the hand (never longer than
  the way flown) and shrink with how much of the flight the screen shows; nearer end on than 0.45 there are none.
- **Claws** rake three steep slashes set side by side across their stroke (`toon-plan.js`, `impact-looks.js`).
- **A punch on a static figure** moves nothing in the hand (its lunge is the blow); **a spell on a static caster**
  (no clip) lunges again, as before the weapon moves.
- **`figure.js`**: `poseWeapon` now runs after `showBody` (the reach and the nocked arrow are measured in the
  scene), and `disposeFigure` takes a nocked arrow away.
- **Dev page**: the frozen clock creeps by 1e-6 ms per reading (`figures-clock.js`). three.js's mixer writes a
  bone only when its value changed, so with dt 0 the upper arms stayed where `body-clips.js` `restAll` put them
  (the bind pose) and every frozen shot of a rigged figure showed a false arm. `figures-blows.js` picks any item
  of the use when the catalogue lacks the usual one (the fixtures), and both dev files declare their globals.

### Not done, and why

- `body-clips.js` is not on my list. In play, `still` (reduced motion) also calls `mixer.update(0)` for an idle
  figure. I patched `matchMedia` to report reduced motion on the dev page and Roman and Nina (Tripo rigs) idled
  with their arms down, not in the bind pose (`recordings/weapons/fix/reduced-motion-idle.png`); a CC rig (Nettle)
  was not checked. If it ever shows, the one-line fix is `body.mixer.update(dt || 1e-6)` in `animateBody`.
- A thrown weapon with two throwables in hand: the attack cue names only the use, not the item, and
  `stage_attack.py` was mine only for the crit and the drop. Adding `item` to the attack cue would settle it.
- Static Dottie: a small weapon's wind-up (a mace) still hides behind her pie arm.
- The draw's string hand on the Tripo rig comes up to the face but the arrow then slants down to the bow; only
  the upper arm turns, so a true draw to the cheek would need the forearm too.

### The two-seat game (not on port 8800)

The game ran on port 8805 (`DM_PORT=8805`, VOICE=off, GLM, saves and log in `recordings/weapons/fix/game/run<N>/`),
both seats played by `tools.playthrough.slice_bot` (run 1 as is; run 2 with the heroes' weapons first and
`--pace`), and my screen watched as the spectator (`watch.localhost:8805/?mute=1&speed=6`, a watcher at line speed
1 falls far behind). After the bot, a scratch driver finished the Underburrow fight by hand. Beat order seen
(beats.jsonl): roll, attack, then hit or miss as the very next beat; after Nina's thrown dagger: equip (the draw
from her pack), roll, attack (use thrown), hit, the target's drops, then her thrown drop. On the watcher the hit
began 725 ms after the attack (inside the flight's 900 ms hold), the thrown drop 3.5 s after the hit (inside the
6 s wait); `dm.errors()` and the screen's console stayed empty. The heroes' bows were never used: no hero of the
slice carries one.

### How the shots were taken

A page helper (`shoot({who, use, outcome, ms, yaw, tilt, dist, settle})`) stands the attacker and Nina on [14, 7]
and [15, 7], waits for the walk to end (`settle`: a frozen shot taken while the attacker still walks shows it
facing the wrong way; Dottie walked from x 26), arms the use, starts `figs.blow` and freezes at `ms`. A page with
many blows behind it piles up dropped daggers on Nina's square: reload between figures if they get in the way.
