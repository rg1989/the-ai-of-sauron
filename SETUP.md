# Set up the game

This guide is for a person, and for a coding agent that helps that person. It tells how to set up the three AI
services of the game: the DM's brain, the decider and the voices. Do the steps in order. Each step ends with a
check.

## Rules for an agent that handles keys

- Do not print a key in the chat, in a log or in a command that you show.
- Do not write a key into a file of this repository. Do not commit a key.
- Ask the person to put each key into their shell profile themselves, or to type it in the game's Settings.
- To check a key, start the game and read the start lines (step 6). The start lines never show a key.

## What the game uses

| Part | What it does | Service | Cost | Without it |
|---|---|---|---|---|
| The DM's brain | Tells the story and speaks for every character | GLM over Z.AI (default), or Claude, OpenAI, Gemini, or a local model | A subscription or pay per use. A local model is free | The game starts, but the DM does not answer |
| The decider | Makes the small choices of the world: what a townsperson does next, whom a creature attacks | Cloudflare Workers AI | Free: the game stays under Cloudflare's free daily allowance | Code makes each choice. The game plays normally |
| The voices | Speak every line | Kokoro on this computer (default), or ElevenLabs | Kokoro is free. ElevenLabs is paid, by the character | With `VOICE=off`, every line is text |
| Speech to text | Hears the player's microphone | Parakeet on this computer, or Groq | Free | Type instead of speaking |

The game reads each key from the environment. The names are in the steps below.

## 1. Install

