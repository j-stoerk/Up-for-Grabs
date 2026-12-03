"""Prepare the pinned supernova expansion CSV from the DES-SN5YR v1.2 Hubble diagram.

Download 4_DISTANCES_COVMAT/DES-SN5YR_HD.csv from the DES release at
https://doi.org/10.5281/zenodo.12720778 (CC BY 4.0), then run:

    python problems/prepare_supernova_expansion.py DES-SN5YR_HD.csv ufg/data/sources/des-supernova-expansion.csv
"""

import argparse
import csv
import hashlib
import math
from pathlib import Path


SOURCE_SHA256 = "95ab1e9f5460a056de37d2b4e28df73ce0c7fd471baba9fb37f1667f41b7901c"
HUBBLE_INTERCEPT = 25 + 5 * math.log10(299792.458 / 70)
BANDS = 32


def prepare(source, target):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the v1.2 DES-SN5YR_HD.csv release file.")
    with source.open(newline="", encoding="utf-8-sig") as file:
        rows = []
        for row in csv.DictReader(file):
            redshift = float(row["zHD"])
            uncertainty = float(row["MUERR_FINAL"])
            if redshift < 0.025 or not 0 < uncertainty <= 0.25:
                continue
            # Use zHD for both redshift factors in the luminosity distance convention.
            factor = (1 + float(row["zHEL"])) / (1 + redshift)
            modulus = float(row["MU"]) - 5 * math.log10(factor)
            excess = modulus - HUBBLE_INTERCEPT - 5 * math.log10(redshift)
            rows.append((redshift, excess, 1 / uncertainty**2))
    rows.sort()
    with target.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("id", "z", "excess"))
        for index in range(BANDS):
            band = rows[len(rows) * index // BANDS:len(rows) * (index + 1) // BANDS]
            weight = math.fsum(w for _, _, w in band)
            redshift = math.fsum(z * w for z, _, w in band) / weight
            excess = math.fsum(e * w for _, e, w in band) / weight
            writer.writerow((f"{index + 1:02d}", f"{redshift:.8f}", f"{excess:.8f}"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.target)
