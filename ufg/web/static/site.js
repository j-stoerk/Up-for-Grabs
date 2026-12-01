// The HTML contains the complete leaderboard, plots and navigation.
(() => {
  const root = document.documentElement;
  root.classList.add("js");
  const sceneURL = document.currentScript.dataset.scene;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const connection = navigator.connection;
  const limited = reduced || connection?.saveData || /(^|-)2g|3g/.test(connection?.effectiveType || "") ||
    (navigator.deviceMemory && navigator.deviceMemory < 4) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4);
  root.dataset.motion = limited ? "0" : "1";
  const ease = "cubic-bezier(.2,.8,.2,1)";
  const move = (node, frames, ms = 200) => root.dataset.motion !== "0" && node.animate?.(frames, {duration: ms, easing: ease});

  if (!limited && !matchMedia("(pointer: coarse)").matches && document.querySelector("[data-scene],.tour-step")) {
    const probe = () => {
      if (document.hidden) return;
      let first, previous, frames = 0, slow = 0;
      function sample(now) {
        if (document.hidden) return;
        if (first === undefined) first = now;
        else { frames++; if (now - previous > 22) slow++; }
        previous = now;
        if (now - first < 1000) requestAnimationFrame(sample);
        else if (frames >= 50 && slow < frames / 10) {
          root.dataset.motion = "2";
          import(sceneURL).then(m => m.start()).catch(() => { root.dataset.motion = "1"; });
        }
      }
      requestAnimationFrame(sample);
    };
    if ("requestIdleCallback" in window) requestIdleCallback(probe, {timeout: 3000});
    else setTimeout(probe, 500);
  }
  document.addEventListener("click", async event => {
    const copy = event.target.closest(".copy");
    if (!copy) return;
    const code = copy.closest(".command").querySelector("code");
    try {
      await navigator.clipboard.writeText(code.textContent);
      copy.textContent = "✓";
      copy.setAttribute("aria-label", "Copied");
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    }
  });
  // Header popovers close on an outside click or Escape.
  document.addEventListener("click", e => {
    for (const menu of document.querySelectorAll("details.connect-menu[open],details.mobile-menu[open]"))
      if (!menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    for (const menu of document.querySelectorAll("details.connect-menu[open]")) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  const palette = document.getElementById("palette");
  const openPalette = () => {
    palette.showModal();
    palette.querySelector("input").focus();
  };
  document.querySelector("[data-palette]")?.addEventListener("click", openPalette);
  palette?.querySelector("input").addEventListener("input", e => {
    for (const link of palette.querySelectorAll("nav a"))
      link.hidden = !link.textContent.toLowerCase().includes(e.target.value.toLowerCase().trim());
  });
  document.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (palette.open) palette.close(); else openPalette();
    }
  });

  const form = document.getElementById("formula-form");
  if (form) {
    let timer, controller;
    const preview = document.getElementById("preview");
    form.elements.formula.addEventListener("input", () => {
      clearTimeout(timer);
      controller?.abort();
      timer = setTimeout(async () => {
        controller = new AbortController();
        try {
          const response = await fetch("/playground/preview", {
            method: "POST", body: new URLSearchParams(new FormData(form)), signal: controller.signal,
          });
          if (!response.ok && response.status !== 422) return;
          const oldCurve = preview.querySelector(".law-line")?.getAttribute("points");
          preview.innerHTML = await response.text();
          const line = preview.querySelector(".law-line");
          if (root.dataset.motion !== "0" && line && oldCurve && oldCurve.split(" ").length === line.points.length) {
            const morph = document.createElementNS("http://www.w3.org/2000/svg", "animate");
            morph.setAttribute("attributeName", "points");
            morph.setAttribute("values", oldCurve + ";" + line.getAttribute("points"));
            morph.setAttribute("dur", ".24s");
            morph.setAttribute("calcMode", "spline");
            morph.setAttribute("keySplines", ".2 .8 .2 1");
            line.append(morph);
            morph.beginElement();
          }
        } catch { /* The full-page Preview button remains available. */ }
      }, 420);
    });
  }
  let audio, sound = false;
  const toggleSound = () => {
    if (!audio && window.AudioContext) audio = new AudioContext();
    if (audio) { audio.resume().catch(() => {}); sound = !sound; }
    return sound;
  };
  const cue = () => {
    if (!sound || !audio || audio.state !== "running") return;
    const tone = audio.createOscillator(), gain = audio.createGain();
    tone.connect(gain); gain.connect(audio.destination);
    gain.gain.setValueAtTime(.035, audio.currentTime);
    gain.gain.exponentialRampToValueAtTime(.001, audio.currentTime + .14);
    tone.frequency.value = 620;
    tone.start(); tone.stop(audio.currentTime + .15);
  };
  const board = document.getElementById("board-rows"), feed = document.getElementById("feed-events");
  if (board || feed) {
    let stream, polling, updateTimer, active = true;
    let since = (board || feed).dataset.since || "0";
    async function refresh(record = false) {
      if (document.hidden) return;
      const url = board ? "/leaderboard/rows?tab=" + encodeURIComponent(board.dataset.tab) : "/feed";
      try {
        const response = await fetch(url, {cache: "no-store"});
        if (!response.ok || document.hidden) return;
        const html = await response.text();
        if (feed) {
          const doc = new DOMParser().parseFromString(html, "text/html");
          const newFeed = doc.getElementById("feed-events");
          if (newFeed) { feed.replaceChildren(...newFeed.childNodes); since = newFeed.dataset.since; }
          return;
        }
        const positions = new Map(Array.from(board.querySelectorAll("tr[data-row]"), r => [r.dataset.row, r.getBoundingClientRect().top]));
        board.innerHTML = html;
        for (const row of board.querySelectorAll("tr[data-row]")) {
          const delta = positions.get(row.dataset.row) - row.getBoundingClientRect().top;
          if (Number.isFinite(delta) && delta) move(row, [{transform:"translateY(" + delta + "px)"},{transform:"translateY(0)"}]);
        }
        if (record) {
          move(board, [{opacity:.5},{opacity:1}], 250);
          const row = board.querySelector("tbody tr");
          if (row) { row.classList.add("record-row"); setTimeout(() => row.classList.remove("record-row"), 1200); }
          cue();
        }
      } catch { /* Retry on the next event or poll. */ }
    }
    function stop() { stream?.close(); stream = undefined; clearInterval(polling); polling = undefined; clearTimeout(updateTimer); }
    function start() {
      stop();
      if (document.hidden || !active) return;
      const poll = () => { stop(); polling = setInterval(refresh, 20000); };
      if (!window.EventSource) { poll(); return; }
      stream = new EventSource("/events?since=" + encodeURIComponent(since));
      let record = false;
      stream.onmessage = e => {
        since = e.lastEventId;
        const item = JSON.parse(e.data);
        record ||= item.kind === "record";
        clearTimeout(updateTimer);
        updateTimer = setTimeout(() => { refresh(record); record = false; }, 120);
      };
      stream.onerror = poll;
    }
    document.addEventListener("visibilitychange", start);
    window.addEventListener("pagehide", () => {active = false; stop();});
    window.addEventListener("pageshow", () => {active = true; start();});
    document.addEventListener("keydown", e => { if (!e.metaKey && !e.ctrlKey && e.key.toLowerCase() === "m" && !palette.open) toggleSound(); });
    start();
  }
  const tour = document.getElementById("tour");
  if (tour) {
    const slides = Array.from(tour.querySelectorAll(".tour-step"));
    let current = 0, overview = false, notes = false, timer;
    const button = name => tour.querySelector('[data-tour="' + name + '"]');
    function show(i) {
      current = (i + slides.length) % slides.length;
      slides.forEach((s,j) => { s.hidden = !overview && j !== current; s.querySelector("aside").hidden = !notes; });
      if (!overview) move(slides[current], [{opacity:.4,transform:"translateY(6px)"},{opacity:1,transform:"none"}]);
    }
    function action(name) {
      if (name === "next") {show(current+1); cue();}
      if (name === "previous") show(current-1);
      if (name === "overview") {overview = !overview; show(current);}
      if (name === "notes") {notes = !notes; show(current);}
      if (name === "autoplay") {
        if (timer) {clearInterval(timer); timer = null;}
        else timer = setInterval(() => { if (!document.hidden) show(current+1); }, 90000/slides.length);
        button(name).textContent = timer ? "Pause" : "Autoplay";
      }
      if (name === "fullscreen") {
        if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
        else tour.requestFullscreen?.().catch(() => {});
      }
      if (name === "sound") button(name).textContent = toggleSound() ? "Sound on" : "Sound off";
    }
    tour.addEventListener("click", e => {const target = e.target.closest("[data-tour]"); if (target) action(target.dataset.tour);});
    const keys = {arrowright:"next"," ":"next",arrowleft:"previous",a:"autoplay",f:"fullscreen",n:"notes",m:"sound",o:"overview"};
    document.addEventListener("keydown", e => {
      if (e.altKey || e.metaKey || e.ctrlKey || palette.open || e.target.closest("input,textarea,button,a")) return;
      const name = keys[e.key.toLowerCase()]; if (name) {e.preventDefault(); action(name);}
    });
    show(0);
  }
})();
