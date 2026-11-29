# Ecosystem map: Germany and India

Takes the unified project dataset built in [`civictech-unified/`](../civictech-unified/), keeps the projects connected to Germany or India, places them at city level, and draws a simple interactive map. It builds on that pipeline's schema and sits alongside the exploratory analysis in [`civictech/`](../civictech/).

## Run

```bash
pip install -r requirements.txt
./run.sh path/to/civictech_unified.parquet   # default: ../civictech-unified/unified/civictech_unified.parquet
python tests/test_geocode.py                 # or: pytest tests
```

`run.sh` runs three steps, which can also be run on their own:

1. `src/geocode.py` selects the Germany and India projects and geocodes them (`--input` also accepts the `.jsonl`, `.json` and `.csv` exports).
2. `src/make_map.py` builds `output/map.html`.
3. `src/check_pins.py` checks every pin independently (see [Checks](#checks)).

Everything runs offline except the map's background tiles and the Leaflet library, which load from the web when `map.html` is opened.

## Outputs (`output/`, not committed)

| File | Content |
|---|---|
| `de_in_projects.csv` | every in-scope project with its geocoding result (one row per project) |
| `de_in_projects.geojson` | pinned projects only, one point each |
| `map.html` | the map: one circle per place, sized by number of projects; click a circle to list them |
| `review_needed.csv` | city values that were not found, or that matched several places; the list to check by hand |
| `stats.md` | counts per country and geocoding outcome, and the top places |

Like `civictech-unified/unified/`, the output folder is git-ignored, so the data itself is not published from this repository until the team has agreed how each source's reuse terms apply.

## Which projects are included

| `scope_basis` | Rule | On the map? |
|---|---|---|
| `hq` | the project's headquarters `country` is Germany or India | yes, if its `city` can be placed |
| `operates_in` | headquartered elsewhere, but Germany or India is in its `countries` list | no, counted in the side panel |

Each project appears once. A project based elsewhere that lists both countries is counted under whichever comes first in its `countries` list. Projects that mention Germany or India only in `geographic_focus` are not included; `stats.md` reports how many there are.

## How cities are placed

Each headquarters `city` is looked up offline in [GeoNames](https://www.geonames.org/) place data (all places in Germany and India with at least 500 inhabitants, bundled in the `geonamescache` package), searching only within the project's own country.

- Names are matched on the official name and the alternate names GeoNames lists, ignoring case and accents, with German umlauts also tried as `ae`/`oe`/`ue` (so `München`, `Munich` and `Muenchen` all match the same place, as do `Bangalore` and `Bengaluru`).
- City values stored as list text (`['Berlin']`) or with several parts (`Berlin, Germany`) are split; country names such as "Germany" are not treated as cities.
- When a name fits several places, the most populous one is used only if it has at least 5 times the population of the next. Otherwise the project is left unpinned rather than guessed.

`geocode_status` records what happened to each project:

| Status | Meaning | Pinned? |
|---|---|---|
| `matched` | exactly one place has this name | yes |
| `ambiguous_resolved` | several places share the name and one clearly dominates (e.g. "Frankfurt" goes to Frankfurt am Main, not Frankfurt (Oder)) | yes, and listed in `review_needed.csv` |
| `override` | set by hand in `city_overrides.csv` | yes |
| `ambiguous` | several places of similar size share the name (e.g. "Neustadt") | no |
| `not_found` | no place of that name, often a region or district (e.g. "Ruhrgebiet") | no |
| `no_city` | no city given | no |
| `override_skip` | set by hand never to pin this name | no |
| `hq_outside` | headquartered outside Germany and India | no |

Pins mark the headquarters city, not every place a project works in, and all projects in one city share one point.

### Fixing a city by hand

Add a row to `city_overrides.csv` with the country, the city value as it appears in the data, and the GeoNames ID of the right place (from the place's page on geonames.org), or `none` to stop that name being pinned. Then rerun `run.sh`. The file starts with one entry: GeoNames lists "New Delhi" as an alternate name of Delhi, so without it New Delhi projects would be labelled Delhi.

## Checks

- `tests/test_geocode.py` covers known spellings and pitfalls (umlauts, old and new Indian city names, list text, ambiguous names, regions, a city searched in the wrong country), the scope rules, the different input formats, and that every override points to a real place in the right country.
- `src/check_pins.py` works backwards from each pin's coordinates to the nearest town and state using a second offline lookup (`reverse_geocoder`), prints one row per place for reading through, and fails if any pin falls outside its expected country.

## Limitations

- City coverage depends on the `city` field in the unified data. In the November 2026 snapshot about half of the Germany and India projects have no city, so they are counted in the side panel but not pinned.
- Regions and states given as a city (e.g. "Thuringia", "Ruhrgebiet", "Goa") are left unpinned rather than placed at a region's centre.
- The unified data is dominated by the Civic Tech Field Guide, so India is likely under-represented; the side panel shows the counts so this stays visible.
- `ambiguous_resolved` choices are usually right for well-known cities but should be read through in `review_needed.csv`.

## Attribution

Place data: GeoNames, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Map tiles: © OpenStreetMap contributors. Map library: [Leaflet](https://leafletjs.com/) 1.9.4. Project data: see the source list and terms in [`civictech-unified/README.md`](../civictech-unified/README.md).
