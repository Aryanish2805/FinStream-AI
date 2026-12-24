# FinStream AI | Phase 8 • React dashboard

## Open the interactive demo

Open FinStream-Demo.html in a desktop or mobile browser. It contains the last 600 of 15,600 seeded simulated transactions scored by the bundled model. The sample uses illustrative receipt times at five events per second. No services or internet are required. Its pipeline tab is offline.

## Run with live simulated events

From the extracted folder in PowerShell with Python 3.12 installed, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000. For the full scheduled stack use the Phase 7 instructions instead. React is already bundled in index.html. No Node installation is required to run the application.

## Investigate a transaction

1. Choose the last 100, 300 or 600 scored events. The volume chart groups events by arrival sequence. Select Reviews to see flagged counts.
2. Click a transaction type or open Review queue. Search account IDs or transaction IDs within the window. Pause freezes dashboard refresh only.
3. Select a row to inspect its score, Isolation Forest result, rule check and leading SHAP contributions. Mark as checked is a local browser annotation. It does not change model decisions and may reset if browser storage is blocked.
4. Export CSV uses all filtered rows in the selected window. Amounts use minor units and receipt times use Unix seconds.
5. Model performance shows held-out metrics. Use the threshold lab from that page on the live server. The pipeline page shows observed input age, scoring backlog, Spark snapshot time and warehouse data where available. It does not directly test every service.

The dashboard refreshes /api/overview every three seconds. KPIs cover the selected scored window. Review flags use the XGBoost cutoff. Anomalies and high-value rule alerts are independent. The warehouse still counts rule alerts. New accounts may produce many anomaly flags until history builds up. PaySim times reflect import time.

## Frontend development

Inside web run npm ci and npm run build to regenerate the server page. The separate demo is a fixed snapshot. Use node build.cjs snapshot.json ../FinStream-Demo.html with a synthetic /api/overview response to create a new snapshot. Never use private transaction data for a shareable file.

# FinStream AI | Phase 7 • Apache Airflow

## Start the scheduled stack

Extract the whole archive. Open PowerShell beside compose.yaml with Docker Desktop running in Linux container mode and Python 3.12 installed. For an existing stack, stop the old project using docker compose down without removing volumes. Keep the same Compose project name to reuse its data. Run the following in the extracted folder.

```powershell
py -3.12 orchestrate.py
py -3.12 orchestrate.py ps -a
Select-String -Path .airflow.env -Pattern '^AF_ADMIN_PASSWORD='
```

Open http://localhost:8080 and sign in as admin with the value after the equals sign. The launcher creates .airflow.env once. Keep that file private and retain it with the volumes. The dashboard remains at http://localhost:8000. The init container should exit successfully. Allow time for Spark to download its connector and produce its first Silver batch.

## Schedules and operating choices

| Workflow | Schedule | Task sequence |
|---|---|---|
| finstream_warehouse | Every five minutes | Require a nonempty Silver Parquet object updated in the last 15 minutes. Load unseen or changed files, publish pending facts, then compare PostgreSQL and ClickHouse totals. |
| finstream_model | Daily at 02:00 UTC (07:30 IST) | Train a separate seeded synthetic benchmark, log to MLflow and recompute its confusion matrix, F1 and average precision. |

Scheduled jobs run while the stack is running. No backfill runs automatically. Each workflow permits one active run and each task has two retries at one-minute intervals and a 20-minute timeout. Each warehouse run scans all Silver file metadata to recover missed batches. Reconciliation checks count, total paise, rule alerts and outstanding publications. Matching totals do not prove every row is identical. With no incoming events, the freshness check can intentionally fail.

The scheduler replaces the polling worker in the warehouse service. Kafka, Spark and live model scoring remain continuous. For the earlier polling setup use the base Compose instructions below without the overlay. Do not run two loaders on the same volumes.

The daily benchmark intentionally repeats the same synthetic split to detect regressions. It does not learn from new customer transactions. It fails on F1 or average precision regressions against a comparable packaged baseline. Results stay in /opt/airflow/results inside the scheduler container with one folder per logical date and a shared mlruns folder. No candidate replaces the deployed model. To review an immediate run choose Trigger DAG in Airflow.

## Check and stop

```powershell
py -3.12 orchestrate.py exec warehouse python /opt/project/check_airflow.py
py -3.12 orchestrate.py logs --tail 60 warehouse airflow-ui spark
py -3.12 orchestrate.py cp warehouse:/opt/airflow/results ./airflow-results
py -3.12 orchestrate.py down
```

The launcher passes arguments through to Docker Compose. For Linux use python3 instead of py -3.12. The local simulator, API and offline threshold lab below still work independently.

## Verification scope

