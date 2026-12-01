// An idle-loaded renderer uses the coordinates from the server-rendered SVG.
export function start() {
  const region = document.querySelector("[data-scene]");
  const svg = region?.querySelector(".data-chart");
  if (!svg || !window.IntersectionObserver) return;
  const canvas = document.createElement("canvas");
  canvas.setAttribute("aria-hidden", "true");
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  region.append(canvas);
  const points = Array.from(svg.querySelectorAll("circle"), c => [c.cx.baseVal.value, c.cy.baseVal.value]);
  const line = Array.from(svg.querySelector(".law-line").points, p => [p.x,p.y]);
  const styles = getComputedStyle(region);
  const ink = styles.getPropertyValue("--soft"), red = styles.getPropertyValue("--red");
  const field = region.dataset.scene === "field";
  let visible = false, frame, last, lastDraw = 0, elapsed = 0, slow = 0, done = false;
  const end = field ? Infinity : 2800;
  const ease = t => t*t*(3-2*t);
  const resize = new ResizeObserver(() => {
    const dpr = Math.min(2, devicePixelRatio);
    canvas.width = Math.max(1, Math.round(region.clientWidth*dpr));
    canvas.height = Math.max(1, Math.round(region.clientHeight*dpr));
  });
  resize.observe(region);
  function reset() {
    canvas.remove(); svg.style.opacity = "";
    resize.disconnect(); observer.disconnect(); done = true;
  }
  function draw(now) {
    if (!visible || document.hidden || done) return;
    if (last !== undefined) {
      const dt = now-last;
      elapsed += dt;
      slow = dt>20 ? slow+1 : Math.max(0,slow-1);
      if (slow > 15) { document.documentElement.dataset.motion = "1"; reset(); return; }
    }
    last = now;
    if (elapsed >= end) {reset(); return;}
    if (now-lastDraw >= 1000/30) {
      lastDraw = now;
      ctx.setTransform(canvas.width/500,0,0,canvas.height/190,0,0);
      ctx.clearRect(0,0,500,190);
      const progress = ease(Math.min(1,elapsed/1100));
      ctx.fillStyle = ink;
      for (let i=0; i<Math.ceil(points.length*progress); i++) {
        let [x,y] = points[i];
        if (field) {x += Math.sin(elapsed/2400+i)*1.3; y += Math.cos(elapsed/2800+i)*1.1;}
        ctx.beginPath(); ctx.arc(x,y,2,0,2*Math.PI); ctx.fill();
      }
      const trace = ease(Math.max(0,Math.min(1,(elapsed-450)/1250)));
      ctx.beginPath(); ctx.strokeStyle = red; ctx.lineWidth = 2;
      line.slice(0,Math.ceil(trace*line.length)).forEach(([x,y],i) => {if (i) ctx.lineTo(x,y); else ctx.moveTo(x,y);});
      ctx.stroke();
    }
    frame = requestAnimationFrame(draw);
  }
  function activate() {
    cancelAnimationFrame(frame); last = undefined;
    if (visible && !document.hidden && !done) {svg.style.opacity = ".15"; frame = requestAnimationFrame(draw);}
  }
  const observer = new IntersectionObserver(([entry]) => {visible = entry.isIntersecting; activate();});
  observer.observe(region); document.addEventListener("visibilitychange", activate);
}
