import csv
import io
import json
import math

import numpy as np
import pytest

from ufg.catalog import Catalog
from ufg.data.recipes import load_rows, split_groups
from ufg.verify.construct import hadamard, ramsey, sorting_network, tensor_rank
from ufg.verify.law import parse_formula, score_metric


@pytest.fixture(scope="module")
def catalog(tmp_path_factory):
    return Catalog(tmp_path_factory.mktemp("catalog"))


def test_splits_are_disjoint_at_group_level_and_repeatable():
    rows = [{"id": f"{g}/{i}", "_group": str(g)} for g in range(20) for i in range(3)]
    parts = split_groups(rows, b"fixed-test-key", "round")
    assert parts == split_groups(rows, b"fixed-test-key", "round")
    groups = [{r["_group"] for r in p} for p in parts.values()]
    assert len(set.union(*groups)) == sum(map(len, groups)) == 20
    assert sum(map(len, parts.values())) == len(rows)


@pytest.mark.parametrize("source", ["__import__('os')", "x.real", "lambda x: x", "x[0]",
                                    "1e999", "sqrt(x, x)", "x**x**x**x**x**x"])
def test_formula_language_boundaries(source):
    with pytest.raises(ValueError):
        parse_formula(source, ["x"], cap=8)


def test_metrics_and_domain_errors():
    expr = parse_formula("sqrt(x) + 1", ["x"])
    assert expr.complexity == 4
    assert expr.evaluate({"x": np.array([4.0, 9.0])}, 2).tolist() == [3.0, 4.0]
    with pytest.raises(ValueError):
        expr.evaluate({"x": np.array([-1.0])}, 1)
    assert score_metric("mae", [3, 5], [1, 5]) == 1
    assert score_metric("rmse", [3, 5], [1, 5]) == pytest.approx(math.sqrt(2))
    assert score_metric("log_rmse", [1, 100], [10, 10]) == pytest.approx(1)
    # Poisson deviance: zero for a perfect rate, 2*mu for an empty window, defined for zero counts.
    assert score_metric("poisson_deviance", [3, 7], [3, 7]) == pytest.approx(0)
    assert score_metric("poisson_deviance", [2], [0]) == pytest.approx(4)
    assert score_metric("poisson_deviance", [1], [math.e]) == pytest.approx(2 * (math.e - (math.e - 1)))
    with pytest.raises(ValueError):
        score_metric("poisson_deviance", [0, 1], [0, 1])


@pytest.mark.slow
def test_sparc_baseline_and_private_boundary(catalog):
    spec = catalog.problem("sparc@1")
    baseline = next(r for r in spec["baselines"] if r["name"] == "Radial acceleration relation")
    result = catalog.verify("sparc", baseline["formula"])
    assert result["score"] == baseline["score"]
    assert result["complexity"] == baseline["complexity"]
    assert isinstance(result["private_pass"], bool)
    assert 0 < result["private_score"] < 1 and 0 < result["score"] < 1
    assert 0 < spec["noise_floor"] < 1
    story = catalog.story("sparc")
    assert len(story["points"]) == 80
    assert all(p["theory"] == p["x"] and p["black_box"] > 0 and p["sigma_dex"] > 0
               for p in story["points"])
    training = list(csv.DictReader(io.StringIO(catalog.public_file("sparc", "train.csv"))))
    rows = catalog._round("sparc")
    assert set(r["id"] for r in training).isdisjoint(
        r["id"] for split in ("hidden_private", "hidden_public") for r in rows[split])
    assert catalog.preview("sparc", baseline["formula"])["score"] == pytest.approx(
        score_metric("log_rmse",
                     [float(r["gbar"])/(1-math.exp(-math.sqrt(float(r["gbar"])/1.2))) for r in training],
                     [float(r["gobs"]) for r in training]))
    with pytest.raises(ValueError, match="checksum"):
        load_rows({**catalog.specs["sparc"]["data"], "sha256": "0"*64}, catalog.key)
    for path in ["splits.json", "../split.key", "Rotmod_LTG.zip", "inputs.csv"]:
        with pytest.raises(KeyError):
            catalog.public_file("sparc", path)
    assert Catalog(catalog.state).verify("sparc", baseline["formula"]) == result


def test_blind_twin_keeps_group_membership_and_changes_scales(catalog):
    plain, blind = catalog._round("sparc"), catalog._round("sparc-blind")
    ratios = []
    for name in plain:
        assert len(plain[name]) == len(blind[name])
        for r, b in zip(plain[name], blind[name], strict=True):
            assert r["id"] != b["id"]
            ratios.append((b["x"]/r["gbar"], b["y"]/r["gobs"]))
    np.testing.assert_allclose(ratios, np.broadcast_to(ratios[0], np.shape(ratios)))
    assert "gbar" not in catalog.public_file("sparc-blind", "train.csv")


