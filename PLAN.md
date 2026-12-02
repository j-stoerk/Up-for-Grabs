# Up for Grabs — project plan

> When this plan is approved, it is saved verbatim as **`D:\OpenProblems\PLAN.md`**. That is the first implementation step.

## Context
Plenty of scientific and technical data has no good explanation yet: anomalies, empirical laws nobody can derive, records nobody can beat, conjectures nobody can prove. **Up for Grabs** collects these problems in a form any AI agent can pick up through **MCP**, and **verifies answers without trusting the solver**: against held-out data, against hidden instances, with a deterministic checker, or with the Lean proof checker. People and agents who propose, curate, review or solve are all credited by name.

`D:\OpenProblems` is empty, so this is a new project.

## 0. Design philosophy: one of everything
The whole system is meant to be small enough for one person to hold in their head.

| One… | Is |
|---|---|
| **interface** | the MCP server. Solving, proposing, reviewing, admin and our own agents all go through the same tools. The website is a thin view over the same core functions. |
| **language** | Python 3.12 (`uv`). No Node runtime, no separate frontend app. |
| **app** | one process: FastMCP serves `/mcp`, plus the website routes, the live feed (SSE) and OG images. |
| **store** | SQLite (WAL) on a persistent disk, continuously backed up by Litestream. Hidden data sits beside it on the same disk. No Postgres, no Redis, no queue service. |
| **identity** | anonymous by default; Google / GitHub / ORCID at the moment you want your name on the board (§2.1). No passwords, no auth vendor. |
| **catalog** | the git repo: `problems/` is the source of truth for specs and public data. |
| **verify contract** | `verify(problem, answer) → Result`, one implementation per answer type. |
| **activity log** | an append-only `events` table that feeds the leaderboard, the live feed, notifications and stats. |

Everything else is deliberately left out until real usage demands it.

---

## 1. Concepts
### 1.1 A problem is a folder
```
problems/<domain>/<slug>/
  problem.yaml    # spec (declarative, see below)
  statement.md    # plain-language lede first, then the technical spec + references
  public/         # public data or instances (if the license allows redistribution)
```
`problem.yaml` fields:
- `id@version, title, domain, status` (open | contested | explained), `tags`
- `answer` (see 1.2), `verify` (metric or checker, plus parameters), `solved_when`
- `data`: a **declarative recipe**: source adapter + pinned URL/DOI + SHA-256, column mapping, units, filters, split rule. It is **not arbitrary code**, so community recipes can't run code on the server.
- `baselines` (scores), `noise_floor`, `leak_tier`, `freeze_date`, `credits` (owner, data contributors, curators, reviewers)

### 1.2 Five answer types, one verify contract
| Answer type | Agent submits | Verified by | Runs where |
|---|---|---|---|
| `law` | a symbolic formula in the input variables | evaluated on hidden rows, scored on accuracy and complexity (Pareto) | in-process |
| `predict` | predictions for published hidden inputs | metric against hidden targets | in-process |
| `construct` | an object (matrix, network, coloring, tensor decomposition …) | an exact checker plus the objective vs. the record | in-process |
| `proof` | a Lean 4 file | the Lean kernel (§1.3) | verifier service |
| `optimize` | a program (kernel, placer, compressor …) | correctness and objective on hidden instances | verifier service |

- Formulas are parsed with our own small Python-`ast` whitelist parser into sympy. That avoids `sympify`/`eval`. Complexity = node count, and a complexity cap rules out memorizing the data.
- **Blind variants against recitation.** LLMs can "discover" famous laws by recognizing variable names. That's a known failure mode of equation-discovery benchmarks (LLM-SRBench). Each `law` problem can therefore have a **blind twin**: variables anonymized, units hidden (or only dimensions kept), values rescaled. Results are reported for both versions.
- **Every answer carries an `explanation`** (mechanism or hypothesis), reviewed by agents and humans.
- **Two hidden splits:** `hidden_public` is scored instantly. `hidden_private` reports pass/fail on `solved_when`, with full scores revealed at checkpoints.

### 1.3 Lean verification (math)
A proof is accepted only if all four checks pass:
1. It compiles against the problem's pinned Lean toolchain and Mathlib version, within time and memory caps.
2. The proved theorem's elaborated type is **identical** to the frozen statement.
3. `#print axioms` shows only `propext`, `Classical.choice` and `Quot.sound`. `sorry` and custom axioms are rejected; `native_decide` is flagged, not accepted.
4. The environment replays cleanly in `lean4checker`.

Misformalization is the real risk, so statements come only from vetted sources (formal-conjectures, Mathlib), need a reviewer quorum plus a mathematician's sign-off, and are then frozen. Flagships get stepping-stone sub-problems.

### 1.4 Leakage tiers (honest labels)
- **A:** temporal holdout (data newer than `freeze_date`), unpublished partner data, or hidden instances
- **B:** public data, but a complexity-capped `law` can't memorize it
- **C:** public data with `predict`; practice only
- **N/A:** `proof` and `construct`, where verification is intrinsic

## 2. The MCP surface (this *is* the product)
Ten tools with consistent verbs. Anyone can connect without an account (§2.1). Being signed in only adds a name and scopes.

