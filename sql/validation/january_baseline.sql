WITH trips AS (
    SELECT count(*) AS trip_rows,
           count(*) FILTER (WHERE tpep_pickup_datetime >= DATE '2025-01-01'
                              AND tpep_pickup_datetime < DATE '2025-02-01') AS january_trips
    FROM staging.yellow_taxi_trip
), inspections AS (
    SELECT count(*) AS inspection_rows,
           count(DISTINCT camis) FILTER (WHERE inspection_date >= DATE '2025-01-01'
                                           AND inspection_date < DATE '2025-02-01') AS january_restaurants
    FROM staging.restaurant_inspection
)
SELECT *, (trip_rows, january_trips, inspection_rows, january_restaurants)
        = (3475226, 3475204, 294597, 1878) AS matches_source
FROM trips CROSS JOIN inspections
\gset
\echo Trips: :trip_rows (January: :january_trips)
\echo Inspection rows: :inspection_rows (distinct January restaurants: :january_restaurants)
\if :matches_source
\else
DO $$ BEGIN RAISE EXCEPTION 'Staging totals differ from the January pilot baseline'; END $$;
\endif

SELECT ST_SRID(geom) AS srid, count(*) AS boundary_features,
       count(DISTINCT locationid) AS distinct_boundary_ids
FROM staging.taxi_zone_boundary GROUP BY ST_SRID(geom);

SELECT l.locationid, l.borough, l.zone
FROM staging.taxi_zone_lookup l
WHERE NOT EXISTS (SELECT 1 FROM staging.taxi_zone_boundary b WHERE b.locationid = l.locationid)
ORDER BY l.locationid;
