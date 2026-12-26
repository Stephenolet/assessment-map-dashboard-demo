# Assessment Map Dashboard, Synthetic Demo

A working map dashboard for household assessment results, with a generator for report maps. Household locations are turned into grid cells before anything reaches the browser, so staff can see patterns without a map of people's homes.

It was rebuilt from a dashboard made for humanitarian monitoring. The place, sites, households and services are invented, and the coordinates are in open ocean.

## What it does

- Colours grid cells by three measures: high or severe vulnerability, poor food consumption, and time to fetch water.
- Filters by site and service type, with zoom, hover details and a summary table.
- Downloads a map of the chosen measure and site, with a title, legend, scale bar and north arrow.
- Lets the user draw an area and make a map of it.
- Writes a full set of 12 report maps from the command line, as PNG or PDF.

## Run it

Python 3.9 or later:

```
pip install -r requirements.txt
python make-synthetic-points.py
python prepare-data.py
python server.py
```

Open http://127.0.0.1:8090. For the report maps:

```
python make-report-maps.py
python make-report-maps.py --format pdf
```

The page uses no outside map service, font or script, so it also runs without internet access.

## How it protects locations

| Step | Rule |
| --- | --- |
| Cleaning | Points are dropped if they are missing, less accurate than 30 m, outside the recorded site, or duplicated |
| Grouping | The rest are grouped into cells about 440 m wide |
| Small cells | A cell with fewer than 10 households is shown as hidden, with no figure |
| Working backwards | If a site would have only one hidden cell, the next smallest is hidden too |
| Rounding | Household counts are rounded to the nearest 5, and measures are given in bands |
| Serving | The server offers two prepared files by name. The assessment file stays in `data/`, which has no address |
| Drawn areas | Maps of drawn areas use the same prepared cells, so drawing many small areas reveals nothing extra |

Grouping lowers the risk but does not remove it. A dark cell can still mark out a group of people. Decide with your protection team which measures may be mapped, how large the cells should be, and who may see them. Do not map the locations of survivor services or safe spaces.

## Files

| File | What it does |
| --- | --- |
| `make-synthetic-points.py` | Creates 3,275 fictional records and the base map, with planted location errors |
| `prepare-data.py` | Cleans, groups and hides; writes `public-data/` |
| `geo.py` | Point-in-polygon and extent helpers |
| `mapmaker.py` | Draws one map |
| `make-report-maps.py` | Draws the full set |
| `server.py` | Serves the page, the two data files and maps on request |
| `static/` | The page, its styles and script |

## Use your own data

Give `prepare-data.py` a CSV with the columns `assessment_id`, `site`, `gps`, `vulnerability`, `food_group` and `water_minutes`. The `gps` column holds latitude, longitude, altitude and accuracy separated by spaces, which is how CommCare and ODK export it. The base map is a GeoJSON file with one polygon for each site and optional points for services. Cell size is in degrees, so check its width in metres at your latitude.

## Before putting it on a server

`server.py` has no sign-in and listens only on the local computer. Run it with a WSGI server behind a reverse proxy that uses HTTPS and asks for a password. The deployment files in `commcare-dashboard-server-template` show one way to do this, and `geospatial-dashboard-documentation` has the matching runbook and data protection note. Better still, copy only `public-data/` to the server and keep the assessment file somewhere else.

## Licence and citation

Released under the MIT License. Citation details are in `CITATION.cff`.
