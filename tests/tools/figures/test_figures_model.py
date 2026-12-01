"""`python -m tools.figures model`: Tripo's chain (upload, model, rig check, rig, clips) for figures of a casting
sheet, with the money rules in code. Tripo is the fake HTTP layer of fakes.py."""

import json

from fakes import painted

from tools.figures.cli import main
from tools.figures.deps import Deps

YES = "Yes, model the lord"


def deps_of(roots, web, lines=None):
    said = [] if lines is None else lines
    return Deps(
        roots=roots,
        web=web,
        env={"TRIPO_API_KEY": "k"},
        say=said.append,
        sleep=lambda _s: None,
        now=lambda: "2026-11-19 12:00",
    )


def model(roots, web, *ids, yes=YES, cap="200", extra=(), said=None):
    argv = ["model", "vale", *ids, *extra]
    if yes is not None:
        argv += ["--yes", yes]
    if cap is not None:
        argv += ["--cap", cap]
    return main(argv, deps_of(roots, web, said))


def state_of(roots, fid):
    return json.loads(roots.state("vale", fid).read_text())


def spend_rows(roots):
    return [line for line in roots.spend.read_text().splitlines() if line.startswith("| 2026")]


def test_a_whole_chain_makes_the_three_files_and_a_state_file_of_tripo_figure(roots, web):
    painted(roots, "vale", "lord")
    assert model(roots, web, "lord") == 0
    raw = roots.raw("vale")
    assert (raw / "lord.model.glb").read_bytes().startswith(b"glb of task-1")
    assert (raw / "lord.rig.glb").read_bytes().startswith(b"glb of task-3")
    assert (raw / "lord.rigged.glb").read_bytes().startswith(b"glb of task-4")
    state = state_of(roots, "lord")
    assert state["start_balance"] == 1000.0
    assert state["token"] == "file_token_1"
    for key, credits in (("model", 40), ("rig-check", 0), ("rig", 25), ("clips", 30)):
        step = state[key]
        assert {"task_id", "before", "expected", "done", "output", "credits", "after"} <= set(step)
        assert step["done"] is True
        assert step["before"] - step["after"] == credits
    assert state["rig-check"]["output"] == {"riggable": True, "rig_type": "biped"}
    assert "model_url" not in state["model"]["output"]
    assert web.balance == 1000 - 95


def test_the_calls_carry_the_settings_of_the_design(roots, web):
    painted(roots, "vale", "lord")
    model(roots, web, "lord")
    body = json.loads(web.sent("/generation/image-to-model")[0][3])
    assert body == {
        "input": "file_token_1",
        "model": "v3.1-20260211",
        "texture": True,
        "pbr": False,
        "texture_quality": "detailed",
        "face_limit": 20000,
        "orientation": "align_image",
    }
    model_task = json.loads(web.sent("/animations/rig-check")[0][3])["input"]
    assert model_task == "task-1-image_to_model"
    rig = json.loads(web.sent("/animations/rig")[0][3])
    assert rig == {
        "input": model_task,
        "model": "v3.0-20260909",
        "rig_type": "biped",
        "spec": "mixamo",
        "out_format": "glb",
    }
    clips = json.loads(web.sent("/animations/retarget")[0][3])
    assert clips == {
        "input": "task-3-animate_rig",
        "animations": ["preset:idle", "preset:walk", "preset:slash"],
        "animate_in_place": True,
        "out_format": "glb",
    }
    upload = web.sent("/files")[0]
    assert upload[2]["Content-Type"].startswith("multipart/form-data; boundary=")
    assert b'name="file"' in upload[3] and b"Content-Type: image/jpeg" in upload[3]


def test_a_quadruped_gets_no_mixamo_spec_and_its_one_walk(roots, web):
    painted(roots, "vale", "wolf")
    web.outputs["animate_rig_check"] = {"riggable": True, "rig_type": "quadruped"}
    assert model(roots, web, "wolf") == 0
    rig = json.loads(web.sent("/animations/rig")[0][3])
    assert rig["rig_type"] == "quadruped" and "spec" not in rig
    clips = json.loads(web.sent("/animations/retarget")[0][3])
    assert clips["animations"] == ["preset:quadruped:walk"]


