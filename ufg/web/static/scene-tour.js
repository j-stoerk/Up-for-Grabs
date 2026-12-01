// The accessible SVGs are also the final frames of the tour. One canvas
// plays the active slide and yields back to the SVG when its beats finish.
export function start(tour) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  if (!ctx || !window.IntersectionObserver) return;
  canvas.className = "tour-canvas";
  canvas.setAttribute("aria-hidden", "true");
  let picture, groups, colors, visible = false, frame = 0, last;
  let time = 0, slow = 0;
  const duration = 1800;
  const bounds = new ResizeObserver(resize);
  const viewport = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    schedule();
  }, {threshold: .2});

  function resize() {
    if (!picture) return;
    const density = Math.min(2, devicePixelRatio || 1);
    canvas.width = Math.round(picture.clientWidth * density);
    canvas.height = Math.round(picture.clientHeight * density);
    draw();
  }

  function progress(value) {
    const p = Math.min(1, Math.max(0, value));
    return p * p * (3 - 2 * p);
  }

  function path(element) {
    if (element.tagName === "path") return new Path2D(element.getAttribute("d"));
    const trace = new Path2D();
    const n = key => Number(element.getAttribute(key));
    if (element.tagName === "circle") trace.arc(n("cx"), n("cy"), n("r"), 0, Math.PI * 2);
    else trace.roundRect(n("x"), n("y"), n("width"), n("height"), n("rx"));
    return trace;
  }

  function draw() {
    ctx.setTransform(canvas.width / 500, 0, 0, canvas.height / 320, 0, 0);
    ctx.clearRect(0, 0, 500, 320);
    const scene = Number(picture.closest(".tour-step").id.split("-").pop()) - 1;
    groups.forEach(({ink, paths}, index) => {
      ctx.lineWidth = index === 0 ? 1.6 : 2.4;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = ctx.fillStyle = colors[ink];
      paths.forEach(({trace, point}, i) => {
        const delay = index * 190 + (i / paths.length) * 460;
        const p = progress((time - delay) / (scene === 4 ? 1060 : 680));
        if (!p) return;
        ctx.save();
        ctx.globalAlpha = p;
        if (scene === 4 && index === 1) {
          ctx.beginPath();
          ctx.rect(0, 0, 70 + 380 * p, 320);
          ctx.clip();
        } else {
          const direction = scene === 3 ? 1 : -1;
          ctx.translate(direction * 28 * (1 - p), point ? -18 * (1 - p) : 0);
        }
        ctx[point && scene === 1 ? "fill" : "stroke"](trace);
        ctx.restore();
      });
    });
  }

  function finish() {
    cancelAnimationFrame(frame);
    frame = 0;
    last = undefined;
    picture?.classList.remove("tour-playing");
    canvas.remove();
  }
  function tick(now) {
    frame = 0;
    if (!visible || document.hidden) { last = undefined; return; }
    if (last !== undefined) {
      const dt = now - last;
      time += Math.min(dt, 50);
      slow = dt > 24 ? slow + 1 : Math.max(0, slow - 1);
    }
    last = now;
    if (slow > 18) { document.documentElement.dataset.motion = "1"; finish(); return; }
    if (time >= duration) { finish(); return; }
    draw();
    schedule();
  }
  function schedule() {
    if (!visible || document.hidden) {
      cancelAnimationFrame(frame);
      frame = 0;
      last = undefined;
    } else if (canvas.isConnected && !frame) frame = requestAnimationFrame(tick);
  }
  function show() {
    finish();
    viewport.disconnect();
    bounds.disconnect();
    const shown = tour.querySelectorAll(".tour-step:not([hidden])");
    if (shown.length !== 1 || document.documentElement.dataset.motion !== "2") return;
    picture = shown[0].querySelector(".tour-picture");
    const art = picture.querySelector("svg");
    const styles = getComputedStyle(picture);
    colors = Object.fromEntries(["soft", "ink", "red"].map(key => [key, styles.getPropertyValue("--" + key).trim()]));
    groups = Array.from(art.children, group => ({
      ink: group.classList.contains("tour-record") ? "red" : group.classList.contains("tour-ink") ? "ink" : "soft",
      paths: Array.from(group.children, element => ({trace: path(element), point: element.tagName === "circle"})),
    }));
    time = slow = 0;
    visible = false;
    picture.append(canvas);
    resize();
    picture.classList.add("tour-playing");
    viewport.observe(picture);
    bounds.observe(picture);
  }

  tour.addEventListener("tour-slide", show);
  document.addEventListener("visibilitychange", schedule);
  show();
}
