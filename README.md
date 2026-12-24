# FinStream AI

[Project homepage](https://finstream-aryanish.vercel.app/) · [Explore the dashboard](https://finstream-aryanish.vercel.app/dashboard.html) · [Try the threshold lab](https://finstream-aryanish.vercel.app/evaluation.html) · [Setup and operating guide](GUIDE.md)

FinStream follows simulated payments from ingestion to review. Open **Review queue**, choose a flagged transfer and inspect which features moved its score. In the threshold lab, compare missed cases with false alerts as you adjust the cutoff.

The public Vercel site serves a frozen sample of 600 scored events. It works without accounts or a backend. Review marks stay in your browser. The local application streams new simulated events and supports the optional data infrastructure below.

## Architecture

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

Open http://127.0.0.1:8000. The dashboard is prebuilt. For Kafka, Spark, MinIO, PostgreSQL, ClickHouse and Airflow, follow the [full setup guide](GUIDE.md). The complete Docker stack still needs a live integration run.

## Model evaluation

The seeded synthetic split contains 42,000 training, 9,000 validation and 9,000 test events. The validation threshold maximizes F1. On the test split the classifier detected 122 of 229 synthetic positives and flagged 18 negatives. Precision was 87.14%, recall 53.28% and F1 66.12%. The scores are uncalibrated and do not establish performance on real payments.

## Release

Only the files in public/ belong on the static host. Deploy that directory as a static site without a build step. The dashboard uses embedded synthetic data and the threshold lab uses aggregated test results. Keep database volumes, credentials, real transactions and internal tools off the public site.

The root index.html is the API client. FinStream-Demo.html works offline. Frontend sources are in web/. The GitHub Actions workflow builds the client, runs Python tests and validates the base Compose configuration. GitHub publishing and Vercel deployment are separate operations.