1. Install [uv](https://docs.astral.sh/uv/) and `ffmpeg`.
2. Clone the repository. Open a terminal in its folder.
3. Get the art and the music (about 550 MB):

   ```bash
   make assets
   ```

4. Get Kokoro's two voice files (354 MB):

   ```bash
   make voices
   ```

**Check:** the folders `art/`, `music/` and `data/kokoro/` are in the repository folder.

## 2. Put a key into the environment

Every key in this guide goes into the shell profile of the person. On macOS that file is `~/.zshrc`.

1. Open `~/.zshrc` in an editor.
2. Add one line for each key:

   ```bash
   export ZAI_API_KEY="paste-the-key-here"
   ```

3. Save the file.
4. Open a new terminal, or run `source ~/.zshrc`.

A key that the host types in the game's Settings goes to `data/settings.json`. That file is not in git, and only
its owner can read it. A typed key wins over the key of the environment.

## 3. The DM's brain

The default is GLM over Z.AI, model `glm-5.3`. The makers of the game developed and tested it with that model.

1. Get an API key from [Z.AI](https://z.ai). The GLM Coding Plan is a flat subscription.
2. Put it into the environment as `ZAI_API_KEY` (step 2).

**To use another brain,** put its key into the environment and choose the brain.

| Brain | Its id | Key in the environment |
|---|---|---|
| GLM (Z.AI) | `glm` | `ZAI_API_KEY` |
| Claude (Anthropic) | `claude` | `ANTHROPIC_API_KEY` |
| OpenAI | `openai` | `OPENAI_API_KEY` |
| Gemini | `gemini` | `GEMINI_API_KEY` |
| Custom: any OpenAI-compatible address (Ollama, LM Studio, OpenRouter) | `custom` | None. Give the address and the model |

Choose the brain in one of three ways:

- **In the game:** press Esc, then Settings, then DM. Choose the brain. "Test" asks it one small question.
- **For one run:** start the game with `DM_BRAIN=claude make`.
- **With a command,** while the game does not run:

  ```bash
  uv run python -c "from game.settings import Settings; s = Settings('data'); s.change({'brain': {'chosen': 'claude'}}); print('brain:', s.brain())"
  ```

  For a local model (Ollama on its default port):

  ```bash
  uv run python -c "from game.settings import Settings; s = Settings('data'); s.change({'brain': {'chosen': 'custom', 'provider': {'id': 'custom', 'address': 'http://localhost:11434/v1', 'model': 'llama3.1'}}}); print('brain:', s.brain())"
  ```

  If the key is missing, the command stops with the reason, for example
  `Claude (Anthropic) is not set up: no API key.`

`DM_MODEL` in the environment changes GLM's model. `glm-5.3-flash` is faster and follows the DM's style sliders
less well.

**Check:** the start line reads `✓ DM: GLM (Z.AI), glm-5.3`. Without a key it reads
`DM: GLM (Z.AI) has no key: the game runs, the DM answers with a note`.

## 4. The decider (free)

The decider is a small, fast model on Cloudflare Workers AI. It never writes text. Code lists the options, the
model gives each a probability, and code rolls on them. `docs/decisions.md` has the design.

Cloudflare gives 10,000 "neurons" free each day. The game counts what it uses and stops at 9,000. After that, code
makes each choice until the next day (UTC). The decider does not cause a bill.

1. Make a free account at [Cloudflare](https://dash.cloudflare.com).
2. In the dashboard, open AI, then Workers AI. Select "Use REST API".
3. Create a Workers AI API token. Copy the token and the account ID.
4. Put both into the environment (step 2):

   ```bash
   export CLOUDFLARE_ACCOUNT_ID="paste-the-account-id-here"
   export CLOUDFLARE_API_TOKEN="paste-the-token-here"
   ```

**Check:** the start line reads `✓ Decider: Cloudflare Clef`. Without the two values it reads
`Decider off: code makes the small choices`.

- The count of the day is in the game: Esc, Settings, Usage. The file is `~/.cache/ai-dm/decide-usage.json`.
- `DECIDE=off make` starts one run without the decider.

## 5. The voices

Kokoro is the default. It is free and runs on this computer. Step 1 installed its files.

**ElevenLabs gives the acted voices.** Every character has its own ElevenLabs voice in
`content/catalog/voices.json`. ElevenLabs is paid, by the character. When the plan has no credits left, the lines
show as text.

1. Get an API key from [ElevenLabs](https://elevenlabs.io). The key needs access to Text to Speech. With the
   "User: read" permission, the game also shows the remaining credits.
2. Put it into the environment as `ELEVENLABS_API_KEY` (step 2).
3. Choose ElevenLabs as the voice engine, in one of two ways:
   - **In the game:** press Esc, then Settings, then Voices. Choose ElevenLabs. "Test" voices one short line.
   - **With a command,** while the game does not run:

     ```bash
     uv run python -c "from game.settings import Settings; s = Settings('data'); s.change({'voice': {'chosen': 'elevenlabs'}}); print('voice:', s.voice())"
     ```

     To go back to Kokoro, use `'kokoro'` in that command.

**Check:** the start line reads `✓ Voice: ElevenLabs`. The remaining credits are in the game: Esc, Settings, Usage.

- The game keeps each voiced clip in `data/voice-cache/` and does not pay for the same clip two times.
- Soon after it starts, the game voices the fixed lines of each story one time: the openings and the cutscenes.
  With ElevenLabs, this uses credits before a game begins.
- `VOICE=off uv run python -m game` starts one run without voices. Use it for tests: it spends nothing.

## 6. Speech to text

On a Mac with Apple silicon, Parakeet runs on the computer and needs no key. The first start gets its model
(2.4 GB). On another computer, get a free key from [Groq](https://console.groq.com) and put it into the environment
as `GROQ_API_KEY`.

## 7. Start the game and read the start lines

```bash
make
```

The game prints one line for each part. With everything set up, the lines are:

```text
The AI of Sauron
  ✓ Port 8800 is free
  ✓ 2 stories checked
  ✓ DM: GLM (Z.AI), glm-5.3
  ✓ Voice: ElevenLabs
  ✓ Decider: Cloudflare Clef

  ▶ Play:    http://localhost:8800
```

Open `http://localhost:8800`. The README tells how to play.

## If a start line is not as expected

| What the game prints | What to do |
|---|---|
| `The content has ... problems`, with files of `art/` that are missing | Run `make assets` |
| A problem that names `data/kokoro/voices-v1.0.bin` | Run `make voices` |
| `DM: ... has no key` | The key of the chosen brain is not in the environment of this terminal. Do step 2, then open a new terminal |
| `Voice: Kokoro`, but you want ElevenLabs | Do step 5, point 3: the key alone does not choose the engine |
| `Decider off: code makes the small choices` | One of the two Cloudflare values is missing, or `DECIDE=off` is set |
| The game asks whether to stop a game that runs on the port | Another game runs there. Answer yes, or stop it with `make stop` |
