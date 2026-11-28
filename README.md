# Environmental Monitoring System

## Project Overview

This project uses Python and PostgreSQL to collect, validate, store, and analyze environmental sensor data. The goal is to simulate a municipal environmental monitoring system in which environmental officers can identify unusual environmental conditions, while system administrators can monitor data quality, processing completeness, and unsuccessful processing attempts.

The system uses historical sensor data to simulate monitoring in consecutive five-minute intervals rather than collecting measurements from live sensors.

## User Types and Expectations

The system is intended for two main user types with different responsibilities and expectations.

### Municipal Environmental Officer

Municipal environmental officers are responsible for monitoring environmental conditions in public spaces and identifying recurring environmental problems. They expect reliable and understandable information to support their decision-making.

- **Input:** Device ID and a period of interest.
- **Expected output:** Environmental summaries and threshold events containing the device ID and relevant timestamps.
- **Typical usage:** Review environmental summaries and threshold events to determine whether further investigation or measures such as adding shade or vegetation should be considered.
- **Reliability expectations:** Missing data could cause temperature events to go undetected, whereas incorrect data could lead to unnecessary investigations. Periods with insufficient readings should be classified as unknown rather than normal, and ongoing conditions should be grouped into a single event.
- **Technical knowledge:** Environmental monitoring knowledge. In an operational system, officers should be able to access the results without programming knowledge.

### System Administrator

System administrators are responsible for ensuring that sensor measurements are collected, stored, and processed reliably. They expect the system to provide sufficient information to identify missing sensor readings and processing failures.

- **Input:** CSV dataset, processing run ID, device ID, and timestamps of monitoring windows requiring recovery.
- **Expected output:** Batch-status and data-quality reports, including record counts, error messages, processing completeness, and unusually long gaps between measurements.
- **Typical usage:** Execute data imports and monitoring processes, identify missing, failed, or unfinished batches, investigate potential sensor communication problems, and manually reprocess failed or missing monitoring windows.
- **Reliability expectations:** Processing failures should be identifiable, reprocessing should not create duplicate records, and successful recovery should be verifiable through batch statuses and processing completeness checks.
- **Technical knowledge:** Familiarity with Docker, SQL, and command-line tools.

The current prototype provides environmental summaries, threshold events, and processing and data-quality reports through SQL queries and terminal commands. In an operational system, these results could be made accessible through user-specific interfaces.

## Dataset