def test_enso_only_releases_inputs_and_never_awards_a_solve(catalog):
    rows = list(csv.DictReader(io.StringIO(catalog.public_file("enso", "inputs.csv"))))
    assert set(rows[0]) == {"id", "year", "month"}
    assert {int(r["year"]) for r in rows} == set(range(2016, 2026))
    with pytest.raises(ValueError, match="per ID"):
        catalog.verify("enso", {"predictions": {}})
    parts = catalog._round("enso")
    perfect = {r["id"]: r["oni"] for split in ("hidden_private", "hidden_public") for r in parts[split]}
    verdict = catalog.verify("enso", {"predictions": perfect})
    assert verdict["score"] == 0 and verdict["private_pass"] and not verdict["solved"]


def test_hadamard_published_witness_and_corruption(catalog):
    rows = catalog.public_file("hadamard-668", "witness.txt").splitlines()
    assert catalog.verify("hadamard-668", {"matrix": rows})["score"] == 0
    rows[0] = rows[1]
    with pytest.raises(ValueError, match="orthogonal"):
        catalog.verify("hadamard-668", {"matrix": rows})
    with pytest.raises(ValueError, match="Entries"):
        hadamard({"matrix": [[True]]}, 1)


def test_strassen_and_laderman(catalog):
    strassen = [
        [[1,0,0,1],[1,0,0,1],[1,0,0,1]],
        [[0,0,1,1],[1,0,0,0],[0,0,1,-1]],
        [[1,0,0,0],[0,1,0,-1],[0,1,0,1]],
        [[0,0,0,1],[-1,0,1,0],[1,0,1,0]],
        [[1,1,0,0],[0,0,0,1],[-1,1,0,0]],
        [[-1,0,1,0],[1,1,0,0],[0,0,0,1]],
        [[0,1,0,-1],[0,0,1,1],[1,0,0,0]],
    ]
    assert tensor_rank({"terms": strassen}, 2) == 7
    witness = json.loads(catalog.public_file("matmul-rank", "laderman.json"))
    assert catalog.verify("matmul-rank", witness)["score"] == 23
    witness["terms"][0][0][0] += 1
    with pytest.raises(ValueError, match="identity"):
        catalog.verify("matmul-rank", witness)


def test_sorting_network_record_and_corruption(catalog):
    record = json.loads(catalog.public_file("sorting-network-17", "record-71.json"))
    assert catalog.verify("sorting-network-17", {"comparators": record["comparators"]})["score"] == 71
    with pytest.raises(ValueError, match="unsorted"):
        catalog.verify("sorting-network-17", {"comparators": record["comparators"][:-1]})
    # Odd-even transposition sort on 5 wires: 10 comparators in 5 rounds.
    bubble = [[i, i + 1] for r in range(5) for i in range(r % 2, 4, 2)]
    assert sorting_network({"comparators": bubble}, 5) == len(bubble)
    for bad in ([[1, 1]], [[2, 1]], [[0, 17]], [[0, True]]):
        with pytest.raises(ValueError):
            sorting_network({"comparators": bad}, 17)


def test_ramsey_counts_match_brute_force_and_published_graphs(catalog):
    import itertools
    import random
    rng = random.Random(3)
    n = 15
    rows = [[0] * n for _ in range(n)]
    for i, j in itertools.combinations(range(n), 2):
        rows[i][j] = rows[j][i] = rng.randint(0, 1)
    brute = sum(len({rows[a][b] for a, b in itertools.combinations(s, 2)}) == 1
                for s in itertools.combinations(range(n), 4))
    assert ramsey({"adjacency": ["".join(map(str, r)) for r in rows]}, n, 4) == brute
    first = catalog.public_file("ramsey-r55", "r55_42some.g6").split()[0]
    assert ramsey({"graph6": first}, 42, 5) == 0
    baseline = catalog.public_file("ramsey-r55", "k43-baseline.txt").split()
    assert catalog.verify("ramsey-r55", {"adjacency": baseline})["score"] == 15
    with pytest.raises(ValueError):
        catalog.verify("ramsey-r55", {"graph6": first})  # 42 vertices, not 43
    asym = [r[:1] + ("1" if r[1] == "0" else "0") + r[2:] if i == 0 else r for i, r in enumerate(baseline)]
    with pytest.raises(ValueError, match="symmetric"):
        ramsey({"adjacency": asym}, 43, 5)


