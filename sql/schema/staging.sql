CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE staging.taxi_zone_lookup (
    locationid integer PRIMARY KEY, borough text, zone text, service_zone text
);

CREATE TABLE staging.restaurant_inspection (
    camis text, dba text, boro text, building text, street text, zipcode text,
    phone text, cuisine_description text, inspection_date date, action text,
    violation_code text, violation_description text, critical_flag text,
    score integer, grade text, grade_date date, record_date date,
    inspection_type text, latitude double precision, longitude double precision,
    community_board text, council_district text, census_tract text,
    bin text, bbl text, nta text, location text
);

CREATE TABLE staging.yellow_taxi_trip (
    vendorid integer, tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp,
    passenger_count bigint, trip_distance double precision, ratecodeid bigint,
    store_and_fwd_flag text, pulocationid integer, dolocationid integer,
    payment_type bigint, fare_amount double precision, extra double precision,
    mta_tax double precision, tip_amount double precision, tolls_amount double precision,
    improvement_surcharge double precision, total_amount double precision,
    congestion_surcharge double precision, airport_fee double precision,
    cbd_congestion_fee double precision
);