def test_a_refused_rig_check_spends_nothing_more(roots, web):
    painted(roots, "vale", "lord")
    web.outputs["animate_rig_check"] = {"riggable": False}
    said = []
    assert model(roots, web, "lord", said=said) != 0
    assert web.sent("/animations/rig") == [] and web.sent("/animations/retarget") == []
    assert any("not riggable" in line and "Nothing more is spent" in line for line in said)
    assert web.balance == 1000 - 40
    again = model(roots, web, "lord", said=said)  # a second run stops at the same place, sending nothing
    assert again != 0 and len(web.sent("/generation/image-to-model")) == 1
    assert len(web.sent("/animations/rig-check")) == 1


def test_a_rig_type_other_than_the_sheets_stops_too(roots, web):
    painted(roots, "vale", "lord")
    web.outputs["animate_rig_check"] = {"riggable": True, "rig_type": "quadruped"}
    said = []
    assert model(roots, web, "lord", said=said) != 0
    assert web.sent("/animations/rig") == []
    assert any("quadruped" in line and "biped" in line for line in said)


def test_a_step_sent_and_not_finished_is_waited_for_and_never_sent_again(roots, web):
    painted(roots, "vale", "ilona")
    state = {
        "start_balance": 1295.0,
        "token": "file_32f8",
        "model": {"task_id": "c635", "before": 1295.0, "expected": 40},
    }
    roots.state("vale", "ilona").write_text(json.dumps(state, indent=1))  # as tripo_figure.py leaves it
    web.add_task("c635", "image_to_model")
    web.polls["image_to_model"] = ["running", "running", "success"]
    assert model(roots, web, "ilona") == 0
    assert web.sent("/files") == []
    assert web.sent("/generation/image-to-model") == []
    after = state_of(roots, "ilona")
    assert after["model"]["task_id"] == "c635" and after["model"]["done"] is True
    assert after["start_balance"] == 1295.0 and after["token"] == "file_32f8"
    assert json.loads(web.sent("/animations/rig-check")[0][3])["input"] == "c635"
    assert json.loads(web.sent("/animations/retarget")[0][3])["animations"] == ["preset:idle", "preset:walk"]


def test_the_finished_pilot_of_tripo_figure_costs_nothing(roots, web):
    painted(roots, "vale", "lord")
    done = {"done": True, "output": {}, "before": 1.0, "after": 1.0, "expected": 0, "credits": 0}
    state = {
        "start_balance": 1390.0,
        "token": "file_02aa",
        "model": {"task_id": "a", **done},
        "rig-check": {"task_id": "b", **done, "output": {"riggable": True, "rig_type": "biped"}},
        "rig": {"task_id": "c", **done},
        "clips": {"task_id": "d", **done},
    }
    roots.state("vale", "lord").write_text(json.dumps(state, indent=1))
    for part in ("model", "rig", "rigged"):
        roots.part("vale", "lord", part).write_bytes(b"kept")
    assert model(roots, web, "lord") == 0
    assert [c for c in web.calls if c[0] == "POST"] == []
    assert spend_rows(roots) == []


def test_a_done_step_whose_file_is_missing_is_fetched_again_for_free(roots, web):
    painted(roots, "vale", "lord")
    model(roots, web, "lord")
    roots.part("vale", "lord", "rig").unlink()
    posts = len([c for c in web.calls if c[0] == "POST"])
    assert model(roots, web, "lord") == 0
    assert roots.part("vale", "lord", "rig").exists()
    assert len([c for c in web.calls if c[0] == "POST"]) == posts


def test_the_cap_stops_before_a_call_that_would_pass_it(roots, web):
    painted(roots, "vale", "lord")
    said = []
    assert model(roots, web, "lord", cap="70", said=said) != 0
    assert len(web.sent("/generation/image-to-model")) == 1
    assert len(web.sent("/animations/rig")) == 1  # 40 + 25 is 65; with the clips 95 would pass 70
    assert web.sent("/animations/retarget") == []
    assert any("cap" in line for line in said)
    assert "clips" not in state_of(roots, "lord")


def test_a_cap_in_dollars_is_counted_in_credits(roots, web):
    painted(roots, "vale", "lord")
    assert model(roots, web, "lord", cap="$0.50") != 0
    assert web.sent("/animations/retarget") == []
    assert len(web.sent("/animations/rig")) == 0  # 40 + 25 is 65 credits, over $0.50
    assert model(roots, web, "lord", cap="$0.95") == 0


