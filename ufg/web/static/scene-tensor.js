// Matrix multiplication: 27 schoolbook products give way to 23 bilinear products, column by
// column, then a scan line checks every coefficient of the multiplication tensor.
export function create({svg, data, color, h}) {
  if (!data?.terms) return null;
  const {terms, x: x0, y: y0, cell, gap} = data;
  const m = terms.length;
  const cells = [];
  terms.forEach((term, c) => term.forEach((vector, g) => vector.forEach((v, r) => {
    if (v) cells.push({c, x: x0 + c * cell + 1, y: y0 + g * (9 * cell + gap) + r * cell + 1, v});
  })));
  const labels = h.labels(svg);
  const counter = labels.find(l => l.kind === "sv-huge");
  const ink = color("ink"), red = color("red"), soft = color("soft");
  const bottom = y0 + 3 * 9 * cell + 2 * gap;
  const beats = [
    {dur: 1400, hold: 300, caption: "Two 3×3 matrices, the schoolbook way: 27 multiplications."},
    {dur: 3000, hold: 300, caption: `Laderman's algorithm needs only ${m}. Each column is one product.`},
    {dur: 1400, hold: 1100, caption: "All 729 coefficients of the multiplication tensor check out."},
  ];
  return {beats, render(ctx, t, clock) {
    const pBook = clock.p(0), pCols = clock.p(1), pScan = clock.p(2);
    // Schoolbook lattice: 27 small squares (3 rows × 9) in the grid area, fading as columns arrive.
    if (pCols < 1) {
      ctx.fillStyle = soft;
      for (let k = 0; k < 27; k++) {
        const a = h.out(pBook * 1.8 - k / 27 * .8) * (1 - h.ease(pCols * 1.4));
        if (a <= 0) continue;
        ctx.globalAlpha = .5 * a;
        ctx.fillRect(x0 + (k % 9) * 22, y0 + 60 + Math.floor(k / 9) * 40, 16, 16);
      }
      ctx.globalAlpha = 1;
    }
    // Columns pop in one at a time, top to bottom within a column.
    const shown = pCols * m;
    for (const {c, x, y, v} of cells) {
      const a = h.back((shown - c) * 1.6 - (y - y0) / (bottom - y0) * .5);
      if (a <= 0) continue;
      const s = 7 * Math.min(1.25, a), o = (7 - s) / 2;
      ctx.globalAlpha = Math.min(1, a);
      if (v > 0) { ctx.fillStyle = ink; ctx.fillRect(x + o, y + o, s, s); }
      else { ctx.strokeStyle = ink; ctx.lineWidth = 1; ctx.strokeRect(x + o + .5, y + o + .5, s - 1, s - 1); }
    }
    ctx.globalAlpha = 1;
    if (pScan > 0 && pScan < 1) {  // verification sweep across the coefficient table
      const x = x0 + m * cell * h.ease(pScan);
      ctx.strokeStyle = red; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(x, y0 - 4); ctx.lineTo(x, bottom + 2); ctx.stroke();
    }
    const right = x0 + m * cell;
    for (const item of labels) {
      if (item.x < right) h.label(ctx, item, color, h.ease(pCols * 3));  // A/B/C row labels and footnote
      else if (item === counter) {
        const value = pCols > 0 ? Math.max(1, Math.ceil(shown)) : Math.round(27 * h.out(pBook));
        const slam = pCols >= 1 ? h.lerp(1.35, 1, h.out(pScan * 5)) : 1;  // lands hard on the final count
        h.label(ctx, item, color, pBook > 0 ? 1 : 0, slam, String(value));
      } else if (item.kind === "sv-label" && item.y < 120) h.label(ctx, item, color, pBook > 0 ? 1 : 0);
      else if (item.kind === "sv-struck") h.label(ctx, item, color, h.ease(pCols * 3));
      else if (item.kind === "sv-big") h.label(ctx, item, color, h.ease(pScan * 3), 1, `${Math.round(729 * h.ease(pScan))} / 729`);
      else if (item.kind === "sv-ok") h.label(ctx, item, color, h.ease((pScan - .8) * 5));
      else h.label(ctx, item, color, h.ease(pScan * 3));
    }
    ctx.fillStyle = soft;
  }};
}
