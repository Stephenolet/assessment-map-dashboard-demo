"""Create a fictional assessment export with GPS points around an invented place.

The coordinates sit in open ocean near 0 degrees north, 0 degrees east, so no
point can be mistaken for a real household.
"""
import csv
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
random.seed(2026)
SITES = {  # name: (west, south, columns, rows, hardship) with cells of 0.004 degrees
    "Site A": (0.012, 0.048, 9, 7, 0.10),
    "Site B": (0.060, 0.052, 8, 6, -0.05),
    "Site C": (0.032, 0.012, 10, 6, 0.00),
}
CELL = 0.004
FACILITIES = [("Clinic", "Site A", 0.27, 0.62), ("Water point", "Site A", 0.70, 0.35), ("School", "Site A", 0.52, 0.80),
              ("Water point", "Site B", 0.30, 0.40), ("School", "Site B", 0.72, 0.66),
              ("Clinic", "Site C", 0.62, 0.55), ("Water point", "Site C", 0.22, 0.42), ("Service desk", "Site C", 0.45, 0.76)]


def outline(west, south, columns, rows):
    """Return a slightly irregular boundary around a site."""
    east, north = west + columns * CELL, south + rows * CELL
    cut = CELL * 1.2
    return [[west + cut, south], [east - cut, south], [east, south + cut], [east, north - cut],
            [east - cut, north], [west + cut, north], [west, north - cut], [west, south + cut], [west + cut, south]]


def main():
    features, rows, number = [], [], 0
    for site, (west, south, columns, n_rows, hardship) in SITES.items():
        width, height = columns * CELL, n_rows * CELL
        features.append({"type": "Feature", "properties": {"kind": "site", "name": site},
                         "geometry": {"type": "Polygon", "coordinates": [outline(west, south, columns, n_rows)]}})
        centres = [(random.uniform(0.2, 0.8), random.uniform(0.2, 0.8)) for _ in range(4)]
        for _ in range(random.randrange(900, 1200)):
            number += 1
            cx, cy = random.choice(centres)
            fx = min(max(random.gauss(cx, 0.17), 0.06), 0.94)
            fy = min(max(random.gauss(cy, 0.17), 0.10), 0.90)
            need = min(max(0.34 + hardship + 0.35 * (fx - 0.5), 0.05), 0.9)
            level = random.choices(["Severe", "High", "Medium", "Low"], [need * 0.35, need * 0.65, 0.4, 0.6 - need / 2])[0]
            rows.append({"assessment_id": f"FIC-{number:05d}", "site": site,
                         "gps": f"{south + fy * height:.6f} {west + fx * width:.6f} 0 {random.uniform(4, 18):.1f}",
                         "vulnerability": level,
                         "food_group": random.choices(["Poor", "Borderline", "Acceptable"], [need, 0.4, 1 - need])[0],
                         "water_minutes": max(0, round(random.gauss(18 + 45 * fy, 9)))})
    for kind, site, fx, fy in FACILITIES:
        west, south, columns, n_rows, _ = SITES[site]
        features.append({"type": "Feature", "properties": {"kind": "facility", "name": kind, "site": site},
                         "geometry": {"type": "Point", "coordinates": [round(west + fx * columns * CELL, 6),
                                                                       round(south + fy * n_rows * CELL, 6)]}})
    # Planted problems: missing, inaccurate, misplaced and duplicated locations.
    for i in range(10, 22):
        rows[i]["gps"] = ""
    for i in range(40, 58):
        rows[i]["gps"] = rows[i]["gps"].rsplit(" ", 1)[0] + " 85.0"
    for i in range(500, 505):
        rows[i]["gps"] = "9.500000 9.500000 0 6.0"
    rows.append(dict(rows[700]))
    (HERE / "data").mkdir(exist_ok=True)
    with open(HERE / "data" / "synthetic-assessment.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (HERE / "data" / "base-map.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} fictional records and a base map to data/")


if __name__ == "__main__":
    main()
