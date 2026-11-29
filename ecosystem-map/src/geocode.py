"""Select the Germany and India projects from civictech_unified and geocode them to city level.

Usage:
    python src/geocode.py [--input PATH] [--out DIR] [--lookups city_lookups.csv]

Writes to DIR (default: output/):
    de_in_projects.csv      every in-scope project, with its geocoding result
    de_in_projects.geojson  pinned projects only (one point per project)
    review_needed.csv       city values that were not found or had more than one possible place
    stats.md                counts used in the README and the map

Cities looked up by hand go in city_lookups.csv (one row per project id); they are used in place of
the dataset's city for that project. See the README.
"""
import argparse
import ast
import csv
import io
import json
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

from gazetteer import COUNTRY_CODES, Gazetteer

HERE = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = HERE.parent / "civictech-unified" / "unified" / "civictech_unified.parquet"
TARGETS = list(COUNTRY_CODES)  # ["Germany", "India"]
PINNED = {"matched", "ambiguous_resolved", "override"}
LIST_COLS = ["countries", "geographic_focus", "issues", "categories", "sdgs", "sources", "source_urls",
             "ai_technology"]
KEEP_COLS = ["id", "name", "url", "organization", "org_type", "status", "city", "country", "countries",
             "issues", "categories", "sdgs", "ai_related", "ai_technology", "start_year", "sources", "source_urls"]


def as_list(v):
    """List fields arrive as arrays (parquet), lists (jsonl), JSON text (sqlite) or ' | ' text (csv)."""
    if v is None:
        return []
    if isinstance(v, float) and v != v:
        return []
    if hasattr(v, "tolist") and not isinstance(v, str):
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if x is not None and str(x).strip()]
    s = str(v).strip()
    if not s:
        return []
    if s.startswith("["):
        try:
            parsed = json.loads(s)
        except ValueError:
            try:
                parsed = ast.literal_eval(s)
            except (ValueError, SyntaxError):
                parsed = None
        if isinstance(parsed, list):
            return [str(x) for x in parsed if x is not None and str(x).strip()]
    return [t.strip() for t in s.split(" | ") if t.strip()]


def as_bool(v):
    """True/False from a real bool or from text ("True", "false"); None when missing."""
    if v is None or (isinstance(v, float) and v != v) or v is pd.NA:
        return None
    if isinstance(v, str):
        t = v.strip().lower()
        return True if t in ("true", "1", "yes") else False if t in ("false", "0", "no") else None
    return bool(v)


def load(path):
    path = Path(path)
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    elif path.suffix == ".jsonl":
        df = pd.read_json(path, lines=True)
    elif path.suffix == ".json":
        df = pd.read_json(path)
    elif path.suffix == ".csv":
        df = pd.read_csv(path, dtype=str)
    else:
        raise ValueError(f"unsupported input type: {path}")
    for c in LIST_COLS:
        if c in df.columns:
            df[c] = df[c].map(as_list)
    return df


def load_overrides(path):
    out = {}
    if not Path(path).exists():
        return out
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            gid = (row.get("geonameid") or "").strip()
            out[(row["country"].strip(), row["city"].strip())] = None if gid.lower() in ("", "none") else int(gid)
    return out


def read_spreadsheet_csv(path):
    """Rows of a CSV saved by Google Sheets, Excel or LibreOffice: UTF-8 or Windows/Mac Excel encoding,
    separated by commas, or by semicolons or tabs as Excel does in German and other locales."""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = max([",", ";", "\t"], key=first.count) if first else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    rows = [{(k or "").strip().lower(): v for k, v in row.items()} for row in reader]
    return [r.strip().lower() for r in (reader.fieldnames or [])], rows


def load_lookups(path):
    """{project id: (city, evidence_url)} from a filled-in lookup sheet. Rows without a city are skipped;
    extra columns (as in output/city_lookup_todo.csv) are ignored."""
    out = {}
    if not Path(path).exists():
        return out
    header, rows = read_spreadsheet_csv(path)
    if header and not {"id", "city"} <= set(header):
        raise ValueError(f"{Path(path).name} needs 'id' and 'city' columns; its first row is {header}")
    for row in rows:
        pid = (row.get("id") or "").strip()
        city = (row.get("city") or "").strip()
        if pid and city:
            out[pid] = (city, (row.get("evidence_url") or "").strip() or None)
    return out


