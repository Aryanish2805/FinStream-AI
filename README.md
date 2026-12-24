# FinStream AI

[Project homepage](https://finstream-aryanish.vercel.app/) · [Explore the dashboard](https://finstream-aryanish.vercel.app/dashboard.html) · [Try the threshold lab](https://finstream-aryanish.vercel.app/evaluation.html) · [Setup and operating guide](GUIDE.md)

FinStream follows simulated payments from ingestion to review. Open **Review queue**, choose a flagged transfer and inspect which features moved its score. In the threshold lab, compare missed cases with false alerts as you adjust the cutoff.

The public dashboard polls a serverless Node API every ten seconds. Railway publishes one synthetic payment per second to a private Kafka broker. A consumer saves the events in SQLite and exposes a [read-only window](https://stream-store-production.up.railway.app/window) and [health check](https://stream-store-production.up.railway.app/health). Vercel scores the latest 600 events with XGBoost and Isolation Forest. The dashboard labels simulator fallback if the feed is stale or unavailable. Guest marks stay in your browser. Sign in with a private workspace key to store marks in Vercel Blob. The downloaded HTML still works offline. The local application streams new simulated events and supports the optional data infrastructure below.

## Full Docker architecture

```mermaid
flowchart TD
    A[Simulator] --> B[Kafka]
    B --> C[SQLite consumer]
    C --> D[XGBoost and Isolation Forest]
    D --> E[FastAPI and React]
    B --> F[Spark Structured Streaming]
    F --> G[MinIO Parquet layers]
    G --> H[PostgreSQL]
    H --> I[ClickHouse]
    I --> E
    J[Airflow] --> H
    J --> K[MLflow candidate evaluation]
```

The transaction ID prevents duplicate inserts in PostgreSQL. An outstanding publication flag allows retries. ClickHouse reports use FINAL to avoid counting replayed facts. Airflow compares counts, amounts and rule alerts after each scheduled load.

## Run the simulator

Use Python 3.12 from the extracted project directory. These commands are for PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000. The dashboard is prebuilt. For Kafka, Spark, MinIO, PostgreSQL, ClickHouse and Airflow, follow the [full setup guide](GUIDE.md). The [base Compose integration run](https://github.com/Aryanish2805/FinStream-AI/actions/runs/51648183620) verified Kafka input, Spark aggregates, three Parquet layers and ClickHouse results. The optional Airflow overlay is outside that test.

## Model evaluation

The seeded synthetic split contains 42,000 training, 9,000 validation and 9,000 test events. The validation threshold maximizes F1. On the test split the classifier detected 122 of 229 synthetic positives and flagged 18 negatives. Precision was 87.14%, recall 53.28% and F1 66.12%. The scores are uncalibrated and do not establish performance on real payments.

## Release

Deploy the contents of cloud/ at the deployment root alongside the public/ directory. See GUIDE.md for storage, monitoring and rebuild instructions. Keep database volumes, credentials, real transactions and internal tools off the public site.

The root index.html is the API client. FinStream-Demo.html works offline. Frontend sources are in web/. The GitHub Actions workflow builds the client, runs Python tests and validates the base Compose configuration. GitHub publishing and Vercel deployment are separate operations.
