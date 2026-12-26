"""Turn household GPS points into grid cells that are safer to show on a map.

Household points never leave this script. The output holds, for each grid cell,
a rounded household count and measures in broad bands. Cells with too few
households are listed as hidden, without any figure.
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from geo import inside

HERE = Path(__file__).resolve().parent
SHARE_BANDS = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 100)]
WATER_BANDS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, None)]


def parse_gps(text):
    """Read 'latitude longitude altitude accuracy'. Return None if it cannot be read."""
    try:
        lat, lon, _, accuracy = (float(part) for part in text.split())
    except ValueError:
        return None
    return lon, lat, accuracy


def band_index(value, bands):
    for index, (low, high) in enumerate(bands):
        if high is None or value < high or (index == len(bands) - 1):
            return index
    return len(bands) - 1


def median(values):
    ordered, middle = sorted(values), len(values) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(HERE / "data" / "synthetic-assessment.csv"))
    parser.add_argument("--base-map", default=str(HERE / "data" / "base-map.geojson"))
    parser.add_argument("--cell", type=float, default=0.004, help="cell size in degrees (0.004 is about 440 m at the equator)")
    parser.add_argument("--minimum", type=int, default=10, help="fewest households shown in a cell")
    parser.add_argument("--max-accuracy", type=float, default=30, help="drop points less accurate than this, in metres")
    args = parser.parse_args()
    if args.minimum < 5:
        raise SystemExit("--minimum must be at least 5")

    base = json.loads(Path(args.base_map).read_text(encoding="utf-8"))
    rings = {f["properties"]["name"]: f["geometry"]["coordinates"][0] for f in base["features"] if f["properties"]["kind"] == "site"}
    dropped, seen, cells = Counter(), set(), defaultdict(list)
    with open(args.input, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["assessment_id"] in seen:
                dropped["duplicate record"] += 1
                continue
            seen.add(row["assessment_id"])
            point = parse_gps(row["gps"])
            if point is None:
                dropped["missing or unreadable location"] += 1
            elif point[2] > args.max_accuracy:
                dropped["location not accurate enough"] += 1
            elif row["site"] not in rings or not inside(point[0], point[1], rings[row["site"]]):
                dropped["location outside the recorded site"] += 1
            else:
                key = (row["site"], math.floor(point[0] / args.cell + 1e-9), math.floor(point[1] / args.cell + 1e-9))
                cells[key].append(row)

    hidden = {key for key, rows in cells.items() if len(rows) < args.minimum}
    for site in rings:  # one hidden cell alone could be worked out from the site total
        site_keys = [k for k in cells if k[0] == site]
        if sum(k in hidden for k in site_keys) == 1:
            shown = [k for k in site_keys if k not in hidden]
            if shown:
                hidden.add(min(shown, key=lambda k: (len(cells[k]), k)))

    features = []
    for key in sorted(cells):
        site, column, line = key
        west, south = column * args.cell, line * args.cell
        ring = [[round(x, 6), round(y, 6)] for x, y in ((west, south), (west + args.cell, south),
                (west + args.cell, south + args.cell), (west, south + args.cell), (west, south))]
        properties = {"site": site, "hidden": key in hidden}
        if key not in hidden:
            rows = cells[key]
            share = lambda test: 100 * sum(test(r) for r in rows) / len(rows)
            properties.update(
                households=5 * round(len(rows) / 5),
                vulnerability=band_index(share(lambda r: r["vulnerability"] in ("High", "Severe")), SHARE_BANDS),
                food=band_index(share(lambda r: r["food_group"] == "Poor"), SHARE_BANDS),
                water=band_index(median([float(r["water_minutes"]) for r in rows]), WATER_BANDS))
        features.append({"type": "Feature", "properties": properties, "geometry": {"type": "Polygon", "coordinates": [ring]}})

    share_labels = ["Under 20%", "20 to 39%", "40 to 59%", "60 to 79%", "80% or more"]
    output = {"type": "FeatureCollection", "minimum": args.minimum,
              "measures": {"vulnerability": {"title": "High or severe vulnerability", "unit": "Share of households", "labels": share_labels},
                           "food": {"title": "Poor food consumption", "unit": "Share of households", "labels": share_labels},
                           "water": {"title": "Time to fetch water", "unit": "Typical round trip", "labels":
                                     ["Under 15 min", "15 to 29 min", "30 to 44 min", "45 to 59 min", "60 min or more"]}},
              "features": features}
    (HERE / "public-data").mkdir(exist_ok=True)
    (HERE / "public-data" / "cells.geojson").write_text(json.dumps(output) + "\n", encoding="utf-8")
    (HERE / "public-data" / "base-map.geojson").write_text(json.dumps(base) + "\n", encoding="utf-8")
    used = sum(len(rows) for rows in cells.values())
    print(f"Households placed on the grid: {used}")
    for reason, count in dropped.items():
        print(f"Dropped, {reason}: {count}")
    print(f"Cells shown: {len(cells) - len(hidden)}. Cells hidden: {len(hidden)}")


if __name__ == "__main__":
    main()
