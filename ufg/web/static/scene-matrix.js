// Hadamard: the full public witness sweeps in, live row pairs are checked, the counter races
// through every pair, then the camera dives into the corner shown by the static picture.
export async function create({svg, data, color, h}) {
  if (!data) return null;
  let rows;
  try {
    const response = await fetch(data.file);
    if (!response.ok) return null;
    rows = (await response.text()).split(/\s+/).filter(Boolean);
  } catch { return null; }
  const n = rows.length;
  if (n !== data.n) return null;
  const {x: x0, y: y0, size, crop, pairs} = data;
  // Rasterise once: one pixel per entry, ink for +1.
  const image = new OffscreenCanvas(n, n), ictx = image.getContext("2d");
  const pixels = ictx.createImageData(n, n);
  const probe = document.createElement("canvas").getContext("2d");
  probe.fillStyle = color("ink"); probe.fillRect(0, 0, 1, 1);
  const [r, g, b] = probe.getImageData(0, 0, 1, 1).data;
  rows.forEach((row, i) => { for (let j = 0; j < n; j++) if (row[j] === "+") pixels.data.set([r, g, b, 255], 4 * (i * n + j)); });
  ictx.putImageData(pixels, 0, 0);
  const signs = rows.map(row => Uint8Array.from(row, c => c === "+"));
  const random = h.rng(668);
  const sample = Array.from({length: 6}, () => { const i = Math.floor(random() * n); let j = Math.floor(random() * n); if (j === i) j = (i + 1) % n; return [i, j]; });
  const labels = h.labels(svg);
  const red = color("red"), soft = color("soft");
  const beats = [
    {dur: 1500, hold: 250, caption: `${n} rows of plus and minus signs.`},
    {dur: 2600, hold: 200, caption: "Any two rows must agree in exactly half their places."},
    {dur: 1500, hold: 250, caption: `All ${h.fmt(pairs)} pairs, checked exactly.`},
    {dur: 1400, hold: 1000, caption: "A Hadamard matrix of order 668."},
  ];
  return {beats, render(ctx, t, clock) {
    const pSweep = clock.p(0), pPairs = clock.p(1), pAll = clock.p(2), pZoom = clock.p(3);
    ctx.imageSmoothingEnabled = pZoom > 0.05 ? false : true;
    // Camera: the whole matrix, then a dive into the top-left crop.
    const zoom = h.ease(pZoom), span = h.lerp(n, crop, zoom ** .6);
    const reveal = Math.max(1, Math.round(n * h.out(pSweep)));
    ctx.drawImage(image, 0, 0, span, Math.min(span, reveal), x0, y0, size, size * Math.min(span, reveal) / span);
    ctx.strokeStyle = color("line"); ctx.lineWidth = 1; ctx.strokeRect(x0, y0, size, size);
    // Right panel: dimensions, the live agreement count, then the pair counter.
    const items = Object.fromEntries(labels.map(l => [l.text, l]));
    let agreeText = null, highlight = null;
    if (pPairs > 0 && pPairs < 1) {
      const k = Math.min(sample.length - 1, Math.floor(pPairs * sample.length));
      const local = (pPairs * sample.length) % 1;
      const [i, j] = highlight = sample[k];
      const upto = Math.floor(n * h.ease(local * 1.6));
      let agree = 0, differ = 0;
      for (let c = 0; c < upto; c++) signs[i][c] === signs[j][c] ? agree++ : differ++;
      agreeText = `${agree} = ${differ}`.replace("=", agree === differ ? "=" : agree > differ ? ">" : "<");
    }
    if (highlight && zoom === 0) {
      ctx.strokeStyle = red; ctx.lineWidth = 1.4;
      for (const row of highlight) { const y = y0 + (row + .5) * size / n; ctx.beginPath(); ctx.moveTo(x0 - 4, y); ctx.lineTo(x0 + size + 4, y); ctx.stroke(); }
    }
    for (const item of labels) {
      if (item.y < 80) h.label(ctx, item, color, h.ease(pSweep * 2));
      else if (item.y < 160) {
        const counted = pAll >= 1 ? pairs : pAll > 0 ? Math.max(sample.length, pairs * h.ease(pAll) ** 3) : pPairs > 0 ? 1 + Math.floor(pPairs * sample.length) : 0;
        if (item.kind === "sv-big") h.label(ctx, item, color, pPairs > 0 ? 1 : 0, 1, h.fmt(counted));
        else h.label(ctx, item, color, pPairs > 0 ? 1 : 0);
      } else if (item.y < 230) {
        if (item.kind === "sv-big") h.label(ctx, item, color, agreeText || pAll > 0 ? 1 : 0, 1, agreeText ?? item.text);
        else h.label(ctx, item, color, pPairs > 0 ? 1 : 0);
      } else if (item.kind === "sv-ok") {
        h.label(ctx, item, color, h.ease(pZoom * 2), h.lerp(1.8, 1, h.back(pZoom * 2)));  // the check slams in
      } else h.label(ctx, item, color, zoom);
    }
    if (pAll > 0 && pAll < 1) {  // flicker of rows being compared at speed
      ctx.strokeStyle = red; ctx.globalAlpha = .5; ctx.lineWidth = 1;
      const k = Math.floor(t / 40);
      for (const row of [(k * 211) % n, (k * 389 + 17) % n]) { const y = y0 + (row + .5) * size / n; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x0 + size, y); ctx.stroke(); }
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = soft;
  }};
}
