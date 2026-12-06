"""Static end frames (inline SVG) and scene data for every non-law problem page.

Each scene's animation (tier 2 only) plays toward exactly this SVG, so readers without
JavaScript or on low motion tiers see the same final picture. Only public files are used.
"""

import csv
import io
import json
import math
import random
from functools import lru_cache

from markupsafe import Markup, escape


def _svg(view, label, body):
    return Markup(f'<svg class="scene-svg" viewBox="0 0 {view}" role="img" aria-label="{escape(label)}">'
                  + "".join(body) + "</svg>")


def _text(x, y, text, cls="sv-small", anchor="start"):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{escape(text)}</text>'


def _r(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ENSO: the public record, with the held-out decade locked away.
def series(spec, catalog):
    rows = list(csv.DictReader(io.StringIO(catalog.public_file(spec["id"], "train.csv"))))
    story = spec.get("story", {})
    if axis := story.get("series"):
        points = sorted((float(r[axis]), float(r[spec["target"]])) for r in rows)
        held, end = story["holdout"], story["until"]
    else:
        points = sorted((int(r["year"]) + (int(r["month"]) - .5) / 12, float(r[spec["target"]])) for r in rows)
        held, end = int(spec["data"]["holdout_from"]), int(spec["data"]["last_year"]) + 1
    start = int(points[0][0])
    maximum = max(abs(v) for _, v in points)
    minimum = 0 if axis else -maximum
    def x(t): return 36 + (t - start) * 452 / (end - start)
    def y(v): return 168 - (v - minimum) * 152 / ((maximum - minimum) * 1.08)
    line = " ".join(f"{_r(x(t))},{_r(y(v))}" for t, v in points)
    zero = y(0)
    area = f"{_r(x(points[0][0]))},{_r(zero)} {line} {_r(x(points[-1][0]))},{_r(zero)}"
    v0, v1 = x(held), x(end)
    # Parallel diagonals; the vault clip path trims them to the box.
    hatch = "".join(f"M{_r(v0 + k)} 14L{_r(v0 + k + 156)} 170" for k in range(-150, int(v1 - v0), 12))
    body = [
        f'<defs><clipPath id="sv-up"><rect x="0" y="0" width="500" height="{_r(zero)}"/></clipPath>'
        f'<clipPath id="sv-down"><rect x="0" y="{_r(zero)}" width="500" height="200"/></clipPath>'
        f'<clipPath id="sv-vault"><rect x="{_r(v0)}" y="14" width="{_r(v1 - v0)}" height="156"/></clipPath></defs>',
        '<path class="grid-line" d="M36 14V170H488"/>',
        f'<line class="sv-zero" x1="36" x2="488" y1="{_r(zero)}" y2="{_r(zero)}"/>',
        f'<polygon class="sv-warm" clip-path="url(#sv-up)" points="{area}"/>',
        f'<polygon class="sv-cool" clip-path="url(#sv-down)" points="{area}"/>',
        f'<polyline class="sv-series" points="{line}"/>',
        f'<rect class="sv-vault" x="{_r(v0)}" y="14" width="{_r(v1 - v0)}" height="156"/>',
        f'<path class="sv-hatch" clip-path="url(#sv-vault)" d="{hatch}"/>',
        _text(_r((v0 + v1) / 2), 84, "?", "sv-big", "middle"),
        _text(_r((v0 + v1) / 2), 104, "HELD OUT", "sv-label", "middle"),
        _text(_r((v0 + v1) / 2), 116, f"{held}–{end - 1}", "sv-label", "middle"),
        _text(36, 186, str(start)), _text(_r(v0), 186, str(held), anchor="middle"), _text(488, 186, str(end), anchor="end"),
        _text(32, 20, f"{maximum:.1f}", anchor="end"), _text(32, 32, story.get("axis", "°C"), "sv-label", "end"),
        _text(32, 170, f"{minimum:.1f}", anchor="end"),
    ]
    return {"svg": _svg("500 196", f"{spec['title']} from {start} to {held - 1}; {held}–{end - 1} held out", body),
            "data": {"vault": [round(v0, 1), round(v1, 1)], "zero": round(zero, 1),
                     "captions": story.get("captions")},
            "caption": f"Public observations {start}–{held - 1} · held-out years {held}–{end - 1}"}


# Hadamard: the published witness. The page shows its top-left corner.
def matrix(spec, catalog):
    rows = catalog.public_file(spec["id"], "witness.txt").split()
    n, crop, size, x0, y0 = len(rows), 48, 240, 16, 10
    cell = size / crop
    d = []
    for i, row in enumerate(rows[:crop]):
        y = y0 + (i + .5) * cell
        j = 0
        while j < crop:
            if row[j] == "+":
                k = j
                while k < crop and row[k] == "+":
                    k += 1
                d.append(f"M{_r(x0 + j * cell)} {_r(y)}h{_r((k - j) * cell)}")
                j = k
            else:
                j += 1
    pairs = n * (n - 1) // 2
    body = [
        f'<rect class="sv-frame" x="{x0}" y="{y0}" width="{size}" height="{size}"/>',
        f'<path class="sv-cells" stroke-width="{_r(cell)}" d="{"".join(d)}"/>',
        _text(x0, y0 + size + 14, f"top-left {crop} × {crop} of {n} × {n}"),
        _text(290, 52, f"{n} × {n}", "sv-big"), _text(290, 68, "entries, each +1 or −1", "sv-label"),
        _text(290, 128, f"{pairs:,}", "sv-big"), _text(290, 144, "row pairs checked exactly", "sv-label"),
        _text(290, 204, f"{n // 2} = {n // 2}", "sv-big"), _text(290, 220, "agreements = disagreements", "sv-label"),
        _text(290, 244, "✓ orthogonal", "sv-ok"),
    ]
    return {"svg": _svg("500 280", f"A {n} by {n} Hadamard matrix; top-left {crop} by {crop} corner shown", body),
            "data": {"file": f"/p/{spec['id']}/data/witness.txt", "n": n, "crop": crop, "x": x0, "y": y0,
                     "size": size, "pairs": pairs},
            "caption": f"The published {n} × {n} certificate: every pair of rows agrees in exactly half its places"}


# Matrix multiplication: the coefficient table of a bilinear algorithm.
def tensor(spec, catalog):
    terms = json.loads(catalog.public_file(spec["id"], spec["public_files"][0]))["terms"]
    x0, y0, cell, gap = 46, 12, 9, 7
    pos, neg = [], []
    for c, term in enumerate(terms):
        for g, vector in enumerate(term):
            for r, value in enumerate(vector):
                if value:
                    x, y = x0 + c * cell, y0 + g * (9 * cell + gap) + r * cell
                    (pos if value > 0 else neg).append(f"M{x + 1} {y + 1}h7v7h-7z")
    width = len(terms) * cell
    body = [
        f'<path class="sv-pos" d="{"".join(pos)}"/>', f'<path class="sv-neg" d="{"".join(neg)}"/>',
        *[_text(x0 - 10, y0 + g * (9 * cell + gap) + 44, name, "sv-label", "end") for g, name in enumerate("ABC")],
        _text(x0, y0 + 3 * 9 * cell + 2 * gap + 14, f"{len(terms)} products · columns", anchor="start"),
        _text(x0 + width + 34, 74, str(len(terms)), "sv-huge"),
        _text(x0 + width + 34, 92, "multiplications", "sv-label"),
        _text(x0 + width + 34, 150, "27 schoolbook", "sv-struck"),
        _text(x0 + width + 34, 214, "729 / 729", "sv-big"), _text(x0 + width + 34, 230, "tensor coefficients match", "sv-label"),
        _text(x0 + width + 34, 252, "✓ exact identity", "sv-ok"),
    ]
    return {"svg": _svg("500 292", f"Coefficient table of a {len(terms)}-product algorithm for 3×3 matrices", body),
            "data": {"terms": terms, "x": x0, "y": y0, "cell": cell, "gap": gap},
            "caption": "Each column is one product: a sum of A entries (top) times a sum of B entries (middle), added into C (bottom). Filled +1, outlined −1."}


# Sorting networks: wires and comparators, laid out by layer.
def network(spec, catalog):
    record = json.loads(catalog.public_file(spec["id"], spec["public_files"][0]))
    n, pairs = record["inputs"], record["comparators"]
    # A layer ends when a comparator reuses a wire. Within a layer, bars whose wire
    # ranges overlap go into separate columns so none hides another.
    layers, current, touched = [], [], set()
    for i, j in pairs:
        if touched & {i, j}:
            layers.append(current)
            current, touched = [], set()
        current.append((i, j))
        touched |= {i, j}
    layers.append(current)
    columns = []
    for layer in layers:
        subs = []
        for i, j in sorted(layer, key=lambda p: p[1] - p[0]):
            home = next((s for s in subs if all(j < a or i > b for a, b in s)), None)
            if home is None:
                subs.append([(i, j)])
            else:
                home.append((i, j))
        columns.extend(subs)
    step = 440 / (len(columns) + 1)
    def wy(w): return 16 + w * 13
    placed = [(i, j, round(40 + (c + 1) * step, 1)) for c, col in enumerate(columns) for i, j in col]
    lines = "".join(f"M{_r(x)} {wy(i)}V{wy(j)}" for i, j, x in placed)
    dots = "".join(f"M{_r(x)} {wy(w)}m-2.4 0a2.4 2.4 0 1 0 4.8 0a2.4 2.4 0 1 0-4.8 0" for i, j, x in placed for w in (i, j))
    body = [
        f'<path class="sv-wire" d="{"".join(f"M30 {wy(w)}H490" for w in range(n))}"/>',
        f'<path class="sv-comparator" d="{lines}"/>', f'<path class="sv-joint" d="{dots}"/>',
        _text(30, wy(n - 1) + 24, f"{len(pairs)} comparators · {record.get('layers', '')} layers · best known"),
        _text(490, wy(n - 1) + 24, f"{len(pairs) - 1}?", "sv-target", "end"),
    ]
    return {"svg": _svg(f"500 {wy(n - 1) + 32}", f"Sorting network on {n} wires with {len(pairs)} comparators", body),
            "data": {"n": n, "comparators": placed, "top": 16, "gap": 13},
            "caption": f"{n} wires run left to right. Each vertical bar swaps its two values if they are out of order."}


def _clique_list(adjacency, size):
    found = []
    def grow(chosen, candidates):
        if len(chosen) == size:
            found.append(sorted(chosen))
            return
        while candidates:
            v = candidates.bit_length() - 1
            candidates &= ~(1 << v)
            grow(chosen + [v], candidates & adjacency[v])
    grow([], (1 << len(adjacency)) - 1)
    return found


# Ramsey: the best public coloring and the monochromatic five-cliques it still contains.
@lru_cache(maxsize=4)
def _ramsey_geometry(text):
    rows = text.split()
    n = len(rows)
    adjacency = [int(row[::-1], 2) for row in rows]
    full = (1 << n) - 1
    complement = [full & ~a & ~(1 << i) for i, a in enumerate(adjacency)]
    bad = _clique_list(adjacency, 5) + _clique_list(complement, 5)
    return rows, n, bad


def graph(spec, catalog):
    rows, n, bad = _ramsey_geometry(catalog.public_file(spec["id"], "k43-baseline.txt"))
    cx, cy, radius = 250, 140, 118
    pts = [(cx + radius * math.cos(-math.pi / 2 + 2 * math.pi * k / n),
            cy + radius * math.sin(-math.pi / 2 + 2 * math.pi * k / n)) for k in range(n)]
    def seg(a, b): return f"M{_r(pts[a][0])} {_r(pts[a][1])}L{_r(pts[b][0])} {_r(pts[b][1])}"
    first = "".join(seg(i, j) for i in range(n) for j in range(i) if rows[i][j] == "1")
    second = "".join(seg(i, j) for i in range(n) for j in range(i) if rows[i][j] == "0")
    red = "".join(seg(a, b) for clique in bad for k, a in enumerate(clique) for b in clique[k + 1:])
    dots = "".join(f"M{_r(x)} {_r(y)}m-2.6 0a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0-5.2 0" for x, y in pts)
    body = [
        f'<path class="sv-edge-a" d="{first}"/>', f'<path class="sv-edge-b" d="{second}"/>',
        f'<path class="sv-bad" d="{red}"/>', f'<path class="sv-vertex" d="{dots}"/>',
        _text(12, 22, f"{n} vertices · {n * (n - 1) // 2} edges"),
        _text(12, 268, f"{len(bad)} single-color five-cliques", "sv-bad-label"),
        _text(488, 268, "0 would prove R(5,5) ≥ 44", anchor="end"),
    ]
    return {"svg": _svg("500 280", f"Two-coloring of the complete graph on {n} vertices with {len(bad)} monochromatic five-cliques", body),
            "data": {"n": n, "rows": rows, "bad": bad, "cx": cx, "cy": cy, "r": radius},
            "caption": "Dark and light lines are the two colors. Red marks the five-point groups that still share one color."}


# Compression: an illustrative stream from the documented generator, never a scored instance.
def stream(spec, catalog):
    rng = random.Random("up-for-grabs illustration")
    motifs = [rng.randint(1, 16) for _ in range(16)]
    cells = []
    for block in range(100):
        motif = rng.randrange(16)
        for rep in range(rng.randint(1, 8)):
            for k in range(motifs[motif]):
                cells.append((motif, block, rep, k))
    total, shown = len(cells), cells[:192]
    x0, y0, size = 20, 26, 14
    shapes = {}
    for index, (motif, block, rep, k) in enumerate(shown):
        x, y = x0 + (index % 32) * size, y0 + (index // 32) * size
        shapes.setdefault(motif, []).append(f"M{x + 1} {y + 1}h12v12h-12z")
    body = [f'<path class="sv-byte" style="opacity:{.16 + .052 * m:.2f}" d="{"".join(d)}"/>' for m, d in sorted(shapes.items())]
    bar_x, scale = 150, 300
    body += [
        _text(x0, 18, f"first {len(shown)} of {total:,} bytes · shade = motif", "sv-label"),
        _text(bar_x - 10, 150, "identity codec", anchor="end"),
        f'<rect class="sv-bar" x="{bar_x}" y="140" width="{scale}" height="13"/>',
        _text(bar_x + scale + 6, 150, "1.00+"),
        f'<line class="sv-goal" x1="{bar_x + .8 * scale}" x2="{bar_x + .8 * scale}" y1="128" y2="196"/>',
        _text(bar_x + .8 * scale, 210, "target ≤ 0.80", "sv-target", "middle"),
        _text(bar_x - 10, 182, "your codec", anchor="end"),
        f'<rect class="sv-slot" x="{bar_x}" y="172" width="{scale}" height="13"/>',
    ]
    return {"svg": _svg("500 220", "An illustrative byte stream of repeated motifs and the score scale", body),
            "data": {"cells": [list(c[:3]) for c in shown], "x": x0, "y": y0, "size": size, "bar": [bar_x, scale]},
            "caption": "Illustrative stream from the documented generator. Scored streams come from secret seeds."}


# Lean: the frozen statement and the four checks a proof must pass.
def proof(spec, catalog):
    source = catalog.public_file(spec["id"], "Challenge.lean")
    lines = [line for line in source.splitlines()
             if line.strip() and not line.startswith(("import", "--", "open "))][:4]
    checks = ["compiles against the pinned Lean and Mathlib", "proves exactly the frozen statement",
              "uses only propext, Classical.choice, Quot.sound", "replays through the kernel checker"]
    body = [_text(24, 34 + 18 * i, line.replace("sorry", "…"), "sv-code") for i, line in enumerate(lines)]
    top = 52 + 18 * len(lines)
    for i, check in enumerate(checks):
        body += [_text(24, top + 26 * i, "✓", "sv-ok"), _text(44, top + 26 * i, check, "sv-check")]
    return {"svg": _svg(f"500 {top + 26 * len(checks)}", "Frozen Lean statement and the four verification checks", body),
            "data": {"lines": len(lines), "checks": len(checks)},
            "caption": "Accepted only when all four checks pass in the isolated verifier"}


def certificate(spec, catalog):
    witness = json.loads(catalog.public_file(spec["id"], spec["public_files"][0]))
    if "vectors" in witness:
        vectors = witness["vectors"]
        count = len(vectors)
        values = [any(row) for row in vectors]
        top = f"{count} spheres"
        target = "Target ≥ 41"
        teaser = "The D₅ witness contains 40 distinct length-√2 vectors."
        captions = ["One marker per vector in the D₅ root system.",
                    "Every pair meets the exact separation rule.", "Find a 41st contact."]
    else:
        count = len(witness["gates"])
        cases = 2 ** spec["verify"]["inputs"]
        values = [case.bit_count() >= 3 for case in range(cases)]
        top = f"{count} gates"
        target = "Target ≤ 28"
        teaser = "One marker per input assignment. Filled marks are majority-true."
        captions = ["The circuit must cover all 32 input assignments.",
                    "The baseline uses 29 gates.", "Can shared intermediate terms reduce the count?"]
    body = [f'<circle class="certificate-cell{" filled" if state else ""}" '
            f'cx="{34 + index % 8 * 27}" cy="{40 + index // 8 * 27}" r="6"/>'
            for index, state in enumerate(values)]
    body.extend((_text(276, 76, top, "sv-big"), _text(276, 110, target, "sv-target")))
    return {"svg": _svg("500 176", teaser, body), "data": {"captions": captions}, "caption": teaser}


def clause_chart(spec, catalog):
    example = json.loads(catalog.public_file(spec["id"], "example.json"))
    values = [literal for clause in example["clauses"] for literal in clause]
    body = [f'<circle class="certificate-cell{" filled" if value > 0 else ""}" '
            f'cx="{37 + i % 3 * 38}" cy="{40 + i // 3 * 27}" r="6"/>'
            for i, value in enumerate(values)]
    body.extend((_text(205, 65, f"{len(example['clauses'])} clauses", "sv-big"),
                 _text(205, 103, "Target 0 unsatisfied", "sv-target")))
    label = "Public formula with one row per clause. Filled marks are positive literals."
    return {"svg": _svg("500 152", label, body), "caption": label,
            "data": {"captions": ["Each row has three literals.",
                      "Every clause needs at least one true literal.", "Find a single assignment that satisfies them all."]}}


def point_tour(spec, catalog):
    points = json.loads(catalog.public_file(spec["id"], "example.json"))
    placed = [(80 + x * 6, 33 + y * 3) for x, y in points]
    path = " ".join(f"{x},{y}" for x, y in [*placed, placed[0]])
    body = [f'<polyline class="tour-line theory-curve" points="{path}"/>']
    body.extend(f'<circle class="certificate-cell filled" cx="{x}" cy="{y}" r="4"/>' for x, y in placed)
    body.extend((_text(36, 22, "Illustrative input order"), _text(464, 228, "Visit all points once", anchor="end")))
    label = "Public point set with an illustrative route in input order"
    return {"svg": _svg("500 244", label, body), "caption": label,
            "data": {"radius": 4, "captions": ["Each input is a set of points.",
                      "A loop in input order is a valid starting route.", "Reorder the visits to shorten the loop."]}}


def prediction_scatter(spec, catalog):
    rows = list(csv.DictReader(io.StringIO(catalog.public_file(spec["id"], "train.csv"))))
    variable = spec["variables"][-1]
    samples = [(float(row[variable]), float(row[spec["target"]])) for row in rows[::max(1, len(rows) // 110)]]
    xvals, yvals = zip(*samples)
    x0, x1, y0, y1 = min(xvals), max(xvals), min(yvals), max(yvals)
    xs = [40 + 445 * (value - x0) / (x1 - x0 or 1) for value in xvals]
    ys = [156 - 134 * (value - y0) / (y1 - y0 or 1) for value in yvals]
    body = ['<path class="grid-line" d="M37 18v142h451"/>']
    body.extend(f'<circle class="certificate-cell filled" cx="{_r(x)}" cy="{_r(y)}" r="2"/>'
                for x, y in zip(xs, ys))
    body.extend((_text(38, 13, spec["target"]), _text(488, 177, variable, anchor="end")))
    label = f"Public training observations, {variable} against {spec['target']}"
    return {"svg": _svg("500 182", label, body), "caption": label,
            "data": {"radius": 2, "captions": ["Training pairs appear one by one.",
                      "Compare the inputs with the known training targets.", "Predict the targets for unseen inputs."]}}


def _beat(*shapes, draw=False):
    return f'<g data-beat{" data-draw" if draw else ""}>{"".join(shapes)}</g>'


def _segment(x1, y1, x2, y2, css="research-edge"):
    return f'<path class="{css}" d="M{_r(x1)} {_r(y1)}L{_r(x2)} {_r(y2)}"/>'


def _dot(x, y, radius=4, css="research-node"):
    return f'<circle class="{css}" cx="{_r(x)}" cy="{_r(y)}" r="{radius}"/>'


def _ring(count, x, y, radius):
    return [(x + radius * math.cos(2 * math.pi * i / count - math.pi / 2),
             y + radius * math.sin(2 * math.pi * i / count - math.pi / 2))
            for i in range(count)]


def _cwc_picture(settings, target):
    size, distance, weight = (settings[k] for k in ("length", "distance", "weight"))
    first = set(range(weight))
    second = set(range(weight - distance // 2)) | set(range(weight, weight + distance // 2))
    changes = first ^ second
    spacing = min(23, 415 / size)
    left = (500 - size * spacing) / 2

    def row(ones, y, title):
        cells = [_text(_r(left), y - 9, title, "sv-check")]
        for i in range(size):
            x = left + i * spacing
            css = "research-bit-one" if i in ones else "research-bit-zero"
            cells.append(f'<rect class="{css}" x="{_r(x)}" y="{y}" width="{_r(spacing - 1)}" height="19" rx="2"/>')
            cells.append(_text(_r(x + (spacing - 1) / 2), y + 13, str(int(i in ones)), "research-digit", "middle"))
        return cells

    difference = [_segment(left + (i + .5) * spacing, 57, left + (i + .5) * spacing, 78, "research-highlight")
                  for i in sorted(changes)]
    body = [_beat(*row(first, 38, "Example word A"), *row(second, 78, "Example word B")),
            _beat(*difference, draw=True),
            _beat(_text(28, 132, f"{distance} differing positions", "sv-check"),
                  _text(472, 132, f"Target ≥ {target} words", "sv-target", "end"))]
    return body, ["Both example words have the same weight.",
                  f"Exactly {distance} positions differ.",
                  f"Build a code with at least {target} words and check every pair."], 150


def _ramsey_picture(settings, target):
    clique, independent = settings["clique"], settings["independent"]
    left, right = _ring(clique, 125, 79, 45), _ring(independent, 375, 79, 45)
    chords = [_segment(*a, *b) for i, a in enumerate(left) for b in left[i + 1:]]
    body = [_beat(*(_dot(*p) for p in left + right)),
            _beat(*chords, draw=True),
            _beat(_text(125, 151, f"{clique}-clique", "sv-check", "middle"),
                  _text(375, 151, f"Independent {independent}-set", "sv-check", "middle"),
                  _text(250, 184, f"Exclude both · Target ≥ {target} vertices", "sv-target", "middle"))]
    return body, ["These two patterns are forbidden.",
                  f"A {clique}-clique has every edge. An independent {independent}-set has none.",
                  f"Build a graph with at least {target} vertices that avoids both."], 201


def _cage_picture(settings):
    degree, girth, upper = (settings[k] for k in ("degree", "girth", "upper"))
    cycle, neighbors = _ring(girth, 125, 79, 47), _ring(degree, 375, 79, 42)
    body = [_beat(*(_dot(*p, 3.8) for p in cycle + neighbors), _dot(375, 79, 6)),
            _beat(*(_segment(*a, *b, "research-highlight") for a, b in zip(cycle, cycle[1:] + cycle[:1])),
                  *(_segment(375, 79, *p) for p in neighbors), draw=True),
            _beat(_text(125, 151, f"Shortest cycle: {girth}", "sv-check", "middle"),
                  _text(375, 151, f"Every degree: {degree}", "sv-check", "middle"),
                  _text(250, 184, f"Target < {upper} vertices", "sv-target", "middle"))]
    return body, [f"A cycle closes after {girth} steps.",
                  f"Every vertex must have {degree} neighbors, and shorter cycles are forbidden.",
                  f"Find a smaller graph than the published {upper}-vertex example."], 201


def _srg_picture(settings):
    vertices, degree, adjacent, nonadjacent = (settings[k] for k in
                                               ("vertices", "degree", "adjacent", "nonadjacent"))

    def pair(x, linked):
        shapes = []
        if linked:
            shapes.append(_segment(x - 24, 37, x + 24, 37, "research-highlight"))
        return [*shapes, _dot(x - 24, 37, 5), _dot(x + 24, 37, 5)]

    def neighborhoods(x):
        return [f'<circle class="research-outline" cx="{x + offset}" cy="87" r="26"/>'
                for offset in (-11, 11)]

    body = [_beat(*pair(125, True), *pair(375, False)),
            _beat(*neighborhoods(125), *neighborhoods(375),
                  _text(125, 94, str(adjacent), "sv-big", "middle"),
                  _text(375, 94, str(nonadjacent), "sv-big", "middle")),
            _beat(_text(125, 143, "Shared if adjacent", "sv-check", "middle"),
                  _text(375, 143, "Shared if nonadjacent", "sv-check", "middle"),
                  _text(250, 178, f"{vertices} vertices · degree {degree}", "sv-target", "middle"))]
    return body, ["The checker distinguishes adjacent and nonadjacent pairs.",
                  f"Adjacent pairs share {adjacent} neighbors. Nonadjacent pairs share {nonadjacent}.",
                  f"Every pair must agree in a graph with {vertices} vertices of degree {degree}."], 195


def research_scene(spec, _catalog):
    checker = spec["verify"]["checker"]
    settings = spec["verify"]["parameters"]
    if checker == "constant_weight":
        body, captions, height = _cwc_picture(settings, round(1 / spec["solved_when"]["at_most"]))
        caption = "Two example words show how Hamming distance is counted."
    elif checker == "ramsey_lower":
        body, captions, height = _ramsey_picture(settings, round(1 / spec["solved_when"]["at_most"]))
        caption = "The two patterns a Ramsey certificate must avoid."
    elif checker == "cage":
        body, captions, height = _cage_picture(settings)
        caption = "The cycle and local degree illustrate the two graph checks."
    else:
        body, captions, height = _srg_picture(settings)
        caption = "The two kinds of vertex pairs and their required shared neighbors."
    return {"svg": _svg(f"500 {height}", f"{caption} {' '.join(captions)}", body),
            "caption": caption, "data": {"captions": captions}}


KINDS = {"predict": series, "hadamard": matrix, "tensor_rank": tensor, "sorting_network": network,
         "ramsey": graph, "optimize": stream, "proof": proof,
         "kissing": certificate, "majority_circuit": certificate, "wasm-tsp": point_tour, "wasm-sat": clause_chart,
         "constant_weight": research_scene, "ramsey_lower": research_scene,
         "cage": research_scene, "strongly_regular": research_scene}
MODULES = {series: "series", matrix: "matrix", tensor: "tensor", network: "network",
           graph: "graph", stream: "stream", proof: "proof", certificate: "certificate",
           prediction_scatter: "certificate", point_tour: "certificate", clause_chart: "certificate",
           research_scene: "research"}


def build(spec, catalog):
    builder = KINDS.get(spec["verify"].get("checker")) or KINDS.get(spec["answer"])
    if builder is series and not (spec.get("story", {}).get("series") or {"year", "month"} <= set(spec["variables"])):
        builder = prediction_scatter
    if builder is None:
        return None
    scene = builder(spec, catalog)
    scene["module"] = MODULES[builder]
    scene["json"] = Markup(json.dumps(scene["data"], separators=(",", ":")).replace("<", "\\u003c"))
    return scene
