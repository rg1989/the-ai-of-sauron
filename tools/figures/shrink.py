"""`shrink <world> <id...>`: the rigged raw file (art/kit/raw/<world>/<id>.rigged.glb) to the board's file
(art/models/<world>/<id>.rigged.glb), as the old rig_models.py shrank a rigged file: only the base colour map, then
gltf-transform optimize (meshopt, a 1024 WebP colour) with nothing that breaks a skin (no simplify, join, flatten
or instance). No `center`: the board stands a model on its feet and over its hips itself (web/js/board/figures/
models.js). The result must keep every bone and clip of the raw file, or nothing is written. Free.

    run_shrink(deps, world, ids) -> exit code
    run_command(command) -> (exit code, the tail of stderr)    the real runner (deps.py)
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from tools.figures import casting
from tools.figures.glb import clip_names, colour_only, joints, read_json, with_json
from tools.figures.stop import Stop

GLTF_TRANSFORM = ["npx", "--yes", "@gltf-transform/cli@4.5.1"]  # not a project dependency, not on PATH
OPTIONS = ["--compress", "meshopt", "--texture-compress", "webp", "--texture-size", "1024"]
SKIN_SAFE = ["--simplify", "false", "--join", "false", "--flatten", "false", "--instance", "false"]
TRIES = 2  # npx sometimes trips over its own cache lock when it is busy


def run_command(command: list[str]) -> tuple[int, str]:
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    return done.returncode, (done.stderr or "").strip()[-400:]


def run_shrink(deps, world: str, ids: list[str]) -> int:
    figures = casting.pick(casting.load(deps.roots, world), ids)
    code = 0
    for figure in figures:
        try:
            _shrink_one(deps, world, figure.id)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    return code


def _shrink_one(deps, world: str, fid: str) -> None:
    raw = deps.roots.part(world, fid, "rigged")
    if not raw.exists():
        raise Stop(f"{fid}: no rigged file ({raw}): run model {world} {fid} first.")
    out = deps.roots.shrunk(world, fid)
    raw_doc = read_json(raw)
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.glb", Path(tmp) / "out.glb"
        src.write_bytes(with_json(raw.read_bytes(), colour_only(read_json(raw))))
        _optimize(deps, src, dst)
        problems = _lost(raw_doc, read_json(dst))
        if problems:
            raise Stop(f"{fid}: the shrunk file {'; '.join(problems)}. Nothing was written.")
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(dst, out)
    clips = ", ".join(clip_names(raw_doc))
    deps.say(
        f"  {fid}: shrunk {raw.stat().st_size / 1e6:.1f} MB -> {out.stat().st_size // 1024} KB, {out} "
        f"(clips {clips}; {len(joints(raw_doc))} bones)"
    )


def _optimize(deps, src: Path, dst: Path) -> None:
    command = [*GLTF_TRANSFORM, "optimize", str(src), str(dst), *OPTIONS, *SKIN_SAFE]
    error = ""
    for _ in range(TRIES):
        code, error = deps.runner(command)
        if code == 0 and dst.exists():
            return
    raise Stop(f"gltf-transform failed: {error}")


def _lost(raw: dict, out: dict) -> list[str]:
    problems = []
    if raw.get("skins") and not out.get("skins"):
        problems.append("lost its skeleton")
    missing_bones = sorted(set(joints(raw)) - set(joints(out)))
    if missing_bones and out.get("skins"):
        problems.append(f"lost the bones {', '.join(missing_bones[:6])}")
    missing_clips = [name for name in clip_names(raw) if name not in clip_names(out)]
    if missing_clips:
        problems.append(f"lost the clips {', '.join(missing_clips)}")
    return problems
