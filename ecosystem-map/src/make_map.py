"""Build a simple Leaflet map (output/map.html) from output/de_in_projects.csv.

One circle per place, sized by the number of projects there; click a circle to list them.
Projects without a pinned city are counted in the side panel, not placed on the map.

Usage:
    python src/make_map.py [--csv output/de_in_projects.csv] [--out output/map.html]
"""
import argparse
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DSSG Ecosystem Map: Germany and India (draft)</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
      integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
        integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<style>
  html, body { margin: 0; height: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 14px; }
  #map { height: 100%; }
  .panel { background: #fff; padding: 8px 10px; border: 1px solid #999; max-width: 290px; line-height: 1.4; }
  .panel h1 { font-size: 15px; margin: 0 0 6px; }
  .panel table { border-collapse: collapse; margin: 6px 0; }
  .panel td, .panel th { padding: 1px 6px 1px 0; text-align: left; }
  .panel td.n, .panel th.n { text-align: right; }
  .panel button { margin: 2px 4px 2px 0; }
  .panel .small { color: #555; font-size: 12px; }
  .popup ul { padding-left: 16px; margin: 4px 0; max-height: 260px; overflow-y: auto; }
  .popup .status { color: #666; }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; }
</style>
</head>
<body>
<div id="map"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const DATA = JSON.parse(document.getElementById("data").textContent);
const COLORS = {"Germany": "#1f77b4", "India": "#ff7f0e"};
const DEFAULT_BOUNDS = {"Germany": [[47.2, 5.8], [55.1, 15.1]], "India": [[6.5, 68.1], [35.7, 97.4]]};

const map = L.map("map");
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 18,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors | ' +
               'Places: <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0) | ' +
               'Projects: civictech_unified (CTFG and other sources)'
}).addTo(map);

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined && text !== null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function safeUrl(u) {
  try { const x = new URL(u); return (x.protocol === "http:" || x.protocol === "https:") ? x.href : null; }
  catch (e) { return null; }
}

function popupFor(place) {
  const box = el("div", null, "popup");
  const head = el("div");
  head.appendChild(el("b", place.place));
  head.appendChild(document.createTextNode(" (" + place.projects.length + " project" + (place.projects.length === 1 ? "" : "s") + ")"));
  box.appendChild(head);
  const ul = el("ul");
  for (const p of place.projects) {
    const li = el("li");
    const url = safeUrl(p.url);
    if (url) { const a = el("a", p.name); a.href = url; a.target = "_blank"; a.rel = "noopener"; li.appendChild(a); }
    else { li.appendChild(document.createTextNode(p.name)); }
    if (p.status) li.appendChild(el("span", " (" + p.status + ")", "status"));
    ul.appendChild(li);
  }
  box.appendChild(ul);
  if (place.flag) box.appendChild(el("div", "Place chosen from several with the same name; check before relying on it.", "status"));
  return box;
}

const layers = {"Germany": [], "India": []};
for (const place of DATA.places) {
  const n = place.projects.length;
  const m = L.circleMarker([place.lat, place.lon], {
    radius: 4 + 3 * Math.sqrt(n), color: COLORS[place.country], weight: 1, fillOpacity: 0.55
  }).bindPopup(() => popupFor(place), {maxWidth: 320});
  m.bindTooltip(place.place + ": " + n);
  m.addTo(map);
  layers[place.country].push([place.lat, place.lon]);
}

function zoomTo(which) {
  const pts = which === "both" ? layers.Germany.concat(layers.India) : layers[which];
  if (pts.length) { map.fitBounds(L.latLngBounds(pts).pad(0.15)); return; }
  if (which === "both") { map.fitBounds([[6.5, 5.8], [55.1, 97.4]]); return; }
  map.fitBounds(DEFAULT_BOUNDS[which]);
}

const Panel = L.Control.extend({
  onAdd: function () {
    const d = el("div", null, "panel");
    d.appendChild(el("h1", "DSSG Ecosystem Map: Germany and India (draft)"));
    const t = el("table");
    const hr = el("tr");
    ["", "Germany", "India"].forEach((h, i) => hr.appendChild(el("th", h, i ? "n" : "")));
    t.appendChild(hr);
    for (const row of DATA.counts) {
      const tr = el("tr");
      tr.appendChild(el("td", row.label));
      tr.appendChild(el("td", row.Germany.toLocaleString(), "n"));
      tr.appendChild(el("td", row.India.toLocaleString(), "n"));
      t.appendChild(tr);
    }
    d.appendChild(t);
    const legend = el("div");
    for (const c of ["Germany", "India"]) {
      const s = el("span"); const dot = el("span", null, "dot"); dot.style.background = COLORS[c];
      s.appendChild(dot); s.appendChild(document.createTextNode(c + "  ")); legend.appendChild(s);
    }
    d.appendChild(legend);
    const b = el("div");
    for (const [label, which] of [["Germany", "Germany"], ["India", "India"], ["Both", "both"]]) {
      const btn = el("button", label); btn.type = "button"; btn.onclick = () => zoomTo(which); b.appendChild(btn);
    }
    d.appendChild(b);
    d.appendChild(el("div", "Each circle is the city where projects are based (their headquarters), not where they work or have impact, " +
                            "sized by number of projects. Projects with no city, an unclear city, or a base outside Germany/India " +
                            "are counted above but not pinned.", "small"));
    d.appendChild(el("div", "Data: " + DATA.input + ", built " + DATA.built + ".", "small"));
    L.DomEvent.disableClickPropagation(d);
    L.DomEvent.disableScrollPropagation(d);
    return d;
  }
});
new Panel({position: "topright"}).addTo(map);
zoomTo("both");
</script>
</body>
</html>
"""


def build(csv_path):
    df = pd.read_csv(csv_path, dtype={"geonameid": "Int64"}, keep_default_na=True)
    pinned = df[df.geocode_precision == "city"].copy()
    places = []
    for (gid, country), g in pinned.groupby(["geonameid", "map_country"]):
        g = g.sort_values("name", key=lambda s: s.str.casefold())
        places.append({
            "place": g.geo_place.iloc[0], "country": country, "geonameid": int(gid),
            "lat": float(g.lat.iloc[0]), "lon": float(g.lon.iloc[0]),
            "flag": bool((g.geocode_status == "ambiguous_resolved").any()),
            "projects": [{"name": r["name"], "url": r["url"] if isinstance(r["url"], str) else None,
                          "status": r["status"] if isinstance(r["status"], str) else None}
                         for r in g.to_dict("records")],
        })
    places.sort(key=lambda p: -len(p["projects"]))

    def n(mask, c):
        return int((mask & (df.map_country == c)).sum())

    hq = df.scope_basis == "hq"
    rows = [
        ("Pinned on the map", df.geocode_precision == "city"),
        ("No city given", hq & df.geocode_status.isin(["no_city", "override_skip"])),
        ("City not matched or unclear", hq & df.geocode_status.isin(["not_found", "ambiguous"])),
        ("Based elsewhere, works there", df.scope_basis == "operates_in"),
        ("Total in scope", df.map_country.notna()),
    ]
    counts = [{"label": label, "Germany": n(m, "Germany"), "India": n(m, "India")} for label, m in rows]
    return places, counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=str(HERE / "output" / "de_in_projects.csv"))
    ap.add_argument("--out", default=str(HERE / "output" / "map.html"))
    ap.add_argument("--input-name", default="civictech_unified")
    ap.add_argument("--built", default=None, help="date shown on the map (default: today)")
    a = ap.parse_args()
    from datetime import date
    places, counts = build(a.csv)
    data = {"places": places, "counts": counts, "input": a.input_name,
            "built": a.built or date.today().isoformat()}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    Path(a.out).write_text(TEMPLATE.replace("__DATA__", blob), encoding="utf-8")
    print(f"wrote {a.out}: {len(places)} places, {sum(len(p['projects']) for p in places)} pinned projects")


if __name__ == "__main__":
    main()
