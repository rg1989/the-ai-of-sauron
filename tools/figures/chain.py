"""Tripo's chain for one figure: upload the painting, model (40 credits), rig check (free), rig (25), clips (10 a
clip), each step once (state.py). A step sent and not finished is waited for, never sent again; a done step whose
file is missing is fetched again for free; a failed step needs --again with new words (money.py).

    make(run, figure)     Stop when this figure stops; money.Refused when the whole command must stop
    step(run, who, state, key, path, body, cost=None, service=None) -> the step's record
                          one step under these rules (prop.py sends a prop's text-to-model with it); `who` has an
                          id and a name; cost and service default to the figure's step (prices.py, SERVICES)
"""

from dataclasses import dataclass

from tools.figures import ledger
from tools.figures.casting import Figure, presets
from tools.figures.deps import Deps
from tools.figures.money import Purse, second_try
from tools.figures.prices import CREDIT_USD, credits_text, step_credits
from tools.figures.state import load, save
from tools.figures.stop import Stop
from tools.figures.tripo import StillRunning, TaskFailed, Tripo, TripoError, kept_output, result_url

SERVICES = {
    "model": "Tripo v3 image-to-model",
    "rig-check": "Tripo v3 rig-check",
    "rig": "Tripo v3 rig",
    "clips": "Tripo v3 retarget",
}
FILES = {"model": "model", "rig": "rig", "clips": "rigged"}
# The biped skeleton of the pilot; every other rig type: the version the old project rigged its quadrupeds with.
RIG_MODEL = {"biped": "v3.0-20260909", "quadruped": "v2.5-20260210"}


@dataclass
class Run:
    deps: Deps
    world: str
    tripo: Tripo
    purse: Purse
    job: str  # "gothic cast (95 credits)"
    yes: str
    again: bool


def make(run: Run, figure: Figure) -> None:
    roots = run.deps.roots
    path = roots.state(run.world, figure.id)
    state = load(path)
    painting = roots.painting(run.world, figure.id)
    if "token" not in state and not painting.exists():
        raise Stop(f"{figure.id}: no painting ({painting}): paint {run.world} {figure.id} first.")
    if "start_balance" not in state:
        state["start_balance"] = run.tripo.balance()
        save(path, state)
    if "token" not in state:
        state["token"] = run.tripo.upload(painting)
        save(path, state)
        run.deps.say(f"  {figure.id}: painting uploaded ({state['token']})")
    model = step(run, figure, state, "model", "/generation/image-to-model", _model_body(state["token"]))
    check = step(run, figure, state, "rig-check", "/animations/rig-check", {"input": model["task_id"]})
    _judge(run, figure, check.get("output") or {})
    rig = step(run, figure, state, "rig", "/animations/rig", _rig_body(figure, model["task_id"]))
    clips = {"input": rig["task_id"], "animations": presets(figure), "animate_in_place": True, "out_format": "glb"}
    step(run, figure, state, "clips", "/animations/retarget", clips)
    run.deps.say(f"  {figure.id}: the chain is done: {roots.part(run.world, figure.id, 'rigged')}")


def _model_body(token: str) -> dict:
    return {
        "input": token,
        "model": "v3.1-20260211",
        "texture": True,
        "pbr": False,
        "texture_quality": "detailed",
        "face_limit": 20000,
        "orientation": "align_image",
    }


def _rig_body(figure: Figure, model_task: str) -> dict:
    body = {"input": model_task, "model": RIG_MODEL[figure.rig], "rig_type": figure.rig}
    if figure.rig == "biped":
        body["spec"] = "mixamo"
    body["out_format"] = "glb"
    return body


def _judge(run: Run, figure: Figure, output: dict) -> None:
    if not output.get("riggable"):
        raise Stop(
            f"{figure.id}: REFUSED: Tripo's rig check says it is not riggable ({output}). Nothing more is spent. "
            f"Paint it again once (paint {run.world} {figure.id} --again with the owner's words); a second refusal "
            "goes to the owner."
        )
    if output.get("rig_type") != figure.rig:
        raise Stop(
            f"{figure.id}: STOP: the rig check says rig type {output.get('rig_type')}, not {figure.rig} as the "
            "casting sheet says. Nothing more is spent."
        )


def _what(run: Run, figure: Figure, state: dict, key: str) -> str:
    tries = 1 + sum(1 for old in state.get("tries", []) if old.get("step") == key)
    return f"{figure.name} ({run.world}/{figure.id}), {key}, try {tries}"


