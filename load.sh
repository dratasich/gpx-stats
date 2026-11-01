#!/bin/bash

DIR=$1
DB=$2
DB_LOCS="${DB%.db}_locations.db"

for f in "$DIR"/*.gpx; do
  uv run python stats_loader/importer.py "$f" --db "$DB" --db-locations "$DB_LOCS"
done
