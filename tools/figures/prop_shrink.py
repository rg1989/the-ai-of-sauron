"""A prop's raw Tripo file shrunk as the pie was (docs/notes/pie.md, "colour-only 1024 webp meshopt"): only the base
colour map kept (metalness 0, roughness 0.85), `gltf-transform center --pivot below` (its bottom on y = 0, its
middle on the y axis), then `optimize --compress meshopt --texture-compress webp --texture-size 1024`. A prop has no
skin, so the optimize is the plain one. Free.

    shrink_prop(deps, raw, out)       Stop when gltf-transform fails (nothing is written)
"""

import shutil
import tempfile
from pathlib import Path

from tools.figures.glb import colour_only, read_json, with_json
from tools.figures.shrink import GLTF_TRANSFORM, OPTIONS, TRIES
from tools.figures.stop import Stop


def shrink_prop(deps, raw: Path, out: Path) -> None:
    if not raw.exists():
        raise Stop(f"no raw model ({raw}): run prop again to fetch it (free).")
    with tempfile.TemporaryDirectory() as tmp:
        src, mid, dst = Path(tmp) / "in.glb", Path(tmp) / "mid.glb", Path(tmp) / "out.glb"
        src.write_bytes(with_json(raw.read_bytes(), colour_only(read_json(raw))))
        _run(deps, [*GLTF_TRANSFORM, "center", str(src), str(mid), "--pivot", "below"], mid)
        _run(deps, [*GLTF_TRANSFORM, "optimize", str(mid), str(dst), *OPTIONS], dst)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(dst, out)
    deps.say(f"  shrunk {raw.stat().st_size / 1e6:.1f} MB -> {out.stat().st_size // 1024} KB, {out}")


def _run(deps, command: list[str], made: Path) -> None:
    error = ""
    for _ in range(TRIES):
        code, error = deps.runner(command)
        if code == 0 and made.exists():
            return
    raise Stop(f"gltf-transform {command[len(GLTF_TRANSFORM)]} failed: {error}")
