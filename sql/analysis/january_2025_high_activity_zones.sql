WITH zones AS (
    SELECT locationid, zone, borough, pickups, inspected_restaurants
    FROM analysis.january_2025_zone_summary
    WHERE locationid NOT IN (264, 265)  -- No geographic boundary
),
cutoffs AS (
    SELECT
        percentile_disc(0.75) WITHIN GROUP (ORDER BY pickups) AS pickup_cutoff,
        percentile_disc(0.75) WITHIN GROUP (ORDER BY inspected_restaurants) AS restaurant_cutoff
    FROM zones
)
SELECT z.zone, z.borough, z.pickups, z.inspected_restaurants
FROM zones AS z
CROSS JOIN cutoffs AS c
WHERE z.pickups >= c.pickup_cutoff
  AND z.inspected_restaurants >= c.restaurant_cutoff
ORDER BY z.pickups DESC, z.locationid;
