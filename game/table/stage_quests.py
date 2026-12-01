"""The stagehand's quests (game/rules/quests.py): a quest opened or done is one quiet state beat that every screen
gets (`what: "quest_open"` or `"quest_done"`, with the quest's id and name; the snapshot's `quests` list reads it).

    set_state(stage, quest_id, state)   the DM's quest act: open a hidden quest, or finish an open told one
                                        (Refused with the reason otherwise)
    finish(stage) -> [quest ids]        the open quests whose rule holds now are done (game/table/jobs.py settle)
"""

from game.rules import quests
from game.table.refusal import refuse_if


def set_state(stage, quest_id: str, state: str) -> None:
    refuse_if(quests.why_not(stage.game, stage.content, quest_id, state))
    stage.game.quests[quest_id] = state
    _told(stage, quest_id, state)


def finish(stage) -> list[str]:
    done = quests.finish(stage.game, stage.content)
    for quest_id in done:
        _told(stage, quest_id, "done")
    return done


def _told(stage, quest_id: str, state: str) -> None:
    name = quests.quest_of(stage.content, quest_id).get("name", quest_id)
    stage.record("state", what=f"quest_{state}", quest=quest_id, name=name)
