import csv
import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path
import random
import secrets
import tempfile
import zipfile


SOURCE_DIR = Path(__file__).with_name("sources")


def _publish_once(temp, path):
    """Make fully written bytes visible atomically, preserving a concurrent winner."""
    if os.name == "nt":
        # Windows rename fails if the destination exists, including on exFAT.
        os.rename(temp, path)
    else:
        os.link(temp, path)


def split_key(state: Path) -> bytes:
    """Keep local installs reproducible across restarts without sharing a default key."""
    state.mkdir(parents=True, exist_ok=True)
    if configured := os.environ.get("UFG_SPLIT_SEED"):
        return configured.encode()
    path = state / "split.key"
    if not path.exists():
        # Publish a fully written file, including during simultaneous first startup.
        with tempfile.NamedTemporaryFile(dir=state, delete=False) as handle:
            handle.write(secrets.token_bytes(32))
        try:
            _publish_once(handle.name, path)
        except FileExistsError:
            pass
        finally:
            Path(handle.name).unlink(missing_ok=True)
    key = path.read_bytes()
    if len(key) != 32:
        raise ValueError("Invalid persisted split seed.")
    return key


def digest(key, namespace, label):
    return hmac.digest(key, f"{namespace}\0{label}".encode(), "sha256")


def split_groups(rows, key, namespace, holdout_from=None):
    groups = sorted({r["_group"] for r in rows})
    if holdout_from is None:
        shuffled = sorted(groups, key=lambda g: digest(key, namespace, g))
        count = max(1, len(groups) // 5)
        a, b = shuffled[:count], shuffled[count:2*count]
    else:
        held = [g for g in groups if g >= holdout_from]
        shuffled = sorted(held, key=lambda g: digest(key, namespace, g))
        count = len(shuffled) // 2
        a, b = shuffled[:count], shuffled[count:]
    memberships = {**dict.fromkeys(a, "hidden_public"), **dict.fromkeys(b, "hidden_private")}
    parts = {name: [] for name in ("public", "hidden_public", "hidden_private")}
    for r in rows:
        parts[memberships.get(r["_group"], "public")].append(r)
    if not all(parts.values()):
        raise ValueError("Recipe must yield three nonempty splits.")
    return parts


def _sparc(raw, recipe):
    rows = []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        if len(members) > 1024 or sum(i.file_size for i in members) > 32 * 1024 * 1024:
            raise ValueError("Source archive exceeds the adapter limits.")
        for path in sorted(archive.namelist()):
            if "/" in path or not path.endswith("_rotmod.dat"):
                continue
            galaxy = path.removesuffix("_rotmod.dat")
            for index, line in enumerate(archive.read(path).decode("ascii").splitlines()):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                radius, obs, error, gas, disk, bulge = map(float, line.split()[:6])
                # Signed v*|v| preserves outward radial forces from hollow mass profiles.
                speed2 = (gas*abs(gas) + recipe["disk_m_l"]*disk*abs(disk)
                          + recipe["bulge_m_l"]*bulge*abs(bulge))
                if min(radius, obs, speed2, error) <= 0 or error / obs > recipe["max_frac_error"]:
                    continue
                factor = 1e16 / (radius * 3.0856775814913673e19)
                rows.append({"id": f"{galaxy}-{index}", "_group": galaxy, "gbar": speed2*factor,
                             "gobs": obs**2*factor, "sigma_dex": 2*error/(obs*math.log(10))})
                if len(rows) > 100_000:
                    raise ValueError("Too many observations in one round.")
    return rows


def _oni(raw, recipe):
    seasons = "DJF JFM FMA MAM AMJ MJJ JJA JAS ASO SON OND NDJ".split()
    rows = []
    for line in raw.decode("ascii").splitlines()[1:]:
        if not line.strip():
            continue
        season, year, _, anomaly = line.split()
        if int(year) <= recipe["last_year"] and abs(float(anomaly)) < 90:
            rows.append({"id": f"{year}-{season}", "_group": year,
                         "year": int(year), "month": seasons.index(season) + 1,
                         "oni": float(anomaly)})
    return rows


def _table(raw, recipe):
    """Map named CSV columns to numeric fields; units are provided in the spec."""
    rows = []
    for record in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if len(rows) >= 100_000:
            raise ValueError("Too many observations in one round.")
        mapped = {name: float(record[source]) for name, source in recipe["columns"].items()}
        if not all(math.isfinite(x) for x in mapped.values()):
            raise ValueError("Nonfinite CSV data.")
        if any(mapped[name] < lo or mapped[name] > hi
               for name, (lo, hi) in recipe.get("bounds", {}).items()):
            continue
        if spread := recipe.get("sigma_dex"):
            # Mean of the quoted upper and lower errors, propagated to log10 of the value.
            value, upper, lower = (float(record[c]) for c in spread)
            mapped["sigma_dex"] = (abs(upper) + abs(lower)) / 2 / (value * math.log(10))
        rows.append({**mapped, "id": record[recipe["id_column"]],
                     "_group": record[recipe["group_column"]]})
    return rows


def _ame(raw, recipe):
    """AME2020 mass table: fixed-width Fortran records; '#' marks estimated values."""
    lines = raw.decode("ascii").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("1N-Z")) + 2
    rows = []
    for line in lines[start:]:
        if len(line) < 78 or not line[14:19].strip():
            continue
        binding, error = line[54:67], line[68:78]
        if "#" in binding or "*" in binding:
            continue
        n, z, a = int(line[4:9]), int(line[9:14]), int(line[14:19])
        element = line[20:23].strip()
        if a < recipe["min_mass_number"] or z < 1 or n < 1:
            continue
        per_nucleon = float(binding) / 1000  # keV -> MeV per nucleon
        rows.append({"id": f"{element}-{a}", "_group": str(z), "A": a, "Z": z,
                     "BA": per_nucleon, "sigma": float(error) / 1000})
    return rows


