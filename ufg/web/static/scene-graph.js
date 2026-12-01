// Ramsey: 43 points, every pair joined, two colors. A search flashes five-point groups,
// then the single-colour five-cliques that survive in the best colouring slam in red.
export function create({data, color, h, svg}) {
  if (!data?.rows) return null;
  const {n, rows, bad, cx, cy, r} = data;
  const pts = Array.from({length: n}, (_, k) => [cx + r * Math.cos(-Math.PI / 2 + 2 * Math.PI * k / n),
                                                 cy + r * Math.sin(-Math.PI / 2 + 2 * Math.PI * k / n)]);
  const edges = [];
  for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) edges.push([i, j, rows[i][j] === "1"]);
  edges.sort((a, b) => (a[0] - a[1]) - (b[0] - b[1]));  // short chords first: the web grows inward
  const ink = color("ink"), soft = color("soft"), red = color("red"), line = color("line");
  const labels = h.labels(svg);
  const random = h.rng(5);
  const flashes = Array.from({length: 40}, () => {
    const set = new Set();
    while (set.size < 5) set.add(Math.floor(random() * n));
    return [...set];
  });
  const total = n * (n - 1) * (n - 2) * (n - 3) * (n - 4) / 120;
  const beats = [
    {dur: 2000, hold: 200, caption: `${n} points. Every pair joined: ${h.fmt(n * (n - 1) / 2)} edges.`},
    {dur: 900, hold: 300, caption: "Each edge gets one of two colors."},
    {dur: 2200, hold: 200, caption: `Search all ${h.fmt(total)} groups of five for one that shares a color.`},
    {dur: 1800, hold: 400, caption: `The best coloring so far still has ${bad.length}.`},
    {dur: 500, hold: 1300, caption: "Zero would prove R(5,5) ≥ 44."},
  ];
  const clique = (ctx, set, alpha, width) => {
    ctx.globalAlpha = alpha; ctx.lineWidth = width; ctx.beginPath();
    set.forEach((a, k) => set.slice(k + 1).forEach(b => { ctx.moveTo(...pts[a]); ctx.lineTo(...pts[b]); }));
    ctx.stroke();
  };
  const web = (ctx, grown, keep) => {
    ctx.beginPath();
    for (let k = 0; k < grown; k++) {
      const [i, j, first] = edges[k];
      if (keep !== null && first !== keep) continue;
      const f = Math.min(1, grown - k), a = pts[i], b = pts[j];
      ctx.moveTo(a[0], a[1]); ctx.lineTo(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f);
    }
    ctx.stroke();
  };
  return {beats, render(ctx, t, clock) {
    const pWeb = clock.p(0), pTwo = clock.p(1), pSearch = clock.p(2), pBad = clock.p(3), pEnd = clock.p(4);
    const grown = edges.length * h.ease(pWeb * 1.2 - .2), split = h.ease(pTwo);
    ctx.lineWidth = .5;
    // One neutral web first; then the two colours separate out of it.
    if (split < 1) { ctx.strokeStyle = soft; ctx.globalAlpha = .22 * (1 - split); web(ctx, grown, null); }
    if (split > 0) {
      ctx.strokeStyle = line; ctx.globalAlpha = .9 * split; web(ctx, grown, false);
      ctx.strokeStyle = ink; ctx.globalAlpha = .32 * split; web(ctx, grown, true);
    }
    ctx.globalAlpha = 1;
    if (pSearch > 0 && pSearch < 1) {
      ctx.strokeStyle = red;
      const k = Math.floor(pSearch * flashes.length);
      clique(ctx, flashes[k], .55, 1.2);
    }
    if (pBad > 0) {
      ctx.strokeStyle = red;
      bad.forEach((set, k) => {
        const a = h.back(pBad * 1.6 - k / bad.length * .6);
        if (a > 0) clique(ctx, set, Math.min(1, a), 1.4 * Math.max(1, 2.4 - 1.4 * a));
      });
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = ink;
    pts.forEach(([x, y], k) => h.dot(ctx, x, y, 2.6 * h.back(pWeb * 3 - k / n * 2)));
    for (const item of labels) {
      if (item.kind === "sv-bad-label") {
        const shown = Math.round(bad.length * h.ease(pBad * 1.2));
        h.label(ctx, item, color, pBad > 0 ? 1 : 0, 1, item.text.replace(/^\d+/, shown));
      } else if (item.x > 400) h.label(ctx, item, color, h.ease(pEnd * 2));
      else if (pSearch > 0 && pSearch < 1 && item.y < 40) h.label(ctx, item, color, 1, 1, `${h.fmt(total * h.ease(pSearch) ** 2)} groups checked`);
      else h.label(ctx, item, color, h.ease(pWeb * 3));
    }
  }};
}
