"""The spend file (docs/spend.md): a line before each paid call, its real cost after it. The table has the form of
the section "gothic cast": when, job (cap), service, what, expected, real.

    add(path, row, real="", tool="tools.figures")   appends the row (its real is empty until the call is done); a
                                   new table (headed "### <tool>: <job>") starts when the file does not end in one
    settle(path, what, real) -> bool   fills the real of the last row with this `what` and an empty real

The picture tool (tools/pictures) writes its rows here too, with tool="tools.pictures".
"""

from dataclasses import dataclass
from pathlib import Path

HEADER = "| when | job (cap) | service | what | expected | real |"
RULE = "|---|---|---|---|---|---|"


@dataclass(frozen=True)
class Row:
    when: str
    job: str
    service: str
    what: str
    expected: str

    def line(self, real: str = "") -> str:
        cells = [self.when, self.job, self.service, self.what, self.expected, real]
        return "|" + "|".join(f" {_cell(cell)} " if _cell(cell) else " " for cell in cells) + "|"


def _cell(text: str) -> str:
    return " ".join(str(text).replace("|", "/").split())


def add(path: Path, row: Row, real: str = "", tool: str = "tools.figures") -> None:
    text = path.read_text() if path.exists() else ""
    lines = [line for line in text.splitlines() if line.strip()]
    start = ""
    if not lines or not lines[-1].startswith("|"):
        start = "\n" if text else ""
        start += f"### {tool}: {row.job}\n\n{HEADER}\n{RULE}\n"
    if text and not text.endswith("\n"):
        start = "\n" + start
    with open(path, "a") as f:
        f.write(start + row.line(real) + "\n")


def settle(path: Path, what: str, real: str) -> bool:
    lines = path.read_text().split("\n")
    for n in range(len(lines) - 1, -1, -1):
        cells = [cell.strip() for cell in lines[n].strip().strip("|").split("|")]
        if lines[n].startswith("|") and len(cells) == 6 and cells[3] == _cell(what) and not cells[5]:
            lines[n] = lines[n].rstrip()[: -len("|")].rstrip() + f" {_cell(real)} |"
            path.write_text("\n".join(lines))
            return True
    return False
