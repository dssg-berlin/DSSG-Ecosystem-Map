#!/usr/bin/env bash
# Build the project table. Arguments are passed on to src/make_table.py (see README).
set -euo pipefail
cd "$(dirname "$0")"
python src/make_table.py "$@"