def scope(row):
    """(map_country, scope_basis) for a project, or (None, None) if it is out of scope.

    hq          -- headquarters country is Germany or India; these can be pinned at their city
    operates_in -- based elsewhere but lists Germany or India among its countries; not pinned
    """
    country = row.get("country")
    country = country if isinstance(country, str) else None
    if country in TARGETS:
        return country, "hq"
    for c in as_list(row.get("countries")):
        if c in TARGETS:
            return c, "operates_in"
    return None, None


def run(df, gaz, lookups=None):
    lookups = lookups or {}
    rows = []
    for rec in df.to_dict("records"):
        map_country, basis = scope(rec)
        if map_country is None:
            continue
        out = {k: rec.get(k) for k in KEEP_COLS if k in rec}
        out["map_country"] = map_country
        out["scope_basis"] = basis
        looked_up = lookups.get(rec.get("id")) if basis == "hq" else None
        if looked_up:
            out.update(city_source="lookup", city_lookup=looked_up[0], lookup_evidence=looked_up[1])
            out.update(gaz.lookup(looked_up[0], map_country))
        elif basis == "hq":
            has_city = isinstance(rec.get("city"), str) and rec.get("city").strip() != ""
            out.update(city_source="dataset" if has_city else None,
                       city_lookup=None, lookup_evidence=None)
            out.update(gaz.lookup(rec.get("city"), map_country))
        else:
            out.update(city_source=None, city_lookup=None, lookup_evidence=None)
            out.update(geocode_status="hq_outside", geonameid=None, geo_place=None, lat=None, lon=None,
                       city_token=None, n_candidates=0, candidate_places=None)
        out["geocode_precision"] = "city" if out["geocode_status"] in PINNED else None
        rows.append(out)
    cols = [k for k in KEEP_COLS if k in df.columns] + [
        "map_country", "scope_basis", "city_source", "city_lookup", "lookup_evidence", "geocode_status",
        "geonameid", "geo_place", "lat", "lon", "city_token", "n_candidates", "candidate_places",
        "geocode_precision"]
    res = pd.DataFrame(rows, columns=cols)
    res["geonameid"] = res["geonameid"].astype("Int64")
    return res


def focus_only_count(df):
    """Projects that mention Germany/India only in geographic_focus (not counted as in scope)."""
    n = Counter()
    for rec in df.to_dict("records"):
        if scope(rec)[0] is not None:
            continue
        for t in TARGETS:
            if t in as_list(rec.get("geographic_focus")):
                n[t] += 1
    return n


def to_geojson(res):
    feats = []
    for r in res[res.geocode_precision == "city"].to_dict("records"):
        props = {k: r.get(k) for k in ["id", "name", "url", "organization", "status", "city", "geo_place",
                                       "map_country", "geocode_status"]}
        props["geonameid"] = int(r["geonameid"])
        props["issues"] = as_list(r.get("issues"))
        props["ai_related"] = as_bool(r.get("ai_related"))
        props["sources"] = as_list(r.get("sources"))
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                      "properties": props})
    return {"type": "FeatureCollection", "features": feats}


def jsonable(v):
    if isinstance(v, list):
        return " | ".join(v)
    if hasattr(v, "item"):
        return v.item()
    return v


