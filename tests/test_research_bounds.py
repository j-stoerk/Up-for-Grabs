from itertools import combinations
from random import Random

import pytest

from problems.prepare_research_bounds import entries
from ufg.catalog import Catalog
from ufg.web.scenes import build
from ufg.verify.research import (
    RESEARCH_CHECKERS, _has_clique, cage, constant_weight, ramsey_lower, strongly_regular,
)


def cycle(order):
    return {"vertices": order, "edges": [[i, i + 1] for i in range(order - 1)] + [[0, order - 1]]}


def test_published_research_batch_is_complete(tmp_path):
    generated = dict(entries())
    assert len(generated) == 200
    assert all(path.read_text(encoding="utf-8") == content for path, content in generated.items())
    catalog = Catalog(tmp_path)
    for path in generated:
        if path.name != "problem.yaml":
            continue
        spec = catalog.problem(path.parent.name)
        assert spec["status"] == "open" and spec["answer"] == "construct"
        assert spec["verify"]["checker"] in RESEARCH_CHECKERS
        assert spec["references"] and "Submit a certificate" in spec["statement"]
        scene = build(spec, catalog)
        assert scene["module"] == "research"
        assert scene["svg"].count("data-beat") == len(scene["data"]["captions"]) == 3
        threshold = spec["solved_when"]["at_most"]
        for baseline in spec["baselines"]:
            assert baseline["score"] > threshold
        if spec["verify"]["checker"] == "strongly_regular":
            p = spec["verify"]["parameters"]
            assert (p["vertices"] - p["degree"] - 1) * p["nonadjacent"] == p["degree"] * (p["degree"] - p["adjacent"] - 1)


def test_code_uses_exact_weight_and_distance():
    settings = dict(length=4, distance=4, weight=2, upper=2)
    assert constant_weight({"words": ["1100", "0011"]}, **settings) == .5
    with pytest.raises(ValueError, match="exactly 2 ones"):
        constant_weight({"words": ["1011"]}, **settings)
    with pytest.raises(ValueError, match="differ"):
        constant_weight({"words": ["1100", "1010"]}, **settings)


def test_clique_search_matches_exhaustive_enumeration():
    rng = Random(31)
    for order in range(2, 9):
        for probability in (.25, .5, .75):
            for _ in range(8):
                edges = [pair for pair in combinations(range(order), 2) if rng.random() < probability]
                graph = [0] * order
                for a, b in edges:
                    graph[a] |= 1 << b
                    graph[b] |= 1 << a
                for size in range(2, order + 1):
                    brute = any(all(graph[a] & (1 << b) for a, b in combinations(group, 2))
                                for group in combinations(range(order), size))
                    assert _has_clique(graph, size) is brute


def test_ramsey_checks_the_complement_and_edge_format():
    assert ramsey_lower(cycle(5), clique=3, independent=3, maximum=8) == .2
    with pytest.raises(ValueError, match="independent set"):
        ramsey_lower(cycle(6), clique=3, independent=3, maximum=8)
    with pytest.raises(ValueError, match="contains a clique"):
        ramsey_lower(cycle(3), clique=3, independent=3, maximum=8)
    repeated = cycle(5)
    repeated["edges"].append([0, 1])
    with pytest.raises(ValueError, match="Duplicate edge"):
        ramsey_lower(repeated, clique=3, independent=3, maximum=8)


def test_cage_checks_exact_girth_in_both_parities():
    assert cage(cycle(5), degree=2, girth=5, upper=8) == 5
    assert cage(cycle(6), degree=2, girth=6, upper=8) == 6
    with pytest.raises(ValueError, match="shorter"):
        cage(cycle(5), degree=2, girth=6, upper=8)
    with pytest.raises(ValueError, match="no cycle"):
        cage(cycle(7), degree=2, girth=6, upper=8)
    disjoint = cycle(3)
    disjoint["vertices"] = 6
    disjoint["edges"].extend([[3, 4], [3, 5], [4, 5]])
    with pytest.raises(ValueError, match="connected"):
        cage(disjoint, degree=2, girth=3, upper=8)


def test_strongly_regular_checks_every_pair():
    assert strongly_regular(cycle(5), vertices=5, degree=2, adjacent=0, nonadjacent=1) == 0
    with pytest.raises(ValueError, match="common neighbors"):
        strongly_regular(cycle(6), vertices=6, degree=2, adjacent=0, nonadjacent=1)
