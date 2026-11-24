
import uuid
from datetime import datetime, timezone

import psycopg

from import_data import DB_CONFIG, process_batch


run_id = uuid.uuid4().hex

test_batch = [
    (
        datetime.fromtimestamp(
            1594512094.735568, tz=timezone.utc
        ),
        "00:0f:00:70:91:0a",
        0.0028400886071015706,
        76.0,
        False,
        0.005114383400977071,
        False,
        0.013274836704851536,
        19.700000762939453
    ),
    (
        datetime.fromtimestamp(
            1594512106.869076, tz=timezone.utc
        ),
        "00:0f:00:70:91:0a",
        0.0029381156266604295,
        76.0,
        False,
        0.005241481841731117,
        False,
        0.013627521132019194,
        19.700000762939453
    )
]

print(f"Recovery test run ID: {run_id}")

with psycopg.connect(**DB_CONFIG) as conn:
    inserted_count = process_batch(
        conn, test_batch, 1, run_id, 0
    )

    skipped_count = len(test_batch) - inserted_count

    assert inserted_count == 0, "Unexpected new measurements"
    assert skipped_count == 2, "Incorrect duplicate count"

    print("Recovery test passed.")
    print(f"Records processed: {len(test_batch)}")
    print(f"Records inserted: {inserted_count}")
    print(f"Duplicate records skipped: {skipped_count}")
