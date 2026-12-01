// Time series: the record draws itself in red ink, warm and cold phases wash in,
// then the held-out decade is locked away behind a hatched vault.
export function create({svg, data, color, h}) {
  const line = h.points(svg.querySelector(".sv-series"));
  if (line.length < 2 || !data) return null;
  const ink = color("ink"), soft = color("soft"), red = color("red"), paper = color("card") || color("paper");
  const [v0, v1] = data.vault, zero = data.zero;
  const area = [[line[0][0], zero], ...line, [line.at(-1)[0], zero]];
  const labels = h.labels(svg);
  const captions = data.captions || ["Public Oceanic Niño Index measurements.",
    "Warm El Niño peaks. Cold La Niña troughs.",
    "The later years go into the vault.", "Estimate the held-out anomalies."];
  const timings = [[2600, 200], [1000, 400], [1100, 300], [600, 1100]];
  const beats = timings.map(([dur, hold], i) => ({dur, hold, caption: captions[i]}));
  return {beats, render(ctx, t, clock) {
    const pDraw = clock.p(0), pFill = clock.p(1), pVault = clock.p(2), pAsk = clock.p(3);
    ctx.lineJoin = ctx.lineCap = "round";
    ctx.strokeStyle = color("grid"); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(36, 14); ctx.lineTo(36, 170); ctx.lineTo(488, 170); ctx.stroke();
    ctx.strokeStyle = soft; ctx.globalAlpha = .5; ctx.beginPath(); ctx.moveTo(36, zero); ctx.lineTo(488, zero); ctx.stroke();
    ctx.globalAlpha = 1;
    if (pFill > 0) {  // phases wash in from the left
      const edge = 36 + 452 * h.ease(pFill);
      for (const [top, tone, alpha] of [[true, red, .16], [false, soft, .2]]) {
        ctx.save(); ctx.beginPath(); ctx.rect(0, top ? 0 : zero, edge, top ? zero : 200); ctx.clip();
        ctx.fillStyle = tone; ctx.globalAlpha = alpha;
        ctx.beginPath(); area.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.fill();
        ctx.restore();
      }
    }
    // The pen draws in red, then the ink settles to the neutral record colour.
    ctx.strokeStyle = pFill > 0 ? mix(red, ink, h.ease(pFill)) : red; ctx.lineWidth = pFill > 0 ? h.lerp(1.6, 1.2, pFill) : 1.6;
    const tip = h.trace(ctx, line, h.ease(pDraw));
    if (tip && pDraw < 1) { ctx.fillStyle = red; h.dot(ctx, tip[0], tip[1], 2.8); }
    if (pVault > 0) {  // the vault slides in from the right edge like a shutter
      const x = h.lerp(500, v0, h.out(pVault));
      ctx.fillStyle = paper; ctx.fillRect(x, 14, Math.max(0, v1 - v0), 156);
      ctx.strokeStyle = soft; ctx.lineWidth = 1; ctx.strokeRect(x, 14, Math.max(0, v1 - v0), 156);
      ctx.save(); ctx.beginPath(); ctx.rect(x, 14, v1 - v0, 156); ctx.clip();
      ctx.globalAlpha = .35; ctx.beginPath();
      for (let k = -150; k < v1 - v0; k += 12) { ctx.moveTo(x + k, 14); ctx.lineTo(x + k + 156, 170); }
      ctx.stroke(); ctx.restore();
    }
    for (const item of labels) {  // axis labels throughout; the vault's labels arrive with the question
      const inVault = item.x > v0 && item.x < v1 && item.y < 120;
      const scale = item.kind === "sv-big" ? h.lerp(1.6, 1, h.out(pAsk * 1.4)) : 1;
      h.label(ctx, item, color, inVault ? h.ease(pAsk * 1.4) : 1, scale);
    }
  }};
}

// Interpolate two CSS colours through the canvas (any CSS colour syntax).
const probe = document.createElement("canvas").getContext("2d");
const cache = new Map();
function rgb(c) {
  if (!cache.has(c)) { probe.fillStyle = "#000"; probe.fillStyle = c; probe.fillRect(0, 0, 1, 1); cache.set(c, probe.getImageData(0, 0, 1, 1).data); }
  return cache.get(c);
}
function mix(a, b, t) { const x = rgb(a), y = rgb(b); return `rgb(${[0, 1, 2].map(i => Math.round(x[i] + (y[i] - x[i]) * t)).join(",")})`; }
