from datetime import timedelta


# 25°C expressed in Fahrenheit
TEMPERATURE_THRESHOLD = 77.0
MIN_TEMPERATURE_READINGS = 10
WINDOW_DURATION = timedelta(minutes=5)


def classify_temperature(reading_count, average_temperature):

    if (
        reading_count is None
        or reading_count < MIN_TEMPERATURE_READINGS
        or average_temperature is None
    ):
        return "unknown"

    if average_temperature > TEMPERATURE_THRESHOLD:
        return "elevated"

    return "normal"


def detect_temperature_events(summaries):

    events = []
    device_states = {}

    for device, window_start, reading_count, avg_temp in summaries:

        status = classify_temperature(
            reading_count,
            avg_temp
        )

        if device not in device_states:
            device_states[device] = {
                "previous_window": None,
                "previous_status": None,
                "event_start": None
            }

        state = device_states[device]

        previous_window = state["previous_window"]

        consecutive = (
            previous_window is not None
            and window_start - previous_window == WINDOW_DURATION
        )

        # Close an active event when temperature returns to normal
        if status == "normal":

            if state["event_start"] is not None:
                events.append((
                    device,
                    TEMPERATURE_THRESHOLD,
                    state["event_start"],
                    window_start
                ))

                state["event_start"] = None

        # Confirm an event after two consecutive elevated windows
        elif status == "elevated":

            if (
                state["event_start"] is None
                and consecutive
                and state["previous_status"] == "elevated"
            ):
                state["event_start"] = previous_window

        # Unknown windows cannot confirm or close an event

        state["previous_window"] = window_start
        state["previous_status"] = status

    # Preserve events that remain open at the end of the dataset
    for device, state in device_states.items():

        if state["event_start"] is not None:
            events.append((
                device,
                TEMPERATURE_THRESHOLD,
                state["event_start"],
                None
            ))

    return events


def save_temperature_events(conn):

    with conn.cursor() as cur:

        # Retrieve monitoring summaries in chronological order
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

        # Detect temperature events
        events = detect_temperature_events(summaries)

        changed_count = 0

        # Store closed events before open events
        events.sort(key=lambda event: event[3] is None)

        for device, threshold, started_at, ended_at in events:

            cur.execute(
                """
                INSERT INTO threshold_events (
                    device,
                    measurement_type,
                    threshold_value,
                    started_at,
                    ended_at
                )
                VALUES (%s, 'temperature', %s, %s, %s)

                ON CONFLICT (
                    device,
                    measurement_type,
                    started_at
                )
                DO UPDATE SET
                    ended_at = EXCLUDED.ended_at

                WHERE threshold_events.ended_at IS NULL
                  AND EXCLUDED.ended_at IS NOT NULL
                """,
                (
                    device,
                    threshold,
                    started_at,
                    ended_at
                )
            )

            changed_count += cur.rowcount

    return len(events), changed_count