Airflow 2.11.0 ran the actual training and validation tasks locally with a test metadata database. Both schedule contracts passed. A separate Airflow test with stub commands forced the first readiness attempt to fail and used a one-second retry delay. The next attempt succeeded before ingestion and reconciliation ran. Tests cover missing and stale Silver data, pending publication, mismatched totals and replay. The full service stack and Airflow web login still need a Docker integration run.

# FinStream AI | Phase 6 • Fraud scoring

## Quick start on Windows

Extract the entire ZIP. Open PowerShell in the folder containing app.py. Use Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000 and select a scored transaction. Open model/Threshold-Lab.html directly to explore test results offline. The dashboard also links to this page at /evaluation. The slider changes the report only.

## What was measured

The supplied XGBoost model uses 60,000 seeded synthetic transactions. In arrival order, 42,000 train the classifier, 9,000 select a threshold by maximum F1 and 9,000 evaluate it. The test set has 229 generated positives. At the selected 43.28% threshold, 122 were caught and 107 missed. There were 18 false alerts and 8,753 true negatives. Precision was 87.14%, recall 53.28%, F1 66.12%, ROC-AUC 0.9857 and average precision 0.7527. Isolation Forest ROC-AUC was 0.8365.

The generator draws different amount and type distributions for the two labels. This makes the simulation easier to classify than unfamiliar transactions. Neither real banking data nor PaySim was used for these metrics. The score is uncalibrated. Never use this demo to block payments. The dashboard retains the original rule-based totals separately.

## Scoring path

One dashboard process reads accepted SQLite events from either the local simulator, the Kafka consumer or historical import. It polls roughly once a second and catches up in batches of 512. Run a single worker. Keep the events table append-only and preserve row order. Scores persist by event ID and model run. A newly trained run triggers rescoring in ingestion order. Stop the server before switching models.

Features use log amount, the log mean of up to five prior amounts for the same account, the difference of those logs, prior count and five transaction-type indicators. Historical events never use later account values. XGBoost supplies exact tree SHAP contributions in log-odds. The sigmoid of the base plus all contributions equals the score. The panel shows four leading contributions. Isolation Forest is rebuilt deterministically on startup from the packaged 2,048 normal training examples. Its cutoff is the validation negative class's 99th percentile. An anomaly alone does not trigger a classifier review.

GET /api/model returns evaluation and thresholds. GET /api/risk?review_only=true lists recent reviews. Use POST /api/score in /docs for a separate prediction. Supply integer minor units, e.g. {"kind":"TRANSFER","cents":3500000,"prior_cents":[15000,68000]}. This endpoint does not persist inputs.

## Retraining and MLflow

Install the training dependency only for retraining. The packaged demo runs without MLflow. The following commands write a separate candidate.

```powershell
.\.venv\Scripts\python.exe -m pip install mlflow-skinny==3.8.1
.\.venv\Scripts\python.exe train.py --output candidate
.\.venv\Scripts\python.exe runs.py
```

For a labeled PaySim CSV sorted by step, run the following instead of synthetic training.

```powershell
.\.venv\Scripts\python.exe train.py --paysim paysim.csv --rows 500000 --output paysim-model
```

The row limit counts source rows. Increase it if a partition lacks either class. Training groups equal steps at split boundaries and uses file order for history within a step. Treat that order as an assumption. Required columns are step, nameOrig, type, amount and isFraud. Avoid evaluating the resulting model on its own training rows. Store MLflow runs privately because reference vectors can contain transaction-derived information. Each training run records parameters, test metrics, model files and the report under mlruns. The ZIP includes trained artifacts and run metadata, not a machine-specific tracking directory.

To serve a candidate, stop the server, back up model, then copy the complete candidate directory into its place as model. Restart locally or rebuild Docker images. Restore the original folder to return to the demo.

## Full stack with Phase 5 warehouse

Run Docker Desktop with Linux containers. Stop any earlier Compose stack first. To preserve existing volumes use the same Compose project name and directory as Phase 4. Run from the extracted directory.

```powershell
docker compose up --build -d
docker compose logs --tail 30 warehouse spark
docker compose exec postgres psql -U finstream -c "SELECT * FROM customer_summary ORDER BY inr DESC LIMIT 10"
```

Open http://localhost:8000 for the top accounts table and http://localhost:8000/api/warehouse for daily transaction types and account totals. Wait for the first Silver batch. Spark runs once per minute and the warehouse polls every 15 seconds. The live feed is independent and can lead the warehouse.

The loader reads Silver Parquet from MinIO. One account represents one simulated customer. PostgreSQL stores account and operation dimensions, one fact per immutable transaction ID and a file ledger. First receipt wins. A pending flag allows a restart to retry ClickHouse writes. Use FINAL when querying the ReplacingMergeTree directly because retries can leave physical copies until merges run. The API reports integer paise and the dashboard displays INR. The daily report shows up to 35 day/type combinations in UTC. Keep database volumes together. A fresh ClickHouse volume alone needs a backfill of published facts.

