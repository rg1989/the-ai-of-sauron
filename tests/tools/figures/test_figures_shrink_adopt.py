"""`shrink` (the rigged raw file to art/models/, its skeleton and clips kept) and `adopt` (the catalogue entry read
from the shrunk file). gltf-transform is a fake runner: no npx, no network."""

import json
import shutil

from fakes import MIXAMO, glb_bytes, rigged_doc

from tools.figures.cli import main
from tools.figures.deps import Deps
from tools.figures.glb import read_json

PLACEHOLDER = "LOOK AT THE MODEL AND WRITE THIS"


class FakeRunner:
    """gltf-transform: copies its input to its output, or does what `change` does to the JSON on the way."""

    def __init__(self, change=None):
        self.commands = []
        self.change = change

    def __call__(self, command):
        self.commands.append(command)
        src, dst = command[command.index("optimize") + 1], command[command.index("optimize") + 2]
        doc = read_json(src)
        if self.change:
            self.change(doc)
        with open(dst, "wb") as f:
            f.write(glb_bytes(doc))
        return 0, ""


def run(roots, *argv, runner=None, said=None):
    lines = [] if said is None else said
    deps = Deps(
        roots=roots,
        web=None,
        env={},
        say=lines.append,
        sleep=lambda _s: None,
        now=lambda: "x",
        runner=runner or FakeRunner(),
    )
    return main(list(argv), deps)


def rigged(roots, fid="lord", doc=None):
    path = roots.part("vale", fid, "rigged")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(glb_bytes(doc or rigged_doc()))
    return path


def catalog(roots):
    return json.loads(roots.catalog().read_text())


def test_shrink_keeps_only_the_colour_map_and_runs_a_skin_safe_optimize(roots):
    rigged(roots)
    runner = FakeRunner()
    assert run(roots, "shrink", "vale", "lord", runner=runner) == 0
    out = roots.shrunk("vale", "lord")
    doc = read_json(out)
    material = doc["materials"][0]
    assert "normalTexture" not in material
    assert "metallicRoughnessTexture" not in material["pbrMetallicRoughness"]
    assert material["pbrMetallicRoughness"]["baseColorTexture"] == {"index": 0}
    command = runner.commands[0]
    assert command[:3] == ["npx", "--yes", "@gltf-transform/cli@4.5.1"]
    for flag in (
        "--compress meshopt",
        "--texture-compress webp",
        "--texture-size 1024",
        "--simplify false",
        "--join false",
        "--flatten false",
    ):
        assert flag in " ".join(command)


def test_shrink_fails_when_the_result_lost_its_clips_or_bones(roots):
    rigged(roots)
    said = []
    lose_clips = FakeRunner(change=lambda doc: doc.update(animations=doc["animations"][:1]))
    assert run(roots, "shrink", "vale", "lord", runner=lose_clips, said=said) != 0
    assert any("slash" in line for line in said)
    assert not roots.shrunk("vale", "lord").exists()
    lose_skin = FakeRunner(change=lambda doc: doc.pop("skins"))
    assert run(roots, "shrink", "vale", "lord", runner=lose_skin, said=said) != 0
    assert any("skeleton" in line for line in said)


def test_shrink_without_a_rigged_file_says_so(roots):
    said = []
    assert run(roots, "shrink", "vale", "lord", said=said) != 0
    assert any("model vale lord" in line for line in said)


def shrunk(roots, fid="lord", doc=None):
    path = roots.shrunk("vale", fid)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(glb_bytes(doc or rigged_doc()))


def test_adopt_writes_the_entry_from_the_file_and_the_sheet(roots):
    shrunk(roots)
    assert run(roots, "adopt", "vale", "lord") == 0
    entry = catalog(roots)["vale/lord"]
    assert entry == {
        "file": "art/models/vale/lord.rigged.glb",
        "front": 270,
        "size": "medium",
        "tall": 1.0,
        "moves": "walk",
        "clips": ["idle", "walk", "attack"],
        "bones": {
            "right": "mixamorig:RightHand",
            "left": "mixamorig:LeftHand",
            "head": "mixamorig:Head",
            "back": "mixamorig:Spine2",
        },
        "looks": PLACEHOLDER,
    }
    assert catalog(roots)["old/roman"] == {"file": "x", "looks": "a man"}
    assert roots.catalog().read_text().endswith("}\n")


