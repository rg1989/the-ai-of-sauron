# The AI of Sauron

A voiced, multiplayer, 3D game master. An AI plays the DM: it tells the story, speaks for every character and moves
the figures on a 3D board. The players speak or type.

Two campaigns:

- **The Runaway Bestiary** (the Dappled Downs): a light storybook adventure, from Thimblewick to the Underburrow.
- **The Invitation** (Karnholt Vale): a gothic story for adults (18+), built on _Dracula_ and _Carmilla_.

<p>
  <img src="docs/screenshots/title.jpg" width="49%" alt="The title screen">
  <img src="docs/screenshots/stories.jpg" width="49%" alt="The story page: The Runaway Bestiary and The Invitation">
</p>
<p>
  <img src="docs/screenshots/intro-runaway-bestiary.jpg" width="49%" alt="The Runaway Bestiary: the opening, told over its painting">
  <img src="docs/screenshots/board-thimblewick.jpg" width="49%" alt="The Runaway Bestiary: the professor's tower in Thimblewick on the 3D board">
</p>
<p>
  <img src="docs/screenshots/intro-the-invitation.jpg" width="49%" alt="The Invitation: the opening, over the Carrow Pass">
  <img src="docs/screenshots/board-karnholt.jpg" width="49%" alt="The Invitation: Karnholt at dusk on the 3D board">
</p>

Each story opens on its painting, told by the narrator. Then the 3D board shows: every figure is its model, the DM's
ready replies are over the text box, and the hero's actions are under it.

## What you need

- A Mac with Apple silicon. The game is developed and tested there.
- [uv](https://docs.astral.sh/uv/). It installs Python 3.13 and the packages.
- `ffmpeg` on the PATH. Speech to text decodes the microphone audio with it.
- A browser with WebGL.
- Node.js 18.18 or later, only for `make check`.

## Set up

1. Clone the repository.
2. Get the art and the music (about 550 MB, into `art/` and `music/`):

   ```bash
   make assets
   ```

3. Get Kokoro's two voice files (354 MB, into `data/kokoro/`):

   ```bash
   make voices
   ```

4. Set the DM's key (see "Keys"; `SETUP.md` has every step for the DM, the decider and the voices):

   ```bash
   export ZAI_API_KEY=your-key
   ```

5. Start the game:

   ```bash
   make play
   ```

The first start gets the speech to text model (Parakeet, 2.4 GB, into `~/.cache/huggingface`).

## Keys

The repository holds no key. The game reads each key from the environment. The host can also type the DM's key and
the ElevenLabs key in the game: Esc, Settings, then DM or Voices. A typed key wins over the environment's key. The
game keeps typed keys in `data/settings.json`, which is not in git.

| Key | What it gives | Cost | Without it |
|---|---|---|---|
| `ZAI_API_KEY` | The DM's brain: GLM over [Z.AI](https://z.ai), the default | A Z.AI subscription | The game starts, but the DM cannot answer |
| `ELEVENLABS_API_KEY` | Acted voices: every character has its own ElevenLabs voice | Paid, by the character | Kokoro's voices: free, made on this Mac |
| `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` | The decider: the small choices of the world, such as what a townsperson does next | Cloudflare's free daily allowance of Workers AI | Code makes each choice |
| `GROQ_API_KEY` | Speech to text on a machine that cannot run Parakeet | Groq's free tier | Not needed on Apple silicon. On another machine, type |

**The one key the game needs** is the DM's. **For the best experience** add the ElevenLabs key and choose ElevenLabs
in Settings, Voices. Add the two Cloudflare values and the town lives by itself. The Cloudflare token needs the
Workers AI permission.

**Another brain in place of GLM.** Choose it in Settings, DM. "Test" asks it one small question.

| Brain | Key |
|---|---|
| Claude (Anthropic) | `ANTHROPIC_API_KEY` |
| OpenAI | `OPENAI_API_KEY` |
| Gemini | `GEMINI_API_KEY` |
| Custom: any OpenAI-compatible address (Ollama, LM Studio, OpenRouter) | Type the address and the key in Settings |

The game was developed and playtested with GLM. `docs/SPEC.md` section 5b has the details of the settings.

**Keys for the content tools.** Only the tools under `tools/` that make new art use them. Play does not.

| Key | Tool |
|---|---|
| `TRIPO_API_KEY` | `tools/figures`: a new 3D figure or prop (paid) |
| `GEMINI_API_KEY` | `tools/figures`, `tools/pictures`, `tools/music`: paintings and music (paid) |

## Other settings

Set these in the environment for one run.

| Setting | What it does |
|---|---|
| `VOICE=off` | No voices: every line is text |
| `DECIDE=off` | No decider: code makes each small choice |
| `DM_PORT` | The port (default 8800) |
| `DM_HOST` | The address the server listens on (default 127.0.0.1) |
| `DM_MODEL` | GLM's model (default `glm-5.3`) |
| `DM_BRAIN` | The brain for this run: `glm`, `claude`, `openai`, `gemini` or `custom` |
| `DM_SAVES` | Another folder for the saved games |

## Play

- Player one (the host) opens `http://localhost:8800`.
- Player two opens `http://guest.localhost:8800` in another window.
- Anyone who only watches opens `http://watch.localhost:8800`.

The host's page opens on the title: New Adventure (solo: only the host takes heroes) or Multiplayer (anyone at
the table takes a hero), then the story. Each player takes a hero in the lobby. The host presses Begin. Speak (hold
the microphone button) or type.

