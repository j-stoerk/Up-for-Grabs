// Lean: the frozen statement types itself out, the open proof is marked, then the four checks
// of the isolated verifier pass one after another.
export function create({svg, data, color, h}) {
  const labels = h.labels(svg);
  const lines = data?.lines ?? 0, checks = data?.checks ?? 0;
  if (!lines || labels.length < lines + 2 * checks) return null;
  const code = labels.slice(0, lines), rows = [];
  for (let i = 0; i < checks; i++) rows.push([labels[lines + 2 * i], labels[lines + 2 * i + 1]]);
  const red = color("red"), soft = color("soft"), ink = color("ink");
  const chars = code.reduce((n, item) => n + item.text.length, 0);
  const hole = code.find(item => item.text.includes("…"));
  const beats = [
    {dur: Math.min(2600, 900 + chars * 14), hold: 250, caption: "The statement is frozen. Nobody can change it."},
    {dur: 900, hold: 250, caption: "Only the proof is left open."},
    {dur: 700 * checks, hold: 200, caption: "A proof is accepted only when every check passes."},
    {dur: 500, hold: 1300, caption: "No reviewer's opinion. Only the kernel's."},
  ];
  return {beats, render(ctx, t, clock) {
    const pType = clock.p(0), pHole = clock.p(1), pCheck = clock.p(2), pEnd = clock.p(3);
    // Typewriter across the code lines, with a caret at the pen.
    let budget = Math.round(chars * pType), caret = null;
    for (const item of code) {
      const shown = item.text.slice(0, Math.max(0, budget));
      budget -= item.text.length;
      if (!shown) continue;
      h.label(ctx, item, color, 1, 1, shown);
      if (budget < 0 || (budget === 0 && pType < 1)) caret = [item.x + ctx.measureText(shown).width + 1, item.y];
    }
    if (caret && pType < 1 && Math.floor(t / 260) % 2 === 0) { ctx.fillStyle = ink; ctx.fillRect(caret[0], caret[1] - 10, 1.4, 12); }
    if (hole && pHole > 0) {  // a red box pulses around the open proof, then settles away
      ctx.font = "400 12px GeistMono, ui-monospace, monospace";  // .sv-code, for measuring
      const start = hole.x + ctx.measureText(hole.text.slice(0, hole.text.indexOf("…"))).width;
      const w = ctx.measureText("…").width;
      const a = Math.sin(Math.PI * Math.min(1, pHole + pCheck * .8)) ** .6;
      ctx.strokeStyle = red; ctx.lineWidth = 1.4; ctx.globalAlpha = a;
      const grow = h.lerp(8, 2, h.out(pHole));
      ctx.strokeRect(start - grow, hole.y - 12 - grow, w + 2 * grow, 15 + 2 * grow);
      ctx.globalAlpha = 1;
    }
    rows.forEach(([tick, text], i) => {
      const local = pCheck * checks - i;  // 0..1 while this check runs
      if (local <= 0) { h.label(ctx, text, color, .35 * h.ease(pHole * 2)); return; }
      const done = h.clamp((local - .55) / .45);
      if (done < 1) {  // a short scanning bar under the line while the check runs
        ctx.font = "400 12px GeistMono, ui-monospace, monospace";
        const x0 = text.x, len = ctx.measureText(text.text).width || 260;
        ctx.fillStyle = soft; ctx.globalAlpha = .5 * (1 - done);
        ctx.fillRect(x0, text.y + 4, len * h.ease(local / .55), 1.5); ctx.globalAlpha = 1;
      }
      ctx.save();  // the check text darkens from pending to passed
      h.label(ctx, text, color, h.lerp(.35, 1, h.ease(done)));
      ctx.restore();
      if (done > 0) h.label(ctx, tick, color, h.ease(done * 2), h.lerp(2, 1, h.back(done)));
    });
    if (pEnd > 0 && pEnd < 1) {  // one green sweep down the ticks
      ctx.fillStyle = color("green"); ctx.globalAlpha = .12 * Math.sin(Math.PI * pEnd);
      ctx.fillRect(16, rows[0][0].y - 16, 468, rows.at(-1)[0].y - rows[0][0].y + 24); ctx.globalAlpha = 1;
    }
  }};
}
