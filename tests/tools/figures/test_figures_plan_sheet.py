"""`plan` (every figure of the sheet, its steps done and the cost of the rest; free), `sheet` (the paintings side by
side for the owner), the casting sheet itself and the spend file's table."""

import json

import pytest
from fakes import SHEET, painted

from tools.figures import casting, ledger
from tools.figures.cli import main
from tools.figures.deps import Deps


def run(roots, *argv, web=None):
    said = []
    deps = Deps(roots=roots, web=web, env={}, say=said.append, sleep=lambda _s: None, now=lambda: "x")
    return main(list(argv), deps), "\n".join(said)


def test_plan_shows_each_figure_its_steps_and_what_the_rest_costs(roots, web):
    painted(roots, "vale", "lord")
    painted(roots, "vale", "ilona")
    state = {"start_balance": 1295.0, "token": "t", "model": {"task_id": "c635", "before": 1295.0, "expected": 40}}
    roots.state("vale", "ilona").write_text(json.dumps(state))
    code, text = run(roots, "plan", "vale", web=web)
    assert code == 0
    assert web.calls == []  # free: not even a balance read
    lines = text.splitlines()
    lord = next(line for line in lines if line.strip().startswith("lord"))
    assert "painted" in lord and "95 credits" in lord
    ilona = next(line for line in lines if line.strip().startswith("ilona"))
    assert "model sent, not finished" in ilona and "45 credits" in ilona  # rig 25, two clips 20; the model is paid
    wolf = next(line for line in lines if line.strip().startswith("wolf"))
    assert "not painted" in wolf and "$0.06" in wolf and "75 credits" in wolf
    assert "1 picture" in text and "215 credits" in text


def test_plan_names_the_free_steps_left(roots):
    path = roots.shrunk("vale", "lord")
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x")
    painted(roots, "vale", "lord")
    done = {"task_id": "a", "done": True, "output": {}}
    state = {"model": done, "rig-check": done, "rig": done, "clips": done}
    roots.state("vale", "lord").write_text(json.dumps(state))
    _, text = run(roots, "plan", "vale")
    lord = next(line for line in text.splitlines() if line.strip().startswith("lord"))
    assert "shrunk" in lord and "adopt" in lord
    book = json.loads(roots.catalog().read_text())
    book["vale/lord"] = {"looks": "LOOK AT THE MODEL AND WRITE THIS"}
    roots.catalog().write_text(json.dumps(book))
    _, text = run(roots, "plan", "vale")
    assert "looks to write" in text


def test_the_sheet_page_shows_the_paintings_side_by_side(roots):
    painted(roots, "vale", "lord")
    code, text = run(roots, "sheet", "vale")
    assert code == 0
    page = roots.sheet("vale").read_text()
    assert page.count("<figure") == 3
    assert "the lord" in page and "A pale lord." in page
    assert 'src="../../../art/kit/raw/vale/lord.jpg"' in page
    assert "not painted" in page
    assert str(roots.sheet("vale")) in text


def test_the_casting_sheet_is_checked_when_it_loads(roots):
    sheet = casting.load(roots, "vale")
    assert sheet.figures["lord"].size == "medium" and sheet.figures["lord"].tall == 1.0
    assert casting.presets(sheet.figures["lord"]) == ["preset:idle", "preset:walk", "preset:slash"]
    assert casting.presets(sheet.figures["wolf"]) == ["preset:quadruped:walk"]
    bad = json.loads(json.dumps(SHEET))
    bad["figures"]["wolf"]["clips"] = ["idle", "walk"]
    bad["figures"]["lord"]["rig"] = "octopod"
    (roots.content / "worlds" / "vale" / "casting.json").write_text(json.dumps(bad))
    with pytest.raises(casting.CastingError) as error:
        casting.load(roots, "vale")
    assert "octopod" in str(error.value) and "quadruped" in str(error.value)


def test_an_unknown_world_or_figure_is_a_plain_sentence(roots):
    code, text = run(roots, "plan", "nowhere")
    assert code != 0 and "casting.json" in text
    code, text = run(roots, "shrink", "vale", "count")
    assert code != 0 and "count" in text


def test_the_spend_table_starts_after_prose_and_continues_a_table(tmp_path):
    spend = tmp_path / "spend.md"
    spend.write_text("# Spend\n\n**This job: $1.00.**\n")
    ledger.add(spend, ledger.Row("t1", "job (cap)", "svc", "first", "$0.06"))
    ledger.add(spend, ledger.Row("t2", "job (cap)", "svc", "second", "$0.06"))
    text = spend.read_text()
    assert text.count("| when | job (cap) | service | what | expected | real |") == 1
    assert text.splitlines()[-2:] == [
        "| t1 | job (cap) | svc | first | $0.06 | |",
        "| t2 | job (cap) | svc | second | $0.06 | |",
    ]
    assert ledger.settle(spend, "first", "about $0.06")
    assert "| t1 | job (cap) | svc | first | $0.06 | about $0.06 |" in spend.read_text()
    assert not ledger.settle(spend, "first", "again")  # a filled real is never written over
    assert not ledger.settle(spend, "third", "x")


def test_a_pipe_in_the_text_does_not_break_the_table(tmp_path):
    spend = tmp_path / "spend.md"
    spend.write_text("")
    ledger.add(spend, ledger.Row("t", "a | b", "svc", "w", "e"))
    assert spend.read_text().splitlines()[-1] == "| t | a / b | svc | w | e | |"
