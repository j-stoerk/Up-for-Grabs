"""Prepare a maintainer-approved observational recipe before it enters the git catalog."""

import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlsplit

import httpx
import yaml

from .recipes import SOURCE_DIR, _publish_once, split_key


_HOSTS = {
    "zenodo.org", "www.cpc.ncep.noaa.gov", "www.ncei.noaa.gov",
    "earthquake.usgs.gov", "exoplanetarchive.ipac.caltech.edu",
    "vizier.cds.unistra.fr", "vizier.cfa.harvard.edu", "api.openalex.org",
}
_LIMIT = 16 * 1024 * 1024


def _check_url(url):
    p = urlsplit(url)
    if (p.scheme != "https" or p.hostname not in _HOSTS or p.port not in (443, None)
            or p.username or p.password):
        raise ValueError("Use a supported scientific HTTPS source or submit a source adapter for review.")


def fetch_pinned(recipe, cache):
    """Fetch only reviewed public files. Fill the immutable cache after hashing."""
    digest = recipe["sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Provide the approved SHA-256 in hexadecimal.")
    source = recipe["source"]
    if not isinstance(source, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", source):
        raise ValueError("Provide a plain source filename.")
    path = cache / digest
    packaged = SOURCE_DIR / source
    if path.is_file() or (packaged.is_file() and hashlib.sha256(packaged.read_bytes()).hexdigest() == digest):
        return  # load_rows verifies the bytes, including already cached data
    cache.mkdir(parents=True, exist_ok=True)
    url = recipe["url"]
    deadline = time.monotonic() + 30
    with httpx.Client(timeout=8, follow_redirects=False, trust_env=False) as client:
        for _ in range(4):
            _check_url(url)
            with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
                if response.is_redirect:
                    url = str(response.url.join(response.headers["location"]))
                    continue
                response.raise_for_status()
                if response.headers.get("content-encoding", "identity") != "identity":
                    raise ValueError("Source must serve the pinned file without transfer compression.")
                h = hashlib.sha256()
                size = 0
                with tempfile.NamedTemporaryFile(dir=cache, delete=False) as handle:
                    tmp = Path(handle.name)
                    try:
                        for chunk in response.iter_raw(chunk_size=65536):
                            size += len(chunk)
                            if size > _LIMIT or time.monotonic() > deadline:
                                raise ValueError("Source download exceeded the recipe limits.")
                            handle.write(chunk)
                            h.update(chunk)
                    except BaseException:
                        handle.close()
                        tmp.unlink(missing_ok=True)
                        raise
                try:
                    if h.hexdigest() != digest:
                        raise ValueError("Pinned source checksum mismatch.")
                    try:
                        _publish_once(tmp, path)
                    except FileExistsError:
                        pass
                finally:
                    tmp.unlink(missing_ok=True)
                return
    raise ValueError("Too many redirects for the pinned source.")


def prepare_reviewed(spec, statement, directory, state):
    """Write an inert, reviewed folder plus its public files in private intake storage."""
    from ..catalog import Catalog

    required = ("id", "version", "title", "domain", "answer", "status", "data", "verify",
                "solved_when", "variables", "target", "leak_tier", "credits")
    if not all(name in spec for name in required) or not isinstance(spec["data"], dict):
        raise ValueError("The reviewed spec is missing required catalog fields.")
    recipe = spec["data"]
    variables = spec["variables"]
    if not isinstance(variables, list) or not 1 <= len(variables) <= 16:
        raise ValueError("Use between one and sixteen numeric input variables.")
    names = [*variables, spec["target"]]
    if (any(not isinstance(n, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", n) for n in names)
            or len(set(names)) != len(names) or "id" in names):
        raise ValueError("Use distinct variable and target names.")
    bound = spec["solved_when"]["at_most"]
    if type(bound) not in (int, float) or not math.isfinite(bound) or bound < 0:
        raise ValueError("Use a finite nonnegative threshold.")
    if spec["answer"] == "law":
        cap = spec["verify"]["complexity_cap"]
        if type(cap) is not int or not 1 <= cap <= 128:
            raise ValueError("The formula cap must be an integer from 1 to 128.")
    if (spec["answer"] not in {"law", "predict"} or spec["leak_tier"] not in {"A", "B", "C"}
            or spec["status"] not in {"open", "explained", "contested"}
            or len(spec.get("baselines", [])) > 12):
        raise ValueError("Invalid answer type, tier, status or baseline count.")
    if not recipe.get("license") or recipe.get("embargo"):
        raise ValueError("A public observational recipe needs redistribution terms.")
    if recipe.get("adapter") not in {"csv", "sparc_rotmod", "noaa_oni"}:
        raise ValueError("Unknown observational adapter.")
    if recipe["adapter"] == "csv" and set(recipe["columns"]) != set(names):
        raise ValueError("Map precisely the input and target columns.")
    if spec.get("public_files"):
        raise ValueError("Observational intake creates train.csv and prediction inputs automatically.")
    cache = state / "approved-sources"
    fetch_pinned(recipe, cache)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
        staging = Path(temp)
        draft = staging / "catalog" / "draft" / "problem"
        draft.mkdir(parents=True)
        (draft / "problem.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")
        (draft / "statement.md").write_text(statement, encoding="utf-8")
        catalog = Catalog(staging / "round", staging / "catalog",
                          seed=split_key(state), source_cache=cache)
        details = catalog.problem(spec["id"])
        public = draft / "public"
        public.mkdir()
        for filename in details["public_files"]:
            (public / filename).write_text(catalog.public_file(spec["id"], filename), encoding="utf-8")
        (draft / "preparation.json").write_text(json.dumps({
            "baselines": details["baselines"], "public_rows": details["public_rows"],
            "noise_floor": details["noise_floor"], "sha256": recipe["sha256"],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        # A committed approval can be retried after a crash. Each proposal is immutable.
        if not directory.exists():
            os.rename(draft, directory)
