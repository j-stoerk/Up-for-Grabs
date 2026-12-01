// Tier-2 scene engine. Loaded only on capable desktops after an idle frame probe.
// A scene is a list of timed beats and a pure render(ctx, t) of the elapsed time, drawn in
// the coordinates of the server-rendered SVG. Every scene ends on that SVG: when it finishes,
// the canvas fades out over the identical static picture. Scene modules receive their helpers
// from here because hashed asset URLs rule out relative imports.
const clamp = t => t < 0 ? 0 : t > 1 ? 1 : t;
const h = {
  clamp,
  ease: t => (t = clamp(t), t * t * (3 - 2 * t)),
  out: t => 1 - (1 - clamp(t)) ** 3,
  back: t => (t = clamp(t), 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2),  // slight overshoot
  lerp: (a, b, t) => a + (b - a) * t,
  // Stroke the first fraction of a polyline; returns the pen tip.
  trace(ctx, pts, frac) {
    if (pts.length < 2 || frac <= 0) return null;
    const f = clamp(frac) * (pts.length - 1), n = Math.floor(f);
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i <= n; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    let tip = pts[n];
    if (n < pts.length - 1) {
      const a = pts[n], b = pts[n + 1], r = f - n;
      tip = [a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r];
      ctx.lineTo(tip[0], tip[1]);
    }
    ctx.stroke();
    return tip;
  },
  dot(ctx, x, y, r) { ctx.beginPath(); ctx.arc(x, y, Math.max(0, r), 0, 2 * Math.PI); ctx.fill(); },
  text(ctx, s, x, y, size = 11, align = "left", font = "GeistMono, ui-monospace, monospace", weight = 400) {
    ctx.font = `${weight} ${size}px ${font}`; ctx.textAlign = align; ctx.textBaseline = "alphabetic";
    ctx.fillText(s, x, y);
  },
  // Deterministic pseudo-random numbers so every replay is the same film.
  rng(seed) { return () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32); },
  points: poly => Array.from(poly?.points || [], p => [p.x, p.y]),
  circles: (svg, sel) => Array.from(svg.querySelectorAll(sel), c => [c.cx.baseVal.value, c.cy.baseVal.value]),
  fmt: n => Math.round(n).toLocaleString("en-US"),
  // SVG <text> labels, drawn on canvas with the same sizes as site.css gives them.
  labels: svg => Array.from(svg.querySelectorAll("text"), el => ({
    el, text: el.textContent, x: +el.getAttribute("x"), y: +el.getAttribute("y"),
    kind: el.getAttribute("class") || "sv-small",
    align: {middle: "center", end: "right"}[el.getAttribute("text-anchor")] || "left",
  })),
  label(ctx, item, color, alpha = 1, scale = 1, override) {
    if (alpha <= 0) return;
    const [size, weight, tone] = FONTS[item.kind] || FONTS["sv-small"];
    ctx.globalAlpha = alpha; ctx.fillStyle = color(tone);
    h.text(ctx, override ?? item.text, item.x, item.y, size * scale, item.align, undefined, weight);
    if (item.kind === "sv-struck") {
      const w = ctx.measureText(override ?? item.text).width;
      ctx.strokeStyle = color(tone); ctx.lineWidth = 1.2; ctx.beginPath();
      ctx.moveTo(item.x - 2, item.y - size * .32); ctx.lineTo(item.x + w + 2, item.y - size * .32); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  },
};
// [font size in SVG units, weight, colour token] — keep in step with the .sv-* rules in site.css.
const FONTS = {
  "sv-small": [10, 400, "soft"], "sv-label": [9, 500, "soft"], "sv-big": [26, 600, "ink"],
  "sv-huge": [64, 600, "ink"], "sv-ok": [12, 600, "green"], "sv-struck": [14, 400, "soft"],
  "sv-target": [11, 600, "red"], "sv-code": [12, 400, "ink"], "sv-check": [12, 400, "ink"],
  "sv-bad-label": [10, 600, "red"],
};

export function start() {
  if (!window.IntersectionObserver || !window.ResizeObserver) return;
  const tour = document.querySelector("#tour[data-module]");
  if (tour) {
    import(tour.dataset.module).then(mod => mod.start(tour)).catch(() => {});
    return;
  }
  const region = document.querySelector("[data-scene][data-module]");
  if (!region) return;
  import(region.dataset.module).then(mod => run(region, mod)).catch(() => {});
}

