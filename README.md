# NYC Urban Mobility & Restaurant Intelligence

A Q1 2025 analysis of NYC yellow taxis and restaurant inspection coverage, built with PostgreSQL 18, PostGIS, Python and Excel.

- **Read:** [final findings](reports/final/q1_findings.md)
- **Explore:** [standalone dashboard](reports/q1_dashboard.html) — download/open locally in a browser; no server, Windows installation or internet connection required.
- **Preview:** [dashboard screenshot](reports/final/dashboard_preview.png).
- **Power BI:** [four-page project](reports/power_bi/UrbanMobility.pbip). Keep its `.Report` and `.SemanticModel` folders beside the `.pbip` file. On a Windows machine with a current Power BI Desktop version supporting PBIP/PBIR, open the project and refresh to load its embedded Q1 aggregate snapshot. No database credentials or Mac file paths are embedded. Desktop rendering and `.pbix` export have not been tested on this Mac.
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
python3 scripts/power_bi_project.py
```

The report script checks trip totals across months, hours, boroughs and endpoints; inspection totals across months, grades and boroughs; and mapped vs unmapped restaurants. It writes the ten Q1 CSVs, two workbooks and four-tab dashboard from the same SQL results. The Power BI project generator uses the reconciled aggregate CSVs to build portable import tables, DAX measures and four report pages. Its pages use separate aggregate tables to avoid accidental cross-grain joins. A refresh in Desktop loads the embedded snapshot; rerun both scripts to update it from PostgreSQL.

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