Only the dashboard and MinIO console expose local ports. Local demo passwords can be overridden using PG_PASSWORD and CH_PASSWORD in .env before first startup. Use one warehouse worker. This demo scans the Silver listing and loads each file into memory.

For a separate Linux test environment install pgserver, chdb, psycopg[binary] and pyarrow. Run python check_warehouse.py for a temporary PostgreSQL server and embedded ClickHouse. Run python check_offline.py for the standalone SQL test without sockets. The latter runs statements individually and tests duplicate ingestion and a lost acknowledgement. It cannot validate network services or transaction rollback.


Extract the ZIP and open the folder containing compose.yaml in PowerShell. Start Docker Desktop with Linux containers. Stop any local demo using port 8000.

```powershell
docker compose up --build -d
docker compose ps -a
docker compose exec dashboard python smoke.py
```

Open http://localhost:8000. The init job should exit with code 0. The smoke test checks that the Kafka-mode API sees new stored events. Check logs with `docker compose logs --tail 40 consumer producer kafka`. Stop with `docker compose down`. Named volumes retain the broker log and SQLite database.

A Python producer publishes JSON keyed by account to three partitions on a single local Kafka broker. The consumer polls one record at a time and commits its offset after database success. Replayed IDs are ignored. Malformed messages are logged by partition and offset and skipped. The dashboard reads the shared database without generating events in Kafka mode. Its Kafka label identifies the configured source, not broker health.

Try `docker compose stop consumer` and watch the count settle while the producer continues. Run `docker compose start consumer` to drain the backlog. This is a development setup with one broker and no replication across machines. 

## Standalone demo without Docker

Open this folder in VS Code. In Windows PowerShell with Python 3.12 installed, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000 and open Review queue. Explore the API at /docs. Stop with Ctrl+C. On Linux or macOS use python3.12 and .venv/bin/python instead.

The simulator adds 30 initial events per launch and aims for five per second. SQLite retains events across restarts in stream.db. Run one server process. Move the database aside while stopped for a fresh run.

## Optional historical data

