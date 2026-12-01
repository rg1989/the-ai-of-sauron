// The turn reel (top centre, only in a fight: ui/initiative.js) and the action panel at the foot of the screen (ui/panel.js,
// docs/action-panel.md). What the strip says comes from ui/turns.js turnView; it shows the fight as it is being
// played (the shown state), so it never tells a result before the roll card and the hit have played. The panel is
// a control and reads the latest state (ui/panel-view.js panelView).
//
//   makeTurnbar({strip, bar, heroCard?, onEndTurn(seat), choice, onUse(seat, item)?, onHero(heroId)?, onSneak(seat, on)?,
//     tip?})
//     -> {strip(turnView | null), bar(panelView | null)}
//     choice: ui/attacks.js makeAttackChoice(); tip: ui/panel-tip.js makeTip (one on document.body by default)

import { makeInitiative } from "./initiative.js";
import { makePanel } from "./panel.js";
import { makeTip } from "./panel-tip.js";

export function makeTurnbar({
  strip,
  bar,
  heroCard = null,
  onEndTurn,
  choice,
  onUse = () => {},
  onHero = () => {},
  onSneak = () => {},
  tip = null,
}) {
  const panel = makePanel({
    root: bar,
    heroRoot: heroCard,
    choice,
    tip: tip || makeTip(document.body),
    onEndTurn,
    onUse,
    onHero,
    onSneak,
  });

  const renderStrip = makeInitiative(strip);

  return { strip: renderStrip, bar: panel.render };
}