**Source:** [Environmental Sensor Telemetry Data - Kaggle](https://www.kaggle.com/datasets/garystafford/environmental-sensor-data-132k)

**License:** CC0: Public Domain

The dataset contains 405,184 records from three devices, including:

- Timestamp
- Device identifier
- Temperature (recorded in Fahrenheit, °F)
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

- Docker with Docker Compose
- Git
- The original Kaggle dataset

Docker is used to allow the system to run on different operating systems, including Windows, Linux, and macOS.

### Setup

1. Clone the GitHub repository or download the project files.
2. Download the dataset from Kaggle.
3. Place the CSV file in `data/iot_telemetry_data.csv`.
4. Open a terminal in the project folder.
5. Create a copy of the `.env.example` file and name it `.env`.

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux and macOS:**

```bash
cp .env.example .env
```

6. Open the `.env` file and replace the placeholder password with a password of your choice.
7. Make sure Docker is running.
8. Start the PostgreSQL database:

```shell
docker compose up -d database
```

9. Check whether the database container is running and has a healthy status:

```shell
docker compose ps
```

The `.env` file contains the database password and should not be uploaded to GitHub. It is therefore excluded from Git.

**Note:** The system was developed and tested on Windows. Commands for Linux and macOS are also provided, but the system has not yet been tested on these operating systems.

## Environmental Officer User Guide

Municipal environmental officers can use the system to review environmental summaries and threshold events for a specific device and period. Based on these results, they can determine whether further investigation or environmental measures should be considered.

Before executing the following commands, the system administrator must have imported the dataset and executed the monitoring pipeline.

### 1. View Available Devices

To view the available device IDs:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device FROM devices ORDER BY device;"
```

As the dataset does not contain geographical information, device IDs are used to represent simulated municipal sensors.

### 2. View Environmental Summaries

The following command retrieves environmental summaries for device `1c:bf:ce:15:ec:4d` between 06:00 and 07:00 on 12 July 2020.

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT window_start, window_end, measurement_count, temperature_reading_count, ROUND(avg_temperature::numeric, 2) AS avg_temperature, ROUND(avg_humidity::numeric, 2) AS avg_humidity, ROUND(avg_co::numeric, 4) AS avg_co FROM monitoring_summaries WHERE device = '1c:bf:ce:15:ec:4d' AND window_start >= '2020-07-12 06:00:00+00' AND window_start < '2020-07-12 07:00:00+00' ORDER BY window_start;"
```

The results include the number of measurements and the average temperature, humidity, and carbon monoxide values for each five-minute window.

The device ID and timestamps in the command can be changed to retrieve summaries for another device or period.

### 3. View Temperature Threshold Events

To view temperature events occurring within or overlapping the selected period:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device, threshold_value, started_at, ended_at, CASE WHEN ended_at IS NULL THEN 'Open' ELSE 'Closed' END AS event_status FROM threshold_events WHERE device = '1c:bf:ce:15:ec:4d' AND started_at < '2020-07-12 07:00:00+00' AND (ended_at IS NULL OR ended_at > '2020-07-12 06:00:00+00') ORDER BY started_at;"
```

The results show when each event started, when it ended, and whether it was closed or remained open at the end of the processed data.

An event that started before the selected period is also displayed if it overlaps that period.

### 4. Review Temperature Conditions

The following command allows environmental officers to distinguish between normal temperatures, elevated temperatures, and periods with insufficient readings.

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT window_start, temperature_reading_count, ROUND(avg_temperature::numeric, 2) AS avg_temperature, CASE WHEN temperature_reading_count IS NULL OR temperature_reading_count < 10 OR avg_temperature IS NULL THEN 'Unknown' WHEN avg_temperature > 77 THEN 'Elevated' ELSE 'Normal' END AS temperature_status FROM monitoring_summaries WHERE device = '1c:bf:ce:15:ec:4d' AND window_start >= '2020-07-12 06:00:00+00' AND window_start < '2020-07-12 07:00:00+00' ORDER BY window_start;"
```

| Status | Meaning |
|---|---|
| Normal | The average temperature is 77°F (25°C) or below, with sufficient readings. |
| Elevated | The average temperature exceeds 77°F (25°C), with sufficient readings. |
| Unknown | Insufficient temperature readings are available to evaluate the window. |

An elevated window does not necessarily represent a threshold event. Two consecutive elevated windows are required to confirm an event.

### 5. Example of Use

For the selected device and period, the system returns 12 monitoring summaries. The historical dataset contains no five-minute average temperature above 77°F (25°C), so no temperature threshold events are detected.

The maximum average temperature recorded in the historical monitoring summaries is approximately 30.59°F.

Environmental officers can use these results to review environmental conditions and determine whether further investigation is necessary.

The temperature threshold is illustrative and does not represent an official environmental safety standard.

All timestamps in these examples refer to the original historical dataset and are expressed in UTC.

## System Administrator User Guide

System administrators are responsible for importing sensor measurements, executing the monitoring pipeline, monitoring data quality, and identifying and recovering unsuccessful processing attempts.

Before executing the following commands, complete the Installation and Configuration steps and ensure that the database container is running.

### 1. Data Ingestion

Execute the data importer:

```shell
docker compose run --build --rm importer python scripts/import_data.py
```

The importer processes the CSV dataset in batches of 1,000 records.

Before insertion, records are validated to identify invalid timestamps, device identifiers, numerical values, Boolean values, and humidity measurements outside the accepted range.

Invalid records are rejected, while duplicate device/timestamp combinations are skipped.

Each processing batch is recorded with a status of `running`, `success`, or `failed`. If a database error occurs during batch processing, the transaction is rolled back and the error is recorded.

To verify the number of stored measurements:

```shell
docker compose exec database psql -U envuser -d environmental_db -c "SELECT COUNT(*) FROM measurements;"
```

After importing the original dataset, the expected number of stored measurements is 405,171.

### 2. Import Batch Status and Error Handling

To retrieve the ten most recent import batches:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT batch_key, status, processed_count, inserted_count, skipped_count, rejected_count, error_message FROM processing_batches WHERE batch_type = 'import' ORDER BY started_at DESC LIMIT 10;"
```

The results allow administrators to review the number of processed, inserted, skipped, and rejected records, as well as any recorded error messages.

To specifically identify failed or unfinished import batches:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT batch_key, status, started_at, finished_at, processed_count, error_message FROM processing_batches WHERE batch_type = 'import' AND status IN ('failed', 'running') ORDER BY started_at DESC;"
```

| Status | Meaning | Administrator action |
|---|---|---|
| Success | Batch processing was completed successfully. | Review rejected and skipped records if necessary. |
| Failed | An error occurred during batch processing. | Review the error message, resolve the cause, and rerun the import. |
| Running | Processing started but has not been recorded as completed. | Determine whether processing is still active or was interrupted. |

The administrator can rerun the importer without creating duplicate measurements.

Previous failure records remain stored even after a subsequent import succeeds. Therefore, a historical failure does not necessarily indicate an unresolved processing problem.

A successful import batch does not guarantee that all expected sensor measurements were received. Sensor data quality must be evaluated separately.

### 3. Sensor Data Quality

The measurement intervals of the three devices were analyzed using the timestamps of consecutive measurements.

| Device | Average interval | Estimated expected interval |
|---|---:|---:|
| 00:0f:00:70:91:0a | 6.18 seconds | 6 seconds |
| 1c:bf:ce:15:ec:4d | 6.53 seconds | 7 seconds |
| b8:27:eb:bf:9d:51 | 3.69 seconds | 4 seconds |

The expected intervals are empirical estimates derived from the historical dataset rather than manufacturer-defined reporting frequencies.

Measurement gaps exceeding 30 seconds are identified for further investigation.

To execute the data quality summary, first copy the SQL file into the database container:

```shell
docker compose cp sql/data_quality_summary.sql database:/tmp/data_quality_summary.sql
```

Execute the SQL file:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -f /tmp/data_quality_summary.sql
```

The report displays the total number of measurements, expected and average reporting intervals, longest measurement gap, and number of gaps exceeding 30 seconds for each device.

To identify individual measurement gaps:

```shell
docker compose cp sql/check_sensor_gaps.sql database:/tmp/check_sensor_gaps.sql
```

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -f /tmp/check_sensor_gaps.sql
```

The results identify the affected device, timestamps of consecutive measurements, duration of the gap, and estimated expected reporting interval.

For the original dataset, 27 gaps exceeding 30 seconds were identified.

In an operational system, administrators could use these results to investigate potential sensor communication problems. However, the identified gaps do not establish the exact number of missing measurements or confirm that a sensor malfunctioned.

### 4. Historical Monitoring Pipeline

Execute the monitoring pipeline:

```shell
docker compose run --rm importer python scripts/process_monitoring.py
```

The historical monitoring period is divided into consecutive five-minute windows.

For each device and window, the system calculates and stores:

- Total number of measurements
- Number of available temperature readings
- Average temperature
- Average humidity
- Average carbon monoxide values

Each monitoring window is recorded as a separate processing batch.

Unique device/window combinations prevent duplicate monitoring summaries during repeated execution.

After processing the monitoring windows, the pipeline evaluates temperature threshold events and stores the results in the database.

Each execution generates a unique monitoring run ID, which is displayed in the terminal and can be used to verify processing completeness.

### 5. Monitoring Completeness

The system compares the expected historical monitoring windows with the processing records associated with the selected run.

To retrieve the ten most recent monitoring runs:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT split_part(batch_key, '_', 1) AS run_id, MIN(started_at) AS run_started_at, COUNT(*) AS batch_records FROM processing_batches WHERE batch_type = 'monitoring' GROUP BY split_part(batch_key, '_', 1) ORDER BY run_started_at DESC LIMIT 10;"
```

The number of batch records represents recorded processing attempts rather than the number of successfully processed windows, as recovery attempts may generate additional records.

Monitoring windows are classified as:

| Status | Meaning |
|---|---|
| Successful | At least one successful processing attempt exists. |
| Failed | A failed attempt exists without a successful or unfinished attempt. |
| Unfinished | A running attempt exists without a successful attempt. |
| Missing | No processing attempt exists for the expected window. |

To check monitoring completeness, copy the SQL file into the database container:

```shell
docker compose cp sql/check_monitoring_completeness.sql database:/tmp/check_monitoring_completeness.sql
```

Execute the SQL file using an existing monitoring run ID:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID -f /tmp/check_monitoring_completeness.sql
```

Replace `YOUR_RUN_ID` with an actual run ID retrieved using the previous query.

For the original dataset, a complete monitoring run contains 2,305 successfully processed windows and achieves 100% processing completeness.

If the completeness percentage is below 100%, the administrator should identify which windows were not successfully processed.

To identify incomplete monitoring windows:

```shell
docker compose cp sql/check_incomplete_windows.sql database:/tmp/check_incomplete_windows.sql
```

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID -f /tmp/check_incomplete_windows.sql
```

Replace `YOUR_RUN_ID` with the selected monitoring run ID.

The query displays the first 20 incomplete windows, including their start time, end time, and processing status.

| Status | Administrator action |
|---|---|
| Failed | Investigate the processing error before recovering the window. |
| Missing | Determine why the window was not processed and execute recovery. |
| Unfinished | Verify whether processing is still active before considering recovery. |
| No results | All expected windows for the selected run were successfully processed. |

Monitoring completeness refers to the processing of expected five-minute windows and is separate from the completeness of individual sensor measurements.

### 6. Monitoring Window Recovery

An administrator can manually recover a failed or previously unprocessed monitoring window.

Use the monitoring completeness report to identify an incomplete run and the incomplete windows report to determine which window requires recovery.

The following command provides an example of recovering a monitoring window:

```shell
docker compose run --rm importer python scripts/recover_monitoring_window.py YOUR_RUN_ID "2020-07-12T00:10:00+00:00"
```

Before executing the command, replace `YOUR_RUN_ID` with an existing monitoring run ID and replace the example timestamp with the start time of the window requiring recovery.

The recovery script:

- Validates the monitoring run ID.
- Requires a timestamp containing a timezone.
- Verifies five-minute window alignment.
- Verifies that the window is within the historical monitoring period.
- Prevents unnecessary recovery of already successful windows.
- Records the recovery attempt under the original monitoring run.
- Preserves previous failure records.
- Prevents duplicate monitoring summaries.

If monitoring summaries for the selected window already exist from a previous run, no additional summaries are inserted.

After recovery, execute the monitoring completeness report again using the same monitoring run ID to verify the updated processing status.

#### Example of Monitoring Window Recovery

During testing, an incomplete monitoring run contained two successfully processed windows and 2,303 missing windows.

After recovering one missing window, the following results were obtained:

| Indicator | Before recovery | After recovery |
|---|---:|---:|
| Expected windows | 2,305 | 2,305 |
| Successful windows | 2 | 3 |
| Failed windows | 0 | 0 |
| Unfinished windows | 0 | 0 |
| Missing windows | 2,303 | 2,302 |
| Processing completeness | 0.09% | 0.13% |

The increase in successful windows confirms that the recovery attempt was recorded under the original monitoring run.

The remaining missing windows were expected because the run was deliberately created for testing purposes.

The recovery script reprocesses individual monitoring summaries. Temperature-event evaluation is performed separately as part of the complete monitoring pipeline.

### 7. Stopping the System

To stop the containers while preserving the stored database contents:

```shell
docker compose down
```

The PostgreSQL database is stored in a persistent Docker volume.

## Temperature Threshold Event Logic

Temperature events are detected using the following rules:

- The average temperature must exceed 77°F (equivalent to 25°C).
- At least 10 available temperature readings must be present within a five-minute window.
- Two consecutive elevated windows are required to confirm an event.
- Ongoing elevated conditions are grouped into a single event.
- An active event is closed when a window with sufficient readings returns to a normal temperature.
- Windows with insufficient temperature readings are classified as unknown and do not independently close an active event.

Detected events are stored in the `threshold_events` table.

The temperature threshold and minimum reading count are illustrative monitoring parameters used for this prototype. The dataset's temperature measurements are recorded in Fahrenheit.

Instructions for retrieving and interpreting the detected events are provided in the Environmental Officer User Guide.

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

The following results reflect the corrected Fahrenheit threshold:

| Indicator | Initial execution | Repeated execution |
|---|---:|---:|
| CSV records processed | 405,184 | 405,184 |
| Measurements inserted | 405,171 | 0 |
| Duplicate records skipped | 13 | 405,184 |
| Invalid records rejected | 0 | 0 |
| Import batches processed | 406 | 406 |
| Monitoring windows processed | 2,305 | 2,305 |
| New monitoring summaries | 6,915 | 0 |
| Temperature events detected | 0 | 0 |
| Temperature events inserted or updated | 0 | 0 |

The initial monitoring execution achieved 100% processing completeness, with no failed, unfinished, or missing monitoring windows.

No temperature events were detected in the historical dataset because the maximum five-minute average temperature was approximately 30.59°F, which is below the illustrative threshold of 77°F.

Separate scenario tests use simulated temperature values to verify event creation, continuation, and closure.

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