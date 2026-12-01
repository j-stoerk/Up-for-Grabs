// Law story: data → textbook theory misses → black box fits → noise floor → the best law in red ink.
export function create({svg, data, color, h, loop}) {
  const obs = h.circles(svg, ".observation");
  if (!obs.length) return null;
  const dots = !!data?.dots;
  const law = dots ? h.circles(svg, ".law-dot") : h.points(svg.querySelector(".law-line"));
  const theory = dots ? h.circles(svg, ".theory-dot") : h.points(svg.querySelector(".theory-curve"));
  const model = dots ? h.circles(svg, ".model-dot") : h.points(svg.querySelector(".model-curve"));
  const band = h.points(svg.querySelector(".noise-band"));
  const ink = color("ink"), soft = color("soft"), red = color("red"), wash = color("line");
  // The value of a curve at x, for residual ticks against a polyline.
  const at = (pts, x) => {
    let i = 1;
    while (i < pts.length - 1 && pts[i][0] < x) i++;
    const [a, b] = [pts[i - 1], pts[i]];
    return b[0] === a[0] ? a[1] : a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]);
  };
  const resid = theory.length < 2 ? [] : obs.map((p, i) => [p, dots ? theory[i] || p : [p[0], at(theory, p[0])]]);

  if (loop) {  // Homepage field: points drift slowly behind the headline while the law line draws once.
    return {loop: true, beats: [{dur: 1e9}], render(ctx, t) {
      ctx.fillStyle = soft; ctx.globalAlpha = .65;
      obs.forEach(([x, y], i) => h.dot(ctx, x + Math.sin(t / 2400 + i) * 1.3, y + Math.cos(t / 2800 + i * 1.7) * 1.1,
                                       2.3 * h.out((t - i * 9) / 500)));
      ctx.globalAlpha = 1; ctx.strokeStyle = red; ctx.lineWidth = 2; ctx.lineJoin = "round";
      if (!dots) h.trace(ctx, law, h.ease((t - 600) / 1600));
    }};
  }

  const beats = [{key: "data", dur: 1300, hold: 250, caption: "The measurements."}];
  if (theory.length) beats.push({key: "theory", dur: 1500, hold: 450,
                                 caption: `${data?.theory || "The textbook theory"} — and where it misses.`});
  if (model.length) beats.push({key: "model", dur: 1100, hold: 350, caption: "A black box fits. It explains nothing."});
  if (band.length) beats.push({key: "band", dur: 900, hold: 250, caption: "The measurement noise. What lies above it is up for grabs."});
  beats.push({key: "law", dur: 1800, hold: 900, caption: "The best law so far."});
  const index = key => beats.findIndex(b => b.key === key);
  const [iTheory, iModel, iBand, iLaw] = ["theory", "model", "band", "law"].map(index);

  return {beats, render(ctx, t, clock) {
    const pData = clock.p(0), pTheory = clock.p(iTheory), pModel = clock.p(iModel);
    const pBand = clock.p(iBand), pLaw = clock.p(iLaw);
    ctx.lineJoin = ctx.lineCap = "round";
    // Noise band washes in from the left.
    if (band.length && pBand > 0) {
      ctx.save(); ctx.beginPath(); ctx.rect(0, 0, 36 + 452 * h.ease(pBand), 200); ctx.clip();
      ctx.fillStyle = soft; ctx.globalAlpha = .12;
      ctx.beginPath(); band.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.fill();
      ctx.restore();
    }
    // Black box: a broad, opaque smear that settles into a thin grey curve as the law arrives.
    if (model.length && pModel > 0) {
      ctx.strokeStyle = ctx.fillStyle = ink;
      if (dots) {
        ctx.globalAlpha = .45;
        model.forEach(([x, y], i) => h.dot(ctx, x, y, 2.4 * h.back(pModel * 1.6 - i / model.length * .6)));
      } else {
        ctx.globalAlpha = h.lerp(.16, .45, h.ease(pLaw)); ctx.lineWidth = h.lerp(9, 1.55, h.ease(pLaw));
        h.trace(ctx, model, h.ease(pModel));
      }
      ctx.globalAlpha = 1;
    }
    // Textbook theory, then its residuals light up in muted red; they fade when the law arrives.
    if (theory.length && pTheory > 0) {
      ctx.strokeStyle = soft; ctx.fillStyle = soft; ctx.lineWidth = 1.55;
      if (dots) {
        ctx.globalAlpha = .9;
        theory.forEach(([x, y], i) => { ctx.beginPath(); ctx.arc(x, y, 2.2 * h.back(pTheory * 1.8 - i / theory.length * .8), 0, 7); ctx.stroke(); });
      } else {
        ctx.setLineDash([5, 3]); h.trace(ctx, theory, h.ease(pTheory / .7)); ctx.setLineDash([]);
      }
      const ticks = h.ease((pTheory - .55) / .45) * (1 - h.ease(pLaw * 1.5));
      if (ticks > 0) {
        ctx.strokeStyle = red; ctx.globalAlpha = .38 * ticks; ctx.lineWidth = 1;
        ctx.beginPath(); resid.forEach(([[x, y], [, y2]]) => { ctx.moveTo(x, y); ctx.lineTo(x, y + (y2 - y) * ticks); }); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
    // Observations drop in from left to right.
    ctx.fillStyle = soft;
    obs.forEach(([x, y], i) => {
      const p = h.out(pData * 1.6 - i / obs.length * .6);
      if (p <= 0) return;
      ctx.globalAlpha = .65 * p; h.dot(ctx, x, y - (1 - p) * 10, 2.3);
    });
    ctx.globalAlpha = 1;
    // The law: one red line drawn with a visible pen tip, or red marks inked in per measurement.
    if (pLaw > 0) {
      ctx.strokeStyle = ctx.fillStyle = red; ctx.lineWidth = 2;
      if (dots) law.forEach(([x, y], i) => h.dot(ctx, x, y, 2 * h.back(pLaw * 1.7 - i / law.length * .7)));
      else {
        const tip = h.trace(ctx, law, h.ease(pLaw));
        if (tip && pLaw < 1) h.dot(ctx, tip[0], tip[1], 3.2);
      }
    }
  }};
}
