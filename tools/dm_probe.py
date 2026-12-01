"""Probe the live DM brain (GLM on Z.AI, flat subscription). Run from the repo root:

    source ~/.zshrc; uv run python -m tools.dm_probe compare [runs]   # forced tool call vs plain JSON
    source ~/.zshrc; uv run python -m tools.dm_probe play [rounds]    # six player lines, parse, lint, repair

Uses the fixture Thimblewick of tests/dm/fixtures.py and the real system prompt. Never part of a test run.
"""

import json
import statistics
import sys
import time

from game.dm.brain import Brain, BrainError, Unparsable
from game.dm.lint import lint
from game.dm.prompt import system_prompt, turn_prompt
from game.dm.reply import REPLY_SCHEMA, Say, parse
from game.state.model import Game
from game.table.passing import is_pass
from tests.dm.fixtures import CONTENT, fighting_game, make_game

TALK = ("roman", "I walk up to the kobolds and ask what they are doing with Maple's pies.")
PLAYER_LINES = [
    ("talk", ("nina", "Excuse me, little sirs, are those Maple's pies?")),
    ("attack", ("roman", "I hit Nib with my staff!")),
    ("trick", ("nina", "I point behind them and shout: Maple is coming with her rolling pin!")),
    ("invent", ("roman", "I look for the kobold hiding in the bush and grab him.")),
    ("pass", ("nina", "I pass my turn.")),
    ("walk", ("roman", "I walk over to the old well and peer down it.")),
]


JSON_WORDS = (
    ("THE REPLY: one JSON object", "THE REPLY: call the reply tool with"),
    ("Answer with the reply object.", "Answer by calling the reply tool."),
)


def for_tool(text: str) -> str:
    """The prompt as the tool mode should read it: asking for a tool call, never for JSON text (review finding 14)."""
    for json_words, tool_words in JSON_WORDS:
        text = text.replace(json_words, tool_words)
    return text


class ToolBrain(Brain):
    """The measured alternative: a forced call of the `reply` tool instead of plain JSON text. Its prompts ask for
    the tool, not for one JSON object, so the measure is fair to it."""

    def body(self, system: str, user: str) -> dict:
        body = super().body(for_tool(system), for_tool(user))
        body["messages"][0]["content"] = for_tool(user)
        body["tools"] = [{"name": "reply", "description": "Your whole reply.", "input_schema": REPLY_SCHEMA}]
        body["tool_choice"] = {"type": "tool", "name": "reply"}
        return body

    def read(self, answer: dict) -> dict:
        for block in answer.get("content", []):
            if block.get("type") == "tool_use" and block.get("name") == "reply":
                return block["input"]
        raise Unparsable("no reply tool call in the answer")


def ask(brain: Brain, system: str, user: str) -> tuple[dict | None, str]:
    try:
        return brain.reply(system, user), ""
    except BrainError as error:
        return None, str(error)


def compare(runs: int) -> None:
    system = system_prompt(CONTENT)
    user = turn_prompt(make_game(), CONTENT, TALK)
    print(f"system {len(system)} chars, turn {len(user)} chars, {runs} runs a mode")
    seconds: dict[str, list[float]] = {"tool": [], "json": []}
    valid = {"tool": 0, "json": 0}
    for n in range(runs):
        for mode in ("tool", "json"):
            brain = ToolBrain() if mode == "tool" else Brain()
            start = time.monotonic()
            raw, error = ask(brain, system, user)
            took = time.monotonic() - start
            seconds[mode].append(took)
            problems = parse(raw)[1] if raw is not None else [error]
            valid[mode] += not problems
            print(
                f"{mode} #{n + 1}: {took:.2f}s tokens {brain.last.get('input_tokens')}/"
                f"{brain.last.get('output_tokens')} problems {problems}"
            )
    for mode, times in seconds.items():
        print(
            f"{mode}: median {statistics.median(times):.2f}s min {min(times):.2f}s max {max(times):.2f}s "
            f"valid {valid[mode]}/{runs}"
        )


def game_for(label: str) -> Game:
    """A fight on Nina's turn for the pass line; the plain Well Lane scene for the rest."""
    if label != "pass":
        return make_game()
    game = fighting_game()
    game.fight.at = 2
    return game


def problems_of(raw: dict, game: Game) -> list[str]:
    """Parse and lint problems as turn.py would send them back (lint on the unchanged board: a probe)."""
    steps, problems = parse(raw)
    for n, step in enumerate(steps, start=1):
        if isinstance(step, Say):
            problems += [f"step {n}: {p}" for p in lint(step, game, CONTENT)]
    return problems


def show(raw: dict | None, error: str, brain: Brain, game: Game) -> list[str]:
    if raw is None:
        print("BRAIN ERROR:", error)
        return []
    print(f"({brain.last.get('seconds')}s, tokens {brain.last.get('input_tokens')}/{brain.last.get('output_tokens')})")
    for step in raw.get("steps", []):
        print("  ", json.dumps(step))
    problems = problems_of(raw, game)
    print("problems:", problems)
    return problems


def play(rounds: int) -> None:
    system = system_prompt(CONTENT)
    brain = Brain()
    for n in range(rounds):
        for label, said in PLAYER_LINES:
            game = game_for(label)
            print(f"\n=== round {n + 1} {label}: {said[1]}  is_pass={is_pass(said[1])}")
            raw, error = ask(brain, system, turn_prompt(game, CONTENT, said))
            problems = show(raw, error, brain, game)
            if problems:
                print("--- repair round")
                repair = turn_prompt(game, CONTENT, said, refused=problems, previous=raw)
                raw, error = ask(brain, system, repair)
                show(raw, error, brain, game)


def main(argv: list[str]) -> None:
    if argv[:1] == ["compare"]:
        compare(int(argv[1]) if len(argv) > 1 else 6)
    elif argv[:1] == ["play"]:
        play(int(argv[1]) if len(argv) > 1 else 1)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
