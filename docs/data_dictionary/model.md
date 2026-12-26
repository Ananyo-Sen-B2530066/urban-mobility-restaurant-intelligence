# Data dictionary and model decisions

| Relation | One row represents | Important fields |
|---|---|---|
| `staging.yellow_taxi_trip`, `staging.yellow_taxi_trip_2025_02`, `staging.yellow_taxi_trip_2025_03` | A record in the corresponding TLC file | Local pickup/drop-off timestamps; `pulocationid`, `dolocationid`; `trip_distance` in miles; `fare_amount`, `tip_amount` in USD; `payment_type=1` denotes card |
| `staging.restaurant_inspection` | One DOHMH source row, often one violation within an event | `camis` business ID; `inspection_date`, `inspection_type`; `score`, `grade`, `action`; violation attributes; WGS84 longitude and latitude |
| `staging.taxi_zone_lookup` | One lookup ID | `locationid`, `zone`, `borough`, `service_zone` |
| `staging.taxi_zone_boundary` | One zone polygon/multipolygon | `locationid`, `geom` in EPSG:2263; 263 shapes, versus 265 lookup IDs |
| `analysis.restaurant` | One observed CAMIS | Latest observed business name, cuisine and reported borough; deterministic tie-break by descriptive fields |
| `analysis.inspection_event` | One inferred inspection | Composite key `(camis, inspection_date, inspection_type)`; score, grade and action once per event; `source_rows` for reconciliation |
| `analysis.inspection_violation` | One source row with a violation code and a real inspection date | Composite event key, code, description and critical flag; no synthetic assumption that codes are globally unique |
| `analysis.q1_restaurant_zone` | One CAMIS inspected in Q1 | Nullable `locationid` and `mapping_status`; also provides the denominator for mapping quality |
| `analysis.q1_2025_taxi_trips` | One source-month-consistent Q1 pickup | Combines the three monthly sources; file membership and pickup timestamp must agree |
| `analysis.q1_inspections` | One Q1 inspection event | Event fields plus geographical borough or `Unmapped` |
| `analysis.q1_zone_comparison` | One lookup ID, including zero-count zones | Pickups, drop-offs, distinct inspected restaurants and their density per km² |

**Inspection key.** The export has no independent inspection-event identifier. Across the snapshot the composite key has no groups with conflicting non-null scores, grades or actions. That supports the grouping but cannot prove two otherwise indistinguishable visits never occurred. Exclude 4,147 placeholder rows dated 1900-01-01 from event/violation views and retain them in staging. No imputation of scores, grades or coordinates.

**Geography.** Use only coordinates observed on the quarter's inspection records. Ignore missing, zero or out-of-range pairs. Create a WGS84 point only if exactly one usable pair remains; transform to EPSG:2263 and use `ST_Covers`. Flag ambiguous and unmatched results rather than assigning to the nearest polygon. Compute km² using spheroidal area. Lookup IDs 264/265 are included in trip reconciliation but excluded from geographic rankings and density.

**SQL to output.** `sql/views/q1_reporting.sql` defines the measures. `scripts/report_q1.py` groups the inspection, trip and zone views separately before combining outputs. Counts are additive across mutually exclusive zones; distinct restaurant counts must not be summed across months or overlapping inspection categories. Fares are base fares, not total charges. Cash tips are not inferred.
