"""Independent check of the pins in output/de_in_projects.csv.

For every pinned place, looks up the nearest town from its coordinates (reverse geocoding with the
offline reverse_geocoder package) and confirms it is in the expected country. Prints one row per place
so the list can be read through by eye, and exits with an error if any pin is in the wrong country.

Usage:
    python src/check_pins.py [--csv output/de_in_projects.csv]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
import reverse_geocoder as rg

HERE = Path(__file__).resolve().parents[1]
CODES = {"Germany": "DE", "India": "IN"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=str(HERE / "output" / "de_in_projects.csv"))
    a = ap.parse_args()

    df = pd.read_csv(a.csv, dtype={"geonameid": "Int64"})
    pinned = df[df.geocode_precision == "city"]
    places = (pinned.groupby(["map_country", "geonameid", "geo_place", "lat", "lon"])
                    .agg(projects=("id", "size"),
                         city_values=("city", lambda s: "; ".join(sorted(set(s.astype(str)))[:3])),
                         geocode_status=("geocode_status", lambda s: "; ".join(sorted(set(s)))))
                    .reset_index())
    if places.empty:
        print("no pinned projects")
        return
    found = rg.search(list(zip(places.lat, places.lon)), mode=1, verbose=False)
    places["nearest_town"] = [f["name"] for f in found]
    places["state"] = [f["admin1"] for f in found]
    places["country_ok"] = [f["cc"] == CODES[c] for f, c in zip(found, places.map_country)]
    places = places.sort_values(["map_country", "projects"], ascending=[True, False])

    with pd.option_context("display.width", 200, "display.max_rows", None, "display.max_colwidth", 40):
        print(places[["map_country", "city_values", "geo_place", "geocode_status", "projects",
                      "nearest_town", "state", "country_ok"]].to_string(index=False))
    print(f"\n{len(pinned)} pinned projects at {len(places)} places")
    bad = places[~places.country_ok]
    if len(bad):
        print(f"{len(bad)} place(s) are NOT in the expected country:")
        print(bad.to_string(index=False))
        sys.exit(1)
    print("every pin is in the expected country")


if __name__ == "__main__":
    main()
