"""Build a filterable, sortable project table for the Germany/India ecosystem map.

Reads the per-project file written by ecosystem-map (output/de_in_projects.csv), optionally adds short
descriptions from the unified dataset, and writes one self-contained HTML page (no external libraries,
works offline).

Usage:
    python src/make_table.py
    python src/make_table.py --input ../ecosystem-map/output/de_in_projects.csv \
                             --unified ../civictech-unified/unified/civictech_unified.parquet
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = HERE.parent / "ecosystem-map" / "output" / "de_in_projects.csv"
DEFAULT_UNIFIED = HERE.parent / "civictech-unified" / "unified" / "civictech_unified.parquet"
DEFAULT_OUT = HERE / "output" / "table.html"
DEFAULT_MAP_LINK = "../../ecosystem-map/output/map.html"
TEMPLATE = HERE / "src" / "template.html"

# Columns read from the input. Everything else (lookup evidence, geocoding internals) is left out.
REQUIRED = ["id", "name"]
DESCRIPTION_CHARS = 200


def split_list(value: str) -> list[str]:
    """Split the ' | '-joined list fields used by the CSV exports."""
    if not value:
        return []
    return [part.strip() for part in str(value).split(" | ") if part.strip()]


def safe_url(value: str) -> str:
    """Return the URL only if it is a plain http(s) link, else an empty string."""
    value = (value or "").strip()
    try:
        parsed = urlparse(value)
    except ValueError:
        return ""
    return value if parsed.scheme in ("http", "https") and parsed.netloc else ""


def host_label(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def to_year(value: str) -> int | None:
    try:
        year = int(float(value))
    except (TypeError, ValueError):
        return None
    return year if 1900 <= year <= 2100 else None


def shorten(text: str, limit: int = DESCRIPTION_CHARS) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:.") + "…"


def read_table(path: Path) -> pd.DataFrame:
    """Read CSV, JSON Lines, JSON or Parquet into a frame of strings."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        # utf-8-sig also accepts files saved by Excel with a BOM.
        return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if suffix == ".parquet":
        df = pd.read_parquet(path)
    elif suffix == ".jsonl":
        df = pd.read_json(path, lines=True)
    elif suffix == ".json":
        df = pd.read_json(path)
    else:
        raise SystemExit(f"Unsupported input format: {path.name}")
    return df


def load_descriptions(path: Path | None) -> dict[str, str]:
    """Map project id -> shortened description, or an empty dict when no unified file is given."""
    if path is None or not path.exists():
        return {}
    df = read_table(path)
    if "id" not in df.columns or "description" not in df.columns:
        return {}
    out = {}
    for pid, desc in zip(df["id"], df["description"]):
        if isinstance(desc, str) and desc.strip():
            out[str(pid)] = shorten(desc)
    return out


def build_records(df: pd.DataFrame, descriptions: dict[str, str] | None = None) -> list[dict]:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise SystemExit(f"Input is missing columns: {', '.join(missing)}")
    descriptions = descriptions or {}

    def col(row, name):
        value = row.get(name, "")
        return "" if value is None or (isinstance(value, float) and pd.isna(value)) else str(value)

    records = []
    for row in df.to_dict(orient="records"):
        pinned = bool(col(row, "lat").strip())
        place = col(row, "geo_place") if pinned else ""
        sources = [s for s in (safe_url(u) for u in split_list(col(row, "source_urls"))) if s]
        records.append({
            "id": col(row, "id"),
            "name": col(row, "name") or col(row, "id"),
            "url": safe_url(col(row, "url")),
            "org": col(row, "organization"),
            "city": place or col(row, "city"),
            "country": col(row, "map_country") or col(row, "country"),
            "status": col(row, "status") or "unknown",
            "orgType": col(row, "org_type") or "unsure",
            "categories": split_list(col(row, "categories")),
            "ai": col(row, "ai_related").strip().lower() in ("true", "1", "yes"),
            "year": to_year(col(row, "start_year")),
            "sources": [{"url": u, "label": host_label(u)} for u in sources],
            "onMap": pinned,
            "desc": descriptions.get(col(row, "id"), ""),
        })
    records.sort(key=lambda r: sort_name(r["name"]))
    return records


def sort_name(name: str) -> str:
    """Sort key that ignores leading quotes and punctuation, e.g. '"DANKE" - ...' sorts under D."""
    return re.sub(r"^\W+", "", name).casefold() or name.casefold()


def facet_counts(records: list[dict]) -> dict:
    def counted(values):
        return [[k, n] for k, n in Counter(values).most_common()]

    return {
        "country": counted(r["country"] for r in records if r["country"]),
        "status": counted(r["status"] for r in records),
        "orgType": counted(r["orgType"] for r in records),
        "category": counted(c for r in records for c in r["categories"]),
    }


def render(records: list[dict], map_link: str, generated: str) -> str:
    payload = {
        "records": records,
        "facets": facet_counts(records),
        "generated": generated,
        "mapLink": map_link,
    }
    # Keep "</script>" and similar out of the inline JSON.
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", data)


def main(argv: list[str] | None = None) -> Path:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                    help="de_in_projects.csv from ecosystem-map (default: %(default)s)")
    ap.add_argument("--unified", type=Path, default=DEFAULT_UNIFIED,
                    help="unified dataset for descriptions; skipped if the file does not exist")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--map-link", default=DEFAULT_MAP_LINK,
                    help="link from the table to the map; empty string hides it")
    args = ap.parse_args(argv)

    if not args.input.exists():
        raise SystemExit(f"{args.input} not found. Run ecosystem-map/run.sh first, or pass --input.")
    records = build_records(read_table(args.input), load_descriptions(args.unified))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(records, args.map_link, dt.date.today().isoformat()), encoding="utf-8")
    with_desc = sum(1 for r in records if r["desc"])
    print(f"wrote {args.out}: {len(records)} projects, {sum(r['onMap'] for r in records)} on the map, "
          f"{with_desc} with a description")
    return args.out


if __name__ == "__main__":
    main()
