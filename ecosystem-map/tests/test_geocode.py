"""Checks for the Germany/India geocoding. Run: python tests/test_geocode.py (or pytest)."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gazetteer import Gazetteer  # noqa: E402
from geocode import as_bool, as_list, load_lookups, load_overrides, run, scope  # noqa: E402
from make_lookup_sheet import as_text, build as build_sheet  # noqa: E402

GAZ = Gazetteer(overrides=load_overrides(ROOT / "city_overrides.csv"))

# Rough country boxes, used to catch a pin landing in the wrong place.
BOX = {"Germany": (47.2, 55.1, 5.8, 15.1), "India": (6.5, 35.7, 68.1, 97.4)}


def look(city, country):
    return GAZ.lookup(city, country)


def test_city_names():
    cases = [
        # (raw city value, country, expected status, expected GeoNames place name)
        ("Berlin", "Germany", "matched", "Berlin"),
        ("['Berlin']", "Germany", "matched", "Berlin"),          # list text from str(list)
        ("Berlin, Germany", "Germany", "matched", "Berlin"),
        ("München", "Germany", "matched", "Munich"),
        ("Muenchen", "Germany", "matched", "Munich"),
        ("Cologne", "Germany", "matched", "Köln"),
        ("Koeln", "Germany", "matched", "Köln"),
        ("Gießen", "Germany", "matched", "Gießen"),
        ("Frankfurt (Oder)", "Germany", "matched", "Frankfurt (Oder)"),
        ("Frankfurt", "Germany", "ambiguous_resolved", "Frankfurt am Main"),
        ("Bangalore", "India", "matched", "Bengaluru"),
        ("Gurgaon", "India", "matched", "Gurugram"),
        ("Bombay", "India", "matched", "Mumbai"),
        ("Calcutta", "India", "matched", "Kolkata"),
        ("Kanpur", "India", "matched", "Kanpur"),
        ("New Delhi", "India", "override", "New Delhi"),          # see city_overrides.csv
        ("Delhi", "India", "matched", "Delhi"),
    ]
    for city, country, status, place in cases:
        r = look(city, country)
        assert r["geocode_status"] == status, (city, r)
        assert r["geo_place"] == place, (city, r)


def test_not_pinned():
    assert look("Neustadt", "Germany")["geocode_status"] == "ambiguous"     # several similar-sized towns
    assert look("Ruhrgebiet", "Germany")["geocode_status"] == "not_found"   # a region, not a city
    assert look("Germany", "Germany")["geocode_status"] == "no_city"        # "Code for Germany"
    assert look(None, "Germany")["geocode_status"] == "no_city"
    assert look("", "India")["geocode_status"] == "no_city"
    assert look("Berlin", "India")["geocode_status"] == "not_found"         # only searched in its own country


def test_as_list_formats():
    assert as_list(np.array(["Germany", "India"], dtype=object)) == ["Germany", "India"]
    assert as_list('["Germany", "India"]') == ["Germany", "India"]
    assert as_list("Germany | India") == ["Germany", "India"]
    assert as_list(None) == [] and as_list(float("nan")) == [] and as_list("") == []
    assert as_bool("False") is False and as_bool("True") is True and as_bool(True) is True
    assert as_bool(None) is None and as_bool(float("nan")) is None


def test_scope_and_run():
    arr = lambda *x: np.array(list(x), dtype=object)  # noqa: E731  (parquet list columns load as arrays)
    df = pd.DataFrame([
        {"id": "a", "name": "A", "city": "Berlin", "country": "Germany", "countries": arr("Germany")},
        {"id": "b", "name": "B", "city": "['Bengaluru']", "country": "India", "countries": arr("India")},
        {"id": "c", "name": "C", "city": "Boston", "country": "United States", "countries": arr("United States", "India")},
        {"id": "d", "name": "D", "city": "Paris", "country": "France", "countries": arr("France")},
        {"id": "e", "name": "E", "city": None, "country": None, "countries": arr()},
        {"id": "f", "name": "F", "city": None, "country": "Germany", "countries": arr("Germany")},
    ])
    assert scope(df.iloc[2].to_dict()) == ("India", "operates_in")
    res = run(df, GAZ).set_index("id")
    assert set(res.index) == {"a", "b", "c", "f"}                 # France-only and no-country rows dropped
    assert res.loc["a", "geocode_precision"] == "city"
    assert res.loc["b", "geo_place"] == "Bengaluru"
    assert res.loc["c", "geocode_status"] == "hq_outside" and pd.isna(res.loc["c", "lat"])
    assert res.loc["f", "geocode_status"] == "no_city"
    for _, r in res[res.geocode_precision == "city"].iterrows():
        lat0, lat1, lon0, lon1 = BOX[r.map_country]
        assert lat0 <= r.lat <= lat1 and lon0 <= r.lon <= lon1, r


def test_overrides_point_to_real_places():
    for (country, city), gid in load_overrides(ROOT / "city_overrides.csv").items():
        if gid is not None:
            p = GAZ.place(gid)
            assert p is not None, (city, gid)
            lat0, lat1, lon0, lon1 = BOX[country]
            assert lat0 <= p["lat"] <= lat1 and lon0 <= p["lon"] <= lon1, (city, p)


def test_lookups():
    arr = lambda *x: np.array(list(x), dtype=object)  # noqa: E731
    df = pd.DataFrame([
        {"id": "a", "name": "A", "city": None, "country": "Germany", "countries": arr("Germany")},
        {"id": "b", "name": "B", "city": "Ruhrgebiet", "country": "Germany", "countries": arr("Germany")},
        {"id": "c", "name": "C", "city": "Bonn", "country": "Germany", "countries": arr("Germany")},
        {"id": "d", "name": "D", "city": "Boston", "country": "United States", "countries": arr("United States", "India")},
        {"id": "e", "name": "E", "city": None, "country": "India", "countries": arr("India")},
    ])
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "city_lookups.csv"
        f.write_text("id,city,evidence_url,note\n"
                     "a,Leipzig,https://example.org/a,\n"
                     "b,Dortmund,,\n"
                     "d,Mumbai,,\n"
                     "e,,,still looking\n", encoding="utf-8")
        lk = load_lookups(f)
    assert set(lk) == {"a", "b", "d"}                              # blank city skipped
    res = run(df, GAZ, lk).set_index("id")
    assert res.loc["a", "geo_place"] == "Leipzig" and res.loc["a", "city_source"] == "lookup"
    assert res.loc["a", "lookup_evidence"] == "https://example.org/a"
    assert res.loc["b", "geo_place"] == "Dortmund"                 # a looked-up city replaces a region
    assert res.loc["c", "city_source"] == "dataset" and res.loc["c", "geo_place"] == "Bonn"
    assert res.loc["d", "geocode_status"] == "hq_outside"          # lookups only apply to Germany/India HQs
    assert res.loc["e", "geocode_status"] == "no_city" and pd.isna(res.loc["e", "city_source"])
    with tempfile.TemporaryDirectory() as tmp:
        flat = res.reset_index().copy()
        for col in ["countries", "sources", "source_urls"]:
            if col in flat:
                flat[col] = flat[col].map(lambda v: " | ".join(as_list(v)))
        flat["sources"] = "CTFG"
        flat["source_urls"] = ""
        flat.to_csv(Path(tmp) / "p.csv", index=False)
        sheet = build_sheet(Path(tmp) / "p.csv")
    assert list(sheet.id) == ["e"]                                 # only unpinned Germany/India HQ projects
    assert as_text("=HYPERLINK(1)") == "'=HYPERLINK(1)" and as_text("Berlin") == "Berlin"


def test_lookups_saved_by_excel():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "city_lookups.csv"           # German Excel: semicolons, Windows encoding
        f.write_bytes("name;id;city;evidence_url\nA;a;Köln;\nB;b;München;https://example.org\n".encode("cp1252"))
        assert load_lookups(f) == {"a": ("Köln", None), "b": ("München", "https://example.org")}
        f.write_text("\ufeffID,City\nc,Gießen\n", encoding="utf-8")   # UTF-8 with a BOM, capitalised headers
        assert load_lookups(f) == {"c": ("Gießen", None)}
        f.write_text("project,town\nd,Bonn\n", encoding="utf-8")
        try:
            load_lookups(f)
            raise AssertionError("a sheet without id and city columns should be refused")
        except ValueError:
            pass


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all checks passed")
