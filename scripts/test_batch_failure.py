import uuid
from datetime import datetime, timezone

import psycopg

from import_data import DB_CONFIG, process_batch


run_id = uuid.uuid4().hex

test_batch = [
    (
        datetime(2020, 7, 12, 0, 0, tzinfo=timezone.utc),
        "rollback_test_device",
        0.003,
        75.0,
        True,
        0.005,
        False,
        0.01,
        20.0
    ),
    (
        datetime(2020, 7, 12, 0, 1, tzinfo=timezone.utc),
        "rollback_test_device",
        0.003,
        150.0,
        True,
        0.005,
        False,
        0.01,
        20.0
    )
]

print(f"Test run ID: {run_id}")

with psycopg.connect(**DB_CONFIG) as conn:
    try:
        process_batch(conn, test_batch, 1, run_id, 0)

    except psycopg.errors.CheckViolation as error:
        print(f"Expected database failure: {error}")

    else:
        raise AssertionError("Expected database failure did not occur")
