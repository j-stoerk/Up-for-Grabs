import csv
import io
import json

import pytest

from ufg.catalog import Catalog
from ufg.data.recipes import load_rows


@pytest.fixture(scope="module")
def catalog(tmp_path_factory):
    return Catalog(tmp_path_factory.mktemp("expansion"))


@pytest.mark.slow
def test_solar_archive_uses_separate_years_and_protects_targets(catalog):
    spec = catalog.problem("solar-flux")
    assert spec["leak_tier"] == "C"
    train = list(csv.DictReader(io.StringIO(catalog.public_file("solar-flux", "train.csv"))))
    inputs = list(csv.DictReader(io.StringIO(catalog.public_file("solar-flux", "inputs.csv"))))
    assert max(float(row["date"]) for row in train) < 2016
    assert min(float(row["date"]) for row in inputs) > 2016
    assert set(inputs[0]) == {"id", "date"}
    guesses = {"predictions": {row["id"]: 100 for row in inputs}}
    verdict = catalog.verify("solar-flux", guesses)
    assert verdict["passed"] and not verdict["solved"]


@pytest.mark.parametrize(("problem", "filename", "key", "score"), [
    ("kissing-5", "d5.json", "vectors", .025),
    ("logic-minimization", "sum-of-products.json", "gates", 29),
])
def test_construct_baselines_and_corruption(catalog, problem, filename, key, score):
    candidate = json.loads(catalog.public_file(problem, filename))
    assert catalog.verify(problem, candidate)["score"] == score
    candidate[key][-1] = candidate[key][0]
    with pytest.raises(ValueError):
        catalog.verify(problem, candidate)


@pytest.mark.slow
@pytest.mark.parametrize("problem", [
    "black-hole-spin", "coral-bleaching", "fusion-confinement", "perovskite-voltage", "satellite-sea-level",
    "supernova-expansion", "earthquake-shaking", "human-heat-tolerance",
    "air-pollution-tomorrow", "grid-peak-demand", "storm-streamflow", "maize-heat-drought", "wastewater-oxygen-demand",
    "llm-confidence", "transformer-shape", "lstm-memory", "alignment-disagreement",
])
def test_data_rounds_score_on_groups_excluded_from_public_data(catalog, problem):
    spec = catalog.specs[problem]
    split = load_rows(spec["data"], catalog.key)
    groups = {name: {row["_group"] for row in rows} for name, rows in split.items()}
    assert groups["public"].isdisjoint(groups["hidden_public"] | groups["hidden_private"])
    assert groups["hidden_public"].isdisjoint(groups["hidden_private"])
    public = list(csv.DictReader(io.StringIO(catalog.public_file(problem, "train.csv"))))
    assert set(public[0]) == {"id", *spec["variables"], spec["target"]}
    assert {row["id"] for row in public} == {row["id"] for row in split["public"]}
    if holdout := spec["data"].get("holdout_from"):
        assert max(groups["public"]) < holdout <= min(groups["hidden_public"] | groups["hidden_private"])
    for baseline in spec["baselines"]:
        verdict = catalog.verify(problem, baseline["formula"])
        assert verdict["passed"] and verdict["score"] >= 0 and verdict["private_score"] >= 0
