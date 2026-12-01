# The whole-table pause (docs/SPEC.md 5b, Pause)

Built 2026-11-18 on the owner's words: "when I click escape and the menu opens, the game should pause, speech should
pause, everything should pause", and "Everyone's game" for two players.

## How it works

- **Server.** `game/table/pausing.py`: `Pausers` (the ids of those pausing, in order, in memory on the table; never
  saved), the `pause` command, `refuse_while_paused` (called by `commands.run` before every handler), `shown` (the
  snapshot's `paused`, names only, `game/table/shown.py`), `tick` (a pausing player no longer online no longer pauses;
  `Table.tick`) and `after_command` (a game out of play is never paused). The floor (`game/table/floor.py`) gets
  `hold(now)` and `release(now)`: while held its wait for screens never reaches the deadline; release pushes the
  deadline by the time held (counted from the wait's start when the hold began before it). Every screen that heard
  still opens the floor while held (harmless: every command is refused anyway).
- **Client.** One play clock, `web/js/play/clock.js` (`playClock`): `now()`, `setTimeout`, `wait`, `hold`, `release`,
  `onHold`. Every timer of a beat runs on it: the beat queue's last-resort limit and its pump (`play/timeline.js`), a
  line's time, its voice start limit and stall limit, the clips' waits (`play/audio.js`, `play/clips.js`), the roll
  card (`play/player.js`), the title card (`ui/cutscene.js`), the level-up card's moment (`ui/heroes/levelup.js`), a
  board step's cap (`ui/board-steps.js`), and the figures' time and cue waits (`board/figures/roster.js` `now`,
  `cues.js`, `cue-*.js`, `attack-looks.js`, `shot-flight.js`). Held, the voice pauses (the `<audio>` element paused,
  the Web Audio context suspended) and goes on at the release from the same place; a line asked for while held starts
  at the release.
- **The page.** `play/pause.js` (pure): the screen holds while, in play, its game menu or the settings opened from it
  are open, or the newest snapshot's `paused` names anyone. It sends `pause {on: true}` when the first of them opens
  and `{on: false}` when the last closes; `ui/game-menu.js` opens the settings before it closes itself, so going to
  Settings sends nothing. `play/page-pause.js` wires it to the page (made in `ui/page-menus.js`, told by the game
  menu's and the settings' `onChange`, fed every newest snapshot by `pageMenus.latest`). `ui/paused.js` draws the
  mark on `#paused` (`css/paused.css`).

## Decisions

1. The pause is read from the newest snapshot as it arrives (`states.take`), not when its beat plays: a state beat
   waits in the queue behind the line it pauses.
2. Who is "me" is never judged by name for the host's resume: a snapshot newer than my pause's answer in which nobody
   pauses means the host resumed for everyone, and my menu (and settings) close. (A page may not know the name the
   server holds: a name given outside the page.)
3. A pause still naming me after my menu closed is sent off again (a lost request); the server ignores an off that
   changes nothing.
4. Who may pause: a seat's owner or the host. A watcher's menu pauses only the watcher's own screen (the server answers
   403 and the page goes on held locally while its menu is open).
5. The host's `new` works while paused and ends the pause: the host's Main menu leads to the title, where New
   Adventure would otherwise be refused by a guest's open menu. `menu` (lobby only) and everything else are refused.
6. A rest chosen in the game menu waits for the pause's off to reach the server first (`page-menus.js` onRest).
7. Music: the title theme plays on the menu screens only and has faded out in play, so the pause has no music to
   hold; there are no other sounds. Nothing else in music.js changed.
8. The board: the figures (walks, clips, fades, effects, flying things, numbers) freeze; the camera, the diorama's own
   life (water, door swings, area flashes on the board's real clock) and the name plates' easing keep the page's
   time. A figure that comes into sight while paused (a page reloaded during a pause) shows at once instead of
   fading in from nothing (its fade would stand still at zero).
9. The mark stands high on the board (120 px down, under the zone name and the round strip), so the figures in the
   middle stay in sight; it catches no click but its button's.
10. Talk (speech to text) is not refused while paused: it only fills the draft.

## Seen on two screens (2026-11-18, port 8822, screens on the test machine)

The host's menu opened 1.5 s into a DM line: both screens held the same line (seq 52) with its subtitle for 12 s with
the play clock standing; the guest saw "Paused: Roman opened the menu", typed a message and was refused with "Roman
paused the game." (draft kept); closing the menu went on with the same line and then the next ones. The guest's menu:
the host saw the mark with "Resume for everyone", his own walk was refused ("Nina paused the game."), and the button
closed the guest's menu and resumed both. A walk paused mid-way stood still on both screens (same screen point over 4
s, clip "walk") and finished after the release. Menu, then Settings, then Esc: exactly one pause on and one off on the
server. A guest page reloaded during a pause showed its figures and the mark. Shots: `recordings/pause/`.

## Testing note

Two pages in one headless Chrome must be two windows, not two tabs: a background tab is throttled and its board
stalls. `tools/eye.mjs go` navigates the first page target and syncs `web/` to the test machine's shared copy; another
session's `go` overwrites that copy with its own worktree's `web/`.
