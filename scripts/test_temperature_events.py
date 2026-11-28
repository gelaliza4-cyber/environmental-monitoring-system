import psycopg

from import_data import DB_CONFIG
from temperature_events import detect_temperature_events


with psycopg.connect(**DB_CONFIG) as conn:
    with conn.cursor() as cur:

        # Retrieve historical monitoring summaries
        cur.execute(
            """
            SELECT
                device,
                window_start,
                temperature_reading_count,
                avg_temperature
            FROM monitoring_summaries
            ORDER BY device, window_start
            """
        )

        summaries = cur.fetchall()

        # Retrieve previously stored temperature events
        cur.execute(
            """
            SELECT
                device,
                threshold_value,
                started_at,
                ended_at
            FROM threshold_events
            WHERE measurement_type = 'temperature'
            """
        )

        stored_events = cur.fetchall()


# Detect events using the Python implementation
detected_events = detect_temperature_events(summaries)

# Verify that no temperature events are detected in the historical dataset
assert len(detected_events) == 0, (
    "Unexpected temperature events detected in historical data"
)

closed_events = sum(
    event[3] is not None
    for event in detected_events
)

open_events = sum(
    event[3] is None
    for event in detected_events
)

print(f"Monitoring summaries evaluated: {len(summaries)}")
print(f"Temperature events detected: {len(detected_events)}")
print(f"Closed events: {closed_events}")
print(f"Open events: {open_events}")

# Compare Python results with the stored database results
assert len(detected_events) == len(stored_events), (
    "The number of detected events does not match"
)

assert set(detected_events) == set(stored_events), (
    "Detected events differ from stored events"
)

print("Temperature event verification passed.")
print("Python and database results match exactly.")