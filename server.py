"""Serve the map dashboard and draw maps on request."""
import os
import threading
from pathlib import Path

from flask import Flask, Response, abort, jsonify, request, send_from_directory

from mapmaker import cells_in, draw, load

HERE = Path(__file__).resolve().parent
PUBLIC_FILES = {"cells.geojson", "base-map.geojson"}  # nothing else in the project can be requested
MINIMUM_CELLS = 3
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
drawing = threading.BoundedSemaphore(2)  # drawing is slow, so limit how many run at once


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                   "script-src 'self'; img-src 'self' blob: data:")
    return response


@app.errorhandler(400)
def bad_request(error):
    return jsonify(error=error.description), 400


def options(cells, base, values):
    measure, site = values.get("measure", "vulnerability"), values.get("site") or None
    names = {f["properties"]["name"] for f in base["features"] if f["properties"]["kind"] == "site"}
    if not isinstance(measure, str) or measure not in cells["measures"]:
        abort(400, "Unknown measure")
    if site is not None and (not isinstance(site, str) or site not in names):
        abort(400, "Unknown site")
    return measure, site


def picture(*args, **kwargs):
    if not drawing.acquire(timeout=20):
        return jsonify(error="The server is busy. Try again in a moment."), 503
    try:
        return Response(draw(*args, **kwargs), mimetype="image/png")
    finally:
        drawing.release()


@app.get("/")
def index():
    return send_from_directory(HERE / "static", "index.html")


@app.get("/static/<name>")
def static_file(name):
    return send_from_directory(HERE / "static", name)


@app.get("/data/<name>")
def data(name):
    if name not in PUBLIC_FILES:
        abort(404)
    return send_from_directory(HERE / "public-data", name, mimetype="application/geo+json")


@app.get("/api/map.png")
def site_map():
    cells, base = load()
    measure, site = options(cells, base, request.args)
    return picture(cells, base, measure, site)


@app.post("/api/boundary-map.png")
def boundary_map():
    cells, base = load()
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Send a JSON object")
    measure, site = options(cells, base, body)
    ring = body.get("boundary")
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and -180 <= v <= 180
    if (not isinstance(ring, list) or not 3 <= len(ring) <= 200
            or not all(isinstance(p, list) and len(p) == 2 and all(number(v) for v in p) for p in ring)):
        abort(400, "The boundary needs 3 to 200 points, each [longitude, latitude]")
    if len(cells_in(cells, site, ring)) < MINIMUM_CELLS:
        abort(400, f"Draw a larger area. It must cover the middle of at least {MINIMUM_CELLS} grid cells.")
    return picture(cells, base, measure, site, boundary=ring)


if __name__ == "__main__":
    if not (HERE / "public-data" / "cells.geojson").exists():
        raise SystemExit("Run make-synthetic-points.py and prepare-data.py first")
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8090")))
