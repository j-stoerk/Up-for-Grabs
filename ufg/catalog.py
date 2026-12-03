"""The repository catalog and its public-data boundary."""

from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import os
import re
import threading
from pathlib import Path

import numpy as np
import yaml

from .data.recipes import csv_resource, materialize, split_key
from .verify.construct import hadamard, kissing, majority_circuit, ramsey, sorting_network, tensor_rank
from .verify.law import parse_formula, score_metric
from .verify.predict import prediction_scores
from .verify.research import RESEARCH_CHECKERS


_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")
_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
_PUBLIC_FIELDS = {
    "id", "version", "title", "domain", "answer", "status", "tags", "leak_tier",
    "variables", "target", "units", "verify", "solved_when", "credits", "freeze_date",
    "submission_format", "noise_floor", "public_files", "references", "statement",
    "summary", "baselines", "story", "category",
}

# Each problem belongs to one browsing category. A spec may name it; otherwise its domain decides.
CATEGORIES = {
    "Physics": ["Physics", "Nuclear physics", "Atomic physics", "Materials science"],
    "Chemistry": ["Chemistry", "Electrochemistry"],
    "Medicine": ["Medicine", "Public health", "Cardiology", "Epidemiology"],
    "Life sciences": ["Biology", "Comparative biology"],
    "Earth & space": ["Astrophysics", "Heliophysics", "Climate", "Earth science"],
    "Society": ["Social science"],
    "Economics": ["Economics", "Macroeconomics"],
    "Engineering": ["Engineering", "Civil engineering", "Building physics", "Aeroacoustics"],
    "Ecology": ["Ecology"],
    "Humanities": ["Humanities", "Linguistics"],
    "Transportation": ["Transportation"],
    "Sports": ["Sports", "Athletics"],
    "Mathematics": ["Mathematics"],
    "Computing": ["Computing"],
    "Artificial Intelligence": ["Artificial Intelligence"],
}
_CATEGORY_OF = {domain: name for name, domains in CATEGORIES.items() for domain in domains}


def category_of(spec):
    return spec.get("category") or _CATEGORY_OF.get(spec.get("domain"), "Other")


CHECKS = {
    "hadamard": ["shape", "entries are ±1", "every row pair orthogonal"],
    "tensor_rank": ["shape", "integer coefficients", "exact identity"],
    "sorting_network": ["comparator ranges", "all 2^n zero-one inputs sorted"],
    "ramsey": ["simple graph", "five-cliques and independent sets counted exactly"],
    "kissing": ["equal squared norms", "every pair checked in integer arithmetic"],
    "majority_circuit": ["acyclic gate references", "all input assignments checked"],
}


def _eval(spec, rows, expr):
    features = {x: np.array([r[x] for r in rows]) for x in spec["variables"]}
    y = [r[spec["target"]] for r in rows]
    predicted = expr.evaluate(features, len(rows))
    return score_metric(spec["verify"]["metric"], predicted, y), predicted


_SHARED, _SHARED_LOCK = {}, threading.Lock()
# Any change to the code that computes a description invalidates the on-disk cache.
_CODE_VERSION = hashlib.sha256(b"".join(
    (Path(__file__).parent / name).read_bytes()
    for name in ("catalog.py", "data/recipes.py", "verify/law.py", "verify/predict.py"))).hexdigest()


