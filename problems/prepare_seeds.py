"""Reproduce the curated CSV snapshots from their cited upstream files.

Run with the directory containing the downloaded files described in SOURCES.
The installed catalog uses the committed SHA-256 digests, never these live URLs.
"""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import io
import json
import math
from pathlib import Path
import re
import zipfile


SOURCES = {
    "solar": "https://services.swpc.noaa.gov/json/solar-cycle/observed-solar-cycle-indices.json",
    "quakes": "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=2019-07-06T03:20:00&endtime=2021-07-06&minlatitude=34.9&maxlatitude=36.3&minlongitude=-118.5&maxlongitude=-117.0&minmagnitude=2.5&orderby=time-asc",
    "census": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv",
    "anage": "https://genomics.senescence.info/species/dataset.zip",
    "supercon": "https://archive.ics.uci.edu/static/public/464/superconductivty+data.zip",
}


def solar(path):
    observations = json.loads(path.read_bytes())
    for row in observations:
        year, month = map(int, row["time-tag"].split("-"))
        if 1996 <= year <= 2025 and row["f10.7"] > 0:
            yield (row["time-tag"], str(year), year + (month - .5) / 12, row["f10.7"])


def aftershocks(path):
    # One event per catalog ID. The mainshock precedes the requested time range.
    main = datetime.fromisoformat("2019-07-06T03:19:53+00:00")
    counts = Counter()
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            elapsed = datetime.fromisoformat(row["time"].replace("Z", "+00:00")) - main
            if row["type"] == "earthquake" and 0 <= elapsed.days < 720:
                counts[elapsed.days] += 1
    for window in range(120):
        start = 6 * window
        yield (f"{start:03d}", f"{window // 4:02d}", start + 3, sum(counts[day] for day in range(start, start + 6)))


def cities(path):
    with path.open(newline="", encoding="latin-1") as file:
        for row in csv.DictReader(file):
            if row["SUMLEV"] != "162" or int(row["POPESTIMATE2020"]) < 20000:
                continue
            state = row["STATE"]
            yield (state + "-" + row["PLACE"], state, int(row["POPESTIMATE2020"]), int(row["POPESTIMATE2025"]))


def zipf(rows):
    groups = defaultdict(list)
    for ident, state, old, size in rows:
        groups[state].append((size, ident))
    for state, group in sorted(groups.items()):
        if len(group) < 10:
            continue
        ordered = sorted(group, reverse=True)
        for index, (size, ident) in enumerate(ordered, 1):
            yield (ident, state, index, size / ordered[0][0])


def anage(path, trait):
    with zipfile.ZipFile(path) as archive:
        table = archive.read("anage_data.txt").decode("utf-8-sig")
    for row in csv.DictReader(io.StringIO(table), delimiter="\t"):
        if row["Class"] != "Mammalia" or row["Data quality"] not in {"acceptable", "high"}:
            continue
        weight, value = ((row["Body mass (g)"], row["Metabolic rate (W)"]) if trait == "power"
                         else (row["Adult weight (g)"], row["Maximum longevity (yrs)"]))
        if weight and value and min(float(weight), float(value)) > 0:
            yield (row["HAGRID"], row["Family"], weight, value)


def superconductors(path):
    with zipfile.ZipFile(path) as archive:
        features = io.TextIOWrapper(archive.open("train.csv"), encoding="utf-8")
        materials = io.TextIOWrapper(archive.open("unique_m.csv"), encoding="utf-8")
        for index, (row, compound) in enumerate(zip(csv.DictReader(features), csv.DictReader(materials), strict=True)):
            elements = "".join(sorted(re.findall(r"[A-Z][a-z]?", compound["material"])))
            if float(row["critical_temp"]) > 0 and elements:
                yield (index, elements, row["number_of_elements"], row["wtd_mean_atomic_mass"],
                       row["range_Valence"], row["critical_temp"])


def prepare(source, output):
    city_rows = list(cities(source / "census"))
    datasets = {
        "solar-flux": (["date", "flux"], solar(source / "solar")),
        "aftershock-rates": (["days", "count"], aftershocks(source / "quakes")),
        "city-growth": (["population", "later_population"], city_rows),
        "city-zipf": (["rank", "relative_size"], zipf(city_rows)),
        "lifespan": (["mass", "years"], anage(source / "anage", "lifespan")),
        "metabolic-allometry": (["mass", "power"], anage(source / "anage", "power")),
        "superconductivity": (["elements", "atomic_mass", "valence_range", "tc"], superconductors(source / "supercon")),
    }
    for name, (columns, rows) in datasets.items():
        with (output / (name + ".csv")).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["id", "group", *columns])
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.downloads, args.output)
