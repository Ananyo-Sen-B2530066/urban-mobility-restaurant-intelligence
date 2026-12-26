-- Run from the project root with psql -X -d urban_mobility -f scripts/loading/load_q1_taxi.sql
\set ON_ERROR_STOP on
BEGIN;
CREATE TABLE staging.yellow_taxi_trip_2025_02 (LIKE staging.yellow_taxi_trip);
CREATE TABLE staging.yellow_taxi_trip_2025_03 (LIKE staging.yellow_taxi_trip);
\copy staging.yellow_taxi_trip_2025_02 FROM PROGRAM 'python3 scripts/loading/stream_taxi.py data/raw/yellow_taxi/yellow_tripdata_2025-02.parquet' WITH (FORMAT csv)
\copy staging.yellow_taxi_trip_2025_03 FROM PROGRAM 'python3 scripts/loading/stream_taxi.py data/raw/yellow_taxi/yellow_tripdata_2025-03.parquet' WITH (FORMAT csv)

-- Use only pickups within the source file's stated month, as in the January pilot.
CREATE VIEW analysis.q1_2025_taxi_trips AS
SELECT * FROM staging.yellow_taxi_trip
WHERE tpep_pickup_datetime >= DATE '2025-01-01' AND tpep_pickup_datetime < DATE '2025-02-01'
UNION ALL
SELECT * FROM staging.yellow_taxi_trip_2025_02
WHERE tpep_pickup_datetime >= DATE '2025-02-01' AND tpep_pickup_datetime < DATE '2025-03-01'
UNION ALL
SELECT * FROM staging.yellow_taxi_trip_2025_03
WHERE tpep_pickup_datetime >= DATE '2025-03-01' AND tpep_pickup_datetime < DATE '2025-04-01';

DO $$
BEGIN
    IF (SELECT count(*) FROM staging.yellow_taxi_trip_2025_02) <> 3577543
       OR (SELECT count(*) FROM staging.yellow_taxi_trip_2025_03) <> 4145257
       OR (SELECT array_agg(n ORDER BY month) FROM (
            SELECT date_trunc('month', tpep_pickup_datetime) AS month, count(*) AS n
            FROM analysis.q1_2025_taxi_trips GROUP BY 1
       ) counts) IS DISTINCT FROM ARRAY[3475204, 3577512, 4145224]::bigint[] THEN
        RAISE EXCEPTION 'Taxi staging or monthly totals differ from the profiled Parquet sources';
    END IF;
END $$;
COMMIT;
