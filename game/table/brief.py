"""A command's arguments, short enough for one log line (game/table/table.py command)."""


def brief(args: dict) -> str:
    text = {k: v for k, v in (args or {}).items() if k != "text"}
    if "text" in (args or {}):
        text["text"] = str(args["text"])[:40]
    return str(text)