def _occupancy_rows(key, round_id):
    rng = random.Random(digest(key, round_id, "instance generator"))
    rows = []
    for group in range(36):
        for index in range(32):
            # Alternate uniform and skewed cardinality distributions by group.
            span = (rng.random() ** (1 + group % 3)) * 381
            cardinality = 4 + int(span)
            occupied = [len({rng.randrange(width) for _ in range(cardinality)}) for width in (64, 128)]
            ident = digest(key, round_id, f"{group}:{index}").hex()[:24]
            rows.append({"id": ident, "_group": group,
                         "occupied_64": occupied[0], "occupied_128": occupied[1], "distinct": cardinality})
    return rows


def load_rows(recipe, key, source_dir=SOURCE_DIR, source_cache=None):
    if recipe["adapter"] == "occupancy_sketch":
        return split_groups(_occupancy_rows(key, recipe["split"]), key, recipe["split"])
    # Sources may only enter the verifier by a pinned digest from the approved store.
    filename = recipe["source"]
    if not filename or Path(filename).name != filename or ":" in filename:
        raise ValueError("Invalid source asset name.")
    path = source_dir / filename
    checksum = recipe["sha256"]
    if (not isinstance(checksum, str) or len(checksum) != 64
            or any(c not in "0123456789abcdef" for c in checksum)):
        raise ValueError("Invalid source checksum.")
    if source_cache is not None and (source_cache / checksum).is_file():
        path = source_cache / checksum
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError("Pinned source checksum mismatch.")
    adapters = {"sparc_rotmod": _sparc, "noaa_oni": _oni, "csv": _table, "ame_mass": _ame}
    if recipe["adapter"] not in adapters:
        raise ValueError("Unknown data adapter.")
    rows = adapters[recipe["adapter"]](raw, recipe)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate observation identifiers.")
    parts = split_groups(rows, key, recipe["split"], recipe.get("holdout_from"))
    if recipe.get("blind"):
        # An affine scale in log space preserves the dex residual and group split.
        def scale(axis):
            bits = int.from_bytes(digest(key, recipe["split"], axis)[:8], "big")
            return 10 ** (6 * bits / 2**64 - 3)
        xscale, yscale = scale("x"), scale("y")
        for name, records in parts.items():
            parts[name] = [{"id": digest(key, "blind-id", r["id"]).hex()[:20],
                            "x": xscale*r["gbar"], "y": yscale*r["gobs"],
                            "sigma_dex": r["sigma_dex"]} for r in records]
    return parts


def materialize(spec, state, key, source_cache=None):
    recipe = spec["data"]
    fingerprint = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()
    directory = state / "hidden" / spec["id"] / str(spec["version"])
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "splits.json"
    signature = digest(key, fingerprint, "frozen split").hex()
    if path.exists():
        frozen = json.loads(path.read_text(encoding="utf-8"))
        if frozen["signature"] != signature:
            raise ValueError("Frozen round differs. Restore its split seed and recipe, or version the problem.")
        return frozen["splits"]
    parts = load_rows(recipe, key, source_cache=source_cache)
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8", delete=False) as f:
        json.dump({"signature": signature, "splits": parts}, f, separators=(",", ":"), allow_nan=False)
    try:
        _publish_once(f.name, path)
    except FileExistsError:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing["signature"] != signature:
            raise ValueError("Conflicting initialization of this frozen round.")
        parts = existing["splits"]
    finally:
        Path(f.name).unlink(missing_ok=True)
    return parts


def csv_resource(rows, fields):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()
