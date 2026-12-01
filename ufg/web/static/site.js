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
  const move = (node, frames, ms = 200, delay = 0) => root.dataset.motion !== "0" &&
    node.animate?.(frames, {duration:ms, delay, easing:ease, fill:delay ? "backwards" : "none"});

  if (!limited && !matchMedia("(pointer: coarse)").matches &&
      document.querySelector("[data-scene],.tour-step,#formula-form")) {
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
          animateArrival();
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

  function countTo(node, from, to, duration) {
    if (!node || !Number.isFinite(from) || !Number.isFinite(to) || from === to || root.dataset.motion === "0") return;
    const label = node.textContent;
    const format = new Intl.NumberFormat(undefined, {maximumSignificantDigits: 4});
    const started = performance.now();
    function step(now) {
      if (!node.isConnected) return;
      const p = Math.min(1, (now - started) / duration);
      node.textContent = p === 1 || document.hidden ? label : format.format(to + (from - to) * (1 - p) ** 3);
      if (p < 1 && !document.hidden) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function morphChart(oldChart, chart) {
    if (!oldChart || !chart || root.dataset.motion !== "2") return;
    const duration = "320ms";
    for (const selector of [".law-line", ".law-dot", ".residual"]) {
      const current = chart.querySelectorAll(selector), previous = oldChart.querySelectorAll(selector);
      if (current.length !== previous.length) continue;
      current.forEach((element, index) => {
        const attrs = element.tagName === "polyline" ? ["points"] :
          element.tagName === "line" ? ["y1", "y2"] : ["cy"];
        for (const name of attrs) {
          const from = previous[index].getAttribute(name), to = element.getAttribute(name);
          if (!from || !to || from.split(" ").length !== to.split(" ").length) continue;
          const animation = document.createElementNS("http://www.w3.org/2000/svg", "animate");
          for (const [key, value] of Object.entries({attributeName:name, from, to, dur:duration,
                   calcMode:"spline", keyTimes:"0;1", keySplines:".18 .82 .25 1", begin:"indefinite"})) {
            animation.setAttribute(key, value);
          }
          animation.addEventListener("endEvent", () => animation.remove(), {once:true});
          element.append(animation);
          animation.beginElement();
        }
      });
    }
  }

  const solved = document.querySelector("[data-explained]");
  if (solved && !limited) {
    const key = "explained:" + solved.dataset.explained;
    try {
      if (!sessionStorage.getItem(key)) {
        sessionStorage.setItem(key, "seen");
        document.querySelector(".stage[data-module]")?.setAttribute("data-manual", "");
        const reveal = document.createElement("span");
        reveal.className = "daybreak";
        reveal.setAttribute("aria-hidden", "true");
        solved.append(reveal);
        move(reveal, [{opacity:.9,transform:"scaleX(1)"},{opacity:0,transform:"scaleX(1.05)"}], 720)
          ?.finished.then(() => reveal.remove(), () => reveal.remove());
        move(solved.querySelector(".page-title"), [{opacity:.35,transform:"translateY(8px)"},{opacity:1,transform:"none"}], 560);
      }
    } catch { /* An ephemeral session can still read the explained problem. */ }
  }

  const form = document.getElementById("formula-form");
  if (form) {
    let timer, controller;
    const preview = document.getElementById("preview");
    form.elements.formula.addEventListener("input", () => {
      clearTimeout(timer);
      controller?.abort();
      timer = setTimeout(async () => {
        const request = controller = new AbortController();
        try {
          const response = await fetch("/playground/preview", {
            method: "POST", body: new URLSearchParams(new FormData(form)), signal: request.signal,
          });
          if (!response.ok && response.status !== 422) return;
          const html = await response.text();
          if (request.signal.aborted) return;
          const oldChart = preview.querySelector("svg");
          const previous = Number(preview.querySelector("[data-score]")?.dataset.score);
          preview.innerHTML = html;
          morphChart(oldChart, preview.querySelector("svg"));
          const score = preview.querySelector("[data-score]");
          countTo(score, previous, Number(score?.dataset.score), 320);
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

  function animateArrival() {
    if (!board || document.hidden || !board.checkVisibility?.()) return;
    board.querySelectorAll("tbody tr[data-row]").forEach((row, i) => {
      row.animate([{opacity:.3,transform:"translateY(7px)"},{opacity:1,transform:"none"}],
        {duration:420, delay:i*30, easing:ease, fill:"backwards"});
      const score = row.querySelector("[data-score]");
      countTo(score, 0, Number(score?.dataset.score), 600 + i * 30);
      const line = row.querySelector(".spark polyline");
      if (line) {
        const length = line.getTotalLength();
        line.animate([{strokeDasharray:`${length} ${length}`,strokeDashoffset:length},
          {strokeDasharray:`${length} ${length}`,strokeDashoffset:0}],
          {duration:680, delay:i*30, easing:ease, fill:"backwards"});
      }
    });
  }

  function gapValue(row) { return Number(row.querySelector("[data-gap]")?.dataset.gap); }
  function showGaps(parent) {
    for (const bar of parent.querySelectorAll("[data-gap]")) bar.style.setProperty("--fill", bar.dataset.gap);
  }
  function celebrate(row, previousGap) {
    if (root.dataset.motion === "0") return;
    row.classList.add("record-row");
    const chip = row.querySelector(".record-chip");
    chip.hidden = false;
    const wash = document.createElement("span");
    wash.className = "record-wash";
    wash.setAttribute("aria-hidden", "true");
    board.append(wash);
    wash.animate([{transform:"translateX(-104%)",opacity:0},{opacity:.65,offset:.38},
      {transform:"translateX(104%)",opacity:0}],{duration:480,easing:ease})
      .finished.then(() => wash.remove(), () => wash.remove());
    const bar = row.querySelector("[data-gap]");
    if (bar && Number.isFinite(previousGap)) move(bar, [{transform:`scaleX(${previousGap})`},
      {transform:`scaleX(${gapValue(row)})`}], 420, 500);
    setTimeout(() => { row.classList.remove("record-row"); chip.hidden = true; }, 2400);
    cue();
  }
  if (board || feed) {
    let stream, polling, updateTimer, active = true;
    let since = (board || feed).dataset.since || "0";
    if (board) showGaps(board);
    let version = 0;
    async function refresh(recordIds = new Set()) {
      const currentVersion = ++version;
      if (document.hidden) return;
      const url = board ? "/leaderboard/rows?tab=" + encodeURIComponent(board.dataset.tab) : "/feed";
      try {
        const response = await fetch(url, {cache: "no-store"});
        if (!response.ok || document.hidden) return;
        const html = await response.text();
        if (document.hidden || currentVersion !== version) return;
        if (feed) {
          const doc = new DOMParser().parseFromString(html, "text/html");
          const newFeed = doc.getElementById("feed-events");
          if (newFeed) { feed.replaceChildren(...newFeed.childNodes); since = newFeed.dataset.since; }
          return;
        }
        const old = new Map(Array.from(board.querySelectorAll("tr[data-row]"), row => [row.dataset.row, {
          top:row.getBoundingClientRect().top, gap:gapValue(row), score:Number(row.querySelector("[data-score]")?.dataset.score),
          records:row.dataset.records,
        }]));
        board.innerHTML = html;
        showGaps(board);
        let celebrated = false;
        for (const row of board.querySelectorAll("tr[data-row]")) {
          const previous = old.get(row.dataset.row);
          const delta = previous ? previous.top - row.getBoundingClientRect().top : 10;
          const record = row.dataset.records.split(" ").some(id => recordIds.has(id));
          if (delta) move(row, [{transform:`translateY(${delta}px)`,opacity:previous ? 1 : .45},
            {transform:"translateY(0)",opacity:1}], record ? 340 : 190, record ? 220 : 0);
          const score = row.querySelector("[data-score]");
          countTo(score, previous?.score, Number(score?.dataset.score), 360);
          if (record && !celebrated && row.dataset.records !== previous?.records) {
            celebrate(row, previous?.gap);
            celebrated = true;
          }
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
      let records = new Set();
      stream.onmessage = e => {
        since = e.lastEventId;
        const item = JSON.parse(e.data);
        if (item.kind === "record" && item.submission_id) records.add(item.submission_id);
        clearTimeout(updateTimer);
        updateTimer = setTimeout(() => { refresh(records); records = new Set(); }, 120);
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
      tour.querySelector(".tour-index").textContent = overview ? "Overview" : (current + 1) + " / " + slides.length;
      button("overview").setAttribute("aria-pressed", String(overview));
      button("notes").setAttribute("aria-pressed", String(notes));
      tour.dispatchEvent(new Event("tour-slide"));
      if (!overview) move(slides[current], [{opacity:.5,transform:"translateY(6px)"},{opacity:1,transform:"none"}]);
    }
    function action(name) {
      if (name === "next") {show(current+1); cue();}
      if (name === "previous") show(current-1);
      if (name === "overview") {overview = !overview; show(current);}
      if (name === "notes") {
        notes = !notes;
        slides.forEach(slide => { slide.querySelector("aside").hidden = !notes; });
        button(name).setAttribute("aria-pressed", String(notes));
      }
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
