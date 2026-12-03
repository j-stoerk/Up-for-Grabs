"""Build the earthquake-shaking CSV from the archived USGS DYFI versions.

Save each URL in the product manifest as <event_id>.txt in a local directory.
Run python problems/prepare_earthquake_shaking.py DOWNLOADS OUTPUT.csv.
"""

import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
import math
from pathlib import Path
from statistics import mean, median


MANIFEST = Path(__file__).with_name("earth") / "earthquake-shaking" / "public" / "source-products.csv"
DISTANCE_EDGES = (5, 10, 20, 35, 55, 80, 120, 175, 250, 350, 500, 750)
PRODUCT_HEADER = "# Columns: Geocoded box,CDI,No. of responses,Hypocentral distance,"


def distance_bands(path):
    observations = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as source:
        if not source.readline().startswith(PRODUCT_HEADER):
            return []
        for box, cdi, responses, km, _, _, suspect, *_ in csv.reader(source):
            if suspect != "0" or not box.endswith(" 10000)") or int(responses) < 3:
                continue
            intensity, distance = float(cdi), float(km)
            if not (math.isfinite(intensity) and 1 <= intensity <= 12):
                continue
            if DISTANCE_EDGES[0] <= distance < DISTANCE_EDGES[-1]:
                band = bisect_right(DISTANCE_EDGES, distance) - 1
                observations[band].append((distance, intensity))
    bands = []
    for band, boxes in sorted(observations.items()):
        if len(boxes) >= 3:
            distances, intensities = zip(*boxes, strict=True)
            bands.append((DISTANCE_EDGES[band], median(distances), round(mean(intensities), 4)))
    return bands


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with MANIFEST.open(encoding="utf-8", newline="") as source:
        products = list(csv.DictReader(source))
    with args.output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target, lineterminator="\n")
        writer.writerow(("id", "group", "distance", "magnitude", "depth", "east", "intensity"))
        for product in products:
            event = product["event_id"]
            bands = distance_bands(args.downloads / f"{event}.txt")
            if len(bands) < 3:
                raise ValueError(f"Not enough distance bands for {event}")
            group = f"{product['utc_date']}/{event}"
            east = int(float(product["longitude"]) >= -105)
            for edge, distance, intensity in bands:
                writer.writerow((f"{event}-{edge}", group, distance, product["magnitude"], product["depth_km"], east, intensity))


if __name__ == "__main__":
    main()
