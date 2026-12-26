"use strict";
const COLOURS = ["#dbe9f6", "#a6c8e4", "#649fcb", "#2f6fa8", "#123f6d"];
const HIDDEN = "#e4e2dc";
const SERVICE_COLOURS = { "Clinic": "#b3261e", "Water point": "#0b7a75", "School": "#7a4b00", "Service desk": "#5b3a8c" };
const SCALE = 10000; // map units per degree
const $ = (id) => document.getElementById(id);
const svg = $("map");
let cells, base, view, home, corners = [], drawing = false;

function make(tag, attributes, parent, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}
const element = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const toMap = ([lon, lat]) => [lon * SCALE, -lat * SCALE];
const pathOf = (ring) => ring.map(toMap).map((p) => p.join(",")).join(" ");
const siteFeatures = () => base.features.filter((f) => f.properties.kind === "site");
const visible = (name) => !$("site").value || $("site").value === name;
const shownCells = () => cells.features.filter((f) => visible(f.properties.site));

function setView(box) {
  view = box;
  svg.setAttribute("viewBox", box.join(" "));
}
function fit() {
  const points = siteFeatures().filter((f) => visible(f.properties.name)).flatMap((f) => f.geometry.coordinates[0].map(toMap));
  const xs = points.map((p) => p[0]), ys = points.map((p) => p[1]);
  const w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys), pad = Math.max(w, h) * 0.07;
  home = [Math.min(...xs) - pad, Math.min(...ys) - pad, w + 2 * pad, h + 2 * pad];
  setView(home.slice());
}
function zoom(factor) {
  const width = Math.min(Math.max(view[2] * factor, home[2] / 8), home[2] * 1.5);
  const ratio = width / view[2], height = view[3] * ratio;
  setView([view[0] + (view[2] - width) / 2, view[1] + (view[3] - height) / 2, width, height]);
  drawMarks();
}
function pointer(event) {
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
  return [point.x, point.y];
}

function drawMap() {
  svg.replaceChildren();
  const measure = $("measure").value;
  for (const feature of siteFeatures().filter((f) => visible(f.properties.name))) {
    make("polygon", { points: pathOf(feature.geometry.coordinates[0]), fill: "#f6f4ee", stroke: "#6b6b6b", "stroke-width": 1.2, "vector-effect": "non-scaling-stroke" }, svg);
  }
  for (const feature of shownCells()) {
    const props = feature.properties;
    const node = make("polygon", { points: pathOf(feature.geometry.coordinates[0]), fill: props.hidden ? HIDDEN : COLOURS[props[measure]], stroke: "#fff", "stroke-width": 1, "vector-effect": "non-scaling-stroke" }, svg);
    node.addEventListener("pointermove", (event) => showTip(event, props.hidden ? [props.site, "Hidden: too few households"]
      : [props.site, `${cells.measures[measure].title}: ${cells.measures[measure].labels[props[measure]]}`, `About ${props.households} households`]));
    node.addEventListener("pointerleave", () => { $("tip").hidden = true; });
  }
  make("g", { id: "marks" }, svg);
  drawMarks();
}
function drawMarks() {
  const layer = $("marks");
  layer.replaceChildren();
  const matrix = svg.getScreenCTM();
  const pixel = matrix ? 1 / matrix.a : view[2] / 800;
  const chosen = new Set([...document.querySelectorAll("#services input:checked")].map((box) => box.value));
  for (const feature of base.features.filter((f) => f.properties.kind === "facility" && chosen.has(f.properties.name) && visible(f.properties.site))) {
    const [x, y] = toMap(feature.geometry.coordinates);
    const node = make("circle", { cx: x, cy: y, r: 7 * pixel, fill: SERVICE_COLOURS[feature.properties.name], stroke: "#fff", "stroke-width": 2 * pixel }, layer);
    node.addEventListener("pointermove", (event) => showTip(event, [feature.properties.name, feature.properties.site]));
    node.addEventListener("pointerleave", () => { $("tip").hidden = true; });
  }
  for (const feature of siteFeatures().filter((f) => visible(f.properties.name))) {
    const points = feature.geometry.coordinates[0].map(toMap);
    const xs = points.map((p) => p[0]);
    make("text", { x: (Math.min(...xs) + Math.max(...xs)) / 2, y: Math.min(...points.map((p) => p[1])) - 6 * pixel, "font-size": 14 * pixel, "font-weight": 600, "text-anchor": "middle", fill: "#333" }, layer, feature.properties.name);
  }
  if (corners.length) {
    make(corners.length > 2 ? "polygon" : "polyline", { points: corners.map((p) => p.join(",")).join(" "), fill: "rgba(179,38,30,.12)", stroke: "#b3261e", "stroke-width": 2 * pixel, "stroke-dasharray": `${6 * pixel} ${4 * pixel}`, "pointer-events": "none" }, layer);
    for (const [x, y] of corners) make("circle", { cx: x, cy: y, r: 4 * pixel, fill: "#b3261e", "pointer-events": "none" }, layer);
  }
}
function showTip(event, lines) {
  if (drawing) return;
  const tip = $("tip"), box = svg.parentElement.getBoundingClientRect();
  tip.replaceChildren(...lines.map((line) => element("div", line)));
  tip.hidden = false;
  tip.style.left = `${Math.min(event.clientX - box.left + 14, box.width - tip.offsetWidth - 8)}px`;
  tip.style.top = `${Math.min(event.clientY - box.top + 14, box.height - tip.offsetHeight - 8)}px`;
}
function drawLegend() {
  const info = cells.measures[$("measure").value];
  $("legend-title").textContent = info.unit;
  $("legend").replaceChildren(...[...info.labels, "Hidden (small count)"].map((label, index) => {
    const item = element("li"), swatch = element("span", "", "swatch");
    swatch.style.background = COLOURS[index] || HIDDEN;
    item.append(swatch, label);
    return item;
  }));
}
function drawTable() {
  const measure = $("measure").value, info = cells.measures[measure];
  $("table-title").textContent = `${info.title}: number of grid cells`;
  const head = element("tr");
  for (const title of ["Site", ...info.labels, "Hidden"]) { const cell = element("th", title); cell.scope = "col"; head.append(cell); }
  $("table-head").replaceChildren(head);
  $("table-body").replaceChildren(...siteFeatures().map((f) => f.properties.name).filter(visible).map((site) => {
    const own = cells.features.filter((f) => f.properties.site === site), row = element("tr");
    row.append(element("td", site));
    info.labels.forEach((_, band) => row.append(element("td", own.filter((f) => !f.properties.hidden && f.properties[measure] === band).length)));
    row.append(element("td", own.filter((f) => f.properties.hidden).length));
    return row;
  }));
}
function refresh() { drawLegend(); drawMap(); drawTable(); }

