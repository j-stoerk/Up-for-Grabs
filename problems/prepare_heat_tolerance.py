"""Prepare the fixed-temperature, increasing-humidity trials from PSU HEAT.

Download the compiled workbook from https://doi.org/10.5281/zenodo.10197956.
Run python problems/prepare_heat_tolerance.py WORKBOOK ufg/data/sources/human-heat-tolerance.csv.
Workbook preparation requires openpyxl. The app reads only the resulting CSV.
"""

import argparse
import csv
import hashlib
from pathlib import Path

import openpyxl


SOURCE_SHA256 = "e55ecd18dfb5aa4539542c9f12225564faca936b27c3386fbbedfddc01083fe6"
MMHG_TO_KPA = 0.1333224


def identifier(value):
    return hashlib.sha256(f"psu-heat/10197956/{value}".encode()).hexdigest()[:16]


def trials(workbook):
    for temperature in (34, 36, 38, 40):
        rows = list(workbook[f"{temperature}C"].values)
        for column, older in ((0, 1), (13, 0)):
            minimal_activity = 1
            for row in rows:
                subject = row[column]
                if subject == "Rest":
                    minimal_activity = 0
                if type(subject) is not int:
                    continue
                vapor_pressure = row[column + 9]
                if not isinstance(vapor_pressure, (int, float)) or not 0 < vapor_pressure < 60:
                    raise ValueError(f"Invalid measured vapor pressure in {temperature}C")
                group = identifier(f"participant/{older}/{subject}")
                trial = identifier(f"trial/{group}/{temperature}/{minimal_activity}")
                yield trial, group, temperature, older, minimal_activity, round(vapor_pressure * MMHG_TO_KPA, 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.workbook.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Workbook does not match the pinned Zenodo source")
    workbook = openpyxl.load_workbook(args.workbook, read_only=True, data_only=True)
    try:
        rows = sorted(trials(workbook))
    finally:
        workbook.close()
    if not rows or len({row[0] for row in rows}) != len(rows):
        raise ValueError("Missing or duplicate chamber trials")
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("id", "group", "temperature", "older", "minimal_activity", "vapor_pressure"))
        writer.writerows(rows)
    print(f"{args.output}: {len(rows)} trials from {len({row[1] for row in rows})} participants, "
          f"sha256 {hashlib.sha256(args.output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
