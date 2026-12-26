BEGIN;
CREATE SCHEMA IF NOT EXISTS analysis;

CREATE OR REPLACE VIEW analysis.january_2025_restaurant_zone AS
WITH locations AS (
    SELECT DISTINCT camis, longitude, latitude,
           (longitude BETWEEN -180 AND 180 AND longitude <> 0
            AND latitude BETWEEN -90 AND 90 AND latitude <> 0) AS usable
    FROM staging.restaurant_inspection
    WHERE inspection_date >= DATE '2025-01-01' AND inspection_date < DATE '2025-02-01'
), restaurants AS (
    SELECT camis, count(*) FILTER (WHERE usable) AS coordinate_pairs,
           min(longitude) FILTER (WHERE usable) AS longitude,
           min(latitude) FILTER (WHERE usable) AS latitude
    FROM locations GROUP BY camis
), points AS (
    SELECT camis, coordinate_pairs,
           CASE WHEN coordinate_pairs = 1 THEN
               ST_Transform(ST_SetSRID(ST_MakePoint(longitude, latitude), 4326), 2263)
           END AS geom
    FROM restaurants
)
SELECT p.camis, p.coordinate_pairs,
       CASE WHEN count(b.locationid) = 1 THEN min(b.locationid) END AS locationid,
       CASE WHEN p.coordinate_pairs = 0 THEN 'no usable coordinates'
            WHEN p.coordinate_pairs > 1 THEN 'conflicting coordinates'
            WHEN count(b.locationid) = 0 THEN 'outside zone boundaries'
            WHEN count(b.locationid) > 1 THEN 'multiple matching zones'
            ELSE 'mapped' END AS mapping_status
FROM points p LEFT JOIN staging.taxi_zone_boundary b ON ST_Covers(b.geom, p.geom)
GROUP BY p.camis, p.coordinate_pairs;

-- Both trip counts use the January pickup cohort, including trips ending in February.
CREATE OR REPLACE VIEW analysis.january_2025_zone_summary AS
WITH trips AS (
    SELECT pulocationid, dolocationid FROM staging.yellow_taxi_trip
    WHERE tpep_pickup_datetime >= DATE '2025-01-01' AND tpep_pickup_datetime < DATE '2025-02-01'
), pickups AS (
    SELECT pulocationid, count(*) AS pickups FROM trips GROUP BY pulocationid
), dropoffs AS (
    SELECT dolocationid, count(*) AS dropoffs FROM trips GROUP BY dolocationid
), restaurants AS (
    SELECT locationid, count(*) AS inspected_restaurants
    FROM analysis.january_2025_restaurant_zone WHERE mapping_status = 'mapped'
    GROUP BY locationid
)
SELECT z.locationid, z.zone, z.borough, coalesce(p.pickups, 0) AS pickups,
       coalesce(d.dropoffs, 0) AS dropoffs, coalesce(r.inspected_restaurants, 0) AS inspected_restaurants
FROM staging.taxi_zone_lookup z
LEFT JOIN pickups p ON z.locationid = p.pulocationid
LEFT JOIN dropoffs d ON z.locationid = d.dolocationid
LEFT JOIN restaurants r ON z.locationid = r.locationid;
COMMIT;
