-- Rebuildable views over the frozen source snapshot; no raw rows are modified.
BEGIN;
CREATE OR REPLACE VIEW analysis.restaurant AS
SELECT DISTINCT ON (camis) camis, dba, cuisine_description, boro
FROM staging.restaurant_inspection
ORDER BY camis, inspection_date DESC, dba, cuisine_description, boro;

CREATE OR REPLACE VIEW analysis.inspection_event AS
SELECT camis, inspection_date, inspection_type, max(score) AS score, max(grade) AS grade,
       max(action) AS action, count(*) AS source_rows
FROM staging.restaurant_inspection
WHERE inspection_date > DATE '1900-01-01'
GROUP BY camis, inspection_date, inspection_type;

CREATE OR REPLACE VIEW analysis.inspection_violation AS
SELECT camis, inspection_date, inspection_type, violation_code, violation_description, critical_flag
FROM staging.restaurant_inspection
WHERE inspection_date > DATE '1900-01-01' AND violation_code IS NOT NULL;

CREATE OR REPLACE VIEW analysis.q1_restaurant_zone AS
WITH locations AS (
    SELECT DISTINCT camis, longitude, latitude,
        longitude BETWEEN -180 AND 180 AND latitude BETWEEN -90 AND 90
        AND longitude <> 0 AND latitude <> 0 AS usable
    FROM staging.restaurant_inspection
    WHERE inspection_date >= DATE '2025-01-01' AND inspection_date < DATE '2025-04-01'
), points AS (
    SELECT camis, count(*) FILTER (WHERE usable) AS pairs,
        CASE WHEN count(*) FILTER (WHERE usable) = 1 THEN
          ST_Transform(ST_SetSRID(ST_MakePoint(min(longitude) FILTER (WHERE usable),
                                               min(latitude) FILTER (WHERE usable)),4326),2263)
        END AS geom
    FROM locations GROUP BY camis
)
SELECT p.camis, CASE WHEN count(b.locationid)=1 THEN min(b.locationid) END AS locationid,
       CASE WHEN pairs=0 THEN 'missing or invalid coordinates'
            WHEN pairs>1 THEN 'conflicting coordinates'
            WHEN count(b.locationid)=0 THEN 'outside boundaries'
            WHEN count(b.locationid)>1 THEN 'multiple boundaries'
            ELSE 'mapped' END AS mapping_status
FROM points p LEFT JOIN staging.taxi_zone_boundary b ON ST_Covers(b.geom,p.geom)
GROUP BY p.camis,pairs;
COMMIT;