def test_no_yes_or_no_cap_is_refused_before_any_call(roots, web):
    painted(roots, "vale", "lord")
    said = []
    assert model(roots, web, "lord", yes=None, said=said) != 0
    assert model(roots, web, "lord", yes="  ", said=said) != 0
    assert model(roots, web, "lord", cap=None, said=said) != 0
    assert web.calls == []
    assert any("--yes" in line for line in said) and any("--cap" in line for line in said)


def test_each_paid_call_has_its_spend_line_before_it_and_its_real_after(roots, web):
    painted(roots, "vale", "lord")
    seen = {}
    web.on_send = lambda path, _body: seen.setdefault(path, spend_rows(roots)[-1])
    model(roots, web, "lord", extra=("--job", "gothic cast"))
    assert seen["/generation/image-to-model"].endswith("| 40 credits, $0.40 | |")
    assert "gothic cast (200 credits)" in seen["/generation/image-to-model"]
    rows = spend_rows(roots)
    assert len(rows) == 4
    assert "Tripo v3 image-to-model" in rows[0] and "the lord (vale/lord), model, try 1" in rows[0]
    assert rows[0].endswith("| 40 credits (balance 1000 to 960), $0.40; task task-1-image_to_model |")
    assert "rig-check" in rows[1] and "riggable, rig type biped" in rows[1]
    assert rows[3].endswith("| 30 credits (balance 935 to 905), $0.30; task task-4-animate_retarget |")
    text = roots.spend.read_text()
    assert text.count("| when | job (cap) | service | what | expected | real |") == 1


def test_a_failed_step_needs_again_with_new_words(roots, web):
    painted(roots, "vale", "lord")
    web.fail.add("animate_rig")
    said = []
    assert model(roots, web, "lord", said=said) != 0
    assert state_of(roots, "lord")["rig"]["failed"] == "failed"
    assert "FAILED" in spend_rows(roots)[-1]
    web.fail.clear()
    assert model(roots, web, "lord", said=said) != 0  # no --again
    assert model(roots, web, "lord", extra=("--again",), said=said) != 0  # the same words as the failed try
    assert len(web.sent("/animations/rig")) == 1
    assert any("--again" in line for line in said) and any("new words" in line for line in said)
    assert model(roots, web, "lord", yes="Yes, try the rig again", extra=("--again",)) == 0
    assert len(web.sent("/animations/rig")) == 2
    state = state_of(roots, "lord")
    assert state["rig"]["done"] is True and state["tries"][0]["step"] == "rig"
    assert "the lord (vale/lord), rig, try 2" in spend_rows(roots)[-2]


def test_no_painting_no_model(roots, web):
    said = []
    assert model(roots, web, "lord", said=said) != 0
    assert [c for c in web.calls if c[0] == "POST"] == []
    assert any("paint" in line for line in said)


def test_it_says_what_it_will_cost_before_it_spends(roots, web):
    painted(roots, "vale", "lord")
    painted(roots, "vale", "ilona")
    said = []
    seen = []
    web.on_send = lambda _path, _body: seen.append(len(said))
    model(roots, web, "lord", "ilona", said=said)
    before = said[: seen[0]]
    assert any("180 credits" in line for line in before)  # 95 for the lord, 85 for Ilona


def test_a_task_that_never_ends_stays_sent_and_is_waited_for_next_time(roots, web):
    painted(roots, "vale", "lord")
    web.polls["image_to_model"] = ["running"] * 400  # longer than the tool waits in one run
    said = []
    assert model(roots, web, "lord", said=said) != 0
    record = state_of(roots, "lord")["model"]
    assert "failed" not in record and "done" not in record
    assert any("still running" in line for line in said)
    web.polls["image_to_model"] = []
    assert model(roots, web, "lord") == 0
    assert len(web.sent("/generation/image-to-model")) == 1


def test_a_dead_link_leaves_the_step_paid_and_its_line_filled(roots, web):
    painted(roots, "vale", "lord")
    web.lost.add("https://files.example/task-1-image_to_model.glb")
    said = []
    assert model(roots, web, "lord", said=said) != 0
    assert state_of(roots, "lord")["model"]["done"] is True
    assert spend_rows(roots)[0].endswith("task task-1-image_to_model |")
    assert any("could not be fetched" in line for line in said)
