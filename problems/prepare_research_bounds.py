"""Regenerate the submitted-certificate rounds from the reviewed bound snapshot."""

import argparse
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent
CODE_SOURCE = "https://aeb.win.tue.nl/codes/Andw.html"
RAMSEY_SOURCE = "https://www.cs.rit.edu/~spr/ElJC/sur.pdf#page=6"
RAMSEY_EXAMPLES = {(4, 6): "https://users.cecs.anu.edu.au/~bdm/data/r46_35some.g6"}
CAGE_SOURCE = "https://houseofgraphs.org/meta-directory/cages"
CAGE_LOWER = "https://arxiv.org/html/2511.07247v3#S4.T2"
SRG_SOURCE = "https://aeb.win.tue.nl/graphs/srg/"


def graph_format(vertices):
    return {"vertices": vertices, "edges": "List of pairs [u, v] with 0 <= u < v < vertices"}


def round_spec(identifier, title, checker, parameters, metric, threshold, summary, *,
               tags, references, credit, submission_format, baseline=None):
    domain = "Computing" if checker == "constant_weight" else "Mathematics"
    spec = {
        "id": identifier, "version": "1", "title": title, "domain": domain,
        "answer": "construct", "status": "open", "leak_tier": "N/A", "tags": tags,
        "summary": summary, "freeze_date": "2026-12-02",
        "verify": {"checker": checker, "metric": metric, "direction": "minimize", "parameters": parameters},
        "solved_when": {"at_most": threshold}, "submission_format": submission_format,
        "credits": {"reference": credit}, "references": references,
    }
    if baseline:
        spec["baselines"] = [{"name": baseline[0], "score": baseline[1]}]
    return spec


def code_round(n, d, w, lower, upper, witness):
    label = f"A({n}, {d}, {w})"
    summary = f"Pack more than {lower} binary words of length {n}, weight {w}, and distance at least {d}."
    statement = f"""{summary}

## The open bound

The constant-weight code number {label} is the maximum size of such a set. Brouwer’s table lists the interval **{lower}–{upper}**. Each pair of words must differ in at least {d} positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly {w} ones and {n-w} zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **{lower + 1}** or more improves the pinned lower bound.

[Source table]({CODE_SOURCE})
"""
    if witness:
        statement += f" · [Published construction]({witness})\n"
    spec = round_spec(f"code-a{n}-{d}-{w}", f"Constant-weight code {label}",
                      "constant_weight", {"length": n, "distance": d, "weight": w, "upper": upper},
                      "reciprocal_word_count", 1 / (lower + 1), summary,
                      tags=["coding theory", "constant-weight code", "Hamming distance"],
                      references=[CODE_SOURCE, *([witness] if witness else [])], credit="Andries E. Brouwer",
                      submission_format={"words": "An array of binary strings"},
                      baseline=(f"Published code with {lower} words", 1 / lower))
    return spec, statement


def ramsey_round(s, t, lower, upper):
    label = f"R({s}, {t})"
    summary = f"Find a graph on at least {lower} vertices with no {s}-clique and no independent set of size {t}."
    limit = min(upper - 1, 200)
    example = RAMSEY_EXAMPLES.get((s, t))
    statement = f"""{summary}

## The open bound

{label} is the smallest number of vertices that forces either a clique of size {s} or an independent set of size {t}. Table Ia in Radziszowski’s survey gives **{lower} ≤ {label} ≤ {upper}**. A graph on {lower} vertices avoiding both patterns would prove **{label} ≥ {lower + 1}**.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The round accepts up to {limit} vertices. The verifier searches for forbidden cliques in the graph and its complement. It reports no verdict if the search reaches its work limit. Explain how you obtained the graph.

The score is 1 divided by the number of vertices. The pinned baseline uses {lower - 1} vertices.

[Small Ramsey Numbers, revision 18, Table Ia]({RAMSEY_SOURCE})
"""
    if example:
        statement += f"\n[Published baseline graphs in graph6 format]({example})\n"
    spec = round_spec(f"ramsey-{s}-{t}", f"Ramsey number {label}",
                      "ramsey_lower", {"clique": s, "independent": t, "maximum": limit},
                      "reciprocal_vertex_count", 1 / lower, summary,
                      tags=["Ramsey theory", "extremal graphs"],
                      references=[RAMSEY_SOURCE, *([example] if example else [])], credit="Stanisław Radziszowski",
                      submission_format=graph_format(lower),
                      baseline=(f"Published graph on {lower - 1} vertices", 1 / (lower - 1)))
    return spec, statement


