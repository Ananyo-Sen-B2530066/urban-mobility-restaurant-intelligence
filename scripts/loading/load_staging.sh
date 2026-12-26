#!/bin/bash
# Run with bash after creating the urban_mobility database.
set -euo pipefail
cd "$(dirname "$0")/../.."
if ! command -v psql >/dev/null; then
    export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
fi

boundary_sql=$(mktemp)
trap 'rm -f "$boundary_sql"' EXIT
shp2pgsql -e -I -s 2263 data/raw/taxi_zones/taxi_zones/taxi_zones.shp \
    staging.taxi_zone_boundary > "$boundary_sql"

# CREATE TABLE deliberately fails if these source tables already exist.
psql -X -v ON_ERROR_STOP=1 --single-transaction -d urban_mobility \
    -f sql/schema/staging.sql -f "$boundary_sql" -f - <<'SQL'
SET DateStyle = 'ISO, MDY';
\copy staging.taxi_zone_lookup FROM 'data/raw/taxi_zones/taxi_zone_lookup.csv' WITH (FORMAT csv, HEADER true)
\copy staging.restaurant_inspection FROM 'data/raw/restaurant_inspections/DOHMH_New_York_City_Restaurant_Inspection_Results_20261204.csv' WITH (FORMAT csv, HEADER true)
\copy staging.yellow_taxi_trip FROM PROGRAM 'python3 scripts/loading/stream_taxi.py' WITH (FORMAT csv)
\i sql/validation/january_baseline.sql
SQL
