# Sight and sneak: the screen half (docs/sight-and-sneak.md section 5)

Built on 2026-11-17 against the contract of sections 2 and 4, while the server half was being built.

## What the page does

- **Shift + pointer over a figure that is not a hero** (`web/js/ui/sight-watch.js`, wired in `web/js/ui/board-hover.js`):
  GET `/api/watch?id=<figure>` once per figure and snapshot `v` (kept; a new `v` forgets the old answers; a refusal is
  kept as "nothing"). An answer that arrives after Shift or the pointer let go is not shown. It eases in (140 ms) and
  fades out (240 ms). The look (second version, after the owner's "it looks chaotic ... a more muted red and not
  checkered ... the cone ... should be like another color, and it should be visibly a cone"):
  - `walks`: the squares as a flat, see-through, muted red field (`#96372d` at 0.33, a thin soft edge, no glow), under
    the vision (`watch-mark.js`, one `area-mark.js` layer).
  - vision, pale gold `#ffe6a0` (`watch-cone.js` geometry, `watch-vision.js` painting): one smooth cone from the
    figure's middle, a ray every 2 degrees across `cone` round `facing`, each ending at the last point along it that
    lies on a `sees` square (at most `sight`; a ray cut only in its last 0.75 square runs on to `sight`, so an open
    cone is a clean arc; a barrel it sees past does not cut it, a wall does); a soft fill with a brighter outline. The
    sneaking cone the same over the `sneak` squares, stronger, inside it. The hearing ring (the `sees` squares outside
    the cone) a faint circle all round, out to the farthest of them, not drawn under the cone. Only the given squares
    are read; no rule is computed. Red is only the walk, gold only the vision, no orange.
  - The figure's middle comes from its square and its size on the board (`board-view.js` `middleOfFigure`).
  - The hover label's "Hold Shift: what it sees" shows only while Shift is up.
- Shift is heard on the window (keydown, keyup, the window losing the focus) and read again from every pointer move
  (`event.shiftKey`), so a Shift pressed while another window had the focus still counts. A Shift pressed while typing
  in a field is a capital letter, not a look.
- The red sight circle on plain hover is gone (`board/figures/rings.js`, `figure.js`, `figures/index.js`).
- The hover label of a hostile (a screen with a seat) adds "Hold Shift: what it sees" (`hover-text.js` `watch`,
  `hover-label.js` `.watch`, `index.html`, `hover.css`).
- **Sneak**: outside a fight the panel's first group, Common, holds one tile, Sneak (game-icons.net `footprint` by
  Lorc, a free cost star, lit a sea green while on, its own look apart from the chosen entry's gold ring,
  `aria-pressed`; the "Sneaking" marks in the same green); its card says what it does and "Click or press Z to
  sneak / to walk normally". A click posts `sneak {seat, on}` for the panel's hero (`play/controls.js` `onSneak`; a
  refusal is a toast). The key presses the tile, so it works only when the tile is there. A sneaking hero shows
  "Sneaking" in the panel marks (`panel-view.js`) and on its party card (`seats.js`, mark kind `sneak`).
- **The slower walk**: a walk cue with `"sneak": true` (one figure) or a move with `"sneak": true` (a walk of several,
  as `game/table/stage_moves.py` sends it) plays at `SNEAK_PACE` 0.55 (`board/figures/cue-rules.js` `paceOf`); the walk
  clip slows with it (body-clips `walkPace`). Measured on the dev page: 4 squares there and back 2205 ms, sneaking
  4009 ms.

## Decisions (not in the design, or changed from it)

1. **The Sneak key is Z, not C.** C is the character sheet (docs/SPEC.md: "a sheet (key C)", docs/heroes.md). Z sits
   by C and the WASD hand. It is in Settings > Keys as "Sneak, or walk normally (outside a fight)" and can be changed.
   The lead may want the design's section 5 to say Z.
2. (First version: `walks` in red stripes over yellow squares. The owner rejected it on 2026-11-17; replaced as above.)
3. Shift works on **any figure that is not a hero** (a friend too, as the contract says), but the label's line is
   only on hostiles, and only for a screen with a seat (a watcher's GET would be refused).
4. The Sneak tile's entry is built on the page (`ui/sneak.js` `sneakItem`), not sent by the server: it is a toggle,
   not an entry of `attacks`. Its card's name reads "Sneak (on)" while on.
5. `main.js` was at 299 lines: the hover wiring moved to `ui/board-hover.js` to make room.
6. The new icon (`web/icons/gi/footprint.svg`, Lorc, CC BY 3.0) needs no new author line, so docs/CREDITS.md is
   unchanged; its counts are now one short ("94 SVG files" is 95, "Lorc ... 60 icons" is 61): the lead may bump them.

## How it was checked

- Node tests first: `tests/js/sight-watch.test.mjs`, `board-watch-mark.test.mjs`, `board-watch-cone.test.mjs` (a
  clear 180-degree cone is a half disc of radius `sight`; a ray blocked after 2 squares stops near 2; a wall cuts the
  cone; the hearing ring), `sneak.test.mjs`,
  `figures-sneak-walk.test.mjs`, the hover line in `hover-text.test.mjs`; `keymap` and `settings-keys` updated.
- Dev page `web/dev/sight.html` (real board view, real hover wiring, fake `/api/watch` in
  `web/dev/fixtures/sight-server.js` that works out a rough cone, ring and reach; only the fake computes a shape).
  On a headless screen Shift is a synthetic `KeyboardEvent` on the window (`sightDev.shift(true)`), or a
  `PointerEvent` with `shiftKey` (`sightDev.point('gorp', true)`); `sightDev.walk(sneak)` times a walk cue.
- `web/dev/heroes-play.html?sneak=roman` and the Z key on it (fake `sneak` route in `hero-play-server.js`).
- The real game (run `sight-screen`, two seats made by the bots, host then guest on one screen): Z on the host made
  Roman sneak (`cmd sneak {'seat': 1, 'on': True} ... ok`), the tile lit, the marks and the card said "Sneaking", and
  the guest's screen showed Roman's card "Sneaking". GET `/api/watch` had no route yet in `game/server/http.py`, so
  Shift over the Professor showed nothing and no error: the overlay on the real server is still to be seen.
- Second version: dev page (the fake's line of sight now blocks only on the tiles of `SIGHT_BLOCKING`; Gorp faces a
  house wall) and the real game (run `sight-screen2`: `/api/watch` was routed by then), the Professor's cone in the
  tower cut by its wall, and Sneak on with Z. Shots `recordings/sight-sneak/v2-*.png`.
- Shots: `recordings/sight-sneak/`.

## Still open

- On the red rug of the tower the muted red of the walk is hard to see (it is meant to be quiet; on grass and stone it
  reads).
- Where a wall is square-stepped the cone's edge steps with it (it follows the squares, as asked).
- Real foes (Nib, Gorp) with the real server's answer are not shot yet: in the run only the tower's friends were in
  sight; Nib and Gorp were shot on the dev page's fake answer.
