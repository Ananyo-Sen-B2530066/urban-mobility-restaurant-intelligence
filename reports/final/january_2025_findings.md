# January 2025: yellow taxi pickups and restaurant inspections

Of New York City's 263 geographic taxi zones, **35 met or exceeded the 75th percentile on both measures**: at least 2,766 yellow taxi pickups and at least 10 distinct restaurants inspected in January. Of those 35 zones, 30 were in Manhattan, three in Brooklyn, and two in Queens.

| Qualifying zone | Yellow taxi pickups | Distinct restaurants inspected |
|---|---:|---:|
| Midtown Center, Manhattan | 169,977 | 13 |
| Astoria, Queens | 3,192 | 28 |

Midtown Center had the most pickups among the qualifying zones, while Astoria had more than twice as many inspected restaurants as Midtown Center. A zone could therefore meet both thresholds with quite different levels of taxi activity and inspection coverage.

**Method.** Pickups are grouped by pickup zone. Each restaurant inspected in January is counted once in its mapped zone, even if it had several violation records. Of 1,878 distinct restaurants inspected, 1,864 could be mapped; 14 lacked usable coordinates. Each threshold was calculated separately across all 263 geographic zones, including zones with zero counts. The two lookup entries without boundaries were excluded.

The restaurant measure describes inspection coverage, not the total number of restaurants operating in a zone. The datasets do not identify where taxi passengers went after their trips.

[SQL query](../../sql/analysis/january_2025_high_activity_zones.sql) · [35 qualifying zones (CSV)](../../data/exports/january_2025_high_activity_zones.csv) · [All geographic zones and scatter plot (Excel)](../excel/january_2025_zone_comparison.xlsx)
