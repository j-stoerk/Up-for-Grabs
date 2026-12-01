// Compression: an illustrative byte stream pours in, its repeated motifs light up, the identity
// codec pays full price, then the target line drops and an empty slot waits for a better codec.
export function create({svg, data, color, h}) {
  if (!data?.cells?.length) return null;
  const {cells, x: x0, y: y0, size, bar: [barX, scale]} = data;
  const ink = color("ink"), soft = color("soft"), red = color("red");
  const labels = h.labels(svg);
  const at = k => [x0 + (k % 32) * size, y0 + Math.floor(k / 32) * size];
  // A cell repeats earlier material when it belongs to the second or later copy of a motif.
  const repeats = cells.map(([, , rep], k) => [k, rep]).filter(([, rep]) => rep > 0).map(([k]) => k);
  const goal = barX + .8 * scale;
  const beats = [
    {dur: 2400, hold: 250, caption: "A stream of bytes, built from short motifs."},
    {dur: 1500, hold: 300, caption: "Every repeat is redundancy a codec can squeeze out."},
    {dur: 1100, hold: 250, caption: "Stored as-is, it costs its full size."},
    {dur: 800, hold: 300, caption: "Solved at 80 % or less."},
    {dur: 700, hold: 1300, caption: "Scored on streams from secret seeds. Your codec goes here."},
  ];
  return {beats, render(ctx, t, clock) {
    const pPour = clock.p(0), pRep = clock.p(1), pBar = clock.p(2), pGoal = clock.p(3), pSlot = clock.p(4);
    // Bytes drop into the grid in reading order.
    cells.forEach(([motif], k) => {
      const a = h.out((pPour * 1.25 - k / cells.length) * 4);  // each cell lands over a quarter of the beat
      if (a <= 0) return;
      const [x, y] = at(k);
      ctx.globalAlpha = (.16 + .052 * motif) * a; ctx.fillStyle = ink;
      ctx.fillRect(x + 1, y + 1 - (1 - a) * 8, 12, 12);
    });
    ctx.globalAlpha = 1;
    if (pRep > 0 && pRep < 1) {  // a red wave over the repeated copies
      ctx.strokeStyle = red; ctx.lineWidth = 1.2;
      repeats.forEach((k, i) => {
        const local = pRep * 4 - i / repeats.length * 3;  // each copy flashes over a quarter of the beat
        const a = local <= 0 || local >= 1 ? 0 : Math.sin(Math.PI * local);
        if (a <= 0) return;
        const [x, y] = at(k);
        ctx.globalAlpha = a; ctx.strokeRect(x + 1.5, y + 1.5, 11, 11);
      });
      ctx.globalAlpha = 1;
    }
    if (pBar > 0) {  // the identity codec fills the whole bar
      const w = scale * h.ease(pBar);
      ctx.fillStyle = soft; ctx.globalAlpha = .45; ctx.fillRect(barX, 140, w, 13); ctx.globalAlpha = 1;
    }
    if (pGoal > 0) {  // the target line drops from above
      const a = h.out(pGoal), top = h.lerp(60, 128, a);
      ctx.strokeStyle = red; ctx.lineWidth = 1.2; ctx.globalAlpha = a; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(goal, top); ctx.lineTo(goal, top + 68); ctx.stroke();
      ctx.setLineDash([]); ctx.globalAlpha = 1;
    }
    if (pSlot > 0) {  // the empty slot draws itself, then breathes once
      const a = h.ease(pSlot);
      ctx.strokeStyle = soft; ctx.lineWidth = 1; ctx.setLineDash([3, 2]);
      ctx.beginPath(); ctx.moveTo(barX, 172); ctx.lineTo(barX + scale * a, 172);
      if (a >= 1) { ctx.lineTo(barX + scale, 185); ctx.lineTo(barX, 185); ctx.closePath(); }
      ctx.stroke(); ctx.setLineDash([]);
    }
    for (const item of labels) {
      if (item.y < 30) h.label(ctx, item, color, h.ease(pPour * 3));
      else if (item.kind === "sv-target") h.label(ctx, item, color, h.ease(pGoal * 1.5), h.lerp(1.7, 1, h.back(pGoal * 1.5)));
      else if (item.text === "1.00+") h.label(ctx, item, color, pBar > 0 ? 1 : 0, 1, pBar < 1 ? h.ease(pBar).toFixed(2) : item.text);
      else if (item.y < 160) h.label(ctx, item, color, h.ease(pBar * 2));
      else h.label(ctx, item, color, h.ease(pSlot * 2));
    }
  }};
}
