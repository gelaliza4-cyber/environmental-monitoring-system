from datetime import datetime, timedelta

from temperature_events import (
    classify_temperature,
    detect_temperature_events
)


def test_temperature_threshold():

    # 25°C is approximately 77°F
    assert classify_temperature(10, 77.0) == "normal"
    assert classify_temperature(10, 78.0) == "elevated"


def test_two_consecutive_elevated_windows():

    start = datetime(2026, 1, 1, 12, 0)

    summaries = [
        ("device_1", start, 10, 78.0),
        ("device_1", start + timedelta(minutes=5), 10, 79.0)
    ]

    events = detect_temperature_events(summaries)

    assert len(events) == 1
    assert events[0][1] == 77.0
    assert events[0][2] == start
    assert events[0][3] is None


if __name__ == "__main__":
    test_temperature_threshold()
    test_two_consecutive_elevated_windows()

    print("Temperature threshold tests passed.")
