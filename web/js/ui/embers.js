// Embers over the menu backdrop (docs/SPEC.md 5b), as the old game had them (its web/js/menus/title.js embers):
// about 70 small glowing sparks that rise and sway; one that leaves the top comes back at the bottom. While stopped
// (the game is played, or the tab is hidden: web/js/ui/backdrop.js) no frame is asked for at all.
//
//   EMBERS                      how many sparks
//   makeEmbers(canvas, {frame, cancel, random, size() -> [w, h], ratio}?) -> {run(on), running(), sparks()}

export const EMBERS = 70;

function spawn(random, [width, height], ratio, y) {
  return {
    x: random() * width,
    y: y === undefined ? height + 10 : y,
    r: (0.6 + random() * 1.8) * ratio,
    vy: (0.25 + random() * 0.7) * ratio,
    vx: (random() - 0.5) * 0.3,
    phase: random() * 6.28,
    life: 0.5 + random() * 0.5,
  };
}

function glow(spark, t, height) {
  const low = Math.max(0, Math.min(1, (spark.y / height) * 1.3));
  return low * spark.life * (0.6 + 0.4 * Math.sin(t / 200 + spark.phase));
}

const SPRITE_SIZE = 32;

function makeSprite() {
  const doc = globalThis.document;
  if (!doc || typeof doc.createElement !== "function") return null;
  const off = doc.createElement("canvas");
  if (!off || typeof off.getContext !== "function") return null;
  off.width = off.height = SPRITE_SIZE;
  const g = off.getContext("2d");
  if (!g || typeof g.createRadialGradient !== "function") return null;
  const half = SPRITE_SIZE / 2;
  const grad = g.createRadialGradient(half, half, 0, half, half, half);
  grad.addColorStop(0, "rgba(255,215,120,1)");
  grad.addColorStop(0.28, "rgba(255,155,65,0.85)");
  grad.addColorStop(0.6, "rgba(255,120,30,0.28)");
  grad.addColorStop(1, "rgba(255,100,20,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, SPRITE_SIZE, SPRITE_SIZE);
  return off;
}

function drawSpark(ctx, spark, alpha, ratio, sprite) {
  if (sprite && typeof ctx.drawImage === "function") {
    const size = Math.max(4, spark.r * 5.5);
    ctx.globalAlpha = alpha;
    ctx.drawImage(sprite, spark.x - size / 2, spark.y - size / 2, size, size);
    return;
  }
  ctx.beginPath();
  ctx.fillStyle = `rgba(255,${150 + Math.floor(spark.r * 20)},70,${alpha})`;
  ctx.shadowBlur = 10 * ratio;
  ctx.shadowColor = "rgba(255,140,40,.9)";
  ctx.arc(spark.x, spark.y, spark.r, 0, 6.283);
  ctx.fill();
}

function browserSize() {
  return [innerWidth * devicePixelRatio, innerHeight * devicePixelRatio];
}

export function makeEmbers(canvas, options = {}) {
  const {
    frame = (fn) => requestAnimationFrame(fn),
    cancel = (id) => cancelAnimationFrame(id),
    random = Math.random,
    size = browserSize,
    ratio = globalThis.devicePixelRatio || 1,
  } = options;
  const ctx = canvas.getContext("2d");
  const sprite = makeSprite();
  let area = size();
  let asked = null;
  [canvas.width, canvas.height] = area;
  const sparks = Array.from({ length: EMBERS }, () => spawn(random, area, ratio, random() * area[1]));

  function step(t) {
    asked = frame(step);
    const fresh = size();
    if (fresh[0] !== area[0] || fresh[1] !== area[1]) [canvas.width, canvas.height] = area = fresh;
    ctx.clearRect(0, 0, area[0], area[1]);
    for (const spark of sparks) {
      spark.y -= spark.vy;
      spark.x += spark.vx + Math.sin(t / 900 + spark.phase) * 0.35;
      if (spark.y < -10) Object.assign(spark, spawn(random, area, ratio));
      drawSpark(ctx, spark, glow(spark, t, area[1]), ratio, sprite);
    }
    if (sprite) ctx.globalAlpha = 1;
  }

  return {
    run(on) {
      if (on && asked === null) asked = frame(step);
      if (!on && asked !== null) {
        cancel(asked);
        asked = null;
      }
    },
    running: () => asked !== null,
    sparks: () => sparks,
  };
}
