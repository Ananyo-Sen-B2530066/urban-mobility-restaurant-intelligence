"""Stream a taxi source as CSV for PostgreSQL COPY without a disk extract."""
import sys

import pyarrow.csv as csv
import pyarrow.parquet as parquet

source = parquet.ParquetFile(sys.argv[1] if len(sys.argv) > 1 else
                             "data/raw/yellow_taxi/yellow_tripdata_2025-01.parquet")
for batch in source.iter_batches(batch_size=65_536):
    csv.write_csv(batch, sys.stdout.buffer, write_options=csv.WriteOptions(include_header=False))
