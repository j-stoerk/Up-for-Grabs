// Sorting network: wires, then comparators by layer, then a shuffled input runs through it.
// Each token is shaded by its value, so the output column reads light-to-dark when sorted.
export function create({svg, data, color, h}) {
  if (!data?.comparators) return null;
  const {n, comparators, top, gap} = data;  // comparators: [i, j, x] in application order
  const wy = w => top + w * gap;
  const ink = color("ink"), red = color("red"), line = color("line"), card = color("card");
  const labels = h.labels(svg);
  // Run a fixed shuffle through the network, recording where each value travels.
  const random = h.rng(17);
  const input = Array.from({length: n}, (_, i) => i);
  for (let i = n - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [input[i], input[j]] = [input[j], input[i]]; }
  const wires = input.slice();
  const moves = [];  // [x, wireA, wireB, swapped]
  for (const [i, j, x] of comparators) {
    const swapped = wires[i] > wires[j];
    if (swapped) [wires[i], wires[j]] = [wires[j], wires[i]];
    moves.push([x, i, j, swapped]);
  }
  // y of value v at horizontal position x, easing across each swap.
  const path = input.map((v, w0) => {
    const steps = [];
    let w = w0;
    for (const [x, i, j, swapped] of moves) {
      if (!swapped || (w !== i && w !== j)) continue;
      const to = w === i ? j : i;
      steps.push([x, w, to]); w = to;
    }
    return {v, w0, steps};
  });
  const yAt = (p, x) => {
    let y = wy(p.w0);
    for (const [sx, from, to] of p.steps) {
      if (x < sx) break;
      y = wy(from) + (wy(to) - wy(from)) * h.ease((x - sx) / 10);
    }
    return y;
  };
  const probe = document.createElement("canvas").getContext("2d");
  const rgb = c => { probe.fillStyle = "#000"; probe.fillStyle = c; probe.fillRect(0, 0, 1, 1); return probe.getImageData(0, 0, 1, 1).data; };
  const [dark, light] = [rgb(ink), rgb(card)];
  const shades = Array.from({length: n}, (_, v) => {
    const k = .18 + .82 * v / (n - 1);
    return `rgb(${[0, 1, 2].map(c => Math.round(light[c] + (dark[c] - light[c]) * k)).join(",")})`;
  });
  const beats = [
    {dur: 900, hold: 100, caption: `${n} wires.`},
    {dur: 1700, hold: 300, caption: `${comparators.length} compare-and-swap steps, the fewest anyone has found.`},
    {dur: 3600, hold: 400, caption: "Any input comes out sorted."},
    {dur: 900, hold: 1200, caption: `Can it be done with ${comparators.length - 1}?`},
  ];
  return {beats, render(ctx, t, clock) {
    const pWire = clock.p(0), pComp = clock.p(1), pRun = clock.p(2), pAsk = clock.p(3);
    ctx.lineCap = "round";
    ctx.strokeStyle = line; ctx.lineWidth = 1;
    const reach = h.lerp(30, 490, h.ease(pWire));
    for (let w = 0; w < n; w++) { ctx.beginPath(); ctx.moveTo(30, wy(w)); ctx.lineTo(reach, wy(w)); ctx.stroke(); }
    const front = h.lerp(14, 506, h.ease(pRun));
    comparators.forEach(([i, j, x], k) => {
      const a = h.out(pComp * 1.5 - k / comparators.length * .5);
      if (a <= 0) return;
      const fired = pRun > 0 && pRun < 1 && moves[k][3] && front >= x && front < x + 26;
      ctx.strokeStyle = ctx.fillStyle = fired ? red : ink;
      ctx.lineWidth = fired ? 2 : 1.3; ctx.globalAlpha = a;
      const mid = (wy(i) + wy(j)) / 2, half = (wy(j) - wy(i)) / 2 * a;
      ctx.beginPath(); ctx.moveTo(x, mid - half); ctx.lineTo(x, mid + half); ctx.stroke();
      h.dot(ctx, x, mid - half, 2.4); h.dot(ctx, x, mid + half, 2.4);
    });
    ctx.globalAlpha = 1;
    if (pRun > 0) {  // the input column travels left to right and fades as the question lands
      ctx.globalAlpha = 1 - h.ease(pAsk * 2);
      for (const p of path) {
        ctx.fillStyle = shades[p.v]; ctx.strokeStyle = ink; ctx.lineWidth = .8;
        const y = yAt(p, front);
        ctx.beginPath(); ctx.arc(front, y, 4.6, 0, 7); ctx.fill(); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
    for (const item of labels) {
      if (item.kind === "sv-target") h.label(ctx, item, color, h.ease(pAsk * 2), h.lerp(1.7, 1, h.back(pAsk * 2)));
      else h.label(ctx, item, color, h.ease(pComp * 2));
    }
  }};
}
