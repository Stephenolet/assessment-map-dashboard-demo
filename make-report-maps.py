"""Write a full set of report maps: every measure, for all sites and for each site."""
import argparse
from pathlib import Path

from mapmaker import draw, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="outputs/maps")
    parser.add_argument("--format", choices=["png", "pdf"], default="png")
    args = parser.parse_args()
    cells, base = load()
    folder = Path(args.output)
    folder.mkdir(parents=True, exist_ok=True)
    sites = [None] + [f["properties"]["name"] for f in base["features"] if f["properties"]["kind"] == "site"]
    count = 0
    for measure in cells["measures"]:
        for site in sites:
            count += 1
            place = (site or "all sites").lower().replace(" ", "-")
            (folder / f"{count:02d}-{measure}-{place}.{args.format}").write_bytes(draw(cells, base, measure, site, file_format=args.format))
    print(f"Wrote {count} maps to {folder}")


if __name__ == "__main__":
    main()
