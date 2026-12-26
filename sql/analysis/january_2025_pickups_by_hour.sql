SELECT
    EXTRACT(HOUR FROM tpep_pickup_datetime)::int AS pickup_hour,
    COUNT(*) AS pickups
FROM staging.yellow_taxi_trip
WHERE tpep_pickup_datetime >= DATE '2025-01-01'
  AND tpep_pickup_datetime <  DATE '2025-02-01'
GROUP BY pickup_hour
ORDER BY pickups DESC, pickup_hour;