async function save(url, options, name) {
  $("status").textContent = "Making the map...";
  try {
    const response = await fetch(url, options);
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.error || "The map could not be made.");
    }
    const link = element("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    $("status").textContent = "Map downloaded.";
    return true;
  } catch (error) {
    $("status").textContent = error.message;
    return false;
  }
}
function setDrawing(on) {
  drawing = on;
  corners = [];
  $("draw-tools").hidden = !on;
  $("draw").setAttribute("aria-pressed", String(on));
  svg.classList.toggle("drawing", on);
  $("tip").hidden = true;
  $("status").textContent = "";
  drawMarks();
}

let drag = null;
svg.addEventListener("pointerdown", (event) => {
  drag = { start: [event.clientX, event.clientY], view: view.slice(), scale: svg.getScreenCTM().a, moved: false };
});
window.addEventListener("pointermove", (event) => {
  if (!drag) return;
  const dx = event.clientX - drag.start[0], dy = event.clientY - drag.start[1];
  if (Math.hypot(dx, dy) > 5) drag.moved = true;
  if (drag.moved) setView([drag.view[0] - dx / drag.scale, drag.view[1] - dy / drag.scale, view[2], view[3]]);
});
window.addEventListener("pointerup", (event) => {
  if (drag && !drag.moved && drawing && corners.length < 200) { corners.push(pointer(event)); drawMarks(); }
  drag = null;
});
window.addEventListener("pointercancel", () => { drag = null; });
window.addEventListener("resize", () => { if (cells) drawMarks(); });
$("zoom-in").addEventListener("click", () => zoom(0.7));
$("zoom-out").addEventListener("click", () => zoom(1 / 0.7));
$("reset").addEventListener("click", () => { fit(); drawMarks(); });
$("measure").addEventListener("change", refresh);
$("site").addEventListener("change", () => { setDrawing(false); fit(); refresh(); });
$("draw").addEventListener("click", () => setDrawing(!drawing));
$("undo").addEventListener("click", () => { corners.pop(); drawMarks(); });
$("cancel").addEventListener("click", () => setDrawing(false));
$("download").addEventListener("click", () => save(`/api/map.png?${new URLSearchParams({ measure: $("measure").value, site: $("site").value })}`, {}, `${$("measure").value}-map.png`));
$("finish").addEventListener("click", () => {
  if (corners.length < 3) { $("status").textContent = "Add at least three corners first."; return; }
  const boundary = corners.map(([x, y]) => [x / SCALE, -y / SCALE]);
  save("/api/boundary-map.png", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ measure: $("measure").value, site: $("site").value, boundary }) }, "area-map.png");
});

async function start() {
  try {
    [cells, base] = await Promise.all(["/data/cells.geojson", "/data/base-map.geojson"].map(async (url) => {
      const response = await fetch(url);
      if (!response.ok) throw new Error(url);
      return response.json();
    }));
  } catch (error) {
    $("status").textContent = "The map data could not be loaded. Run prepare-data.py, then reload.";
    return;
  }
  for (const [key, info] of Object.entries(cells.measures)) $("measure").add(new Option(info.title, key));
  for (const feature of siteFeatures()) $("site").add(new Option(feature.properties.name, feature.properties.name));
  const kinds = [...new Set(base.features.filter((f) => f.properties.kind === "facility").map((f) => f.properties.name))].sort();
  for (const kind of kinds) {
    const label = element("label"), box = element("input"), dot = element("span", "", "dot");
    box.type = "checkbox"; box.value = kind; box.checked = true;
    box.addEventListener("change", drawMarks);
    dot.style.background = SERVICE_COLOURS[kind];
    label.append(box, dot, kind);
    $("services").append(label);
  }
  fit();
  refresh();
}
start();
