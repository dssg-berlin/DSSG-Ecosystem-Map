#!/usr/bin/env bash
# Build the Germany/India subset, the map and the checks.
# Usage: ./run.sh [path/to/civictech_unified.parquet]
set -euo pipefail
cd "$(dirname "$0")"
INPUT="${1:-../civictech-unified/unified/civictech_unified.parquet}"
python src/geocode.py --input "$INPUT"
python src/make_map.py
python src/make_lookup_sheet.py
python src/check_pins.py