Extract the [PaySim CSV](https://www.kaggle.com/datasets/ealaxi/paysim1) into this folder as paysim.csv. Stop the server, then run

```powershell
.\.venv\Scripts\python.exe pipeline.py paysim.csv
$env:FINSTREAM_MODE="paysim"
.\.venv\Scripts\python.exe app.py
```

Use a fresh terminal to return to simulation. Historical mode shows file order and original currency units. The importer stores origin, operation and amount in paysim.db. Row numbers identify events, so only replay the same unchanged file against that database. It commits every 10,000 rows. Zero, negative, malformed or sub-cent amounts are rejected. No fraud labels are used. The 50,000 threshold is illustrative and alerts are unverified.


## Spark analytics

Start the Compose stack above. The Spark container needs Maven access on first startup. Check docker compose logs -f spark and open http://localhost:8000/api/minutes after startup. The dashboard shows the newest minute, which may still be accumulating. The API exposes up to 60 nonempty minutes. Spark uses Kafka timestamps in UTC and processes every ten seconds independently of SQLite.

This laptop demo runs local[2] on one machine. It accepts ordinary positive decimal amounts with at most two fractional digits. A five-minute event-time watermark limits deduplication, so old replays may differ from the permanent SQLite ID index. Complete mode retains minute aggregates across the entire run. Long deployments should switch to bounded incremental storage. Checkpoints and snapshots persist on the metrics volume.

For the standalone Spark recovery test install Java 17 and run
```powershell
python -m pip install pyspark==3.5.5
python check_spark.py
```

## Phase 4 • MinIO

Start Docker Compose as above. After Spark starts, run

```powershell
docker compose exec spark python /app/verify_lake.py
```

Open http://localhost:9001 and select the finstream bucket. Local demo credentials are finstream and local-demo-only. Set MINIO_ROOT_USER and MINIO_ROOT_PASSWORD in a local .env file before startup to override both services. Keep the demo local. The MinIO API is internal to Compose.

| Prefix | Contents | How to query |
|---|---|---|
| bronze/ | Kafka key and payload bytes, partition, offset, timestamp and metadata, including malformed records | Read all batches |
| silver/ | Validated transactions with decimal INR and five-minute watermark deduplication | Read all batches |
| gold/ | Complete UTC minute summaries with counts, volume and alert totals | Read only the highest numbered batch to avoid double counting |

Each independent query triggers every 60 seconds. Layers can temporarily reflect different offsets. Each reads Kafka directly with shared Spark transformations. The local driver stages one Parquet file per batch, then uploads it with a deterministic name so a retried batch replaces its prior object. Keep the metrics checkpoint volume, broker and object volume together. Resetting only checkpoints can overwrite earlier batches. Never combine old and new Gold snapshots. Complete snapshots grow over time and this single-machine design is intended for short demonstrations.

The local check_spark.py test uses filesystem storage. The container check verifies MinIO object presence. Inspect Spark logs if the checks fail. The three lake queries share a Spark process with dashboard analytics, so a failed upload can restart analytics.

## Interactive dashboard header

Move across a page header to bend the monochrome tubes. Click its background or use the palette button for another color combination. The play and pause control affects only the header. Motion starts paused when reduced motion is enabled. The component renders its own WebGL geometry and falls back to SVG when WebGL is unavailable. No runtime CDN is needed.

The interactive tubes are inspired by [Kevin Levron’s Tubes Cursor](https://www.framer.com/@kevin-levron/). The React component in web/TubesBackground.jsx accepts children, className and enableClickInteraction.

## Public landing page

The hosted dashboard requires the cloud API. Open FinStream-Demo.html locally for the offline version. The homepage uses local Syne and Sora fonts, a scroll-driven portal, a keyboard-accessible deck and the launcher in launcher.js. Press / to search, navigate with arrows and press Enter, or use 1 through 4 outside the input. The download link saves the self-contained dashboard. The public dashboard supports #transactions, #review, #model and #health deep links. To rebuild it from web/, use node build.cjs snapshot.json ../public/dashboard.html with synthetic data only. Preserve the separate landing page at public/index.html.

## Cloud deployment and checks

The fallback simulator is a deterministic rolling window. Event IDs depend on the UTC second. The API reconstructs up to five prior payments per account from the preceding 30 minutes. Cold starts rebuild the window. No bank data, Kafka broker or durable event archive is involved. The homepage categories and four sample payments describe the dated offline snapshot.

Run python export_cloud.py after retraining with synthetic data. Run python -m unittest with Node 24 and Python 3.12 installed. The parity test compares predictions and per-feature contributions against Python. Package cloud/api, cloud/score.js, cloud/model.gz, the cloud package files and vercel.json at the deploy root beside public/. Link a private Blob store using BLOB_READ_WRITE_TOKEN on the server only. Use separate stores for untrusted preview environments.

GET /api/overview returns the window. GET /api/model returns evaluation metadata. POST /api/score accepts JSON with kind, positive integer cents and optional prior_cents. GET /api/health checks private storage and model loading. Function logs include route, status and latency.

Choose Sign in and Create workspace. Copy the random bearer key to a password manager. Possession grants access. There is no email recovery. Signing out clears the key from the tab without revoking it. Re-enter the key to reload cloud marks. Guest marks do not merge. The private object contains up to 5,000 checked event IDs, with conditional writes to detect concurrent edits. No identities or payment details are saved. This is demo access control. Before handling sensitive data add identity verification, revocation, distributed rate limiting, retention policies and an audit trail.

Run python monitor.py to verify public health, authentication rejection and advancing events. With docker compose up --build -d running locally, python monitor.py --stack waits for Kafka ingestion, Spark aggregates and ClickHouse reports. For local load checks start uvicorn app:app --port 8765 and run python load_check.py in a second terminal. The test sends 120 requests to loopback only.

For local integration only, Minio.Dockerfile builds the original April 2025 MinIO release from pinned upstream source because its Docker image was retired. Keep this fixture isolated. Use maintained object storage for any hosted pipeline.

## Railway trial services

The private finstream-ingest broker uses apache/kafka-native:3.9.1, one partition, one replica and two-hour log retention. The stream-store Bun function consumes the transactions topic and retains up to 12 hours in SQLite at /data/feed.db on a Railway volume. Its first run seeds 40 minutes of synthetic history. The broker log is ephemeral. Check the private consumer and volume before any redeployment.

The repository includes the staged Spark extension in railway/stream.ts. railway/minutes.py and railway/run.sh are designed for the apache/spark:3.5.5-python3 service every ten minutes. It reads the previous hour, deduplicates by second and sends complete 60-event aggregates to the minutes topic. This differs from the Docker warehouse workflow. A staged configuration does not mean Spark is running.

Production uses FINSTREAM_READ_ORIGIN=https://stream-store-production.up.railway.app for read-only synthetic events. The monitor checks for Kafka on two requests and fails if either reports fallback. Without that setting it makes no external request. If configured, stale or invalid responses switch the dashboard to Simulator fallback. Test with node --test cloud/stream.test.js. Package cloud/stream.js alongside score.js when deploying.
