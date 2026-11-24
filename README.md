
# Environmental Monitoring System

## Project Overview

This project uses Python and PostgreSQL to collect, validate, store, and analyze environmental sensor data. The goal is to simulate a municipal environmental monitoring system in which environmental officers can identify unusual environmental conditions, while system administrators can monitor data quality, processing completeness, and unsuccessful processing attempts.

The system uses historical sensor data to simulate monitoring in consecutive five-minute intervals rather than collecting measurements from live sensors.

## Dataset

**Source:** [Environmental Sensor Telemetry Data - Kaggle](https://www.kaggle.com/datasets/garystafford/environmental-sensor-data-132k)

**License:** CC0: Public Domain

The dataset contains 405,184 records from three devices, including:

- Timestamp
- Device identifier
- Temperature
- Humidity
- Carbon monoxide (CO)
- Liquefied petroleum gas (LPG)
- Smoke
- Light
- Motion

After excluding 13 duplicate device/timestamp combinations, 405,171 unique measurements were stored in PostgreSQL.

The original dataset is not included in the GitHub repository. Download the dataset from Kaggle and place the CSV file in the following location:

`data/iot_telemetry_data.csv`

## Tools Used

- **Python:** Performs data validation, batch processing, monitoring, threshold-event detection, and recovery.
- **PostgreSQL 17:** Stores measurements, monitoring summaries, processing records, device information, and threshold events.
- **SQL:** Supports data aggregation, data quality analysis, and monitoring completeness reporting.
- **Docker Compose:** Provides a reproducible environment for the database and Python processing scripts.
- **Git and GitHub:** Support version control and project documentation.

## System Architecture

The system consists of the following processing stages:

1. Historical CSV dataset
2. Python data validation and batch processing
3. PostgreSQL measurement storage
4. Five-minute monitoring summary generation
5. Temperature threshold-event detection
6. Data quality and processing completeness reporting
7. Manual recovery of unsuccessful monitoring windows

## Database Structure

The database contains five main tables:

| Table | Purpose |
|---|---|
| measurements | Stores individual environmental sensor measurements. |
| devices | Stores registered devices and their estimated measurement intervals. |
| processing_batches | Records import and monitoring processing attempts, statuses, counts, and error messages. |
| monitoring_summaries | Stores aggregated environmental measurements for each device and five-minute window. |
| threshold_events | Stores detected temperature events, including their start and end times. |

Database constraints and unique indexes are used to prevent duplicate records and maintain data integrity.

The database structure and device registrations are automatically initialized when a new PostgreSQL database is created.

## Installation and Configuration

### Prerequisites

- Docker Desktop
- Git
- The original Kaggle dataset

### Setup

1. Clone the GitHub repository or download the project files.
2. Download the dataset from Kaggle.
3. Place the CSV file in `data/iot_telemetry_data.csv`.
4. Open PowerShell in the project folder.
5. Create a local environment configuration file:

```powershell
Copy-Item .env.example .env
```

6. Open `.env` and replace the placeholder password with a password of your choice.
7. Start Docker Desktop.
8. Start the PostgreSQL database:

```powershell
docker compose up -d database
```

The `.env` file is excluded from Git and should not be uploaded to the repository.

## Data Ingestion

Execute the data importer:

```powershell
docker compose run --build --rm importer python scripts/import_data.py
```

The importer processes the CSV dataset in batches of 1,000 records.

Before insertion, records are validated to identify invalid timestamps, device identifiers, numerical values, Boolean values, and humidity measurements outside the accepted range.

Invalid records are rejected, while duplicate device/timestamp combinations are skipped.

Each processing batch is recorded with a status of `running`, `success`, or `failed`. If a database error occurs during batch processing, the transaction is rolled back and the error is recorded.

To verify the number of stored measurements:

```powershell
docker compose exec database psql -U envuser -d environmental_db -c "SELECT COUNT(*) FROM measurements;"
```

## Sensor Data Quality

The measurement intervals of the three devices were analyzed using the timestamps of consecutive measurements.

| Device | Average interval | Estimated expected interval |
|---|---:|---:|
| 00:0f:00:70:91:0a | 6.18 seconds | 6 seconds |
| 1c:bf:ce:15:ec:4d | 6.53 seconds | 7 seconds |
| b8:27:eb:bf:9d:51 | 3.69 seconds | 4 seconds |

The expected intervals are empirical estimates derived from the historical dataset rather than manufacturer-defined reporting frequencies.

Measurement gaps exceeding 30 seconds are identified for further investigation.

To execute the data quality summary:

```powershell
Get-Content -Raw .\sql\data_quality_summary.sql | docker compose exec -T database psql -U envuser -d environmental_db
```

To identify measurement gaps:

```powershell
Get-Content -Raw .\sql\check_sensor_gaps.sql | docker compose exec -T database psql -U envuser -d environmental_db
```

## Historical Monitoring Pipeline

Execute the monitoring pipeline:

```powershell
docker compose run --rm importer python scripts/process_monitoring.py
```

The historical monitoring period is divided into consecutive five-minute windows.

For each device and window, the system calculates and stores:

- Total number of measurements
- Number of valid temperature readings
- Average temperature
- Average humidity
- Average carbon monoxide concentration

Each monitoring window is recorded as a separate processing batch.

Unique device/window combinations prevent duplicate monitoring summaries during repeated execution.

## Temperature Threshold Events

Temperature events are detected using the following rules:

- The average temperature must exceed 25 degrees Celsius.
- At least 10 valid temperature readings must be available within a five-minute window.
- Two consecutive elevated windows are required to confirm an event.
- Consecutive elevated conditions are grouped into a single event.
- An active event is closed when a valid window returns to a normal temperature.
- Windows with insufficient temperature readings are classified as unknown and do not independently close an active event.

Detected events are stored in the `threshold_events` table.

The temperature threshold and minimum reading count are illustrative monitoring parameters used for this prototype.

To view the detected events:

```powershell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device, threshold_value, started_at, ended_at FROM threshold_events ORDER BY device, started_at;"
```

## Monitoring Completeness

Each execution of the monitoring pipeline generates a unique monitoring run ID.

The system compares the expected historical monitoring windows with the processing records associated with the selected run.

Monitoring windows are classified as:

- **Successful:** At least one successful processing attempt exists.
- **Failed:** A failed attempt exists without a successful or unfinished attempt.
- **Unfinished:** A running attempt exists without a successful attempt.
- **Missing:** No processing attempt exists for the expected window.

To check monitoring completeness, replace `YOUR_RUN_ID` with the monitoring run ID displayed in the terminal:

```powershell
Get-Content -Raw .\sql\check_monitoring_completeness.sql | docker compose exec -T database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID
```

To identify unsuccessful or missing windows:

```powershell
Get-Content -Raw .\sql\check_incomplete_windows.sql | docker compose exec -T database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID
```

The second query displays the first 20 incomplete windows.

Monitoring completeness refers to the processing of expected five-minute windows and is separate from the completeness of individual sensor measurements.

## Monitoring Window Recovery

An administrator can manually recover a failed or previously unprocessed monitoring window.

```powershell
docker compose run --rm importer python scripts/recover_monitoring_window.py YOUR_RUN_ID "2020-07-12T00:00:00+00:00"
```

Replace the monitoring run ID and timestamp with the corresponding values for the window that requires recovery.

The recovery script:

- Validates the monitoring run ID.
- Requires a timestamp containing a timezone.
- Verifies five-minute window alignment.
- Verifies that the window is within the historical monitoring period.
- Prevents unnecessary recovery of already successful windows.
- Records the recovery attempt under the original monitoring run.
- Preserves previous failure records.
- Prevents duplicate monitoring summaries.

After recovery, the monitoring completeness report can be executed again to verify the updated processing status.

The recovery script restores individual monitoring summaries. Temperature-event evaluation is performed separately as part of the complete monitoring pipeline.

## Testing and Validation

The system was tested using normal processing, invalid input, simulated database failures, recovery attempts, and repeated execution.

### Functional Tests

| Test | Result |
|---|---|
| Initial data import | Passed |
| Duplicate measurement prevention | Passed |
| Invalid record rejection | Passed |
| Import transaction rollback | Passed |
| Import processing after a simulated failure | Passed |
| Monitoring summary generation | Passed |
| Monitoring transaction rollback | Passed |
| Temperature-event detection and closure | Passed |
| Insufficient temperature reading handling | Passed |
| Duplicate temperature-event prevention | Passed |
| Monitoring completeness reporting | Passed |
| Failed monitoring window recovery | Passed |
| Missing monitoring window recovery | Passed |
| Invalid recovery request rejection | Passed |
| Automatic database initialization | Passed |
| Fresh environment execution | Passed |
| Repeated execution without duplicate data | Passed |

### Reproducibility Testing

A separate Docker Compose project was created to verify that the system could be initialized and executed using an empty database without manually creating additional tables or registering devices.

The following results were obtained:

| Indicator | Initial execution | Repeated execution |
|---|---:|---:|
| CSV records processed | 405,184 | 405,184 |
| Measurements inserted | 405,171 | 0 |
| Duplicate records skipped | 13 | 405,184 |
| Invalid records rejected | 0 | 0 |
| Import batches processed | 406 | 406 |
| Monitoring windows processed | 2,305 | 2,305 |
| New monitoring summaries | 6,915 | 0 |
| Temperature events detected | 14 | 14 |
| Temperature events inserted or updated | 14 | 0 |

The initial monitoring execution achieved 100% processing completeness, with no failed, unfinished, or missing monitoring windows.

Of the 14 detected temperature events, 13 were closed and one remained open at the end of the historical monitoring period.

### Temperature-Event Tests

The temperature-event detection logic can be tested using:

```powershell
docker compose run --rm importer python scripts/test_temperature_scenarios.py
```

Database storage behavior can be tested using:

```powershell
docker compose run --rm importer python scripts/test_temperature_storage.py
```

Additional test scripts for batch failures, recovery, and event verification are available in the `scripts` directory.

Failure and recovery tests should preferably be executed in a separate test environment because they may create additional processing records.

## Stopping the System

To stop the containers while preserving the stored database contents:

```powershell
docker compose down
```

The PostgreSQL database is stored in a persistent Docker volume.

## Limitations

- The system processes historical sensor data rather than live measurements.
- The five-minute monitoring windows are simulated through sequential processing rather than a real-time scheduler.
- The temperature threshold is illustrative and is not intended to represent an official environmental safety standard.
- Expected sensor measurement intervals are estimated from the historical dataset.
- Measurement gaps indicate potential missing readings but do not establish the exact number of lost measurements.
- Monitoring window recovery requires manual intervention.
- The system assumes a fixed historical dataset and does not automatically recalculate existing summaries when historical measurements change.
- Monitoring results are accessed through terminal output and SQL queries rather than a graphical dashboard.

## Future Development

The system could be extended to support:

- Real-time sensor data ingestion
- Scheduled monitoring execution
- Automatic retry mechanisms
- Additional environmental threshold rules
- Interactive monitoring dashboards
- Automated notifications for environmental officers
- Registration of additional monitoring devices and locations
