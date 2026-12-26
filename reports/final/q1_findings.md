# Where NYC yellow taxi activity and restaurant inspections overlapped

**January–March 2025.** Manhattan accounted for 9,827,037 of 11,197,940 yellow taxi pickups (87.8%). The zone with the most pickups was Midtown Center (513,558), while the highest density of inspected restaurants was at Penn Station/Madison Sq West (94 restaurants; 270.36 per km²). Those are different measures: JFK Airport recorded 433,500 pickups and no restaurants mapped from the quarter's inspection records. A zero does not imply that no restaurants operated there.

## Transportation

| Pickup month | Trips | Average positive duration, minutes | Average nonnegative base fare | Average nonnegative card tip |
|---|---:|---:|---:|---:|
| January | 3,475,204 | 15.04 | $18.32 | $4.11 |
| February | 3,577,512 | 15.43 | $18.16 | $4.07 |
| March | 4,145,224 | 16.08 | $19.28 | $4.26 |

The busiest pickup hour was 6–7 p.m. on both weekdays and weekends: 9,746 pickups per weekday versus 8,442 per weekend day in that hour. These are daily averages over 64 weekdays and 26 weekend days, not comparisons of unequal monthly totals. March had more trips and a higher mean fare than either preceding month; these observations alone do not explain the change.

The median positive trip distance was **1.78 miles**. The source includes 422 distances above 1,000 miles, with a maximum of 320,136.29. The transportation workbook retains the requested positive-distance means for audit, but they are outlier-sensitive; the median is the better description of a typical trip. Duration means exclude 29,495 trips with nonpositive duration. These metric-specific exclusions do not remove trips from pickup counts.

## Restaurant inspections

There were **6,066 inspection events across 5,003 distinct restaurant IDs**. Of these restaurants, 4,955 mapped uniquely to a taxi zone (99.0%); 45 had missing or invalid coordinates and 3 were outside the boundaries. All 48 remain in the inspection analysis. Only the 4,955 mapped restaurants contribute to geographic density.

| Inspection month | Events | With a score | Mean recorded score |
|---|---:|---:|---:|
| January | 2,196 | 1,904 | 17.25 |
| February | 1,844 | 1,650 | 16.08 |
| March | 2,026 | 1,715 | 19.94 |

Of all events, 2,915 had grade A and 2,477 had no recorded grade. A missing grade is not a failing grade. Of 18,511 recorded violation rows, 9,648 were marked critical. The most common code was **10F**, concerning non-food-contact surfaces or equipment (2,716 rows). These are violation records, not 2,716 distinct restaurants.

American (734), Chinese (447), and Coffee/Tea (404) were the three most frequent cuisine labels among inspected restaurants. Cuisine is taken from the latest observed descriptive record in the source snapshot, not a reconstructed Q1 business registry.

## Interpretation

Pickup and drop-off counts describe the same yellow taxi trips, grouped by their respective endpoints. Restaurant counts refer to distinct businesses inspected **during this quarter**, not all active restaurants. Density divides that count by the full taxi-zone polygon area. Zone overlap is descriptive; neither passenger destinations after a trip nor restaurant revenue is observed.

Explore the [transportation workbook](../excel/q1_transportation.xlsx), [restaurant workbook](../excel/q1_restaurants.xlsx), or [underlying tables](../../data/exports/q1/). To build the dashboard on Windows, use the [Power BI import guide](../power_bi/README.md).
