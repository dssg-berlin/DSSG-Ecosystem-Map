"""Tests for make_table.py. Run with: python tests/test_make_table.py  (or: pytest tests)"""
import json
import re
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import make_table as mt  # noqa: E402

COLUMNS = ["id", "name", "url", "organization", "org_type", "status", "city", "country", "categories",
           "ai_related", "start_year", "source_urls", "map_country", "geo_place", "lat", "lookup_evidence"]


def sample_frame():
    rows = [
        ["b-proj", "Beta", "https://beta.example.org", "OK Lab München", "non-profit", "active", "München",
         "Germany", "Open data | Politik", "False", "2017.0",
         "https://directory.civictech.guide/listing/Beta | https://codefor.de/projekte/beta/",
         "Germany", "Munich", "48.1", "https://evidence.example/imprint"],
        ["a-proj", "alpha", "javascript:alert(1)", "", "", "", "Pune", "India", "", "True", "",
         "https://example.org/a", "India", "", "", ""],
        ["c-proj", "Gamma </script><b>x</b>", "ftp://files.example", "Org", "research", "research", "",
         "Germany", "Health", "true", "1850", "not a url", "Germany", "", "", ""],
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def records():
    return mt.build_records(sample_frame(), {"b-proj": "Short text."})


def test_split_list():
    assert mt.split_list("A | B |  | C ") == ["A", "B", "C"]
    assert mt.split_list("") == []


def test_safe_url_keeps_only_http():
    assert mt.safe_url("https://x.org/a") == "https://x.org/a"
    assert mt.safe_url("http://x.org") == "http://x.org"
    assert mt.safe_url("javascript:alert(1)") == ""
    assert mt.safe_url("ftp://x.org") == ""
    assert mt.safe_url("x.org") == ""


def test_to_year():
    assert mt.to_year("2017.0") == 2017
    assert mt.to_year("") is None
    assert mt.to_year("1850") is None  # outside the plausible range


def test_shorten():
    text = "word " * 100
    out = mt.shorten(text, 50)
    assert len(out) <= 51 and out.endswith("…")
    assert mt.shorten("  a   b ") == "a b"


def test_sort_name_ignores_leading_punctuation():
    assert mt.sort_name('"DANKE" - Assistent') == 'danke" - assistent'
    assert mt.sort_name("...") == "..."


def test_records_sorted_and_mapped():
    recs = records()
    assert [r["id"] for r in recs] == ["a-proj", "b-proj", "c-proj"]  # case-insensitive by name
    beta = recs[1]
    assert beta["city"] == "Munich"  # geocoded place when pinned
    assert beta["onMap"] is True
    assert beta["categories"] == ["Open data", "Politik"]
    assert beta["year"] == 2017
    assert beta["desc"] == "Short text."
    assert [s["label"] for s in beta["sources"]] == ["directory.civictech.guide", "codefor.de"]


def test_defaults_for_missing_values():
    alpha = records()[0]
    assert alpha["url"] == ""  # unsafe scheme dropped
    assert alpha["status"] == "unknown"
    assert alpha["orgType"] == "unsure"
    assert alpha["city"] == "Pune"  # raw city when not pinned
    assert alpha["onMap"] is False
    assert alpha["ai"] is True


def test_fields_not_carried_over():
    for r in records():
        assert "lookup_evidence" not in r and "lat" not in r
        assert "evidence.example" not in json.dumps(r)


def test_missing_required_column():
    try:
        mt.build_records(pd.DataFrame({"name": ["x"]}))
    except SystemExit as e:
        assert "id" in str(e)
    else:
        raise AssertionError("expected SystemExit")


def test_facets():
    f = mt.facet_counts(records())
    assert f["country"][0] == ["Germany", 2]
    assert dict(map(tuple, f["category"])) == {"Open data": 1, "Politik": 1, "Health": 1}


def test_render_embeds_data_safely():
    html = mt.render(records(), "../map.html", "2026-12-13")
    assert "__DATA__" not in html
    # Data from the input must not be able to close the data <script> block.
    blob = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1)
    payload = json.loads(blob.replace("<\\/", "</"))
    assert len(payload["records"]) == 3
    assert payload["mapLink"] == "../map.html"
    assert any(r["name"].startswith("Gamma </script>") for r in payload["records"])


def test_main_end_to_end():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        csv = tmp / "de_in_projects.csv"
        sample_frame().to_csv(csv, index=False, encoding="utf-8")
        unified = tmp / "unified.jsonl"
        unified.write_text(json.dumps({"id": "a-proj", "description": "Alpha does things."}) + "\n",
                           encoding="utf-8")
        out = mt.main(["--input", str(csv), "--unified", str(unified), "--out", str(tmp / "t.html")])
        html = out.read_text(encoding="utf-8")
        assert "Alpha does things." in html
        assert "München" in html


def test_main_without_unified_file():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        csv = tmp / "in.csv"
        sample_frame().to_csv(csv, index=False, encoding="utf-8-sig")  # Excel-style BOM
        out = mt.main(["--input", str(csv), "--unified", str(tmp / "missing.parquet"),
                       "--out", str(tmp / "t.html"), "--map-link", ""])
        assert out.exists()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
