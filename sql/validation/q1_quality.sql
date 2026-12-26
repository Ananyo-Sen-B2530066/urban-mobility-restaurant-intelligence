-- Run using psql -X -v ON_ERROR_STOP=1 -d urban_mobility -f sql/validation/q1_quality.sql
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM staging.restaurant_inspection WHERE inspection_date > DATE '1900-01-01'
        GROUP BY camis, inspection_date, inspection_type
        HAVING camis IS NULL OR inspection_type IS NULL OR count(DISTINCT score)>1
            OR count(DISTINCT grade)>1 OR count(DISTINCT action)>1
    ) THEN RAISE EXCEPTION 'Inspect the candidate event key before aggregating'; END IF;
    IF (SELECT sum(source_rows) FROM analysis.inspection_event) IS DISTINCT FROM
       (SELECT count(*) FROM staging.restaurant_inspection WHERE inspection_date > DATE '1900-01-01')
       THEN RAISE EXCEPTION 'Event source rows do not reconcile'; END IF;
    IF EXISTS (
        SELECT camis,inspection_date,inspection_type FROM analysis.inspection_violation
        EXCEPT
        SELECT camis,inspection_date,inspection_type FROM analysis.inspection_event
    ) THEN RAISE EXCEPTION 'Orphan violation'; END IF;
END $$;

SELECT count(*) FILTER (WHERE trip_distance>1000) AS above_1000_miles,
       max(trip_distance) AS maximum_miles,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY trip_distance)
           FILTER (WHERE trip_distance>0) AS median_positive_miles,
       count(*) FILTER (WHERE tpep_dropoff_datetime<=tpep_pickup_datetime) AS nonpositive_duration
FROM analysis.q1_2025_taxi_trips;
