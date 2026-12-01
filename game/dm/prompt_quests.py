"""The quests of the turn prompt in an act whose quests finish (game/rules/quests.py changeable): the open ones by
id (a told one says the DM finishes it), the done ones by name, and the hidden ones the DM may open with the quest
act. An act whose quests never finish shows only its open quests, as before (game/dm/prompt.py).

    part(game, content) -> str
"""

from game.content.model import Content
from game.state.model import Game

TOLD = " (done when you say so: quest, state done)"


def part(game: Game, content: Content) -> str:
    all_quests = content.act.quests
    open_ = [q for q in all_quests if game.quests.get(q["id"]) == "open"]
    done = [q["name"] for q in all_quests if game.quests.get(q["id"]) == "done"]
    hidden = [q for q in all_quests if q.get("hidden") and q["id"] not in game.quests]
    lines = ["OPEN QUESTS:", *[_line(q) for q in open_]] if open_ else ["OPEN QUESTS: none."]
    if done:
        lines.append(f"DONE QUESTS: {'; '.join(done)}.")
    if hidden:
        lines.append("HIDDEN QUESTS (open one with quest, state open, once the heroes learn of it):")
        lines += [f"- {q['id']}: {q['name']}: {q['summary']}" for q in hidden]
    return "\n".join(lines)


def _line(quest: dict) -> str:
    told = TOLD if quest.get("done") == {"told": True} else ""
    return f"- {quest['id']}: {quest['name']}: {quest['summary']}{told}"
