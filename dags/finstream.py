"""Airflow 2.11. All schedules in UTC. No network calls during DAG parsing."""
import os
from datetime import datetime, timezone, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

common = dict(start_date=datetime(2026,1,1,tzinfo=timezone.utc),catchup=False,
              max_active_runs=1,tags=['finstream'],
              default_args=dict(retries=2,retry_delay=timedelta(minutes=1),
                                execution_timeout=timedelta(minutes=20)))


def task(name, command):
    return BashOperator(task_id=name,bash_command='set -eu\n'+command,
                        append_env=True,env={
                            'PROJECT':os.getenv('FINSTREAM_PROJECT','/opt/project'),
                            'PY':os.getenv('FINSTREAM_PYTHON','/opt/jobs/bin/python'),
                            'RUNS':os.getenv('FINSTREAM_RUNS','/opt/airflow/results'),
                            'BATCH':'{{ ts_nodash }}'})


with DAG('finstream_warehouse',schedule='*/5 * * * *',**common) as warehouse_dag:
    ready=task('check_silver','"$PY" "$PROJECT/jobs.py" ready')
    ingest=task('load_and_publish','"$PY" "$PROJECT/jobs.py" ingest')
    totals=task('compare_totals','"$PY" "$PROJECT/jobs.py" reconcile')
    ready >> ingest >> totals

with DAG('finstream_model',schedule='0 2 * * *',**common) as model_dag:
    train=task('train_candidate','''mkdir -p "$RUNS"
cd "$RUNS"
"$PY" "$PROJECT/train.py" --output "$RUNS/$BATCH"''')
    validate=task('verify_candidate','"$PY" "$PROJECT/jobs.py" evaluate "$RUNS/$BATCH"')
    train >> validate