def write_stats(res, df, focus, path, input_path, gaz=None):
    lines = ["# Germany and India subset: geocoding stats", "",
             f"Input: `{Path(input_path).name}` ({len(df):,} projects). Run on {date.today().isoformat()}.", ""]
    lines += ["| | Germany | India |", "|---|---:|---:|"]

    def cnt(mask, c):
        return int((mask & (res.map_country == c)).sum())

    lines.append(f"| In scope (total) | {cnt(res.map_country.notna(), 'Germany'):,} | {cnt(res.map_country.notna(), 'India'):,} |")
    for basis, label in [("hq", "Headquartered there"), ("operates_in", "Based elsewhere, operates there")]:
        m = res.scope_basis == basis
        lines.append(f"| {label} | {cnt(m, 'Germany'):,} | {cnt(m, 'India'):,} |")
    for st in ["matched", "ambiguous_resolved", "override", "ambiguous", "not_found", "no_city", "override_skip"]:
        m = res.geocode_status == st
        lines.append(f"| geocode: `{st}` | {cnt(m, 'Germany'):,} | {cnt(m, 'India'):,} |")
    pinned = res.geocode_precision == "city"
    by_hand = res.geocode_precision.eq("city") & res.city_source.eq("lookup")
    lines.append(f"| **Pinned on the map** | **{cnt(pinned, 'Germany'):,}** | **{cnt(pinned, 'India'):,}** |")
    lines.append(f"| of which the city was looked up by hand (`city_lookups.csv`) | {cnt(by_hand, 'Germany'):,} | {cnt(by_hand, 'India'):,} |")
    places = res[pinned].groupby("map_country").geonameid.nunique()
    lines.append(f"| Distinct places pinned | {int(places.get('Germany', 0)):,} | {int(places.get('India', 0)):,} |")
    lines.append(f"| Mention the country only in `geographic_focus` (not in scope) | {focus.get('Germany', 0):,} | {focus.get('India', 0):,} |")
    if gaz is not None and pinned.any():
        pop = res.loc[pinned, "geonameid"].map(lambda i: gaz.place(int(i))["population"])
        big = pinned.copy()
        big.loc[pinned] = pop >= 100_000
        share = {c: cnt(big, c) / cnt(pinned, c) if cnt(pinned, c) else 0 for c in TARGETS}
        lines.append(f"| Pinned projects based in places of 100,000+ people | {share['Germany']:.0%} | {share['India']:.0%} |")
    hq = res.scope_basis == "hq"
    for c in TARGETS:
        n_hq = cnt(hq, c)
        if n_hq:
            lines.append("")
            lines.append(f"{c}: {cnt(pinned, c) / n_hq:.1%} of headquartered projects pinned.")
    lines += ["", "## Top places", "", "| Place | Country | Projects |", "|---|---|---:|"]
    top = res[pinned].groupby(["geo_place", "map_country"]).size().sort_values(ascending=False).head(15)
    for (place, c), n in top.items():
        lines.append(f"| {place} | {c} | {n} |")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default=str(DEFAULT_INPUT))
    ap.add_argument("--out", default=str(HERE / "output"))
    ap.add_argument("--overrides", default=str(HERE / "city_overrides.csv"))
    ap.add_argument("--lookups", default=str(HERE / "city_lookups.csv"))
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = load(a.input)
    gaz = Gazetteer(overrides=load_overrides(a.overrides))
    lookups = load_lookups(a.lookups)
    res = run(df, gaz, lookups)
    unused = set(lookups) - set(res.loc[res.scope_basis == "hq", "id"])
    if unused:
        print(f"note: {len(unused)} id(s) in {Path(a.lookups).name} are not Germany/India-headquartered projects "
              f"in this input and were not used: {', '.join(sorted(unused)[:10])}")

    flat = res.copy()
    for c in flat.columns:
        flat[c] = flat[c].map(jsonable)
    flat.to_csv(out / "de_in_projects.csv", index=False)
    (out / "de_in_projects.geojson").write_text(json.dumps(to_geojson(res), ensure_ascii=False, default=jsonable),
                                                encoding="utf-8")
    review = res[(res.scope_basis == "hq") & res.geocode_status.isin(["not_found", "ambiguous", "ambiguous_resolved"])]
    (review.groupby(["map_country", "city", "city_lookup", "geocode_status", "geo_place", "candidate_places"], dropna=False)
           .size().rename("projects").reset_index().sort_values("projects", ascending=False)
           .to_csv(out / "review_needed.csv", index=False))
    write_stats(res, df, focus_only_count(df), out / "stats.md", a.input, gaz)
    print((out / "stats.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
