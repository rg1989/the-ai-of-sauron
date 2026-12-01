"""The check of an act's `brief` (game/dm/prompt_people.py): "near" (every turn prompt tells what the people near
the heroes are, know and keep secret) or left out (the turn prompt as it always was).

    problems(content) -> [problem]
"""

from game.content.model import Content

BRIEFS = ("", "near")


def problems(content: Content) -> list[str]:
    act = content.act
    if act.brief in BRIEFS:
        return []
    return [
        f'act {act.id}: brief is "near" (the turn prompt tells what the people near the heroes know) or left out, '
        f"not {act.brief!r}"
    ]
