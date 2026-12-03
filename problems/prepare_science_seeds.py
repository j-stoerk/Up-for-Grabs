"""Convert the five cited upstream releases into the catalog's pinned CSVs.

Download the inputs listed in ufg/data/sources/README.md into one directory, then run
python problems/prepare_science_seeds.py DOWNLOADS ufg/data/sources
"""

import argparse
from collections import defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean
from zipfile import ZipFile


def numbers(row, *columns):
    try:
        values = tuple(float(row[column]) for column in columns)
    except ValueError:
        return None
    return values if all(map(math.isfinite, values)) else None


def sea_level(source):
    annual = defaultdict(dict)
    with source.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.reader(line for line in file if not line.startswith("#"))
        next(reader)
        for date, *missions in reader:
            year = int(float(date))
            if 1993 <= year <= 2024:
                observations = [float(value) for value in missions if value]
                if observations:
                    annual[year][date] = mean(observations)
    for year in range(1993, 2025):
        yield year, year, year - 1993 + 0.5, round(mean(annual[year].values()), 4)


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def black_holes(source):
    with ZipFile(source) as archive:
        name, = (name for name in archive.namelist() if name.endswith("/simulations.json"))
        catalog = json.loads(archive.read(name))
    for ident, row in sorted(catalog.items()):
        if not ident.startswith("SXS:BBH:") or "deprecated" in row.get("keywords", []):
            continue
        eccentricity = row.get("reference_eccentricity")
        if not isinstance(eccentricity, (float, int)) or not 0 <= eccentricity <= 0.01:
            continue
        mass1, mass2 = row.get("reference_mass1"), row.get("reference_mass2")
        spin1 = row.get("reference_dimensionless_spin1")
        spin2 = row.get("reference_dimensionless_spin2")
        remnant = row.get("remnant_dimensionless_spin")
        orbit = row.get("reference_orbital_frequency")
        if not (mass1 and mass2 and spin1 and spin2 and remnant and orbit and math.hypot(*orbit)):
            continue
        norm = math.hypot(*orbit)
        axis = [value / norm for value in orbit]
        p1, p2 = dot(spin1, axis), dot(spin2, axis)
        if any(math.hypot(*(value - projection * direction for value, direction in zip(spin, axis))) > 0.01
               for spin, projection in ((spin1, p1), (spin2, p2))):
            continue
        if mass2 > mass1:
            mass1, mass2, p1, p2 = mass2, mass1, p2, p1
        q = mass2 / mass1
        projected = (p1 + q*q*p2) / (1 + q*q)
        final_spin = dot(remnant, axis)
        if not (0 < q <= 1 and abs(projected) <= 1 and abs(final_spin) <= 1):
            continue
        eta = q / (1 + q)**2
        difference = (p1 - p2) * (1 - q) / (1 + q)
        # Close reruns belong to the same group, including either spin order near equal mass.
        group = f"{round(q*20)}:{round(projected*20)}:{round(difference*20)}"
        yield (ident, group, *(round(x, 8) for x in (eta, projected, difference, final_spin)))


def coral_bleaching(source):
    with source.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        next(reader)  # ERDDAP unit row
        for row in reader:
            values = numbers(row, "TSA_DHW", "SSTA", "depth", "Average_Bleaching")
            if values is None or not row["Ecoregion"].strip():
                continue
            heat, anomaly, depth, fraction = values
            if heat >= 0 and depth > 0 and 0 <= fraction <= 100:
                yield row["ID"], row["Ecoregion"], heat, anomaly, depth, fraction


def fusion(source):
    with source.open(newline="", encoding="utf-8-sig") as file:
        next(file)  # Numbered column index before the actual headers
        for row in csv.DictReader(file):
            if row["SELDB5"] != "1":
                continue
            values = numbers(row, "IP", "BT", "NEL", "PLTH", "RGEO", "KAREA", "AMIN", "MEFF", "DELTA", "TAUTH")
            if values is None:
                continue
            ip, field, density, power, radius, elongation, minor_radius, mass, delta, confinement = values
            if min(abs(ip), abs(field), density, power, radius, elongation, minor_radius, mass, confinement) <= 0 or delta <= -1:
                continue
            yield (row[""], row["TOK"], abs(ip) / 1e6, abs(field), density / 1e19, power / 1e6,
                   radius, elongation, round(minor_radius / radius, 8), mass, delta, confinement)


def perovskites(source):
    csv.field_size_limit(16 * 1024 * 1024)
    architecture = {"nip": 0, "pin": 1}
    with ZipFile(source) as archive:
        name, = (name for name in archive.namelist() if name.endswith("/Perovskite_database_content_all_data.csv"))
        with archive.open(name) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                values = numbers(row, "Perovskite_band_gap", "Perovskite_thickness", "JV_default_Voc")
                doi = row["Ref_DOI_number"].strip().lower()
                layout = architecture.get(row["Cell_architecture"].strip().lower())
                if values is None or not doi.startswith("10.") or layout is None:
                    continue
                gap, thickness, voltage = values
                if 0.9 <= gap <= 3.2 and 10 <= thickness <= 2500 and 0 < voltage <= gap:
                    yield row["Ref_ID"], doi, gap, thickness, layout, voltage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    snapshots = [
        ("sea-level.csv", "satellite-sea-level.csv", "years,level", sea_level),
        ("sxs.zip", "black-hole-spin.csv", "eta,spin,spin_difference,final_spin", black_holes),
        ("coral.csv", "coral-bleaching.csv", "heat,anomaly,depth,bleached", coral_bleaching),
        ("fusion.csv", "fusion-confinement.csv", "current,field,density,power,radius,elongation,aspect,mass,delta,confinement", fusion),
        ("perovskite.zip", "perovskite-voltage.csv", "gap,thickness,inverted,voltage", perovskites),
    ]
    for source, target, header, prepare in snapshots:
        rows = list(prepare(args.downloads / source))
        if not rows or len({row[0] for row in rows}) != len(rows):
            raise ValueError(f"Missing rows or duplicate observation IDs in {source}")
        path = args.output / target
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["id", "group", *header.split(",")])
            writer.writerows(rows)
        print(f"{target}: {len(rows)} rows, {len({row[1] for row in rows})} groups, "
              f"sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