def cage_round(degree, girth, lower, upper, witness):
    summary = f"Construct a connected {degree}-regular graph of girth {girth} on fewer than {upper} vertices."
    statement = f"""{summary}

## The open bound

The ({degree}, {girth}) cage problem asks for the smallest simple graph in which every vertex has {degree} neighbors and the shortest cycle has length {girth}. The cited bounds put the minimum between **{lower} and {upper}** vertices. House of Graphs provides the {upper}-vertex example.

## Submit a certificate

Supply `vertices` and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. A submitted graph must be connected and have girth exactly {girth}. The checker verifies the degrees and uses breadth-first search to check the shortest cycle. The score is the number of vertices. Explain the construction you used.

[House of Graphs bounds]({CAGE_SOURCE}) · [Baseline graph file]({witness}) · [Lower-bound survey, Table 2]({CAGE_LOWER})
"""
    spec = round_spec(f"cage-{degree}-{girth}", f"Cage graph with degree {degree}, girth {girth}",
                      "cage", {"degree": degree, "girth": girth, "upper": upper},
                      "vertex_count", upper - 1, summary, tags=["cage problem", "extremal graphs"],
                      references=[CAGE_SOURCE, CAGE_LOWER, witness], credit="House of Graphs maintainers",
                      submission_format=graph_format(upper),
                      baseline=(f"Published graph on {upper} vertices", upper))
    return spec, statement


def srg_round(vertices, degree, adjacent, nonadjacent, table):
    label = f"SRG({vertices}, {degree}, {adjacent}, {nonadjacent})"
    source = f"{SRG_SOURCE}srgtab{table}.html"
    summary = f"Find a strongly regular graph with parameters {label}."
    statement = f"""{summary}

## The open existence question

The graph has exactly {vertices} vertices, each with degree {degree}. Two adjacent vertices must have exactly {adjacent} common neighbors, and two distinct nonadjacent vertices exactly {nonadjacent}. The linked reference marks existence for these parameters as unresolved.

## Submit a certificate

Supply `vertices` set to {vertices} and an `edges` list of unique pairs `[u, v]` with `0 <= u < v < vertices`. The checker verifies the degree of every vertex and the common-neighbor count of every pair. A valid graph is a certificate of existence. Explain how you obtained it.

[Brouwer’s table for {table} vertices]({source})
"""
    spec = round_spec(f"srg-{vertices}-{degree}-{adjacent}-{nonadjacent}", label,
                      "strongly_regular", {"vertices": vertices, "degree": degree,
                                          "adjacent": adjacent, "nonadjacent": nonadjacent},
                      "existence_certificate", 0, summary, tags=["strongly regular graph", "graph design"],
                      references=[source], credit="Andries E. Brouwer",
                      submission_format=graph_format(vertices))
    return spec, statement


FAMILIES = {"constant_weight": code_round, "ramsey": ramsey_round, "cage": cage_round,
            "strongly_regular": srg_round}


def entries():
    data = json.loads((ROOT / "research_bounds.json").read_text(encoding="utf-8"))
    for family, build in FAMILIES.items():
        for row in data[family]:
            spec, statement = build(*row)
            directory = ROOT / ("coding-theory" if family == "constant_weight" else "graphs") / spec["id"]
            yield directory / "problem.yaml", yaml.safe_dump(spec, sort_keys=False, allow_unicode=True)
            yield directory / "statement.md", statement


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the checked-in entries differ.")
    args = parser.parse_args()
    for path, content in entries():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                parser.error(f"Catalog entry needs regeneration: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