- **A friend on another computer, same Wi-Fi:** `make play-lan`. The server then listens beyond this Mac, and the
  lobby's Invite friends box shows the address. `make play` stays on this Mac only.
- **Stop the game:** Ctrl+C, or `make stop` from another terminal. When a game is already running on the port,
  `make play` asks whether to stop it and start a new one. Another app on port 8800 is left alone and named.
- **A new game:** the host chooses New Adventure or Multiplayer on the title (Esc, then Main menu).
- **Save and load:** Save game and Load game are in the game menu (Esc). Load Game is also on the title.
- **No voices:** `VOICE=off uv run python -m game`.

## Art and music

The game shows every figure as its 3D model. A missing file is an error at the start, never a silent stand-in.
The folders `art/` (models, scenery, paintings) and `music/` are not in git. Without them the game prints the
missing files and stops.

`make assets` gets them from the latest release of this repository, as one archive (`art-and-music.tar.gz`). The
archive holds every model, painting and track made for the two campaigns, and the free 3D packs that the scenery
uses. `docs/CREDITS.md` names every third-party asset and its licence.

To make the archive after new art: `uv run python -m tools.assets pack`. The tool unpacks the archive into an
empty folder and runs the content check there. An archive that a fresh clone cannot start with is refused.

## Work on it

Read `CLAUDE.md`, then `docs/SPEC.md`, `docs/contracts.md` and `docs/acceptance.md`. Lessons are in
`docs/LESSONS.md`, the skills in `.claude/skills/`. `content/README.md` tells how to write a campaign.

**With a coding agent.** `AGENTS.md` tells any agent where to start, which guide fits which job, and which lines
of `CLAUDE.md` are about the first owner's own computers and accounts. Claude Code reads `CLAUDE.md` and the skills
by itself. To set up the game, ask the agent to follow `SETUP.md`.

```bash
make check
```

`make check` needs the art: some tests read the real `art/` folder.

## Licence

- **The code** (`game/`, `web/js/`, `tools/`, `tests/`): the MIT licence, in `LICENSE`.
- **The story and the art made for this game**: all rights reserved. That is the worlds, the acts, the characters
  and their texts in `content/`, and the models, paintings and music in the release archive that this project made.
- **Third-party work** keeps its own licence: the rules data (SRD 5.2.1, CC BY 4.0), the 3D packs, the icons,
  three.js and the voices. `docs/CREDITS.md` names each one.