def test_adopt_lists_only_the_roles_the_file_has(roots):
    shrunk(roots, "ilona", rigged_doc(clips=("idle", "walk")))
    run(roots, "adopt", "vale", "ilona")
    entry = catalog(roots)["vale/ilona"]
    assert entry["clips"] == ["idle", "walk"] and entry["tall"] == 0.95


def test_adopt_never_overwrites_written_looks_or_a_tuned_front(roots):
    shrunk(roots)
    run(roots, "adopt", "vale", "lord")
    book = catalog(roots)
    book["vale/lord"].update(looks="a pale lord in a red coat", front=265, hide=[{"what": "x"}])
    roots.catalog().write_text(json.dumps(book, indent=1) + "\n")
    assert run(roots, "adopt", "vale", "lord") == 0
    entry = catalog(roots)["vale/lord"]
    assert entry["looks"] == "a pale lord in a red coat"
    assert entry["front"] == 265 and entry["hide"] == [{"what": "x"}]


def test_adopt_fails_plainly_when_a_bone_is_missing(roots):
    shrunk(roots, doc=rigged_doc(bones=[b for b in MIXAMO if b != "mixamorig:LeftHand"]))
    said = []
    assert run(roots, "adopt", "vale", "lord", said=said) != 0
    assert any("mixamorig:LeftHand" in line for line in said)
    assert "vale/lord" not in catalog(roots)


def test_adopt_without_a_shrunk_file_says_so(roots):
    said = []
    assert run(roots, "adopt", "vale", "lord", said=said) != 0
    assert any("shrink vale lord" in line for line in said)


def test_the_real_tool_runs_gltf_transform_through_npx(roots, monkeypatch):
    """The default runner is a plain subprocess; here it is replaced, so no npx runs in a test."""
    calls = []

    def fake_run(command, **_kw):
        calls.append(command)
        shutil.copy(command[command.index("optimize") + 1], command[command.index("optimize") + 2])

        class Done:
            returncode = 0
            stderr = ""

        return Done()

    monkeypatch.setattr("tools.figures.shrink.subprocess.run", fake_run)
    rigged(roots)
    deps = Deps(roots=roots, web=None, env={}, say=lambda _l: None, sleep=lambda _s: None, now=lambda: "x")
    assert main(["shrink", "vale", "lord"], deps) == 0
    assert calls and calls[0][0] == "npx"


HAND_MADE = """{
 "old/roman": {
  "file": "x",
  "clips": ["idle", "walk"],
  "looks": "a man"
 },
 "vale/lord": {
  "file": "old",
  "front": 265,
  "bones": {"right": "R"},
  "looks": "a pale lord"
 },
 "old/nina": {"file": "y", "looks": "a woman"}
}
"""


def test_adopt_changes_only_its_own_entry_and_keeps_the_rest_as_written(roots):
    shrunk(roots)
    shrunk(roots, "ilona", rigged_doc(clips=("idle", "walk")))
    roots.catalog().write_text(HAND_MADE)
    assert run(roots, "adopt", "vale", "lord", "ilona") == 0
    text = roots.catalog().read_text()
    assert text.startswith(
        '{\n "old/roman": {\n  "file": "x",\n  "clips": ["idle", "walk"],\n  "looks": "a man"\n },\n'
    )
    assert ' "old/nina": {"file": "y", "looks": "a woman"},\n' in text
    book = json.loads(text)
    assert list(book) == ["old/roman", "vale/lord", "old/nina", "vale/ilona"]
    assert book["vale/lord"]["front"] == 265 and book["vale/lord"]["looks"] == "a pale lord"
    assert book["vale/lord"]["bones"]["right"] == "mixamorig:RightHand"
    assert book["vale/ilona"]["looks"] == PLACEHOLDER
    assert text.endswith('  "looks": "LOOK AT THE MODEL AND WRITE THIS"\n }\n}\n')
