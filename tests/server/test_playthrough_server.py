"""tools/playthrough/server.sh (docs/integration.md section 8): a bot run never spends and never writes the owner's
data. It is read, never run: a test starts no server."""

from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "playthrough" / "server.sh"


def _launch() -> str:
    lines = [line for line in SCRIPT.read_text().splitlines() if "-m game" in line]
    assert len(lines) == 1, lines
    return lines[0]


def test_the_brain_is_always_glm_whatever_the_host_chose():
    words = _launch().split()
    assert "DM_BRAIN=glm" in words  # not ${DM_BRAIN:-glm}: an exported DM_BRAIN must not override it


def test_the_data_root_is_the_runs_own_folder():
    """data/settings.json and the voice cache of a run go under the run, never the repository's data/."""
    assert 'DM_ROOT="$PWD/$dir/root"' in _launch().split()
    text = SCRIPT.read_text()
    assert 'mkdir -p "$dir/saves" "$dir/root/data"' in text
    assert "for shared in content art music web; do" in text  # the rest of the root is the repository's own
