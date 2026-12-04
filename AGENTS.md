# For an agent that works on this code

This file is for any coding agent and for the person who directs it. Claude Code reads `CLAUDE.md` by itself. Other
agents read this file. Both give the same rules.

## Start here

1. Read `CLAUDE.md`: the three rules of the game, the hard limits, the code rules and the campaign engine.
2. Read `docs/SPEC.md` (the design). Then read `docs/contracts.md` (the exact shapes) and `docs/acceptance.md`
   (what "it works" means).
3. Read `docs/LESSONS.md` before you change something that looks easy. Each lesson is a mistake that was made once.

The docs quote "the owner" with a date. Each quote is a design decision and its reason. Keep the decision unless
the person you work for decides otherwise.

## Run it

- **`SETUP.md` is the full procedure**: the keys of the DM's brain, the decider and the voices, how to choose each
  one, and the start line that proves each step. Follow it when the person asks you to set up the game. Its first
  section has the rules for an agent that handles keys.
- `make assets` gets the art and the music. `make voices` gets the voice files. Without them the game does not
  start.
- `make` starts the game on `http://localhost:8800`. `VOICE=off uv run python -m game` starts a silent game: use
  it for tests on screen.
- `make check` runs the formatters, the linters and every test. Run it before each commit.
- The DM needs a key (`README.md`, "Keys"). The tests need none: a fake brain replays scripted replies, and no test
  calls a network.

## Where things are

| Path | What it holds |
|---|---|
| `game/` | The server (Python 3.13): the rules, the state, the DM's checked actions, the table |
| `web/js/` | The page: plain ES modules and three.js, with no build step |
| `content/` | The campaigns as data: worlds, acts, zones, people, items (`content/README.md`) |
| `tools/` | The campaign tools: figures, pictures, music, odds, playthroughs, the art archive |
| `tests/` | The Python tests, and the page's tests in `tests/js/` |
| `docs/` | The design, the contracts, the lessons, the credits |
| `.claude/skills/` | How-to guides for the common jobs, one Markdown file each |

## The how-to guides

Each guide is `.claude/skills/<name>/SKILL.md`. Any agent can read them. Read the one that fits the job before you
start.

| Job | Guide |
|---|---|
| Add or change anything in `content/`: a world, an act, people, quests, cutscenes, items, heroes | `writing-world-content` |
| Build or change a zone's map or its 3D scenery | `dressing-a-zone` |
| Add or change a 3D figure, a held prop or a voice | `adding-a-figure` |
| Find a free 3D pack for a model the project does not have | `adopting-free-asset-packs` |
| Change an act, the DM's prompt, the reply check or a board cue | `keeping-the-dm-on-the-board` |
| Look at a change on the board before you call it done | `checking-the-board-on-screen` |
| Play a change on two screens and judge the result | `playing-two-screens` |
| Write down what went wrong, so that it does not happen again | `recording-a-lesson` |
| Hand work to other agents | `briefing-agents` |

## Lines in CLAUDE.md that are about the first owner

`CLAUDE.md` was written for the agents of the person who made this game. Read "the owner" as the person you work
for. These lines are about his computers and his accounts, not yours:

- **Git.** The two remotes (`origin`, `public`), `tools/publish.sh` and the account name belong to him. Use your
  own fork and your own remote. The rule under them holds for you too: push only when your person asks.
- **"The test machine" and "the owner's live hub".** They are his machines. Your headless screen runs on your own
  computer: `tools/eye.mjs` does that when `recordings/eye-remote.json` is absent.
- **The archive of the old project** (`archive/old-project/`). It is not in this repository.
- **`docs/spend.md` and the spending caps.** They record his money. The rule holds with your person in his place:
  ask before you use a paid service (Gemini, Tripo, fal.ai, ElevenLabs).

Every other line of `CLAUDE.md` holds for every agent: the three rules, the limits on browsers and sound, the code
rules, the campaign engine and "look at the result on screen before you say done".

## Licence

The code is MIT. The story and the art made for this game are all rights reserved (`README.md`, "Licence"). Do not
copy the campaigns or the art into another project. Write your own campaign with the engine: that is what it is for.
