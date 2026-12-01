"""Props from words: `"props"` of the casting sheet and `python -m tools.figures prop`: Tripo v3 text-to-model (30
credits) with the money rules of `model`, the raw file, the shrink (base colour only, centred with its pivot below,
meshopt, WebP 1024) to art/kit/models/made/, and the skins.json and items.json entries printed, never written. And a
figure's own pose and style. Tripo is the fake HTTP layer of fakes.py; gltf-transform a fake runner."""

import json
import shutil

import pytest
from fakes import SHEET, glb_bytes, rigged_doc

from tools.figures import casting
from tools.figures.casting import CastingError
from tools.figures.cli import main
from tools.figures.deps import Deps
from tools.figures.glb import read_json

YES = "Yes, make the stake"
STAKE = {"name": "ash stake", "prompt": "a short wooden stake, single object, plain background", "length": 0.3}
MIRROR = {"name": "hand mirror", "prompt": "a small silver hand mirror, single object, plain background"}
MODEL_URL = "https://files.example/task-1-text_to_model.glb"


class PropRunner:
    """gltf-transform center and optimize: each copies its input to its output."""

    def __init__(self):
        self.commands = []

    def __call__(self, command):
        self.commands.append(command)
        for verb in ("center", "optimize"):
            if verb in command:
                at = command.index(verb)
                shutil.copy(command[at + 1], command[at + 2])
        return 0, ""


def with_props(roots, props=None, **figure_rows):
    sheet = json.loads(json.dumps(SHEET))
    sheet["props"] = {"stake": STAKE, "mirror": MIRROR} if props is None else props
    sheet["figures"].update(figure_rows)
    roots.casting("vale").write_text(json.dumps(sheet))


def run(roots, web, *argv, runner=None, said=None):
    deps = Deps(
        roots=roots,
        web=web,
        env={"TRIPO_API_KEY": "k"},
        say=(said if said is not None else []).append,
        sleep=lambda _s: None,
        now=lambda: "2026-11-19 12:00",
        runner=runner or PropRunner(),
    )
    return main(list(argv), deps)


def prop(roots, web, *ids, yes=YES, cap="60", extra=(), runner=None, said=None):
    argv = ["prop", "vale", *ids, *extra]
    if yes is not None:
        argv += ["--yes", yes]
    if cap is not None:
        argv += ["--cap", cap]
    return run(roots, web, *argv, runner=runner, said=said)


def made(roots, pid="stake"):
    return roots.art / "kit" / "models" / "made" / f"{pid}.glb"


def spend_rows(roots):
    return [line for line in roots.spend.read_text().splitlines() if line.startswith("| 2026")]


def test_the_sheet_reads_props_and_refuses_a_wrong_one(roots):
    with_props(roots)
    sheet = casting.load(roots, "vale")
    assert sheet.props["stake"].prompt == STAKE["prompt"] and sheet.props["stake"].length == 0.3
    assert sheet.props["mirror"].length == 0.3  # the default
    with_props(roots, {"lord": STAKE, "bad": {"name": "x", "prompt": "", "length": -1}})
    with pytest.raises(CastingError) as error:
        casting.load(roots, "vale")
    assert "lord: it is a figure and a prop" in str(error.value)
    assert "bad: no prompt" in str(error.value) and "bad: length" in str(error.value)


def test_a_figure_may_give_its_own_pose_and_style(roots):
    wolf = dict(SHEET["figures"]["wolf"], pose="Pose: on all fours.", style="An animal study. ")
    with_props(roots, wolf=wolf)
    sheet = casting.load(roots, "vale")
    assert casting.prompt(sheet, sheet.figures["wolf"]) == "An animal study. A grey wolf. Pose: on all fours."
    assert casting.prompt(sheet, sheet.figures["lord"]) == SHEET["style"] + "A pale lord. " + SHEET["pose"]


def test_a_prop_is_one_text_to_model_call_its_raw_file_and_its_state(roots, web):
    with_props(roots)
    web.files[MODEL_URL] = glb_bytes(rigged_doc(clips=(), bones=()))
    assert prop(roots, web, "stake") == 0
    sent = web.sent("/generation/text-to-model")
    assert len(sent) == 1
    assert json.loads(sent[0][3]) == {
        "prompt": STAKE["prompt"],
        "model": "v3.1-20260211",
        "texture": True,
        "pbr": False,
        "texture_quality": "detailed",
        "face_limit": 20000,
    }
    assert roots.part("vale", "stake", "model").read_bytes() == web.files[MODEL_URL]
    state = json.loads(roots.state("vale", "stake").read_text())
    assert state["model"]["done"] and state["model"]["yes"] == YES
    row = spend_rows(roots)[-1]
    assert "| Tripo v3 text-to-model | ash stake (vale/stake), model, try 1 | 30 credits, $0.30 |" in row
    assert row.endswith("30 credits (balance 1000 to 970), $0.30; task task-1-text_to_model |")


