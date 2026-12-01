"""A person a cutscene stages beside the heroes stays there (owner, 2026-11-22: a captain came into frame, spoke and
walked off, "who is this guy? Why is he going away?"). An `after` walk of someone the same cutscene staged needs a
`why`, the story's reason they leave (a vampire refused at the door goes back up the castle road). Otherwise let
them stay, or play the cutscene where they stand with {"meet": "<person id>"} and no stage.

    problems(content) -> list[str]
"""

from game.content.model import Content


def problems(content: Content) -> list[str]:
    out = []
    for scene in content.act.cutscenes:
        staged = {step["who"] for step in scene.stage}
        for step in scene.after:
            if step["who"] in staged and not str(step.get("why") or "").strip():
                out.append(
                    f"cutscene {scene.id}: {step['who']} is brought to the heroes, then walks away with no why: let "
                    f'them stay, or play the cutscene where they stand ({{"meet": "{step["who"]}"}}), or say the '
                    "story's reason in the walk's \"why\""
                )
    return out
