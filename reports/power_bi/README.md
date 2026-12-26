# Build the dashboard in Power BI Desktop on Windows

1. Clone the repository or download and extract its ZIP on Windows. The prepared CSVs are in `data/exports/q1/`; no database connection is needed.
2. In a blank Power BI Desktop report, choose **Home → Get data → Text/CSV**. Start with `zones.csv`, then import other files separately as needed. Do not combine the folder into one table: the files describe different levels of detail.
3. In **Transform data**, set counts to *Whole number*, `month` to *Date*, averages and density to *Decimal number*, and violation codes to *Text*. Keep `locationid` as an identifier with **Don't summarize**.
4. For a first check, create cards summing `zones[pickups]` and `zones[inspected_restaurants]`. With no filters these should show **11,197,940** and **4,955**. There were **5,003** inspected restaurants in total; `mapping.csv` accounts for the 48 that could not be placed in a zone.
5. Save your own report in this folder, for example as `UrbanMobility.pbix`.

| Analysis | Prepared files |
|---|---|
| Monthly trips, peak hours, pickup boroughs | `transport_months.csv`, `hour_profile.csv`, `borough_trips.csv` |
| Zone comparisons and inspected restaurants per km² | `zones.csv`, `mapping.csv` |
| Inspection events, cuisines, grades and violations | `inspection_months.csv`, `borough_inspections.csv`, `cuisines.csv`, `grades.csv`, `violations.csv` |

These are aggregate snapshots. For a zone chart or borough slicer, use the fields in `zones` together. Do not directly join the aggregate tables by borough or month: that can repeat counts. Keep geographic rankings to IDs 1–263; keep IDs 264 and 265 for citywide trip reconciliation. Label restaurant counts **distinct restaurants inspected in Q1**, not total operating restaurants.
