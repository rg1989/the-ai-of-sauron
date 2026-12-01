# Sight cones, walk reach, Sneak and the sneak opening

The owner, 2026-11-17: "all of the characters and game and the enemy units should all have a range at which they're
able to get triggered by me by seeing me and attack me ... I can be within line of sight, but far away enough for
them to not see me ... if I hold the shift button while hovering the cursor on top of them, it should basically show
me ... what he can see ... color all the squares on which, if I would stand, he would see me, of course, taking into
account line of sight and distance ... yellow ... and red color should be the distance he can walk ... the distance
he can walk should consider obstacles ... so he will have to go around ... the vision should always be some sort of
cone in front of the unit. It could be a very wide cone, almost up to 180, and maybe on some units, some enemies, it
could be less ... this would allow me ... if I am tippy-toeing and moving slow and quiet, be able to approach enemies
from behind and start the battle from a critical strike, opportunity strike."

His choices the same day: the opening blow **by the book** (SRD 5.2.1: an unseen attacker has advantage; surprised
creatures roll initiative with disadvantage), and a **Sneak toggle** ("Sneaking, a hero walks slower and a foe
notices it only in the near half of its cone. Walking normally, a foe also hears it within 2 squares all round, even
from behind. Shift+hover shows the full cone and the sneaking half.").

This changes docs/SPEC.md section 8a ("Enemies see you"): a foe's sight is a cone, not a circle.

## 1. The rule (server, one function for every use)

- Every non-hero figure has `facing` (degrees, 0 north, 180 south: today's field), `sight` (squares: today's field)
  and `cone` (degrees, the width of what it sees, centred on its facing). `cone` comes from the figure's entry or its
  kind's (`content/catalog/kinds.json`, act `people`), **180 by default**; a kind with blindsight also notices all
  round within its blindsight radius (the gelatinous cube: Wobbler). A square is in the cone when the angle from the
  figure's facing to the square's centre is at most `cone / 2`; the figure's own square and the 8 around it count as
  in front only when they are in the cone too (no "eyes in the back").
- **A hostile notices a hero** standing on a square when it has a clear line to it (`game/rules/grid.py`
  `line_of_sight`, open doors let it through) and:
  - the hero **walks normally**: the square is in the cone within `sight`, or within **2 squares** all round
    (hearing, as the crow flies, still a clear line);
  - the hero **sneaks**: the square is in the cone within `ceil(sight / 2)` (the near half); no hearing.
  Everything that asks "does this foe see that hero" uses this one rule: the notice after a walk
  (`game/rules/notice.py`), where a walk stops (`game/rules/watch.py` `stop_at`), Hide's "a foe can see you"
  (`game/rules/hide.py`), and the opening blow below. Today's circle check goes.
- **Facing**: a figure faces its last step (today); a placed figure's entry may give `facing` (act `people`); the act
  gives the foes of the Runaway Bestiary facings that make sense of where they stand and what they watch (skill
  `writing-world-content`). A creature that turns to strike faces its target (today).

## 2. Sneak (server)

- A hero figure has `sneaking` (bool, in the snapshot, saved; an old save loads false). `POST /api/sneak {seat, on}`
  sets it for that seat's hero, outside a fight only (409 "Not in a fight: a fight is no time to sneak."). A fight's
  start sets every hero's `sneaking` false. The DM's BOARD says "(sneaking)" after a sneaking hero's name, so the
  narration fits; the DM cannot set it (no act).
- A sneaking hero's walk is slower on the board: its `walk` cue carries `"sneak": true`.
- In a fight there is no sneaking: Hide and the Hidden mark (docs/action-panel.md) are the fight's own way.

## 3. The opening blow (server, SRD 5.2.1)

- A hero's attack (any entry with an attack roll) on a foe whose watch has not noticed the party, made from a square
  where that foe does not notice it by the rule above (as the hero stands now, sneaking or not), has **advantage**
  ("Unseen: advantage"), so a rogue's Sneak Attack can fire. A save spell gets nothing more.
- That blow opens the fight as today (the hero acts first). The foes of that watch are **surprised**: they roll
  initiative with disadvantage (the first turn cue's notes say so: "Nib: surprised, initiative with disadvantage").
- An attack from a square the foe does notice is today's opening, unchanged.

## 4. What a figure watches (server: a read, not the snapshot)

`GET /api/watch?id=<figure>` (any player with a seat, or the host): for a non-hero figure the party sees now (else 404
"Not in sight."), on the party's zone:

```json
{"id": "nib", "facing": 180, "cone": 180, "sight": 4, "speed": 6,
 "sees":  [[10, 23], [11, 23]],
 "sneak": [[10, 23]],
 "walks": [[9, 22], [10, 22]]}
```

- `sees`: every square where a hero walking normally would be noticed (the cone at full sight, and the hearing
  ring); `sneak`: where a sneaking hero would be (the near half of the cone); `walks`: the squares it can reach in
  one turn's movement (`speed` squares, around walls, shut doors and figures, by the game's own paths:
  `game/rules/path.py`), its own square left out. Only squares the party knows (`Game.known`), so it never shows
  the map past the fog. Computed by the same rule code as section 1; the page never computes a shape.
- In a fight too (then `walks` is its speed for a turn, whatever it has spent).

## 5. The page

- **Shift + pointer over a figure** (a non-hero figure on the board): the board tints the squares of its watch:
  `sees` pale yellow, `sneak` stronger yellow over it, `walks` red over both (semi-transparent, so the yellow shows
  under the red's edge). It follows the pointer and Shift: let go of either and it fades. Fetched once per figure and
  snapshot version `v`. Reuses the tinted squares of the spell areas (`web/js/board/area-mark.js`).
- The faint red sight **circle** on plain hover goes (it is a circle; sight is a cone now). The hover label of a
  hostile adds a small line: "Hold Shift: what it sees".
- **Sneak**: a toggle on the panel outside a fight (a Common-style tile with the tip-toe icon, lit while on), and a
  key (**Z**, in the settings' keys list like the others; C was already the character sheet). It acts for the panel's hero. While on, the hero's panel
  marks show "Sneaking", the party card shows it, and its walk plays slower. In a fight the toggle is not shown.
- The overlay is a picture of the server's answer only.