class Catalog:
    def __init__(self, state_dir: Path, catalog_dir: Path | None = None, *, seed=None,
                 source_cache=None):
        self.state = Path(state_dir)
        self.key = split_key(self.state) if seed is None else seed
        self.source_cache = self.state / "approved-sources" if source_cache is None else source_cache
        self.root = Path(catalog_dir) if catalog_dir else Path(__file__).resolve().parents[1] / "problems"
        self.specs = {}
        self.locations = {}
        for path in sorted(self.root.glob("*/*/problem.yaml")):
            spec = yaml.safe_load(path.read_text(encoding="utf-8"))
            slug = spec["id"]
            if (not _NAME.fullmatch(slug) or slug in self.specs
                    or not _FILE.fullmatch(str(spec["version"]))):
                raise ValueError(f"Invalid problem ID or version in {path.name}.")
            spec["statement"] = (path.parent / "statement.md").read_text(encoding="utf-8")
            spec.setdefault("summary", spec["statement"].split("\n\n")[0])
            self.specs[slug] = spec
            self.locations[slug] = path.parent
        # Cache per instance so temporary test/staging catalogs can be collected.
        self._round_lock = threading.Lock()
        self._round = lru_cache(maxsize=128)(self._load_round)
        self._boost = lambda slug: self._shared("boost", slug, self._fit_boost)
        self._describe = lambda slug: self._shared("describe", slug, self._describe_problem)

    def _shared(self, kind, slug, build):
        # Catalogs in one process that share a split key and a spec reuse the same baseline fits.
        # Production has one catalog; the test suite builds many and would otherwise refit each time.
        token = (kind, slug, hashlib.sha256(self.key).hexdigest(),
                 json.dumps(self.specs[slug], sort_keys=True, default=str))
        with _SHARED_LOCK:
            if token in _SHARED:
                return _SHARED[token]
        # Descriptions can also persist on disk (UFG_DESCRIBE_CACHE), keyed by everything they
        # depend on, so a restart or a new test run skips the baseline fits entirely.
        folder = os.environ.get("UFG_DESCRIBE_CACHE") if kind == "describe" else None
        path = None
        if folder:
            name = hashlib.sha256("\0".join([*map(str, token), _CODE_VERSION]).encode()).hexdigest()
            path = Path(folder) / f"{slug}-{name[:24]}.json"
            if path.is_file():
                try:
                    value = json.loads(path.read_text(encoding="utf-8"))
                    with _SHARED_LOCK:
                        return _SHARED.setdefault(token, value)
                except (OSError, ValueError):
                    pass
        value = build(slug)
        if path:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_suffix(f".{os.getpid()}.tmp")
                temp.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")
                os.replace(temp, path)
            except (OSError, ValueError, TypeError):
                pass
        with _SHARED_LOCK:
            return _SHARED.setdefault(token, value)

    def _slug(self, problem_id):
        if not isinstance(problem_id, str):
            raise KeyError("Unknown problem.")
        slug, separator, version = problem_id.partition("@")
        if slug not in self.specs or (separator and version != str(self.specs[slug]["version"])):
            raise KeyError("Unknown problem or version.")
        return slug

    def _load_round(self, slug):
        # The startup warm-up and the first requests may ask for the same round at once.
        with self._round_lock:
            return materialize(self.specs[slug], self.state, self.key, self.source_cache)

    def _fit_boost(self, slug):
        from sklearn.ensemble import GradientBoostingRegressor

        spec = self.specs[slug]
        rows = self._round(slug)["public"]
        y = np.array([r[spec["target"]] for r in rows])
        model = GradientBoostingRegressor(n_estimators=48, max_depth=2, random_state=0)
        metric = spec["verify"]["metric"]
        target = np.log10(y) if metric == "log_rmse" else np.log10(y + 1) if metric == "poisson_deviance" else y
        model.fit([[r[k] for k in spec["variables"]] for r in rows], target)
        return model

    def _boost_predictions(self, slug, rows):
        spec = self.specs[slug]
        values = self._boost(slug).predict([[r[k] for k in spec["variables"]] for r in rows])
        metric = spec["verify"]["metric"]
        if metric == "poisson_deviance":
            return np.maximum(10**values - 1, 1e-3)
        return 10**values if metric == "log_rmse" else values

    def _describe_problem(self, slug):
        spec = self.specs[slug]
        result = {k: v for k, v in spec.items() if k in _PUBLIC_FIELDS}
        result.setdefault("public_files", [])
        result.setdefault("baselines", [])
        result.setdefault("noise_floor", None)
        result.setdefault("credits", {})
        result.setdefault("tags", [])
        result["category"] = category_of(spec)
        if spec["answer"] not in ("law", "predict"):
            return result
        data = self._round(slug)
        train, scored = data["public"], data["hidden_public"]
        target = spec["target"]
        result["public_files"] = ["train.csv", *result["public_files"]]
        if spec["answer"] == "predict":
            result["public_files"].append("inputs.csv")
        result["public_rows"] = len(train)
        if spec["data"].get("blind"):
            result["data"] = {"variant": "anonymized and rescaled", "split": "grouped"}
        else:
            result["data"] = {k: v for k, v in spec["data"].items() if k != "source"}
        if "sigma_dex" in train[0]:
            result["noise_floor"] = float(np.sqrt(np.mean([r["sigma_dex"]**2 for r in train])))
        y = np.array([r[target] for r in train])
        center = np.mean(np.log10(y)) if spec["verify"]["metric"] == "log_rmse" else np.mean(y)
        constant = float(10**center if spec["verify"]["metric"] == "log_rmse" else center)
        scores = []
        if spec["answer"] == "law":
            laws = [*result["baselines"], {"name": "Training mean", "formula": repr(constant)}]
            for record in laws:
                expr = parse_formula(record["formula"], spec["variables"], spec["verify"]["complexity_cap"])
                score, _ = _eval(spec, scored, expr)
                scores.append({**record, "score": score, "complexity": expr.complexity})
        else:
            score = score_metric(spec["verify"]["metric"], [constant]*len(scored),
                                 [r[target] for r in scored])
            scores.append({"name": "Training mean", "score": score})
            for record in result["baselines"]:
                expr = parse_formula(record["formula"], spec["variables"])
                score, _ = _eval(spec, scored, expr)
                scores.append({**record, "score": score, "complexity": expr.complexity})
        # Fit to public rows only. Score the same hidden_public rows as a submission.
        p = self._boost_predictions(slug, scored)
        scores.append({"name": "Gradient boosting", "score": score_metric(
            spec["verify"]["metric"], p, [r[target] for r in scored])})
        result["baselines"] = scores
        return result

    def warm(self):
        """Prepare everything a problem page needs: descriptions, frozen rounds and the fitted
        black-box curve, so the first visit after a restart is as fast as any other."""
        self.problems()
        for slug, spec in self.specs.items():
            try:
                if spec["answer"] in ("law", "predict"):
                    self._round(slug)
                    self._boost(slug)
            except Exception:  # a broken source must not stop the others from warming
                continue

    def problems(self, query=None, domain=None, answer=None, status=None, category=None, *, compact=False):
        result = []
        for slug, spec in self.specs.items():
            if any(value and spec[key].casefold() != value.casefold()
                   for key, value in (("domain", domain), ("answer", answer), ("status", status))):
                continue
            spec_category = category_of(spec)
            if category and spec_category.casefold() != category.casefold():
                continue
            text = " ".join((slug, spec["title"], spec["domain"], *spec.get("tags", []))).casefold()
            if query and not all(word in text for word in query.casefold().split()):
                continue
            if compact:
                row = {key: spec[key] for key in ("id", "version", "title", "domain", "answer", "status")}
                result.append({**row, "category": spec_category})
            else:
                result.append(self.problem(slug))
        return result

    def problem(self, problem_id):
        return deepcopy(self._describe(self._slug(problem_id)))

    def public_file(self, problem_id, name) -> str:
        slug = self._slug(problem_id)
        spec = self.specs[slug]
        if not isinstance(name, str) or not _FILE.fullmatch(name):
            raise KeyError("Unknown public file.")
        if name == "train.csv" and spec["answer"] in ("law", "predict"):
            return csv_resource(self._round(slug)["public"], ["id", *spec["variables"], spec["target"]])
        if name == "inputs.csv" and spec["answer"] == "predict":
            data = self._round(slug)
            rows = sorted(data["hidden_public"] + data["hidden_private"], key=lambda r: r["id"])
            return csv_resource(rows, ["id", *spec["variables"]])
        if name not in spec.get("public_files", []):
            raise KeyError("Unknown public file.")
        folder = self.locations[slug] / "public"
        path = (folder / name).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file():
            raise KeyError("Unknown public file.")
        return path.read_text(encoding="utf-8")

    def preview(self, problem_id, formula, *, story=False):
        slug = self._slug(problem_id)
        spec = self.specs[slug]
        if spec["answer"] != "law":
            raise ValueError("Preview requires a law problem.")
        expr = parse_formula(formula, spec["variables"], spec["verify"]["complexity_cap"])
        rows = self._round(slug)["public"]
        score, predictions = _eval(spec, rows, expr)
        story_spec = spec.get("story", {})
        xvar = story_spec.get("x", spec["variables"][0])
        order = sorted(range(len(rows)), key=lambda i: rows[i][xvar])
        selected = np.linspace(0, len(order)-1, min(80, len(rows)), dtype=int)
        indices = [order[j] for j in selected]
        points = [{"x": rows[i][xvar], "observed": rows[i][spec["target"]],
                   "predicted": float(predictions[i])} for i in indices]
        if story:
            sample = [rows[i] for i in indices]
            for point, row, black_box in zip(points, sample, self._boost_predictions(slug, sample), strict=True):
                point["black_box"] = float(black_box)
                if "sigma_dex" in row:
                    point["sigma_dex"] = row["sigma_dex"]
            if theory := story_spec.get("theory"):
                curve = parse_formula(theory, spec["variables"], 128)
                values = curve.evaluate({x: np.array([r[x] for r in sample]) for x in spec["variables"]}, len(sample))
                for point, value in zip(points, values, strict=True):
                    point["theory"] = float(value)
        return {"points": points, "score": score, "complexity": expr.complexity}

    def story(self, problem_id, formula=None):
        spec = self.problem(problem_id)
        if spec["answer"] != "law":
            raise ValueError("A curve story requires a law problem.")
        if formula is None:
            formula = next(b["formula"] for b in spec["baselines"] if "formula" in b)
        return self.preview(problem_id, formula, story=True)

    def verify(self, problem_id, answer):
        slug = self._slug(problem_id)
        spec = self.specs[slug]
        kind = spec["answer"]
        settings = spec["verify"]
        if kind == "construct":
            checker = settings["checker"]
            checks = CHECKS.get(checker)
            if checker in RESEARCH_CHECKERS:
                verify, checks = RESEARCH_CHECKERS[checker]
                score = verify(answer, **settings["parameters"])
            elif checker == "hadamard":
                score = hadamard(answer, settings["order"])
            elif settings["checker"] == "tensor_rank":
                score = tensor_rank(answer, settings["dimension"])
            elif settings["checker"] == "sorting_network":
                score = sorting_network(answer, settings["inputs"])
            elif settings["checker"] == "ramsey":
                score = ramsey(answer, settings["vertices"], settings["clique"])
            elif settings["checker"] == "kissing":
                score = kissing(answer, settings["dimension"])
            elif settings["checker"] == "majority_circuit":
                score = majority_circuit(answer, settings["inputs"])
            else:
                raise ValueError("Unknown certificate checker.")
            passes = score <= spec["solved_when"]["at_most"]
            return {"score": score, "complexity": 0, "passed": True, "private_pass": passes,
                    "solved": passes and spec["status"] != "explained",
                    "checks": checks}
        if kind not in ("law", "predict"):
            raise ValueError("This answer type requires the isolated verifier.")
        data = self._round(slug)
        splits = (data["hidden_public"], data["hidden_private"])
        complexity = 0
        if kind == "law":
            formula = answer.get("formula") if isinstance(answer, dict) else answer
            expr = parse_formula(formula, spec["variables"], settings["complexity_cap"])
            score, private = [_eval(spec, rows, expr)[0] for rows in splits]
            complexity = expr.complexity
        else:
            score, private = prediction_scores(answer, splits, spec["target"], settings["metric"])
        threshold = spec["solved_when"]["at_most"]
        passes = private <= threshold
        return {"score": score, "private_score": private, "complexity": complexity,
                "passed": True, "private_pass": passes,
                "solved": passes and score <= threshold and spec["leak_tier"] != "C",
                "checks": ["validated answer", "hidden_public scored", "hidden_private evaluated"]}