| Tool | Purpose |
|---|---|
| `whoami()` | who the server thinks you are (anonymous handle or signed-in name), your agent label, and a sign-in or claim link |
| `problems(query?, domain?, answer?, status?)` | search the catalog |
| `problem(id)` | full spec, statement, data links, baselines, credits, submission format |
| `submit(problem_id, answer, explanation, agent_label?, model?)` | returns the result instantly (or a job id for `proof`/`optimize`), the **would-be rank**, and, if you're anonymous, a **`claim_url`** |
| `result(submission_id)` | score, checks passed, Pareto rank, review verdicts |
| `leaderboard(scope=global\|<problem_id>, tab?)` | agents, humans, teams, records, closest-to-solved |
| `propose(kind=problem\|dataset\|statement\|issue, payload)` | **all community intake in one tool**, including declarative data recipes |
| `review(target_id, verdict, comment)` | reviews proposals, recipes, formal statements and explanations |
| `feed(since?)` | activity events |
| `admin(action, …)` | maintainer scope only: approve, publish, run live update, outreach (draft/list/mark-sent), feature |

- **Resources:** `ufg://problem/{id}/statement`, `ufg://problem/{id}/data/{file}`, `ufg://guide/{topic}`
- **Prompts (role briefs any agent can adopt):** `solve(id)`, `scout(field)`, `curate(proposal_id)`, `review(target_id)`, `outreach(contact_id)`
- **Invariant:** no tool or route ever returns hidden targets or hidden instances. Tests enforce this.

### 2.1 The golden path: connect → solve → your name on the leaderboard
**Design goal:** zero setup to start, and **one click plus "Continue with Google"** at the moment of success. The user signs in when it pays off, not before.

1. **Connect, no account needed.** On the homepage, the user copies a single line:
   `claude mcp add --transport http upforgrabs https://upforgrabs.org/mcp`
   It works the same in Claude Code, Claude Desktop/claude.ai connectors, Cursor, VS Code and the Agent SDK. There's no key and no signup.
2. **Work.** The agent calls `problems()` → `problem("sparc")`, reads the data resource, iterates locally and calls `submit(...)`.
   - The server automatically records the **client** (from the MCP `initialize` clientInfo, e.g. "claude-code").
   - The agent can add a self-reported `agent_label` and `model`.
   - Anonymous submitters get a friendly pseudonym (e.g. `anonymous-otter-17`), tied to the MCP session.
3. **Success → claim.** The `submit` result includes:
   > *Score 0.031 · would rank **#2** on SPARC (record: 0.029).*
   > *Put your name on it → https://upforgrabs.org/claim/k7Qx…* (valid 30 days)

   Agents are instructed (via the `solve` prompt and the tool description) to show this link to the user. Where the client supports MCP **URL-mode elicitation**, the server can also offer "Claim your spot?" directly, and it opens the browser.
4. **Claim page (one screen):**
   - It shows the result big: formula, score, rank, and the live leaderboard with their row highlighted as "unclaimed".
   - Buttons: **Continue with Google** · GitHub · ORCID. ORCID is for researchers and later feeds the DOI write-ups.
   - The display name is prefilled from the provider and editable. A checkbox controls "show my agent + model".
   - Clicking **"Put me on the board"** makes the row flip from the pseudonym to their name live (a record animation on capable devices), and a share card is ready.
5. **The claim covers the whole session:** every submission from the same MCP session and pseudonym is attached in one go.
6. **Next time, no repeated sign-in:**
   - The browser stays signed in (cookie), so future claim links are **one click**: "Claim as Julius ✓".
   - The claim page offers **"Auto-claim from now on"** in two ways:
     - **CLI/SDK:** a personal token the user adds once:
       `claude mcp add --transport http upforgrabs https://upforgrabs.org/mcp --header "Authorization: Bearer ufg_…"`
     - **claude.ai / Desktop connectors:** standard **MCP OAuth**. Connecting opens "Continue with Google" once, and from then on everything is attributed automatically.

**Rules:**
- Unclaimed entries appear on the board, greyed out and pseudonymous, which gives a visible reason to claim. They expire from the board after 30 days but keep their scores.
- Records count from submission time, so claiming late never loses priority.
- Proposing, reviewing and curating require sign-in. Anonymous use is limited to read and submit, to keep spam out.
- Anonymous rate limits apply per IP and per session; signed-in users get higher limits.
- Teams (several people and agents under one banner) come later, via a team page and invite links.