def step(run: Run, figure, state: dict, key: str, path: str, body: dict, cost=None, service=None) -> dict:
    record = state.get(key)
    if record and record.get("done"):
        _fetch_missing(run, figure, key, record)
        run.deps.say(f"  {figure.id} {key}: done before (task {record['task_id']})")
        return record
    if record and record.get("failed"):
        second_try(record, run.yes, run.again, f"{figure.id} {key}")
        state.setdefault("tries", []).append({"step": key, **record})
        del state[key]
        record = None
    if record:
        run.deps.say(f"  {figure.id} {key}: sent before (task {record['task_id']}), not finished: waiting for it")
    else:
        record = _send(run, figure, state, key, path, body, cost, service)
    return _finish(run, figure, state, key, record)


def _send(run: Run, figure, state: dict, key: str, path: str, body: dict, cost=None, service=None) -> dict:
    roots = run.deps.roots
    cost = step_credits(key, figure) if cost is None else cost
    what = _what(run, figure, state, key)
    run.purse.take(cost, f"{figure.id} {key} ({cost} credits)")
    before = run.tripo.balance()
    expected = credits_text(cost) if cost else "free"
    ledger.add(roots.spend, ledger.Row(run.deps.now(), run.job, service or SERVICES[key], what, expected))
    record = {"before": before, "expected": cost, "yes": run.yes}
    try:
        record["task_id"] = run.tripo.send(path, body)
    except (TripoError, OSError, ValueError) as error:
        after = run.tripo.balance()
        record.update(failed=f"not sent: {str(error)[:200]}", after=after)
        state[key] = record
        save(roots.state(run.world, figure.id), state)
        ledger.settle(roots.spend, what, f"FAILED, not sent ({str(error)[:120]}); {_spent(before, after)}")
        raise Stop(f"{figure.id} {key}: Tripo refused the call: {error}. A second try needs --again.") from None
    state[key] = record
    save(roots.state(run.world, figure.id), state)
    run.deps.say(f"  {figure.id} {key}: sent (task {record['task_id']}, {expected})")
    return record


def _spent(before: float, after: float) -> str:
    used = before - after
    return f"{used:g} credits (balance {before:g} to {after:g}), ${used * CREDIT_USD:.2f}"


def _finish(run: Run, figure: Figure, state: dict, key: str, record: dict) -> dict:
    roots = run.deps.roots
    what = _what(run, figure, state, key)
    before = record.get("before", 0.0)
    try:
        task = run.tripo.wait(record["task_id"])
    except StillRunning as running:
        raise Stop(f"{figure.id} {key}: {running}. Run model again to wait for it (free, never sent again).") from None
    except TaskFailed as failed:
        after = run.tripo.balance()
        record.update(failed=failed.status, after=after)
        save(roots.state(run.world, figure.id), state)
        _settle(run, what, f"FAILED ({failed.status}); {_spent(before, after)}; task {record['task_id']}")
        raise Stop(
            f"{figure.id} {key}: Tripo's task ended {failed.status}. Nothing more is spent on {figure.id}; a second "
            "try needs --again with the owner's new words."
        ) from None
    after = run.tripo.balance()
    record.update(done=True, output=kept_output(task), credits=task.get("credits_consumed"), after=after)
    save(roots.state(run.world, figure.id), state)
    run.purse.correct(record.get("expected", 0), float(task.get("credits_consumed") or 0))
    real = f"{_spent(before, after)}; task {record['task_id']}"
    if key == "rig-check":
        output = record["output"]
        real += f"; {'riggable' if output.get('riggable') else 'NOT riggable'}, rig type {output.get('rig_type')}"
    _settle(run, what, real)
    if key in FILES:
        _download(run, figure, key, task)
    run.deps.say(f"  {figure.id} {key}: ok, {_spent(before, after)}")
    return record


def _settle(run: Run, what: str, real: str) -> None:
    """The real of this call's line; a call an earlier run sent (the lead's script) gets a line of its own."""
    spend = run.deps.roots.spend
    if not ledger.settle(spend, what, real):
        row = ledger.Row(run.deps.now(), run.job, "Tripo v3", f"{what} (sent by an earlier run)", "see that run")
        ledger.add(spend, row, real)


def _download(run: Run, figure: Figure, key: str, task: dict) -> None:
    out = run.deps.roots.part(run.world, figure.id, FILES[key])
    url = result_url(task)
    if not url:
        raise Stop(f"{figure.id} {key}: the task gave no file. Run model again to fetch it (free).")
    try:
        run.tripo.download(url, out)
    except OSError as error:
        raise Stop(f"{figure.id} {key}: the file could not be fetched ({error}); run model again (free).") from None
    run.deps.say(f"  {figure.id} {key}: {out} ({out.stat().st_size // 1024} KB)")


def _fetch_missing(run: Run, figure: Figure, key: str, record: dict) -> None:
    if key not in FILES or run.deps.roots.part(run.world, figure.id, FILES[key]).exists():
        return
    run.deps.say(f"  {figure.id} {key}: done, its file is missing: fetching it again (free)")
    _download(run, figure, key, run.tripo.task(record["task_id"]))