async function run(region, mod) {
  const svg = region.querySelector("svg");
  if (!svg) return;
  const box = svg.viewBox.baseVal, W = box.width, H = box.height;
  const styles = getComputedStyle(region);
  const color = name => styles.getPropertyValue("--" + name).trim();
  let data = null;
  try { data = JSON.parse(region.querySelector(".scene-data")?.textContent || "null"); } catch { /* static only */ }
  await document.fonts?.ready;
  const canvas = document.createElement("canvas");
  canvas.className = "scene-canvas"; canvas.setAttribute("aria-hidden", "true");
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const scene = await mod.create({svg, data, W, H, color, region, h, loop: region.dataset.scene === "field"});
  if (!scene) return;

  const caption = document.createElement("p");
  caption.className = "scene-caption"; caption.setAttribute("aria-hidden", "true");
  const replay = document.createElement("button");
  replay.type = "button"; replay.className = "scene-replay";
  replay.hidden = !region.hasAttribute("data-manual");
  replay.textContent = region.hasAttribute("data-manual") ? "Play animation" : "↻ Replay";
  region.append(canvas);
  if (!scene.loop) region.append(caption, replay);

  const starts = [];
  let total = 0;
  for (const b of scene.beats) { starts.push(total); total += b.dur + (b.hold || 0); }
  // clock.p(i) is the linear progress of beat i at the current time: 0 before, 1 after.
  const clock = {t: 0, p: i => i < 0 || i >= starts.length ? (i < 0 ? 1 : 0) : clamp((clock.t - starts[i]) / scene.beats[i].dur)};

  let visible = false, frame = 0, last, slow = 0, shown = -1, done = false, playing = false;
  const resize = new ResizeObserver(() => {
    const dpr = Math.min(2, devicePixelRatio || 1);
    canvas.width = Math.max(1, Math.round(svg.clientWidth * dpr));
    canvas.height = Math.max(1, Math.round(svg.clientHeight * dpr));
    if (playing) paint();
  });
  resize.observe(svg);

  function paint() {
    ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.save(); scene.render(ctx, clock.t, clock); ctx.restore();
  }
  function setCaption(i) {
    if (i === shown || scene.loop) return;
    shown = i;
    caption.classList.remove("on");
    const text = scene.beats[i]?.caption || "";
    setTimeout(() => { caption.textContent = text; if (text && playing) caption.classList.add("on"); }, 140);
  }
  function finish() {
    playing = false; done = true;
    region.classList.remove("playing");
    caption.classList.remove("on");
    replay.textContent = "↻ Replay";
    replay.hidden = false;
  }
  function fallback() {
    cancelAnimationFrame(frame); canvas.remove(); caption.remove(); replay.remove();
    region.classList.remove("playing"); resize.disconnect(); observer.disconnect();
    document.documentElement.dataset.motion = "1";
    done = true; playing = false;
  }
  function tick(now) {
    if (!visible || document.hidden || !playing) { last = undefined; return; }
    if (last !== undefined) {
      const dt = now - last;
      clock.t += Math.min(dt, 50);
      slow = dt > 24 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 24) return fallback();
    }
    last = now;
    let i = 0;
    while (i + 1 < starts.length && clock.t >= starts[i + 1]) i++;
    setCaption(i);
    if (!scene.loop && clock.t >= total) { clock.t = total; paint(); return finish(); }
    paint();
    frame = requestAnimationFrame(tick);
  }
  function play() {
    clock.t = 0; shown = -1; done = false; playing = true; last = undefined;
    replay.hidden = true;
    region.classList.add("playing");
    cancelAnimationFrame(frame); frame = requestAnimationFrame(tick);
  }
  replay.addEventListener("click", play);
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible && !done && !playing && !region.hasAttribute("data-manual")) play();
    else if (visible && playing) { cancelAnimationFrame(frame); frame = requestAnimationFrame(tick); }
  }, {threshold: .35});
  observer.observe(region);
  document.addEventListener("visibilitychange", () => {
    cancelAnimationFrame(frame);
    last = undefined;
    if (!document.hidden && visible && playing) frame = requestAnimationFrame(tick);
  });
}
