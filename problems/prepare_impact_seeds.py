"""Build the public-benefit snapshots from the releases in ufg/data/sources/README.md.

Run python problems/prepare_impact_seeds.py DOWNLOADS ufg/data/sources.
"""

import argparse
from collections import defaultdict
import csv
from datetime import date, datetime, timedelta
import hashlib
import io
import math
from pathlib import Path
from statistics import mean, median
from zipfile import ZipFile


DAY = timedelta(days=1)
WEEK = timedelta(days=7)


def numbers(row, *columns):
    try:
        values = tuple(float(row[column]) for column in columns)
    except ValueError:
        return None
    return values if all(map(math.isfinite, values)) else None


def beijing_air(source):
    with ZipFile(source) as outer:
        archive_name, = (name for name in outer.namelist() if name.endswith(".zip"))
        archive_bytes = outer.read(archive_name)
    with ZipFile(io.BytesIO(archive_bytes)) as archive:
        for name in sorted(name for name in archive.namelist() if name.endswith(".csv")):
            observations = defaultdict(dict)
            with archive.open(name) as raw:
                for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")):
                    day = date(*(int(row[column]) for column in ("year", "month", "day")))
                    values = numbers(row, "PM2.5", "TEMP", "DEWP", "RAIN", "WSPM")
                    if values is not None and min(values[0], values[3], values[4]) >= 0:
                        observations[day][int(row["hour"])] = values
            station = Path(name).name.split("_")[2]
            daily = {}
            for day, samples in observations.items():
                if len(samples) < 18:
                    continue
                pm, temp, dew, rain, wind = (mean(column) for column in zip(*samples.values(), strict=True))
                daily[day] = pm, wind, rain, max(0, temp - dew)
            for target_day in sorted(daily):
                today = target_day - DAY
                yesterday = today - DAY
                if today not in daily or yesterday not in daily:
                    continue
                pm, wind, rain, dryness = daily[today]
                values = pm, daily[yesterday][0], wind, rain, dryness, daily[target_day][0]
                yield f"{station}-{target_day}", target_day.strftime("%Y-%m"), *(round(v, 5) for v in values)


def grid_peak(source):
    observations = defaultdict(list)
    with source.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            stamp = datetime.fromisoformat(row["ts"])
            values = numbers(row, "demand", "weighted_temperature")
            if values is not None and values[0] > 0:
                observations[stamp.date()].append((stamp.hour, *values))
    daily = {}
    for day, rows in observations.items():
        if sorted(row[0] for row in rows) == list(range(24)):
            _, demand, temperature = zip(*rows, strict=True)
            daily[day] = max(demand) / 1000, mean(temperature)
    for day in sorted(daily):
        previous = day - DAY
        last_week = day - WEEK
        if previous not in daily or last_week not in daily:
            continue
        peak, temperature = daily[previous]
        prior_peak, prior_temperature = daily[last_week]
        monday = day - day.weekday() * DAY
        yield (day, monday, round(peak, 6), round(prior_peak, 6), round(temperature, 4),
               round(prior_temperature, 4), int(day.weekday() >= 5), round(daily[day][0], 6))


def streamflow_peaks(source):
    with source.open(encoding="utf-8-sig") as file:
        fields = file.readline().split()
        columns = [fields.index(name) + 3 for name in ("Vp_me", "Pmax_me", "duration_P", "q_begin", "antP10", "sm", "peak_tot")]
        for index, line in enumerate(file, start=1):
            # Regular subsampling keeps the archive small without conditioning on the outcome.
            if index % 5:
                continue
            cells = line.split()
            if len(cells) != len(fields) + 3:
                raise ValueError(f"Unexpected number of fields in streamflow record {index}")
            values = numbers(cells, *columns)
            if values is None:
                continue
            total, intensity, hours, base, wet10, soil, peak = values
            if min(total, intensity, hours, peak) <= 0 or min(base, wet10) < 0 or not 0 <= soil <= 1:
                continue
            start = date.fromisoformat(cells[2])
            end = date.fromisoformat(cells[4])
            year = start.year + (start.month >= 10)
            if year != end.year + (end.month >= 10):
                continue
            yield (f"event-{index:06}", year, *(f"{v:.9g}" for v in values))


def maize_yields(source):
    with ZipFile(source) as archive:
        with archive.open("Kansas_Maize_CellYear_YieldAnomaly_Panel_1981_2016.csv") as raw:
            cells = defaultdict(dict)
            for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")):
                values = numbers(row, "yield_t_ha", "seasonal_precipitation_sum_mm", "heat_p90_days",
                                 "sm_p20_days", "compound_overlap_days")
                if values is not None and values[0] > 0 and float(row["climate_coverage_pct"]) >= 95:
                    cells[row["cell_id"]][int(row["yield_year"])] = values
    for cell, annual in sorted(cells.items()):
        for year, (yield_per_ha, rain, heat, dry, compound) in sorted(annual.items()):
            prior_yields = [annual[prior][0] for prior in range(year - 5, year) if prior in annual]
            if len(prior_yields) >= 3:
                yield (f"{cell}-{year}", year, round(median(prior_yields), 6), rain, heat, dry, compound, yield_per_ha)


def wastewater(source):
    with ZipFile(source) as archive:
        with archive.open("water-treatment.data") as raw:
            for row in csv.reader(io.TextIOWrapper(raw, encoding="ascii", newline="")):
                if not row:
                    continue
                day = datetime.strptime(row[0], "D-%d/%m/%y").date()
                # The archive numbers variables 1–38 after the leading date.
                values = numbers(row, 1, 5, 6, 26, 24)
                if values is not None and min(values) >= 0:
                    yield day, day.strftime("%Y-%m"), *values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    snapshots = [
        ("air.zip", "air-pollution-tomorrow.csv", ("today", "yesterday", "wind", "rain", "dryness", "pm25"), beijing_air),
        ("grid.csv", "grid-peak-demand.csv", ("yesterday", "last_week", "temperature", "prior_temperature", "weekend", "peak"), grid_peak),
        ("flood.txt", "storm-streamflow.csv", ("precipitation", "intensity", "hours", "base", "wet10", "soil", "peak"), streamflow_peaks),
        ("crop.zip", "maize-heat-drought.csv", ("recent_yield", "rain", "heat", "dry", "compound", "yield_ha"), maize_yields),
        ("water.zip", "wastewater-oxygen-demand.csv", ("flow", "cod_in", "solids_in", "solids_out", "bod_out"), wastewater),
    ]
    for source, target, header, prepare in snapshots:
        rows = list(prepare(args.downloads / source))
        if not rows or len({row[0] for row in rows}) != len(rows):
            raise ValueError(f"Missing rows or duplicate observation IDs in {source}")
        path = args.output / target
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["id", "group", *header])
            writer.writerows(rows)
        print(f"{target}: {len(rows)} rows, {len({row[1] for row in rows})} groups, "
              f"sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
