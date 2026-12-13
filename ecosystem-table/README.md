# Ecosystem table: Germany and India

A filterable, sortable table of the Germany and India projects, to sit next to the map (see the "filterable table + map" option in #3). It reads the per-project file written by [`ecosystem-map/`](../ecosystem-map/) (#9), so the table and the map show the same set of projects.

The output is one self-contained HTML file. It uses no external libraries or fonts, so it also works offline.

## Run

```bash
pip install -r requirements.txt
../ecosystem-map/run.sh            # writes ../ecosystem-map/output/de_in_projects.csv
./run.sh                           # writes output/table.html
python tests/test_make_table.py    # or: pytest tests
```

`run.sh` passes its arguments on to `src/make_table.py`:

| Option | Default | Purpose |
|---|---|---|
| `--input` | `../ecosystem-map/output/de_in_projects.csv` | projects to list |
| `--unified` | `../civictech-unified/unified/civictech_unified.parquet` | adds a short description (first 200 characters) per project; skipped if the file does not exist. `.jsonl`, `.json` and `.csv` exports also work |
| `--out` | `output/table.html` | where to write the page |
| `--map-link` | `../../ecosystem-map/output/map.html` | link from the table to the map; `--map-link ""` hides it |

## What the table offers

- Free-text search over name, organisation, description, city and categories. Several words must all match.
- Filters for country, status, organisation type and category, with counts. Two switches: AI-related only, and on the map only.
- Click a column header to sort, and click again to reverse. Empty values always sort last.
- "Download shown rows (CSV)" saves the filtered rows. Cells that start with `=`, `+`, `-` or `@` are prefixed with `'` so that spreadsheet apps do not run them as formulas.
- Projects without a map pin are marked "not on map". Their city, if any, is shown as given in the source data.

## Data handling

- Only these fields are carried into the page: id, name, website, organisation, city, country, status, organisation type, categories, AI flag, start year, source links, whether the project is on the map, and the short description. Geocoding internals and the lookup evidence columns are left out.
- Only `http` and `https` links are kept. All values are inserted into the page as text, not HTML.
- `output/` is git-ignored, like `ecosystem-map/output/` and `civictech-unified/unified/`. The data is not published from this repository until the team has agreed how each source's reuse terms apply. The page footer names the sources and points to `civictech-unified/README.md` for their terms.

## Limitations

- The table inherits the scope and the geocoding of `ecosystem-map/`. Status, type and categories are as reported by the sources and are not verified.
- Categories mix English (Civic Tech Field Guide) and German (Civic Data Lab, Code for Germany) labels, because the sources use different vocabularies. They are shown as given.
- Descriptions are in the language of the source and are not translated.
