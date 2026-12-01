export function create({svg, color, h, data}) {
  const circles = h.circles(svg, ".certificate-cell");
  const values = Array.from(svg.querySelectorAll(".certificate-cell"), c => c.classList.contains("filled"));
  const labels = h.labels(svg);
  const line = h.points(svg.querySelector(".tour-line"));
  const beats = [{dur:1500, hold:250, caption:data.captions[0]},
    {dur:650, hold:350, caption:data.captions[1]},
    {dur:650, hold:950, caption:data.captions[2]}];
  return {beats, render(ctx, t, clock) {
    if (line.length) {
      ctx.strokeStyle = color("soft");
      ctx.lineWidth = 1.55;
      ctx.setLineDash([5, 3]);
      h.trace(ctx, line, h.ease(clock.p(1)));
      ctx.setLineDash([]);
    }
    circles.forEach(([x, y], i) => {
      const p = h.back(clock.p(0) * 1.65 - i / circles.length * .65);
      if (p <= 0) return;
      ctx.fillStyle = values[i] ? color("ink") : color("line");
      h.dot(ctx, x, y - (1 - p) * 6, (data.radius ?? 6) * p);
    });
    for (const [i, label] of labels.entries()) {
      const p = h.ease(clock.p(i === 0 ? 1 : 2));
      h.label(ctx, label, color, p, .93 + .07 * p);
    }
  }};
}
