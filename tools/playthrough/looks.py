"""Close looks of the fix round (docs/notes/fixes.md) inside a slice run: the hover light and its label on a figure,
a door, the old well and a pie on the ground; the camera keys; a figure out of sight inside a building. Each look is
a screenshot of one screen and a note in the report of what the page said.

    hover(play, label, who, figure=None, cell=None, h=0)   point at a figure (by id) or a square, shoot, note the label
    keys(play, who)                                         hold W, then E, and note how the view moved
    hidden(play, who, fid)                                  note whether the snapshot hides it and its plate shows
"""

import json
import time


def hover(play, label: str, who: str, figure: str | None = None, cell=None, h: float = 0) -> str:
    if figure is not None:
        play.eval(who, f"dm.pointFigure({json.dumps(figure)})")
    else:
        play.eval(who, f"dm.point({json.dumps(cell)}, {h})")
    time.sleep(1.5)  # the glow eases in and the far screen draws a few frames
    tip = play.eval(who, "dm.tip()")
    play.shot(f"hover-{label}", who)
    play.notes.append(f"hover {label} on the {who} screen: the label reads {tip!r}")
    play.eval(who, "dm.point(null)")
    return tip


def keys(play, who: str) -> None:
    view = "(() => { const v = dm.view(); return [v.x, v.y, v.yaw]; })()"
    before = play.eval(who, view)
    play.eval(who, "dm.key('w', true)")
    time.sleep(1.0)
    play.eval(who, "dm.key('w', false)")
    after_w = play.eval(who, view)
    play.eval(who, "dm.key('e', true)")
    time.sleep(1.2)
    play.eval(who, "dm.key('e', false)")
    after_e = play.eval(who, view)
    play.shot("keys-after-w-and-e", who)
    play.notes.append(
        f"camera keys on the {who} screen: view {before} -> W held 1 s {after_w} -> E held 1.2 s {after_e}"
    )


def hidden(play, who: str, fid: str) -> None:
    js = f"""(() => {{
      const f = dm.latest().figures.find((g) => g.id === {json.dumps(fid)});
      const plate = document.querySelector('.fig-plate[data-id={fid}]');
      return {{inSnapshot: !!f, plate: plate ? plate.style.display : 'none', clip: dm.clipOf({json.dumps(fid)})}};
    }})()"""
    seen = play.eval(who, js)
    play.notes.append(f"{fid} on the {who} screen: {seen}")