@pytest.mark.slow
def test_new_law_baselines_reproduce(catalog):
    for pid in ("nuclear-binding", "exoplanet-radius", "aftershock-rates", "city-growth",
                "city-zipf", "lifespan", "metabolic-allometry", "superconductivity",
                "aqueous-solubility", "hydration-free-energy", "molecular-polarizability", "alpha-decay",
                "ionization-energies", "preston-curve", "qt-interval", "mortality-curve",
                "electrolyte-conductivity", "solid-electrolytes", "thermal-runaway",
                "concrete-strength", "okun-law", "running-records", "bird-eggs", "incubation-time",
                "heaps-law", "zipf-words", "building-heating", "airfoil-noise", "fuel-economy"):
        spec = catalog.problem(pid)
        named = next(b for b in spec["baselines"] if "formula" in b)
        result = catalog.verify(pid, {"formula": named["formula"]})
        assert result["score"] == named["score"] and not result["solved"]
        assert {b["name"] for b in spec["baselines"]} >= {"Training mean", "Gradient boosting"}
        if spec.get("story", {}).get("theory"):
            assert "theory" in catalog.story(pid)["points"][0]


def test_hadamard_428():
    # Kharaghani and Tayfeh-Rezaie (doi:10.1002/jcd.20043), Turyn-type
    # sequences in the compact Sage encoding. Expand the Goethals–Seidel array.
    compressed = "060989975b685d8fc80750b21c0212eceb26"
    x, y, z, w = sequences = [[], [], [], []]
    for i, digit in enumerate(compressed):
        n = 3 if i == len(compressed) - 1 else 4
        for sequence, bit in zip(sequences, format(int(digit, 16), f"0{n}b")):
            sequence.append(1 if bit == "0" else -1)
    a, b = z + w, z + [-v for v in w]
    blocks = [a + x, a + [-v for v in x], b + y, b + [-v for v in y]]
    A, B, C, D = [np.stack([np.roll(seq, i) for i in range(107)]) for seq in blocks]
    reverse = lambda matrix: matrix[:, ::-1]
    matrix = np.block([
        [A, reverse(B), reverse(C), reverse(D)],
        [-reverse(B), A, -reverse(D.T), reverse(C.T)],
        [-reverse(C), reverse(D.T), A, -reverse(B.T)],
        [-reverse(D), -reverse(C.T), reverse(B.T), A],
    ])
    assert hadamard({"matrix": matrix.tolist()}, 428) == 0


def test_approved_preparation_exports_only_public_data(catalog, tmp_path):
    import hashlib
    from ufg.data.intake import _check_url, prepare_reviewed

    raw = ("id,batch,mass,force\n" + "\n".join(f"{i},{i//4},{i},{3*i}" for i in range(40))).encode()
    checksum = hashlib.sha256(raw).hexdigest()
    cache = tmp_path / "approved-sources"
    cache.mkdir()
    (cache / checksum).write_bytes(raw)
    spec = {
        "id": "test-measurements", "version": "1", "domain": "Testing", "title": "Measurements",
        "status": "open", "answer": "law", "target": "f", "variables": ["m"], "leak_tier": "B",
        "credits": {}, "verify": {"metric": "rmse", "complexity_cap": 32},
        "solved_when": {"at_most": 0.1},
        "data": {"adapter": "csv", "source": "fixture.csv", "sha256": checksum,
                 "split": "by-batch", "id_column": "id", "group_column": "batch",
                 "columns": {"f": "force", "m": "mass"}, "license": "CC0-1.0"},
    }
    draft = tmp_path / "intake" / "test-proposal"
    prepare_reviewed(spec, "A reviewed test statement.", draft, tmp_path)
    assert (draft / "problem.yaml").is_file()
    assert (draft / "statement.md").read_text() == "A reviewed test statement."
    assert json.loads((draft / "preparation.json").read_text())["public_rows"] == 24
    assert len((draft / "public" / "train.csv").read_text().splitlines()) == 25
    assert not list(draft.rglob("splits.json"))
    with pytest.raises(ValueError, match="HTTPS source"):
        _check_url("http://127.0.0.1/dataset.csv")
    with pytest.raises(ValueError, match="HTTPS source"):
        _check_url("https://zenodo.org.example.com/dataset.csv")


def test_categories_cover_the_sciences(catalog):
    from collections import Counter
    counts = Counter(p["category"] for p in catalog.problems())
    assert "Other" not in counts
    assert counts["Chemistry"] >= 3 and counts["Physics"] >= 3 and counts["Medicine"] >= 3
    assert {"Engineering", "Economics", "Sports", "Ecology", "Humanities", "Transportation"} <= set(counts) and len(counts) >= 14
    batteries = [p for p in catalog.problems() if "batteries" in p["tags"]]
    assert len(batteries) == 3 and {p["category"] for p in batteries} == {"Chemistry"}
    assert {p["id"] for p in catalog.problems(category="medicine")} >= {"qt-interval", "preston-curve", "mortality-curve"}
