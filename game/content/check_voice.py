"""The check of an act's voice (docs/notes/act-voice.md): a `role` the act names is a written text. An act without one
is told today's role (game/dm/prompt.py TELLER).

    problems(content) -> [problem]
"""

from game.content.model import Content


def problems(content: Content) -> list[str]:
    act = content.act
    role = act.role
    if role is None:
        return []
    if not isinstance(role, str):
        return [f"act {act.id}: the role is a text (who tells the story and how it speaks), not {role!r}"]
    if not role.strip():
        return [f"act {act.id}: the role is empty: write who tells the story and how it speaks, or leave it out"]
    return []
