"""The credits file's lines for the old game's tracks (docs/CREDITS.md, section HEADER): one line a file, written
once, inside the section (made at the end of the file the first time).

    add(path, line) -> bool        False when the line is there already
"""

from pathlib import Path

HEADER = "## The old project's music (tools.music adopt)"
INTRO = (
    'Tracks of the owner\'s old project "The AI of Sauron" (archived in `archive/old-project/music/`), made there\n'
    "with Lyria from the prompts its `index.json` keeps, copied unchanged by `python -m tools.music adopt` into the\n"
    "folder a world's music sheet (`content/worlds/<world>/music.json`) files them in."
)


def add(path: Path, line: str) -> bool:
    text = path.read_text() if path.exists() else ""
    if line in text.splitlines():
        return False
    if HEADER not in text:
        text = text.rstrip("\n") + f"\n\n{HEADER}\n\n{INTRO}\n\n"
    start = text.index(HEADER)
    after = text.find("\n## ", start + len(HEADER))
    end = len(text) if after < 0 else after + 1
    section = text[start:end].rstrip("\n")
    if not section.splitlines()[-1].startswith("- "):
        section += "\n"  # a blank line between the section's words and its first line
    section += f"\n{line}\n"
    rest = text[end:]
    path.write_text(text[:start] + section + ("\n" + rest if rest else ""))
    return True