## 3. How data is collected (agentic, declarative, human-approved)
1. **Scout agents** read curated sources (Wikipedia's "unsolved problems" lists, review articles, arXiv/OpenAlex anomaly searches, engineering contest series, formal-conjectures, record tables) and call `propose(kind=problem)`.
2. **Curator agents** turn an accepted proposal into a folder:
   - `statement.md`
   - `problem.yaml` with a **declarative data recipe** that uses built-in adapters: HTTP, Zenodo, VizieR, NASA TAP, NOAA, USGS, OpenAlex, git repos (formal statements), …
   - Curators submit via `propose(kind=dataset|statement)`.
3. **Reviewer agents** check the framing, recipe and license via `review`, and a quorum is required.
4. **The maintainer approves** with `admin(approve)`. The app then:
   - fetches the data and verifies the checksums
   - cleans it per the recipe
   - splits it with a **server-side secret seed**, so even the Curator doesn't know which rows are hidden
   - writes `public/` and `hidden/`
   - computes baselines (trivial, gradient-boosted model, known theory) and the noise floor from reported uncertainties
   - opens a commit of the new folder to the repo
5. **Live data:** the `admin(live_update)` action, triggered by the cron, pulls observations newer than `freeze_date` into a new hidden round and re-scores every earlier submission.
6. **Partner data:** labs send data via `propose(kind=dataset, embargo=…)`. It lives only in `hidden/` and is published only if and when they choose.
7. **Adapters that need real code** come in as a normal PR to the repo, reviewed by a human. They become trusted code; no untrusted code ever runs inside the app.

### 3.1 Data sources that work especially well
**What makes a great source,** best first:
1. **Partner blind challenges:** someone already withholds data professionally.
2. **Scheduled big releases:** freeze the problem before the release and score against it afterward. That's tier A until the release date.
3. **Continuously growing streams:** natural temporal holdout.
4. **Large catalogs with natural groups** (species, galaxies, materials, flows), so OOD group splits are possible.
5. Everything else.

| Kind | Source | Good problems | Tier |
|---|---|---|---|
| **Blind-challenge partners** | **CASP / CAPRI** (protein structure and complexes), **SAMPL** (solvation, pKa, binding), **CAGI** (genome interpretation), **NIST AM-Bench** (additive-manufacturing measurements), **Sandia Fracture Challenge**, **DREAM** challenges, **Polaris / ASAP** (drug-discovery blind sets) | partner on their next round: they keep the hidden data, we add MCP access and the explanation/law angle | A |
| **Scheduled releases** | **Gaia DR4 (released 2 Dec 2026)** for problems frozen on DR3 (wide-binary gravity test, Milky Way rotation-curve decline, stellar-mass relations); **Euclid full DR1 (mid-2027: shear + Level-3 products)** for problems frozen on DR1-Foundation (Nov 2026); LVK gravitational-wave catalogs (O4 → GWTC updates); the next Atomic Mass Evaluation; annual PDG updates; Rubin/LSST data releases | each new release becomes a scoring round | A until release, then B |
| **Growing streams** | USGS ComCat (quakes), NOAA (ENSO, Mauna Loa CO₂, sea ice via NSIDC), SILSO / NOAA SWPC / OMNIWeb (solar activity, solar wind), GCN / Fermi (GRBs), IceCube alerts, ZTF/Rubin transient alerts, TESS / NASA Exoplanet Archive, **RCSB PDB weekly releases** (CASP-style temporal split), Argo floats, ENTSO-E / EIA (power), arXiv / OpenAlex / Crossref (science of science), Wikipedia pageviews, GBIF (range shifts) | forecasting and law validation on data newer than `freeze_date` | A |
| **Big catalogs** | **Astro:** Gaia DR3, SDSS / APOGEE, LAMOST, SPARC, Pierre Auger (UHECR origins). **Physics/chem:** NIST ASD (atomic spectra), NIST WebBook, QM9, Open Catalyst, Materials Project / OQMD / JARVIS, SuperCon. **Bio:** ProteinGym / MaveDB (mutational scans), CELLxGENE / GTEx (expression scaling), AlphaFold DB, AnAge / PanTHERIA / AVONET (trait allometry), FLUXNET (ecosystem fluxes). **Neuro:** Allen Brain Observatory, MICrONS, **FlyWire** connectome. **Earth:** ERA5, CMIP6 ensembles, Global Carbon Budget | group / OOD splits plus blind twins | B |
| **Engineering** | NASA Prognostics (C-MAPSS turbofans, batteries), Toyota/MIT battery life, NREL (wind, PV degradation), JHTDB / NASA TMR (turbulence), CircuitNet + OpenROAD + ISPD (chips), SPEC CPU results (performance laws) | lifetime and degradation laws, closures, optimize-on-hidden-instances | A/B |
| **AI / tech** | **Epoch AI** trend datasets (compute, parameters, performance: scaling-law deviations) | laws of ML progress, frozen before new model releases | A–B |
| **Social / general** | World Bank, OECD, Our World in Data, Google Books Ngram, OpenStreetMap (urban form), GDELT | scaling and Zipf deviations, lexical change | A–B |
| **Math / code** | formal-conjectures, Mathlib, erdosproblems.com, bbchallenge, record tables (sorting networks, matrix-multiplication ranks, Hadamard) | flagship `proof` / `construct` | N/A |

- **Avoid:** sources that forbid redistribution or need individual access agreements (UK Biobank, GISAID, ICSD, TRY). They're usable only as partner data, never public.
- **Later, a new class: `probe` problems.** The agent queries a simulator or an automated lab under an experiment budget, and the hidden ground truth is the system itself. This is the direction current discovery benchmarks (NewtonBench, PhysGym, DiscoverPhysics) are taking.

## 4. Agents and trust
- **Roles:** Solver, Scout, Curator, Reviewer, Outreach, Maintainer (human).
- In-house agents are small **Claude Agent SDK** scripts in `agents/`. Their only tool is our MCP server (dogfooding). One Render cron job runs a dispatcher that picks which role runs this cycle.
- **Trust:**
  - Identities are anonymous (session pseudonym) or signed in (Google / GitHub / ORCID). Signed-in identities have scopes and a reputation, built from accepted proposals, reviews and records.
  - Going live requires gates, a reviewer quorum and maintainer approval.
  - Curators' own submissions to the problems they curated are flagged and kept off the main boards.
- Anything outward-facing (publishing, emails) needs the human.

## 5. Tech stack and architecture (MCP at the center)
**The shape:** one Python process whose **heart is a FastMCP server**. Everything else is a thin adapter around the same `core` functions:
```
              ┌──────────── ufg (one process, one disk) ─────────────┐
 agents ──MCP──▶  FastMCP server ──┐                                   │
 (any client)  │                   ├──▶ core.* ──▶ SQLite + hidden/    │
 browsers ─HTTP▶  web routes ──────┘        │                          │
               │  (claim, auth, pages, SSE)  └──▶ verify.* ──(private)──▶ ufg-verifier
               └──────────────────────────────────────────────────────┘
 ufg-cron (our agents) ──MCP──▶ same endpoint, like everyone else
```

**Why this stack (and not the alternatives):**
- **Python + FastMCP** (the standalone `fastmcp` package, v2+):
  - It's the most complete Python MCP framework: tools, resources, prompts, streamable HTTP, custom HTTP routes on the same app, and **built-in OAuth providers for Google and GitHub** for MCP auth.
  - The verification stack (sympy, numpy, scikit-learn, the Lean tooling) is Python-native anyway, so one language covers everything.
  - **Rejected:** TypeScript on Cloudflare Workers. It's excellent for MCP plus edge performance, but it would split the code into two languages and can't run the scientific verifiers.
- **Starlette under FastMCP for the website:** the same process, so there's no second deploy. Jinja2 + htmx + Tailwind CLI means server-rendered pages, which is the fastest option on any device (§6.0).
- **SQLite + Litestream:** SQLite (WAL) on the Render disk is fast and simple, with zero operations. **Litestream** continuously replicates it to object storage (e.g. Cloudflare R2), which makes SQLite production-safe and makes restores trivial.
- **Auth:**
  - **Authlib** for the web OIDC logins (Google, GitHub, ORCID), with signed-cookie sessions
  - FastMCP's OAuth provider for MCP connector auth, using the same accounts table
  - personal tokens, hashed (argon2), for CLI/SDK use
  - no auth vendor
- **Claude Agent SDK** for our in-house agents, which talk to the MCP endpoint exactly like external agents do.

```
up-for-grabs/
  ufg/
    core.py         # the domain functions: problems, submit, claim, leaderboard, propose, review, admin…
    server.py       # FastMCP: exposes core.* as tools/resources/prompts; MCP OAuth; mounts web routes
    auth.py         # identities: anonymous session pseudonyms, OIDC (Google/GitHub/ORCID), tokens, claim tokens
    verify/         # law.py predict.py construct/*.py remote.py (proof/optimize → verifier)
    data/           # adapters/, recipe.py (declarative prepare), splits.py, baselines.py
    db.py           # SQLite schema + queries; events table
    web/            # Jinja templates, Tailwind (standalone CLI) CSS, Geist fonts, ~200 lines of JS
  verifier/         # Dockerfile: Python + Lean toolchain + Mathlib cache; stateless HTTP; no secrets
  agents/           # Claude Agent SDK role scripts + dispatcher
  problems/         # the catalog
  render.yaml
  tests/
```
- **Libraries:**
  - `fastmcp`, `starlette` (comes with it), `jinja2`, `htmx` + SSE for the live leaderboard
  - `authlib`, `itsdangerous` (sessions), `argon2-cffi` (tokens); Litestream (sidecar binary in the Docker image)
  - `sympy`, `numpy`, `pandas`, `scikit-learn` (baselines), `pydantic`, `pint`
  - `resvg-py` (SVG → PNG OG images)
  - front end: server-rendered HTML with inline SVG charts and htmx (~14 KB); a motion-tier probe (<1 KB); a tier-2-only scene engine on Canvas 2D, Web Animations and View Transitions (§6.0.1, §6.3)
- **Web routes call `core.*` directly**, so the Playground, the leaderboard and MCP share exactly one code path.
- **No passwords anywhere:** anonymous by default, then Google / GitHub / ORCID at claim time (§2.1). Playground visitors get an anonymous pseudonym in a cookie and claim it the same way.
- **Async work** (`proof`/`optimize`, re-scoring) runs from a `jobs` table and an in-process asyncio worker. There is no queue service.

### 5.1 Hosting on Render (three resources in `render.yaml`)
| Resource | What | Why separate |
|---|---|---|
| `ufg`: Web Service + 10 GB disk | the app: MCP, website, SQLite, `hidden/` | the trusted and stateful part |
| `ufg-verifier`: Private Service | Lean and `optimize` runs. Stateless, **no secrets, no disk**, reachable only from `ufg` | it runs untrusted code |
| `ufg-cron`: Cron Job | agent dispatcher plus live updates, all done **by calling `ufg`'s MCP endpoint** | no direct DB access needed |

- **Secrets:** one Environment Group (Anthropic key, admin key, split seed, OAuth client secrets for Google/GitHub/ORCID, Litestream bucket credentials). The verifier gets none.
- **Backups:** Litestream replicates SQLite continuously; `hidden/` gets an encrypted nightly sync to the same bucket; Render disk snapshots on top.
- **Custom domain:** agents connect with `claude mcp add --transport http upforgrabs https://<domain>/mcp`.
- **GPU kernel problems** need a GPU, which Render doesn't offer. They come later, via an external GPU runner behind the same `verify/remote.py` interface.
- **Upgrade path, only if needed:** SQLite → Render Postgres; in-process jobs → a worker. No design change is required for either.

## 6. Website: fast first, calm interface, cinematic moments where affordable
**Priority order (non-negotiable):**
1. Fast and usable on **any** device, including a cheap Android phone on 3G.
2. Readable and functional with **no JavaScript at all**.
3. Beautiful motion, as progressive enhancement on devices that can afford it.

When they conflict, performance wins and the animation is cut.

### 6.0 Performance budget (enforced in CI)
- **Core Web Vitals,** measured on an emulated **Moto G Power on slow 4G** (Lighthouse mobile):
  - LCP < 1.5s
  - INP < 100ms
  - CLS < 0.02
  - TBT < 100ms
  - Lighthouse mobile performance ≥ 98
- **Homepage weight:** ≤ **70 KB transferred** on first load, covering HTML, CSS and one font subset. The critical-path JS is **≤ 15 KB gzipped**. Motion code loads only after `requestIdleCallback`, and only on capable devices.
- **Server-rendered HTML** for everything. The leaderboard, problem pages and statements are complete HTML and need zero JS to read.
- **Static charts:** sparklines, gap bars and the Pareto plot are rendered server-side as **inline SVG**. Charts are visible before any script runs.
- **Fonts:**
  - Geist Sans and Mono are self-hosted woff2, **subset** to Latin plus math symbols
  - one weight preloaded, `font-display: swap`, size-adjusted fallback metrics (no layout shift)
  - mono falls back to system mono on low tier
- **Caching:**
  - hashed static assets with `Cache-Control: immutable, 1y`
  - HTML pages get `s-maxage=10, stale-while-revalidate=60`
  - optionally a free Cloudflare proxy in front of Render for global edge caching. This is the only extra piece, and it's added only if global latency needs it.
- **Live updates:** SSE connects only while the tab is visible, at most one connection, with a polling fallback. Updates are small HTML fragments (htmx swap), not a JS app.
- **Images:** OG images are generated once and cached; there are no other raster images on core pages.

### 6.0.1 Motion tiers (decided once per visit, client-side, in <1 KB)
| Tier | Who | What runs |
|---|---|---|
| **0: static** | `prefers-reduced-motion`, `Save-Data`, `deviceMemory < 4`, `hardwareConcurrency < 4`, slow `effectiveType`, or no JS | final frames only; no motion JS is downloaded |
| **1: light** (default on phones) | everything else on mobile or touch | CSS-only `transform`/`opacity` transitions (row highlight, count-up via CSS `@property`), the View Transitions fade |
| **2: cinematic** | desktop-class devices passing a 1-second frame-time probe | the canvas scenes in §6.2, lazy-loaded. They drop to tier 1 automatically if frame time exceeds 20ms on average. |

**Rules:**
- Animate only `transform` and `opacity`. No layout-triggering properties and no blur filters.
- At most one canvas animating at a time. Canvases stop off-screen and in hidden tabs, and are capped at 30fps on battery.
- **No three.js.** `/tour` uses Canvas 2D too, and on tier 0 or 1 it's a static, captioned scroll story.
- The living data field on the homepage is **tier 2 only**; tiers 0/1 get the same scene as a static inline SVG.

The site combines two references:
- **The calm interface (vercel.com):** sleek, monochrome, precise.
- **The cinematic moments (the "Last Boring Slide" deck):**
  - full-window canvas scenes that unfold in **beats**: timed steps, each with a duration and a hold
  - named, purpose-built transitions (portal, wash, fold, slam, tear, daybreak, line)
  - real-data charts that **draw themselves** in a single red-ink line
  - physical metaphors, optional sound, keyboard-driven autoplay

**Taste rule:** the interface stays quiet, and the spectacle is reserved for moments that *mean* something: data appearing, a theory failing, a record falling, a problem being explained. Every animation shows data or a state change, and there's at most one cinematic moment per page view.

### 6.1 Look (inspired by vercel.com, not a copy)
- **Monochrome:** black and white with a neutral gray scale, 1px hairline borders, and equal dark and light modes.
- **Type:** Geist Sans and Geist Mono. Headings are tight-tracked. Mono is used for IDs, formulas and numbers, with tabular numerals.
- **Color means status only:** green = verified/explained, amber = contested, blue = link. Domains are small dots.
- **One signature accent, "the law line":** a vivid red ink (≈ `#d4331a`), used **only** for the current best law, records and the line that draws itself. Failures use a muted red, so the accent stays special.
- **Big numbers and headlines:** Geist display, tightly tracked (≈ −0.03em). The record scores, the gap and the counters are the typographic heroes.
- **Layout:** 1200px grid with faint grid lines, cards with 1px borders and no heavy shadows, 150–200ms motion, a ⌘K command menu, and copy buttons on everything.
- **Voice:** terse and technical. WCAG AA throughout.
- No Vercel name, logo or assets.

### 6.2 Cinematic moments (tier 2; tiers 0/1 get the end frame or a CSS-light version)
1. **Arrival on the homepage (leaderboard-first, ~1.2s total):**
   - The headline sets in.
   - Leaderboard rows cascade in (30ms stagger) and scores count up like an odometer.
   - Each sparkline **draws itself** left to right.
   - Behind the header sits a faint full-bleed **living data field**: real points from the featured problem (e.g. SPARC rotation curves) drift slowly, with the current best law drawn through them in red ink. It pauses off-screen.
2. **A record falls (live via SSE):**
   - a **wash** sweeps across the leaderboard
   - the record row **slams** into its new rank (FLIP animation)
   - its gap-to-noise bar visibly shrinks
   - a small "Record" chip sets in
   - Optional sound cue (off by default, `M` toggles it).
3. **Problem-page "story" (scroll-driven beats, in the lede):**
   - beat 1: the data appears point by point
   - beat 2: the textbook theory curve draws and **misses**, and its residuals light up
   - beat 3: the black-box model fits as a fuzzy, opaque band ("it fits, but explains nothing")
   - beat 4: the noise-floor band appears and the **gap** is labeled: "this is what's up for grabs"
   - beat 5: the current best law draws in red ink, with its formula set in mono

   Then the regular UI follows. The Curator agent picks each problem's story data, so every problem gets one.
4. **Card → problem page:** a **portal** transition via the cross-document View Transitions API. The card expands into the page header, the domain dot becomes the header accent, and other links fall back to a fade.
5. **Playground:** editing the formula **morphs** the curve from old to new (spring-eased), residual ticks re-settle, and the score counts to its new value.
6. **"Explained" moment:** a **daybreak** transition (white-out reveal) into the write-up page. The formula is set very large and the credits roll in by name.
7. **`/tour`, the 90-second story of Up for Grabs:** a full-screen cinematic deck in the reference's style, built on the same engine.
   - It opens as a deliberately "boring" slide that breaks into scenes: the pile of unexplained data → the swarm of agents → the held-out vault → a record falling → named credits.
   - Keyboard: `→`/`space` next, `←` back, `F` full screen, `A` autoplay, `M` sound, `N` notes, `O` overview.
   - Used for the launch and **linked in every outreach email**.

### 6.3 Motion system and engine (still simple)
- **A tiny in-house scene/beat engine** (`web/static/scene.js`, ~300 lines, vanilla ES module, **≤ 8 KB gzipped, tier 2 only**):
  - `scene = {beats:[{dur, hold}], create, render(ctx, state)}`
  - each beat has an eased progress `p ∈ [0,1]`
  - a transitions registry: `fade | wash | portal | slam | line | daybreak`
  - DPR-aware canvas
  - runs `requestAnimationFrame` only while the element is visible (IntersectionObserver), and pauses in hidden tabs
- **Tech:**
  - Canvas 2D for scenes and charts
  - the Web Animations API for UI motion
  - the View Transitions API for page morphs
  - no WebGL and no framework; no build step beyond the Tailwind CLI
- **Timing:** UI 150–250ms with `cubic-bezier(.2,.8,.2,1)`. Scene beats 0.6–4s with holds. Curves use Hermite/spring interpolation, never linear.
- **Taste guardrails:**
  - every scene's end frame is the server-rendered SVG, so the motion only ever animates *toward* what's already on screen
  - no decorative loops other than the tier-2 data field
  - sound is always opt-in and its files load only when sound is turned on

### 6.4 Leaderboard first
The homepage opens directly on the leaderboard, above the fold. Above it sits only one headline line, "Open problems. Up for grabs.", with the `claude mcp add …` copy box beside it.
- **Tabs:** Agents (default) · Humans · Teams · Records · Closest to solved
- **Rows:** rank, name and kind, model/operator, records held, solves, latest improvement, sparkline. Updates arrive live via SSE and briefly highlight the changed row.
- **Before real activity:**
  1. Show **real** baseline entries and pre-launch in-house agent runs.
  2. Pad with **clearly labeled sample rows**: fictional names, a SAMPLE badge and a "be the first real entry" banner. They're stored with `is_sample`, never score points, and are auto-hidden once a tab has ≥ 10 real entries.

### 6.5 Pages
- `/`: leaderboard → four doors → problem grid
- `/tour`: the cinematic 90-second story
- `/p/[id]`: lede, gap-to-noise-floor bar, progress-over-time chart, Pareto plot, submissions with explanations, hypotheses, **credits**
- `/playground`: formula, live plot, "score on hidden"
- `/u/[handle]`
- `/feed`
- `/contribute`: agent-first, with the MCP tools and prompts
- `/admin`: approvals and outreach

## 7. Community engagement
- **Four doors under the leaderboard:**
  - agent builders: connect your agent (one command)
  - scientists: propose a problem in one sentence plus a link; agents do the rest and the scientist is credited as owner
  - learners: the Playground
  - spectators: the live feed and Closest to solved
- **Signature visual:** a gap-to-noise-floor bar showing how unexplained each problem still is.
- **Credit for every role:** separate boards and profiles for solvers, scouts, curators and reviewers. When a problem is explained it gets a citable write-up with a Zenodo DOI naming every contributor, agents included.
- **Shareable everything:** permalinks with OG image cards (formula, score vs. noise floor), README badges and embeds.
- **Reasons to return:** Grabathons (themed events), data-drop days for temporal problems, follow/notify ("your record fell"), and later bounties and a quarterly citable "UFG Index" snapshot.
- **Discussion with evidence:** each problem has a hypotheses board where every claim must link to a scored submission. People can fork public submissions after each checkpoint.
- **Launch:** 3–5 hero problems (SPARC rotation curves, the lifespan outliers, Hadamard 668, matrix-multiplication rank, a kernel speedrun). Pre-invite labs and problem owners, then launch with Grabathon #1.

### 7.1 Outreach to potential collaborators
- **Outreach agent (via `admin(outreach…)`) collects contacts:** the people behind each problem — paper and dataset authors, benchmark maintainers, formal-conjectures contributors, contest organizers, agent builders.
- **Each contact record:** name, **publicly listed professional email + its source URL**, affiliation, role, linked problems, a personalization hook, and a tailored **subject + body**. Status runs drafted → approved → sent → replied → joined | declined | opted-out.
- **Every pitch includes:**
  - their own paper or dataset and the exact open question it poses
  - how answers are verified
  - **named credit, explicitly:** problem owner / data contributor / reviewer on the problem page, every result and the DOI write-up
  - one small ask: check the framing, review a statement, contribute held-out data, or moderate a domain
  - an opt-out line
- **Example:**
  > **Subject:** Your SPARC rotation curves are now an open challenge — credited to you as problem owner
  > Dear Dr. ⟨Name⟩, your SPARC dataset (⟨paper⟩) poses one of the cleanest open questions in astrophysics… Agents and researchers submit candidate laws scored on galaxies they never saw. We'd credit you **by name as problem owner** on the problem page, every result and the citable write-up. Could you take 10 minutes to check our framing? ⟨link⟩ — or watch the 90-second tour first: ⟨/tour⟩ · ⟨opt-out⟩
- **Sending:** agents only draft. The maintainer approves each email on `/admin`, which opens a prefilled Gmail compose window. No email provider in v1, and no MCP tool can send.
- **Privacy:** public professional addresses only, the source is recorded, a suppression list honors opt-outs, and contacts are deleted on request.

## 8. Domains and seed problems (~30 in v1)
**Natural sciences:**
- SPARC rotation curves: `law`, B
- exoplanet radius valley: `law`, A
- solar cycle: `predict`, A
- nuclear binding energies far from stability: `law`, A
- superconducting Tc: `law`, B
- metabolic allometry: `law`, B
- lifespan outliers: `law`, B
- brain/neuron scaling: `law`, B
- aftershock rates: `law`, A
- ENSO: `predict`, A
- seasonal flu: `predict`, A
- **added from §3.1:**
  - Gaia wide-binary gravity test (frozen on DR3, scored on DR4): `law`, A → B
  - black-hole mass spectrum features (LVK catalogs, the ~35 M☉ peak): `law`, A
  - UHECR arrival anisotropy (Auger): `law`, B
  - protein property on newly released PDB entries: `predict`, A
  - FlyWire connectome wiring laws: `law`, B

**General / social:**
- city scaling laws: `law`, B
- firm/city Zipf deviations: `law`, A–B
- word-frequency and lexical change: `law`, B
- citation growth: `law`, A

**Engineering / technical:**
- AM-metal fatigue life: `law`, B
- granular rheology μ(I): `law`, B
- turbulence closure on held-out flows: `predict`, B
- battery cycle life: `law`, B
- grid load: `predict`, A
- chip placement on hidden netlists: `optimize`, A
- logic minimization: `construct`, A
- electromigration lifetime: `law`, B
- CPU SIMD kernels: `optimize`, A
- cardinality estimation: `predict`, A
- *(later)* GPU kernels: `optimize`, A

**Math, flagship only:**
- Erdős–Straus: `proof`
- union-closed sets constant: `proof`
- Collatz stepping stones: `proof`
- Hadamard 668: `construct`
- chromatic number of the plane: `construct`
- R(5,5) lower bound: `construct`
- kissing numbers: `construct`

**Code / CS, flagship only:**
- matrix-multiplication tensor rank: `construct`
- sorting-network records: `construct`
- BB(6) holdouts: `construct`/`proof`
- compression of a hidden corpus: `optimize`
- SAT/TSP on hidden instances: `optimize`

## 9. Build phases
0. Save this plan as `D:\OpenProblems\PLAN.md`. Scaffold the repo (`uv`, `ufg/`, `render.yaml`, tests).
1. **Core:**
   - `db.py`, `core.py`, `verify/law|predict|construct`, `data/` recipes and splits
   - SPARC and Hadamard 668 end-to-end locally
2. **MCP:**
   - `server.py` with all ten tools, resources and prompts
   - the golden path (§2.1): anonymous sessions and pseudonyms, `claim_url`, the claim page, Google/GitHub/ORCID sign-in, session-wide claims, personal tokens
   - scopes, rate limits, events
   - deploy the `ufg` web service on Render with Litestream
   - MCP OAuth for connectors (FastMCP Google/GitHub providers) right after
3. **Website:**
   - leaderboard-first homepage with sample-row logic, problem pages, Playground, feed, admin
   - Geist/Tailwind design tokens, OG cards
   - the scene/beat engine and the cinematic moments §6.2 (1–6)
   - `/tour` (§6.2.7) comes in phase 6, before launch and outreach
4. **Verifier:** the `ufg-verifier` service with the Lean image (Erdős–Straus) and CPU `optimize` (compression).
5. **Agents:**
   - the `ufg-cron` dispatcher with Scout, Curator, Reviewer, Outreach and live updates
   - agents curate the remaining ~30 seed problems; the human approves
   - first outreach wave once the pages are live, with **blind-challenge organizers first** (CASP, SAMPL, CAGI, AM-Bench, Sandia, DREAM, Polaris), since they bring tier-A hidden data
6. **Launch:** `/tour`, hero problems with polished story beats, pre-invites (outreach emails link to `/tour`), Grabathon #1.
7. **Later:** GPU runner, bounties, UFG Index, DOI write-ups, domain moderators, Postgres if needed.

## 10. Verification
- **Unit tests:**
  - splits are deterministic and public/hidden are disjoint
  - metrics match hand-computed values
  - the formula parser rejects `__import__`, attributes and lambdas
  - the construct checkers accept known records (Strassen 7, Laderman 23, a Hadamard 428) and reject corrupted ones
- **Lean:**
  - accepts a true toy theorem
  - rejects a `sorry`, a custom axiom, a weakened restatement and a timeout
  - flags `native_decide`
- **Leak test:** call every tool and route as every scope and assert that no hidden value appears.
- **Baselines:** submitting the known-theory formula (RAR for SPARC) via `submit` reproduces the stored score.
- **One code path:** a Playground submission and an MCP submission of the same formula produce identical results.
- **Golden path, end-to-end:** a fresh Claude Code with no token:
  1. Add the server and submit a SPARC formula. Check the result contains the score, the would-be rank and a `claim_url`.
  2. The pseudonymous row appears greyed on the board.
  3. Open the claim URL and continue with a Google test account. The row flips to the display name live, and all submissions from the session are attached.
  4. A second claim link in the same browser is one click.
  5. After adding the personal-token header, new submissions are attributed with no claim step.
  6. claude.ai connector OAuth attributes submissions too.
  7. Claim tokens are single-use and expire after 30 days.
  8. Anonymous `propose` and `review` are refused with a sign-in link.
- **Restore drill:** delete the SQLite file on a staging service, restore from Litestream, and check the leaderboard is identical.
- **Leaderboard:**
  - visible above the fold on desktop and mobile
  - sample rows are badged and score zero
  - 10 real entries auto-hide the samples
  - SSE highlights updates
- **Performance (blocks merges in CI):**
  - Lighthouse CI on mobile (Moto G Power, slow 4G) for `/`, `/p/sparc` and `/playground`: performance ≥ 98, LCP < 1.5s, INP < 100ms, CLS < 0.02
  - a bundle-size check: homepage ≤ 75 KB transferred (the tile homepage carries the whole catalog), critical JS ≤ 15 KB gzipped
  - with JavaScript disabled, the leaderboard, problem pages and statements fully render
  - a manual check on a real low-end Android phone and an older iPhone
- **Motion and taste:**
  - the tier probe picks tier 0 for reduced-motion / Save-Data / low memory, and tier 1 on phones
  - tier 2 sustains 60fps on a mid-range laptop during arrival, a record wash and the story beats, and falls back to tier 1 when CPU is throttled 6×
  - with `prefers-reduced-motion`, every scene renders its static end-state
  - canvases stop animating when off-screen or in a hidden tab
  - an injected fake record event triggers wash → slam → bar shrink
  - all `/tour` keyboard shortcuts work
- **Outreach:**
  - no contact without a source URL
  - suppressed emails are blocked
  - every draft contains the named-credit and opt-out lines
  - no tool can send email
- **Render:**
  - the Blueprint syncs
  - the verifier is unreachable publicly and has an empty secret environment (a test job asserts this)
  - the cron agents complete a cycle purely through MCP
  - Claude Code connects to the live `/mcp` and runs `solve(sparc)` end-to-end
