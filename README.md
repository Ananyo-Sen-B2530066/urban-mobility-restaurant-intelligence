# NYC Urban Mobility & Restaurant Intelligence

A Q1 2025 analysis of NYC yellow taxis and restaurant inspection coverage, built with PostgreSQL 18, PostGIS, Python and Excel.

- **Read:** [final findings](reports/final/q1_findings.md)
- **Power BI on Windows:** [import guide and verification totals](reports/power_bi/README.md). The dashboard will be authored in Power BI Desktop; the repository supplies its inputs.
- **Analyze:** [transportation workbook](reports/excel/q1_transportation.xlsx), [restaurant workbook](reports/excel/q1_restaurants.xlsx), [Q1 CSVs](data/exports/q1/).
- **Model:** [entity relationships](docs/erd/model.md), [dictionary and methodology](docs/data_dictionary/model.md), [source checks](sql/validation/q1_quality.sql).
- **January pilot:** [findings](reports/final/january_2025_findings.md) and [zone comparison](reports/excel/january_2025_zone_comparison.xlsx).

## Refresh from an existing project database

From the project root, with `urban_mobility` available to your PostgreSQL role:

```sh
# Postgres.app on macOS; omit if psql is already on PATH.
export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
python3 -m pip install -r requirements.txt
psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f sql/schema/restaurant_model.sql
psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f sql/views/q1_reporting.sql
psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f sql/validation/q1_quality.sql
python3 scripts/report_q1.py
```

The report script checks trip totals across months, hours, boroughs and endpoints; inspection totals across months, grades and boroughs; and mapped vs unmapped restaurants. It writes ten Q1 CSVs and two Excel workbooks. A Windows user can import those CSVs without installing PostgreSQL or running the refresh scripts.

## Rebuild the database from source snapshots

Install PostgreSQL, PostGIS (including `shp2pgsql`) and the Python dependencies. Raw files are excluded from version control. The project uses:

1. [TLC trip records and zone files](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page): place `yellow_tripdata_2025-01.parquet`, `yellow_tripdata_2025-02.parquet`, and `yellow_tripdata_2025-03.parquet` under `data/raw/yellow_taxi/`.
2. Place `taxi_zone_lookup.csv` under `data/raw/taxi_zones/` and extract the full shapefile (including sidecars) under `data/raw/taxi_zones/taxi_zones/`.
3. [DOHMH inspection results](https://data.cityofnewyork.us/d/rs6k-p7g6): the frozen local export is `data/raw/restaurant_inspections/DOHMH_New_York_City_Restaurant_Inspection_Results_20261204.csv`. A later live export is not an exact replacement. Validate source hashes against `docs/data_quality/source_sha256.txt` from the project root with `shasum -a 256 -c docs/data_quality/source_sha256.txt`.

On a **fresh database only**, run the following before the refresh commands above. The import scripts use transactions and refuse to overwrite existing staging tables.

```sh
createdb urban_mobility
bash scripts/loading/load_staging.sh
psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f sql/views/january_zone_comparison.sql
psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f scripts/loading/load_q1_taxi.sql
```
