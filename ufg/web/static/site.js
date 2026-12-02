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

  // Tier 1: every figure draws itself in once it scrolls into view. Lines trace left to right,
  // marks pop in by x position, fills and labels fade. The page's primary scene is left to the
  // tier-2 film on capable desktops. Everything ends on the unchanged server-rendered SVG.
  const primary = document.querySelector("#tour[data-module]") || document.querySelector("[data-scene][data-module]");
  const filmCandidate = !limited && !matchMedia("(pointer: coarse)").matches && primary;
  const figures = reduced || !window.IntersectionObserver || !Element.prototype.animate ? [] :
    [...document.querySelectorAll(".stage svg, svg.data-chart, svg.pareto, svg.trend, svg.spark")]
      .filter((svg, i, all) => all.indexOf(svg) === i && !(filmCandidate && primary.contains(svg)));
  const drawIn = svg => {
    const width = svg.viewBox?.baseVal?.width || 500, spark = svg.classList.contains("spark");
    const marks = [...svg.querySelectorAll("circle,rect,polygon,polyline,path,line,text,use")]
      .filter(el => !el.closest("defs,clipPath") && !el.classList.contains("grid-line"));
    const span = spark ? 500 : marks.length > 1500 ? 600 : 900;
    const at = el => {
      const x = +(el.getAttribute("cx") ?? el.getAttribute("x") ?? el.getAttribute("x1") ?? 0);
      return Math.max(0, Math.min(1, x / width));
    };
    for (const el of marks) {
      const tag = el.tagName.toLowerCase(), style = getComputedStyle(el);
      const stroked = (tag === "polyline" || tag === "path" || tag === "line") && style.fill === "none" && style.strokeDasharray === "none";
      let length = 0;
      if (stroked) try { length = el.getTotalLength(); } catch { /* not rendered */ }
      if (length > 0) {
        el.animate([{strokeDasharray: `${length} ${length}`, strokeDashoffset: length},
                    {strokeDasharray: `${length} ${length}`, strokeDashoffset: 0}],
                   {duration: spark ? 700 : 1300, delay: spark ? 0 : 250, easing: ease, fill: "backwards"});
      } else if (tag === "circle" || (tag === "rect" && marks.length > 40)) {
        el.style.transformBox = "fill-box"; el.style.transformOrigin = "center";
        el.animate([{opacity: 0, transform: "scale(0)"}, {opacity: style.opacity, transform: "scale(1)"}],
                   {duration: 380, delay: 150 + at(el) * span, easing: "cubic-bezier(.3,1.5,.5,1)", fill: "backwards"});
      } else {
        el.animate([{opacity: 0}, {opacity: style.opacity}], {duration: 500, delay: tag === "text" ? span : 200 + at(el) * span * .6,
                                                 easing: ease, fill: "backwards"});
      }
    }
  };
  if (figures.length) {
    for (const svg of figures) svg.dataset.draw = "pending";
    const seen = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        seen.unobserve(entry.target);
        drawIn(entry.target);
        entry.target.dataset.draw = "done";
      }
    }, {threshold: .2});
    for (const svg of figures) seen.observe(svg);
  }

  // A problem page plays its figure's film straight away, once the page transition has settled;
  // the film itself falls back to the static picture if frames run slow.
  if (filmCandidate && document.querySelector("[data-problem]")) {
    setTimeout(() => {
      root.dataset.motion = "2";
      import(sceneURL).then(m => m.start()).catch(() => { root.dataset.motion = "1"; });
    }, 450);
  } else if (filmCandidate || (!limited && !matchMedia("(pointer: coarse)").matches && document.querySelector(".tour-step,#formula-form"))) {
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
  // Tile homepage: one mosaic. On a desktop it fills the viewport exactly. The grid is chosen for
  // the tiles on screen, so cells stay close to one shape; spare cells are taken up by problem tiles
  // that grow to 2×1 or 1×2. Filtering by category re-plans the grid and the tiles glide to their places.
  const mosaic = document.querySelector("[data-mosaic]");
  if (mosaic) {
    const tiles = [...mosaic.querySelectorAll(".problem-tile")];
    const pager = mosaic.querySelector("[data-pager]"), pagerLabel = pager.querySelector("[data-pager-label]");
    const tools = mosaic.querySelector(".catalog-tools"), categorySelect = tools.querySelector("select");
    const boardDialog = document.getElementById("catalog-board"), boardTile = mosaic.querySelector(".t-board");
    const boardPosition = document.createComment("");
    boardTile.before(boardPosition);
    const cats = [...document.querySelectorAll("[data-categories] [data-category]")];
    let category = cats.find(c => c.hasAttribute("aria-current"))?.dataset.category || "", pageIndex = 0;
    const compactMode = matchMedia("(max-width: 839px), (max-height: 599px)");
    for (const control of document.querySelectorAll("[data-leaderboard]")) control.addEventListener("click", event => {
      if (!mosaic.hasAttribute("data-compact")) return;
      event.preventDefault();
      palette.close();
      boardDialog.showModal();
    });
    const spanOf = el => (el.dataset.span || "1x1").split("x").map(Number);
    const pick = list => list[Math.floor(Math.random() * list.length)];
    const clear = el => { el.style.gridColumn = el.style.gridRow = ""; delete el.dataset.grown; };
    const fixedTiles = () => [...mosaic.children].filter(el => el.classList.contains("tile") &&
      !el.classList.contains("problem-tile") && el !== pager && getComputedStyle(el).display !== "none");

    function pack(cols, rows, items, grow, compact) {
      const grid = Array.from({length: rows}, () => Array(cols).fill(null));
      const fitsAt = (c, r, w, h) => r + h <= rows && c + w <= cols &&
        grid.slice(r, r + h).every(line => line.slice(c, c + w).every(cell => !cell));
      const put = (el, c, r, w, h) => { for (let y = r; y < r + h; y++) for (let x = c; x < c + w; x++) grid[y][x] = el; return [c, r, w, h]; };
      const placed = new Map();
      if (items.includes(pager)) placed.set(pager, put(pager, cols - 1, rows - 1, 1, 1));
      if (compact) placed.set(brandTile, put(brandTile, 0, 0, cols, 1));
      function vacancies(w, h) {
        const spots = [];
        for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) if (fitsAt(c, r, w, h)) spots.push([c, r]);
        return spots;
      }
      // Every large tile, the headline and the category filter included, takes a random free spot.
      for (const el of items.filter(el => !placed.has(el) && spanOf(el)[0] * spanOf(el)[1] > 1).sort(() => Math.random() - .5)) {
        const [w, h] = spanOf(el);
        // On a re-plan (a new category), large tiles keep their cell when it is still free.
        const kept = lastSpots.get(keyOf(el));
        if (kept && fitsAt(kept[0], kept[1], w, h)) { placed.set(el, put(el, kept[0], kept[1], w, h)); continue; }
        const spots = vacancies(w, h);
        if (!spots.length) return null;
        const [c, r] = pick(spots); placed.set(el, put(el, c, r, w, h));
      }
      for (const el of grow) {
        const wide = pick(vacancies(2, 1));
        const spot = wide || pick(vacancies(1, 2));
        if (!spot) break;
        placed.set(el, put(el, ...spot, wide ? 2 : 1, wide ? 1 : 2));
      }
      // Spread navigation across rows before filling the remaining cells with problems.
      const navCount = grid.map(row => row.filter(el => el?.classList.contains("nav")).length);
      for (const el of items.filter(el => el.classList.contains("t-action"))) {
        const spots = vacancies(1, 1);
        if (!spots.length) return null;
        const fewest = Math.min(...spots.map(([, r]) => navCount[r]));
        const [c, r] = pick(spots.filter(([, r]) => navCount[r] === fewest));
        placed.set(el, put(el, c, r, 1, 1));
        navCount[r]++;
      }
      for (const el of items.filter(el => !placed.has(el))) {
        const spot = vacancies(1, 1)[0];
        if (!spot) return null;
        placed.set(el, put(el, ...spot, 1, 1));
      }
      // Any cell still empty is absorbed by a neighbouring single tile.
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        if (grid[r][c]) continue;
        const near = [[c - 1, r, "x"], [c + 1, r, "x"], [c, r - 1, "y"], [c, r + 1, "y"]].find(([x, y]) => {
          const el = grid[y]?.[x]; const box = el && el !== pager && placed.get(el);
          return box && box[2] === 1 && box[3] === 1;
        });
        if (!near) continue;
        const el = grid[near[1]][near[0]], box = placed.get(el);
        const merged = near[2] === "x" ? [Math.min(c, box[0]), r, 2, 1] : [c, Math.min(r, box[1]), 1, 2];
        placed.set(el, put(el, ...merged));
      }
      return placed;
    }

    // The headline tile carries the category filter; it takes the smallest span in which both fit.
    const brandTile = mosaic.querySelector(".t-brand");
    const growing = [...mosaic.querySelectorAll("[data-spans]")];
    const lastSpots = new Map();
    const keyOf = el => el.getAttribute("href") || (el.hasAttribute("data-palette") ? "search"
      : [...el.classList].find(c => c.startsWith("t-") || c === "pager"));
    // Coming back from a problem (or with the back button) restores the arrangement that was left.
    const navigation = performance.getEntriesByType?.("navigation")[0];
    let restoring = false;
    try {
      restoring = navigation?.type === "back_forward" || !!sessionStorage.getItem("ufg:from");
      sessionStorage.removeItem("ufg:from");
    } catch { /* private mode */ }
    let saved = null, pageSpans = {};
    try { saved = restoring ? JSON.parse(sessionStorage.getItem("ufg:catalog-layout") || "null") : null; } catch { saved = null; }
    if (saved?.category === category && saved.compact === compactMode.matches) pageIndex = saved.pageIndex || 0;

    function plan(chosen, compact) {
      const style = getComputedStyle(mosaic), gap = parseFloat(style.rowGap) || 10;
      const width = mosaic.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const height = mosaic.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
      const maxCols = Math.max(compact ? 2 : 4, Math.floor((width + gap) / ((compact ? 144 : 118) + gap)));
      const maxRows = Math.max(compact ? 2 : 3, Math.floor((height + gap) / ((compact ? 104 : 84) + gap)));
      if (compact) brandTile.dataset.span = `${maxCols}x1`;
      const fixedCells = fixedTiles().reduce((n, el) => n + spanOf(el)[0] * spanOf(el)[1], 0);
      const capacity = maxCols * maxRows - fixedCells;
      const roomyCells = Math.floor((width + gap) / (184 + gap)) * Math.floor((height + gap) / (128 + gap));
      const room = compact ? capacity : Math.min(capacity, Math.max(8, roomyCells - fixedCells));
      const paged = chosen.length > room;
      // Leave space for wide problem tiles on full pages.
      const size = paged ? Math.max(1, room - 1 - (compact ? 0 : Math.floor((room - 1) / 5))) : chosen.length;
      const pages = Math.max(1, Math.ceil(chosen.length / Math.max(1, size)));
      pageIndex %= pages;
      const shown = chosen.slice(pageIndex * size, (pageIndex + 1) * size);
      const displayed = fixedCells + shown.length + (paged ? 1 : 0);
      // The final page uses the same grid shape as the full pages.
      const total = paged ? fixedCells + room : displayed;
      // Pick the column count whose cells come closest to a 4:3 shape, with few spare cells.
      let best = null;
      for (let cols = compact ? maxCols : 4; cols <= maxCols; cols++) {
        const rows = Math.ceil(total / cols);
        if (rows > maxRows || rows < 2) continue;
        const cellW = (width - (cols - 1) * gap) / cols, cellH = (height - (rows - 1) * gap) / rows;
        const cost = Math.abs(Math.log(cellW / cellH / 1.33)) + (cols * rows - total) * .06;
        if (!best || cost < best.cost) best = {cols, rows, cellW, cellH, cost};
      }
      best ||= {cols: maxCols, rows: maxRows, cellW: (width - (maxCols - 1) * gap) / maxCols, cellH: (height - (maxRows - 1) * gap) / maxRows};
      return {...best, shown, paged, pages, size, spare: best.cols * best.rows - displayed};
    }

    const layout = (animate, compact = compactMode.matches) => {
      const chosen = tiles.filter(t => !category || t.dataset.category === category);
      const before = animate ? new Map([...mosaic.children].map(el => [el, el.getBoundingClientRect()])) : null;
      [...mosaic.children].forEach(clear);
      mosaic.style.gridTemplateColumns = mosaic.style.gridTemplateRows = "";
      mosaic.toggleAttribute("data-compact", compact);
      tools.hidden = !compact;
      if (compact && !boardDialog.contains(boardTile)) boardDialog.append(boardTile);
      if (!compact && boardDialog.contains(boardTile)) {
        boardDialog.close();
        boardPosition.after(boardTile);
      }
      mosaic.dataset.fit = ""; document.body.classList.add("fit");
      for (const el of growing) {
        const key = keyOf(el);
        el.dataset.span = (saved?.compact === compact && saved.spans?.[key]) || pageSpans[key] || el.dataset.spans.split(" ")[0];
      }
      const g = plan(chosen, compact);
      for (const t of tiles) t.hidden = !g.shown.includes(t);
      pager.hidden = !g.paged;
      if (g.paged) {
        const rest = chosen.length - pageIndex * g.size - g.shown.length;
        pager.querySelector("[data-pager-more]").textContent = rest > 0 ? `${rest} more` : "Back to the start";
        pagerLabel.textContent = `Page ${pageIndex + 1} of ${g.pages}`;
      }
      const items = [...mosaic.children].filter(el => el.classList.contains("tile") && !el.hidden && getComputedStyle(el).display !== "none");
      const signature = [g.cols, g.rows, category, pageIndex, items.map(keyOf).sort().join(",")].join("/");
      let placed = null;
      if (saved && saved.cells && saved.signature === signature) {
        const byKey = new Map(items.map(el => [keyOf(el), el]));
        placed = new Map(Object.entries(saved.cells).map(([key, box]) => [byKey.get(key), box]).filter(([el]) => el));
        if (placed.size !== items.length) placed = null;
      }
      saved = null;
      for (let extra = g.spare, tries = 0; extra >= 0 && !placed; tries = (tries + 1) % 3, extra -= tries ? 0 : 1) {
        const grow = new Set([...g.shown].sort(() => Math.random() - .5).slice(0, extra));
        placed = pack(g.cols, g.rows, items, grow, compact);
      }
      if (!placed && !compact) return layout(animate, true);
      if (!placed) return;
      mosaic.style.gridTemplateColumns = `repeat(${g.cols}, minmax(0, 1fr))`;
      mosaic.style.gridTemplateRows = `repeat(${g.rows}, minmax(0, 1fr))`;
      mosaic.style.setProperty("--cell-w", g.cellW + "px");
      mosaic.style.setProperty("--cell-h", g.cellH + "px");
      for (const [el, [c, r, w, h]] of placed) {
        el.style.gridColumn = `${c + 1} / span ${w}`;
        el.style.gridRow = `${r + 1} / span ${h}`;
        if (el.classList.contains("problem-tile")) el.toggleAttribute("data-grown", w * h > 1);
      }
      if (brandTile) {
        const box = brandTile.getBoundingClientRect();
        brandTile.style.setProperty("--tile-w", box.width + "px"); brandTile.style.setProperty("--tile-h", box.height + "px");
      }
      // A tile that lists larger spans (the headline, the agent command) grows until its content fits.
      const spans = Object.fromEntries(growing.map(el => [keyOf(el), el.dataset.span]));
      const tight = !compact && growing.find(el => el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1);
      if (tight) {
        const options = tight.dataset.spans.split(" "), next = options[options.indexOf(tight.dataset.span) + 1];
        if (next) { spans[keyOf(tight)] = next; saved = {spans, compact}; return layout(animate); }
      }
      pageSpans = spans;
      for (const [el, box] of placed) if (box[2] * box[3] > 1 && !el.classList.contains("problem-tile")) lastSpots.set(keyOf(el), box);
      try {
        sessionStorage.setItem("ufg:catalog-layout", JSON.stringify({signature, spans, compact, category, pageIndex,
          cells: Object.fromEntries([...placed].map(([el, box]) => [keyOf(el), box]))}));
      } catch { /* storage full or disabled */ }
      if (!before || root.dataset.motion === "0") return;
      // Tiles that stay glide from where they were; new ones grow in.
      let i = 0;
      for (const [el] of placed) {
        const a = before.get(el), b = el.getBoundingClientRect();
        if (a && a.width) {
          el.animate([{transform: `translate(${a.left - b.left}px, ${a.top - b.top}px) scale(${a.width / b.width}, ${a.height / b.height})`, transformOrigin: "0 0"},
                      {transform: "none", transformOrigin: "0 0"}], {duration: 420, easing: ease});
        } else {
          el.animate([{opacity: 0, transform: "scale(.92)"}, {opacity: 1, transform: "none"}], {duration: 340, delay: 60 + 12 * i++, easing: ease, fill: "backwards"});
        }
      }
    };
    function replaceCatalogURL(href) {
      history.replaceState(null, "", href);
      if (window.navigation?.currentEntry) window.navigation.updateCurrentEntry({state: {ufgCatalog: true}});
    }
    function filterBy(link) {
      for (const other of cats) other.toggleAttribute("aria-current", other === link);
      category = categorySelect.value = link.dataset.category;
      pageIndex = 0;
      replaceCatalogURL(link.href);
      layout(true);
    }
    for (const link of cats) link.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      filterBy(link);
    });
    categorySelect.addEventListener("change", () => filterBy(cats.find(link => link.dataset.category === categorySelect.value)));
    pager.addEventListener("click", () => { pageIndex++; layout(true); });
    // The clicked tile opens into the problem page header across the navigation.
    for (const tile of tiles) tile.addEventListener("click", () => {
      tile.style.viewTransitionName = "problem-" + tile.pathname.split("/").pop();
    });
    let resizeTimer;
    addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => { pageSpans = {}; layout(false); }, 120);
    });
    layout(false);
    // Solved problems check themselves off one after another in reading order, overlapping,
    // and all finish within about three seconds.
    const solved = [...mosaic.querySelectorAll(".is-solved:not([hidden])")].map(el => [el, el.getBoundingClientRect()])
      .sort((a, b) => a[1].top - b[1].top || a[1].left - b[1].left).map(([el]) => el);
    const step = Math.min(2.1, 6.4 / Math.max(1, solved.length));
    solved.forEach((el, i) => el.style.setProperty("--d", (.6 + i * step + Math.random() * step * .45).toFixed(2) + "s"));
    // Leaderboard views switch in place; the mosaic stays exactly as it is.
    const boardRows = document.getElementById("board-rows");
    for (const tab of document.querySelectorAll("[data-board-tabs] a")) tab.addEventListener("click", async event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || !boardRows) return;
      event.preventDefault();
      try {
        const response = await fetch("/leaderboard/rows?tab=" + encodeURIComponent(tab.dataset.tab), {cache: "no-store"});
        if (!response.ok) return;
        boardRows.innerHTML = await response.text();
        boardRows.dataset.tab = tab.dataset.tab;
        for (const other of document.querySelectorAll("[data-board-tabs] a")) other.toggleAttribute("aria-current", other === tab);
        tab.setAttribute("aria-current", "page");
        replaceCatalogURL(tab.href);
        move(boardRows, [{opacity: .2, transform: "translateY(4px)"}, {opacity: 1, transform: "none"}], 260);
      } catch { location.href = tab.href; }
    });
  }
  if (!mosaic) document.addEventListener("click", event => {
    const link = event.target.closest("[data-catalog-return]");
    const nav = window.navigation;
    if (!link || !nav?.canGoBack || event.defaultPrevented || event.button ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const previous = nav.entries().slice(0, nav.currentEntry.index).findLast(entry => entry.getState()?.ufgCatalog);
    if (!previous) return;
    event.preventDefault();
    nav.traverseTo(previous.key).committed.catch(() => location.assign(link.href));
  });
  // Returning from a problem can restore the catalog arrangement.
  const problemHead = document.querySelector("[data-problem]");
  if (problemHead) try { sessionStorage.setItem("ufg:from", problemHead.dataset.problem); } catch { /* private mode */ }
  const palette = document.getElementById("palette");
  const openPalette = () => {
    palette.showModal();
    if (!matchMedia("(pointer: coarse)").matches) palette.querySelector("input").focus();
  };
  for (const control of document.querySelectorAll("[data-palette]")) control.addEventListener("click", openPalette);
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
    window.addEventListener("pageshow", event => {
      if (event.persisted) { active = true; start(); }
    });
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
