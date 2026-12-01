"""uv run python -m game: the game server (docs/integration.md section 7).

1. Every campaign of the content is loaded and checked (game/content/library.py): any problem is printed, each
   line naming its campaign, and the server does not start (exit 1).
2. The settings (game/settings.py, <data>/settings.json): the brain the host chose (GLM over Z.AI by default, its key
   ZAI_API_KEY) and the voice engine (Kokoro, ElevenLabs or off; VOICE is the first-run default, VOICE=off holds
   for the run). With no key the game still runs and the DM answers with the toast.
3. The speaker voices each line on the engine chosen at that moment (game/voice/chosen.py); the table asks the brain
   chosen at that moment (game/dm/chosen.py). SettingsApi (game/settings_api.py) serves the settings routes.
4. The table holds every campaign's content: it goes on from <saves>/current.json when that is there (DM_SAVES puts
   the saves elsewhere).
5. The decider (game/decide/): Cloudflare's Clef models when CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are set
   and DECIDE is not off; it makes the world's small choices (townsfolk going about their day).
6. The HTTP server (game/server/http.py) on DM_HOST:DM_PORT. One log line per command and per brain call.
   Before it all, the port: a game already running there is stopped when the host says yes in the terminal, and
   another app on it is left alone (game/server/port.py). The start prints one short line a step and then where to
   play (game/start_lines.py).
7. The host's Usage tab (game/usage/): the decider's count, ElevenLabs' balance with the stored key, and every
   Gemini answer's tokens priced into GEMINI_SPEND (else ~/.cache/ai-dm/gemini-spend.json).
"""

import logging
import signal
import sys
import threading
from functools import partial
from pathlib import Path

from game.config import Config
from game.content.library import check_all, load_all
from game.decide.decider import make_decider
from game.decide.usage import Usage
from game.dm import providers
from game.dm.chosen import ChosenBrain
from game.server import port
from game.server.http import serve
from game.settings import Settings
from game.settings_api import SettingsApi
from game.start_lines import quiet_libraries, step, where_to_play
from game.table import seats
from game.table.table import Table
from game.usage.gemini_spend import GeminiSpend
from game.usage.view import UsageView
from game.usage.voices import VoiceBalance
from game.voice.chosen import ChosenEngine
from game.voice.engines import kokoro_ready
from game.voice.kept import Kept, fixed_lines
from game.voice.speaker import Speaker

log = logging.getLogger("game")
VOICES = {"kokoro": "Kokoro", "elevenlabs": "ElevenLabs", "off": "off"}


def build(config: Config, out=sys.stdout, env=None):
    """(table, server) ready to serve, or None when the content has problems (they are printed). `env` is the
    environment the settings take their defaults and keys from (os.environ when None)."""
    contents, problems = load_all(config.content)
    problems += check_all(contents, config.root)
    if problems:
        print(f"The content has {len(problems)} problems:", file=out)
        for problem in problems:
            print(f"- {problem}", file=out)
        return None
    step(f"{len(contents)} stories checked", out)
    content = next(iter(contents.values()))  # the catalogues (the voices) are shared by every campaign
    kokoro_dir = Path(config.data) / "kokoro"
    store = Settings(config.data, env=env, kokoro_ready=lambda: kokoro_ready(kokoro_dir))
    _brain_line(store, out)
    spend = GeminiSpend(config.gemini_spend)
    brain = ChosenBrain(store, make=partial(providers.make, tally=spend.count))
    engine = ChosenEngine(store, kokoro_dir)
    engine.current()  # the engine chosen now is made at once: Kokoro's missing files stop the start, as before
    step(f"Voice: {VOICES.get(store.voice(), store.voice())}", out)
    kept = Kept(Path(config.data) / "voice-cache")  # kept by engine: a clip is never played on another engine
    speaker = Speaker(engine, content.voices, Path(config.saves), kept=kept, clips=config.voice_clips)
    for campaign in contents.values():  # the openings and the cutscenes, made while the lobby waits (Kokoro only)
        speaker.prepare(fixed_lines(campaign))
    decider = make_decider(config.cloudflare_account, config.cloudflare_token, config.decide, config.decide_usage)
    step("Decider: Cloudflare Clef" if decider else "Decider off: code makes the small choices", out)
    # a start is the menu; a player's line is judged by the DM's own model (owner, 2026-11-23)
    table = Table(contents, brain, speaker, config.saves, decider=decider, judge=brain, resume=False)
    if getattr(table, "kept_save", None):
        step(f"Your last game is kept as a save: {table.kept_save}", out)
    settings = SettingsApi(store, host_check(table), brain, engine, content.voices)
    server = serve(table, config, settings=settings, usage=usage_view(config, store, decider, spend))
    threading.Thread(target=_warm_ears, name="stt-warm", daemon=True).start()
    return table, server


def _brain_line(store: Settings, out) -> None:
    pid = store.brain()
    name = providers.spec_of(pid).name
    if store.provider_ready(pid):
        step(f"DM: {name}, {store.provider(pid)['model']}", out)
    else:
        step(f"DM: {name} has no key: the game runs, the DM answers with a note", out, ok=False)


def host_check(table: Table):
    """is_host(player) for the settings: the table's own rule (Table.is_host, else game/table/seats.py under the
    table's lock)."""
    if callable(getattr(table, "is_host", None)):
        return table.is_host

    def is_host(player) -> bool:
        who = getattr(player, "id", player)
        with table.lock:
            return seats.is_host(table.game, who)

    return is_host


def usage_view(config: Config, store: Settings, decider, spend: GeminiSpend) -> UsageView:
    """The host's Usage tab: the decider's own count (the count file when this run has no decider), ElevenLabs'
    balance with the key the settings hold at that moment, and what the game spent on Gemini."""
    counted = decider.usage if decider else Usage(config.decide_usage)
    voices = VoiceBalance(lambda: store.eleven()["key"])
    return UsageView(counted, voices, spend, decisions_off=_decisions_off(config, decider))


def _decisions_off(config: Config, decider) -> str:
    if decider:
        return ""
    if config.decide == "off":
        return "The decider is off for this run (DECIDE=off): the world's small choices are made by code."
    return "No Cloudflare keys are set: the world's small choices are made by code."


def _warm_ears() -> None:
    from game.voice import stt

    stt.warm()


def main(env=None, ask=port.ask_in_terminal, machine=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    quiet_libraries()
    config = Config.from_env(env)
    print("The AI of Sauron", flush=True)
    held = port.free_for_game(config.port, machine or port.Machine(), sys.stdout, ask)
    if held is not None:
        return held
    logging.getLogger("game").setLevel(logging.WARNING)  # the steps say it while the game starts
    built = build(config, env=env)
    logging.getLogger("game").setLevel(logging.INFO)  # then one line per command and per brain call
    if built is None:
        return 1
    table, server = built
    where_to_play(config.host, server.server_address[1])
    _serve(table, server)
    return 0


def _serve(table, server) -> None:
    signal.signal(signal.SIGTERM, _stop_on_term)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        _hold_stops()
        print("\n  Stopping...", flush=True)
    finally:
        server.server_close()
        table.stop()
        table.speaker.close(5)
    print("  Stopped.", flush=True)


def _hold_stops() -> None:
    """A second Ctrl+C, or the uv wrapper passing its own signal on, does not break the clean stop."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)


def _stop_on_term(signum, frame) -> None:
    _hold_stops()
    raise KeyboardInterrupt


if __name__ == "__main__":
    sys.exit(main())
