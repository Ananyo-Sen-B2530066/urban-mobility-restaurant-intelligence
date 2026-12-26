BEGIN;
CREATE OR REPLACE VIEW analysis.q1_transport_month AS
SELECT date_trunc('month',tpep_pickup_datetime)::date AS month, count(*) AS pickups,
       round(avg(trip_distance) FILTER (WHERE trip_distance>0)::numeric,2) AS mean_positive_miles,
       round(avg(extract(epoch FROM tpep_dropoff_datetime-tpep_pickup_datetime)/60)
             FILTER (WHERE tpep_dropoff_datetime>tpep_pickup_datetime),2) AS mean_positive_minutes,
       round(avg(fare_amount) FILTER (WHERE fare_amount>=0)::numeric,2) AS mean_nonnegative_fare_usd,
       round(avg(tip_amount) FILTER (WHERE payment_type=1 AND tip_amount>=0)::numeric,2) AS mean_card_tip_usd
FROM analysis.q1_2025_taxi_trips GROUP BY 1;

CREATE OR REPLACE VIEW analysis.q1_hour_profile AS
WITH daily AS (
    SELECT tpep_pickup_datetime::date AS day, extract(hour FROM tpep_pickup_datetime)::int AS hour,
           count(*) AS pickups FROM analysis.q1_2025_taxi_trips GROUP BY 1,2
)
SELECT CASE WHEN extract(isodow FROM day)>5 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       hour,sum(pickups)::bigint AS pickups,
       round(sum(pickups)::numeric / CASE WHEN extract(isodow FROM day)>5 THEN 26 ELSE 64 END,1) AS mean_per_day
FROM daily GROUP BY 1,2,extract(isodow FROM day)>5;

CREATE OR REPLACE VIEW analysis.q1_zone_comparison AS
WITH trips AS (
    SELECT pulocationid,dolocationid FROM analysis.q1_2025_taxi_trips
), pickups AS (SELECT pulocationid,count(*) AS n FROM trips GROUP BY 1),
dropoffs AS (SELECT dolocationid,count(*) AS n FROM trips GROUP BY 1),
restaurants AS (SELECT locationid,count(*) AS n FROM analysis.q1_restaurant_zone GROUP BY 1)
SELECT z.locationid,z.zone,z.borough,coalesce(p.n,0) AS pickups,coalesce(d.n,0) AS dropoffs,
       coalesce(r.n,0) AS inspected_restaurants,
       round((coalesce(r.n,0)/nullif(ST_Area(ST_Transform(b.geom,4326)::geography)/1e6,0))::numeric,2)
           AS inspected_restaurants_per_km2
FROM staging.taxi_zone_lookup z LEFT JOIN pickups p ON p.pulocationid=z.locationid
LEFT JOIN dropoffs d ON d.dolocationid=z.locationid LEFT JOIN restaurants r ON r.locationid=z.locationid
LEFT JOIN staging.taxi_zone_boundary b ON b.locationid=z.locationid;

CREATE OR REPLACE VIEW analysis.q1_inspections AS
SELECT e.*, coalesce(z.borough,'Unmapped') AS borough
FROM analysis.inspection_event e JOIN analysis.q1_restaurant_zone m USING (camis)
LEFT JOIN staging.taxi_zone_lookup z USING (locationid)
WHERE inspection_date >= DATE '2025-01-01' AND inspection_date < DATE '2025-04-01';
COMMIT;
