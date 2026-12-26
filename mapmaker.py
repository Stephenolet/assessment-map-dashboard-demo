"""Draw report maps from the prepared grid cells."""
import io
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Polygon  # noqa: E402

from geo import bounds, inside  # noqa: E402

HERE = Path(__file__).resolve().parent
COLOURS = ["#dbe9f6", "#a6c8e4", "#649fcb", "#2f6fa8", "#123f6d"]
HIDDEN = "#e4e2dc"
MARKERS = {"Clinic": ("P", "#b3261e"), "Water point": ("o", "#0b7a75"), "School": ("s", "#7a4b00"), "Service desk": ("^", "#5b3a8c")}


def load():
    folder = HERE / "public-data"
    return tuple(json.loads((folder / name).read_text(encoding="utf-8")) for name in ("cells.geojson", "base-map.geojson"))


def centre(feature):
    ring = feature["geometry"]["coordinates"][0]
    return (ring[0][0] + ring[2][0]) / 2, (ring[0][1] + ring[2][1]) / 2


def cells_in(cells, site=None, boundary=None):
    """Select cells by site and, if given, by whether their centre is inside a drawn boundary."""
    return [f for f in cells["features"] if (not site or f["properties"]["site"] == site)
            and (not boundary or inside(*centre(f), boundary))]


def draw(cells, base, measure, site=None, boundary=None, title=None, file_format="png", dpi=160):
    info = cells["measures"][measure]
    sites = [f for f in base["features"] if f["properties"]["kind"] == "site" and (not site or f["properties"]["name"] == site)]
    if not sites:
        raise ValueError("Unknown site")
    chosen = cells_in(cells, site, boundary)
    west, south, east, north = bounds([boundary] if boundary else [f["geometry"]["coordinates"][0] for f in sites], 0.12)
    figure = Figure(figsize=(9.5, 6.4))
    FigureCanvasAgg(figure)
    axis = figure.add_axes([0.03, 0.08, 0.68, 0.78])
    for feature in sites:
        axis.add_patch(Polygon(feature["geometry"]["coordinates"][0], closed=True, facecolor="#f6f4ee", edgecolor="#6b6b6b", lw=1.1, zorder=1))
    for feature in chosen:
        props = feature["properties"]
        axis.add_patch(Polygon(feature["geometry"]["coordinates"][0], closed=True, zorder=2, lw=0.8, edgecolor="white",
                               facecolor=HIDDEN if props["hidden"] else COLOURS[props[measure]]))
    if boundary:
        axis.add_patch(Polygon(boundary, closed=True, fill=False, edgecolor="#b3261e", lw=1.8, ls="--", zorder=5))
    kinds = set()
    for feature in base["features"]:
        if feature["properties"]["kind"] != "facility" or (site and feature["properties"]["site"] != site):
            continue
        x, y = feature["geometry"]["coordinates"]
        if west <= x <= east and south <= y <= north:
            marker, colour = MARKERS[feature["properties"]["name"]]
            axis.plot(x, y, marker=marker, color=colour, ms=9, mec="white", mew=1.2, ls="none", zorder=6)
            kinds.add(feature["properties"]["name"])
    if not boundary:
        for feature in sites:
            ring = feature["geometry"]["coordinates"][0]
            axis.annotate(feature["properties"]["name"], ((min(p[0] for p in ring) + max(p[0] for p in ring)) / 2, max(p[1] for p in ring)),
                          xytext=(0, 5), textcoords="offset points", ha="center", va="bottom", fontsize=10, weight="bold", color="#333333")
    axis.set_xlim(west, east)
    axis.set_ylim(south, north)
    axis.set_aspect(1 / math.cos(math.radians((south + north) / 2)))
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_color("#c9c6bd")
    # A scale bar about a quarter of the map wide, rounded to a tidy distance.
    metres = 111320 * math.cos(math.radians((south + north) / 2))
    length = max([d for d in (100, 200, 500, 1000, 2000, 5000) if d <= (east - west) * metres / 4] or [100])
    x0, y0 = west + (east - west) * 0.03, south + (north - south) * 0.04
    axis.plot([x0, x0 + length / metres], [y0, y0], color="#333333", lw=3, solid_capstyle="butt", zorder=7)
    axis.text(x0, y0 + (north - south) * 0.015, f"{length} m" if length < 1000 else f"{length // 1000} km", fontsize=8.5, color="#333333", zorder=7)
    axis.annotate("N", xy=(0.965, 0.965), xytext=(0.965, 0.875), xycoords="axes fraction", ha="center", va="center", fontsize=10,
                  arrowprops={"arrowstyle": "-|>", "color": "#333333"})
    place = "Drawn area" if boundary else site or "All sites"
    figure.text(0.03, 0.945, title or info["title"], fontsize=15, weight="bold", color="#222222")
    figure.text(0.03, 0.895, f"{place}. {info['unit']} in each grid cell.", fontsize=10, color="#555555")
    handles = [Patch(facecolor=c, edgecolor="#bbbbbb", label=t) for c, t in zip(COLOURS, info["labels"])]
    handles.append(Patch(facecolor=HIDDEN, edgecolor="#bbbbbb", label="Hidden (small count)"))
    legend = figure.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.73, 0.87), frameon=False, title=info["unit"], alignment="left", fontsize=9.5)
    legend.get_title().set_fontweight("bold")
    if kinds:
        marks = [Line2D([], [], marker=MARKERS[k][0], color=MARKERS[k][1], ls="none", ms=8, label=k) for k in sorted(kinds)]
        services = figure.legend(handles=marks, loc="upper left", bbox_to_anchor=(0.73, 0.48), frameon=False, title="Services", alignment="left", fontsize=9.5)
        services.get_title().set_fontweight("bold")
    figure.text(0.03, 0.03, "Fictional data for demonstration. Cells with few households are hidden.", fontsize=8.5, color="#555555")
    buffer = io.BytesIO()
    figure.savefig(buffer, format=file_format, dpi=dpi, facecolor="white")
    return buffer.getvalue()
