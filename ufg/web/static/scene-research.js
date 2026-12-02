// Play the same SVG geometry the page shows when motion is disabled.
function geometry(element) {
  const number = name => Number(element.getAttribute(name));
  if (element.localName === "path") return new Path2D(element.getAttribute("d"));
  const path = new Path2D();
  if (element.localName === "circle") {
    path.arc(number("cx"), number("cy"), number("r"), 0, 2 * Math.PI);
  } else {
    const bounds = [number("x"), number("y"), number("width"), number("height")];
    if (path.roundRect) path.roundRect(...bounds, number("rx"));
    else path.rect(...bounds);
  }
  return path;
}

export function create({svg, data, h}) {
  const labels = new Map(h.labels(svg).map(label => [label.el, label]));
  const layers = Array.from(svg.querySelectorAll("[data-beat]"), group => {
    const draw = group.hasAttribute("data-draw");
    return Array.from(group.children, element => {
      const style = getComputedStyle(element);
      const label = labels.get(element);
      if (label) {
        return {label, fill: style.fill, size: parseFloat(style.fontSize),
          font: style.fontFamily, weight: style.fontWeight};
      }
      return {path: geometry(element), fill: style.fill, stroke: style.stroke,
        width: parseFloat(style.strokeWidth), opacity: Number(style.opacity),
        length: draw ? element.getTotalLength() : 0};
    });
  });
  const timings = [[900, 250], [1100, 500], [600, 1300]];
  return {
    beats: data.captions.map((caption, i) => ({caption, dur: timings[i][0], hold: timings[i][1]})),
    render(ctx, _elapsed, clock) {
      layers.forEach((items, layer) => {
        const progress = clock.p(layer);
        if (!progress) return;
        items.forEach((item, index) => {
          const reveal = h.ease(progress * 1.36 - .36 * index / items.length);
          if (!reveal) return;
          ctx.save();
          ctx.globalAlpha = reveal * (item.opacity ?? 1);
          if (item.label) {
            const {text, x, y, align} = item.label;
            ctx.fillStyle = item.fill;
            h.text(ctx, text, x, y, item.size, align, item.font, item.weight);
          } else {
            if (layer === 0) ctx.translate(0, 6 * (1 - reveal));
            if (item.fill !== "none") {
              ctx.fillStyle = item.fill;
              ctx.fill(item.path);
            }
            if (item.stroke !== "none") {
              ctx.strokeStyle = item.stroke;
              ctx.lineWidth = item.width;
              if (item.length && reveal < 1) {
                ctx.setLineDash([item.length, item.length]);
                ctx.lineDashOffset = item.length * (1 - reveal);
              }
              ctx.stroke(item.path);
            }
          }
          ctx.restore();
        });
      });
    },
  };
}
