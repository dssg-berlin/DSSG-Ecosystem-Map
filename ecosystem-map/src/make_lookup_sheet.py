"""Build the to-do sheet of Germany/India projects that still need a city (output/city_lookup_todo.csv).

Lists every project headquartered in Germany or India that is not on the map because it has no usable
city, grouped by where it came from, with its website and source link so a volunteer can look it up.
Fill in `city` (and `evidence_url`, the page that shows it), save the filled rows as city_lookups.csv
next to this README, and rerun ./run.sh.

Usage:
    python src/make_lookup_sheet.py [--csv output/de_in_projects.csv] [--out output/city_lookup_todo.csv]
"""
import argparse
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
UNPINNED = ["no_city", "not_found", "ambiguous", "override_skip"]

# Order in the sheet: quickest wins first, the group the team may leave out last.
GROUPS = [
    "city given is a region or unclear",
    "CTFG (country only)",
    "CorrelAid",
    "Civic Innovation Platform",
    "other",
    "Civic Coding project map",
    "Civic Coding community page",
]


def group(row):
    urls = str(row.get("source_urls") or "")
    if row.get("geocode_status") in ("not_found", "ambiguous", "override_skip"):
        return "city given is a region or unclear"
    if "civic-coding.de" in urls and "projektlandkarte" in urls:
        return "Civic Coding project map"
    if "civic-coding.de" in urls and ("/community" in urls or "vorschauseite" in urls):
        return "Civic Coding community page"
    if "correlaid" in urls:
        return "CorrelAid"
    if "civic-innovation" in urls:
        return "Civic Innovation Platform"
    if "CTFG" in str(row.get("sources") or ""):
        return "CTFG (country only)"
    return "other"


def first_url(v):
    s = str(v or "")
    return s.split(" | ")[0] if s and s != "nan" else ""


def build(csv_path):
    df = pd.read_csv(csv_path, dtype=str)
    todo = df[(df.scope_basis == "hq") & df.geocode_status.isin(UNPINNED)].copy()
    todo["group"] = todo.apply(group, axis=1)
    todo["group_order"] = todo.group.map({g: i for i, g in enumerate(GROUPS)})
    todo = todo.sort_values(["map_country", "group_order", "name"], key=lambda s: s.str.casefold() if s.dtype == object else s)
    def col(name):
        return todo[name] if name in todo else pd.Series("", index=todo.index, dtype=object)

    tried = col("city_lookup").replace("", None)
    # The columns a volunteer needs come first: what the project is, where to look, and what to fill in.
    out = pd.DataFrame({
        "name": col("name").map(as_text),
        "website": col("url").map(as_text),
        # a lookup that was tried but not matched stays visible so it can be corrected
        "city": tried.fillna(""),
        "evidence_url": col("lookup_evidence").fillna(""),
        "note": tried.notna().map({True: "looked up, but not matched to a place: check spelling", False: ""}),
        "country": todo.map_country,
        "group": todo.group,
        "organization": col("organization").map(as_text),
        "source_link": col("source_urls").map(first_url).map(as_text),
        "city_in_data": col("city").map(as_text),
        "id": todo.id,
    })
    return out


def as_text(v):
    """Keep a value that starts like a formula as text when the sheet is opened in a spreadsheet app."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@"):
        return "'" + v
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=str(HERE / "output" / "de_in_projects.csv"))
    ap.add_argument("--out", default=str(HERE / "output" / "city_lookup_todo.csv"))
    a = ap.parse_args()
    out = build(a.csv)
    out.to_csv(a.out, index=False, encoding="utf-8")
    print(f"wrote {a.out}: {len(out)} projects to look up")
    print(out.groupby(["country", "group"], sort=False).size().to_string())


if __name__ == "__main__":
    main()
