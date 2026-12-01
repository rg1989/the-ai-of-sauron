# Acceptance: the first slice

Each line is checked in a real two-seat game (two muted headless screens, the real GLM brain) and, where code can
check it, by an automated test. Yesterday's failures first.

## Yesterday's failures, as checks

1. **No invented people.** A reply whose `say` is by someone not on the board, or that names a person who is not
   in the act, is refused and repaired. A new person or creature exists only through `spawn`, stands on the board
   with a model, and, once hired as a guide (`join_party`), goes down the well with the party.
2. **What a figure is said to carry, it carries.** Nib holds a pie in each hand and Gorp holds a pie (3D props on
   their hand bones). What a model itself shows is written in its `looks` (Nib's bottle-bottom goggles, Gorp's
   basket of pies on his back) and only that may be said. A narrator line that gives a figure a thing it does not
   hold, wear or show is refused.
3. **What happens is shown.** A kobold that is hit flinches and drops the pie in its right hand (else left) onto its
   square, where a hero can pick it up. A caught kobold drops everything, bursts into paper pages that fly to Folio,
   and leaves the board. A fleeing kobold walks along a path to the old well, dives in, and later stands in the
   Underburrow.
4. **Turns.** In a fight: after I act or speak on my turn, the turn stays mine only while I have something left,
   and End turn is on my screen the whole time it is my turn, and it works before I have done anything. "I pass my
   turn", "I skip my turn", "pass", "I'm done", "end turn" end it. Both screens show the same current fighter in the
   same snapshot version. Outside a fight, no screen shows any turn.
5. **The party travels together.** When one hero goes down the well, every hero in Thimblewick goes, and so do Folio
   and any hired guide. The Underburrow's arrival cutscene starts after all of them stand there, and the camera shows
   them.
6. **A covered hero stays readable.** With the camera turned so the old well is between it and a hero, the well
   stays solid and the hero shows as a coloured silhouette of its own 3D model. No flat picture appears anywhere.
7. **Who speaks is plain.** While a line plays, the speaker's figure has a speaking ring and a raised name plate,
   the subtitle names them, and every speaker except the narrator stands on the board.

## The slice, end to end

- A fresh server opens on the title (the menu: no figures). The host chooses Multiplayer and the Runaway Bestiary
  (its card has its cover painting); the guest's page waits ("the host is choosing a story") and then shows the
  lobby too. The lobby's Invite friends box lists the second window here (and the Wi-Fi address under
  `make play-lan`). Two screens (`localhost:8800`, `guest.localhost:8800`) join one lobby, each takes a hero, the
  host begins. Nothing starts before Begin.
- In a solo game (New Adventure) the guest who tries to take a hero is told "This is a solo game: only the host
  takes heroes. You can watch."; the host may take two heroes and plays both.
- The host's Back in the lobby goes to the title (the server's menu); a restart of the server with a game in play
  goes on with that game (Continue); a lobby is not kept over a restart (the title, at the same difficulty).
- The lobby shows the difficulty (Story for a new game); the host can change it there and in play, in a fight too;
  both screens show the calm note "Difficulty: <Name>", and the next roll card shows the foe's AC (or the foe's bonus)
  after the level (Nib: AC 7 at Story, 10 at Easy, 12 at Standard, 14 at Hard). The guest sees the level only.
- The prologue and opening play; the Great Sneeze cutscene plays in the Inkwell Tower with the Professor and Folio
  standing there; the heroes are inside the tower, and its roof is open.
- The heroes walk out (the door opens), to Well Lane; Nib and Gorp notice them and the fight starts, or the
  heroes talk or trick them.
- The fight runs with turns as above; the kobolds are caught or one flees down the well.
- The party goes down the old well; the Underburrow's cutscene plays with the toll kobolds at the ladder; they walk
  back to their bridge after it.
- A player can try to break it: invent a character ("a kobold in a bush"), talk instead of attacking, split up,
  walk away from the fight, turn the camera behind scenery. The board and the story stay the same thing.

## The checks

`make check` is green: ruff format and lint, eslint, prettier, pytest, node tests, the content check.