def test_a_prop_is_shrunk_as_the_pie_was_into_the_made_pack(roots, web):
    with_props(roots)
    web.files[MODEL_URL] = glb_bytes(rigged_doc(clips=(), bones=()))
    runner = PropRunner()
    assert prop(roots, web, "stake", runner=runner) == 0
    center, optimize = runner.commands
    assert center[:4] == ["npx", "--yes", "@gltf-transform/cli@4.5.1", "center"]
    assert center[-2:] == ["--pivot", "below"]
    assert optimize[3] == "optimize"
    assert optimize[-6:] == ["--compress", "meshopt", "--texture-compress", "webp", "--texture-size", "1024"]
    material = read_json(made(roots))["materials"][0]
    assert "normalTexture" not in material
    assert "metallicRoughnessTexture" not in material["pbrMetallicRoughness"]


def test_it_prints_the_skin_and_item_entries_and_writes_neither(roots, web):
    with_props(roots)
    web.files[MODEL_URL] = glb_bytes(rigged_doc(clips=(), bones=()))
    before = sorted(p.name for p in (roots.content / "catalog").iterdir())
    said = []
    assert prop(roots, web, "stake", said=said) == 0
    skin = next(line for line in said if "skins.json" in line)
    item = next(line for line in said if "items.json" in line)
    assert json.loads("{" + skin.split("skins.json", 1)[1].strip() + "}")["stake"] == {
        "model": "made/stake.glb",
        "length": 0.3,
        "grip": 0.5,
        "rest": "forward",
        "hand": "right",
    }
    entry = json.loads("{" + item.split("items.json", 1)[1].strip() + "}")["stake"]
    assert entry["name"] == "ash stake" and entry["skin"] == "stake" and entry["slot"] == "hand"
    assert sorted(p.name for p in (roots.content / "catalog").iterdir()) == before


def test_a_made_prop_is_never_sent_again_and_a_lost_shrink_is_made_for_free(roots, web):
    with_props(roots)
    web.files[MODEL_URL] = glb_bytes(rigged_doc(clips=(), bones=()))
    assert prop(roots, web, "stake") == 0
    made(roots).unlink()
    calls = len(web.calls)
    assert prop(roots, web, "stake") == 0
    assert web.sent("/generation/text-to-model") == web.sent("/generation/text-to-model")[:1]
    assert made(roots).exists()
    assert all(call[1] != "/generation/text-to-model" for call in web.calls[calls:])


def test_no_yes_no_cap_or_a_cap_below_the_price_sends_nothing(roots, web):
    with_props(roots)
    assert prop(roots, web, "stake", yes=None) == 2
    assert prop(roots, web, "stake", cap=None) == 2
    assert prop(roots, web, "stake", cap="20") == 2
    assert web.sent("/generation/text-to-model") == []


def test_a_failed_prop_needs_again_and_new_words(roots, web):
    with_props(roots)
    web.fail.add("text_to_model")
    assert prop(roots, web, "stake") == 1
    assert "FAILED" in spend_rows(roots)[-1]
    web.fail.clear()
    assert prop(roots, web, "stake") == 2
    assert prop(roots, web, "stake", extra=("--again",)) == 2
    assert len(web.sent("/generation/text-to-model")) == 1
    web.files["https://files.example/task-2-text_to_model.glb"] = glb_bytes(rigged_doc(clips=(), bones=()))
    assert prop(roots, web, "stake", yes="Yes, once more", extra=("--again",)) == 0
    assert "try 2" in spend_rows(roots)[-1]


def test_plan_lists_the_props_with_their_price(roots, web):
    with_props(roots)
    said = []
    assert run(roots, web, "plan", "vale", said=said) == 0
    assert web.calls == []
    stake = next(line for line in said if line.strip().startswith("stake"))
    assert "prop" in stake and "no model yet" in stake and "30 credits, $0.30" in stake
    assert "2 props" in said[0]
    assert "315 credits" in said[-1]  # the figures' 95 + 85 + 75 and two props of 30


def test_a_prop_id_is_refused_by_paint_and_model(roots, web):
    with_props(roots)
    assert run(roots, web, "model", "vale", "stake", "--yes", YES, "--cap", "90") == 2
    assert web.calls == []
