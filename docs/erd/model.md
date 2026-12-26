# Reporting model

Logical relationships below are implemented as PostgreSQL views over immutable staging imports. The diagram does not imply physical foreign keys in the source files.

```mermaid
erDiagram
    RESTAURANT ||--o{ INSPECTION_EVENT : receives
    INSPECTION_EVENT ||--o{ INSPECTION_VIOLATION : records
    RESTAURANT ||--o| Q1_RESTAURANT_ZONE : inspected_in_quarter
    TAXI_ZONE_LOOKUP o|--o{ Q1_RESTAURANT_ZONE : mapped_to
    TAXI_ZONE_LOOKUP ||--o| TAXI_ZONE_BOUNDARY : has
    TAXI_ZONE_LOOKUP ||--o{ Q1_TAXI_TRIP : pickup_zone
    TAXI_ZONE_LOOKUP ||--o{ Q1_TAXI_TRIP : dropoff_zone
```

Restaurant → inspection uses `camis`. Inspection → violation uses `(camis, inspection_date, inspection_type)`. Geography uses `locationid`. No direct join is made between individual trips and inspection events.
