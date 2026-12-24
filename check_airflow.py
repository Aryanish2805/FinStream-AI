"""Exercise DAG parsing and schedule contracts inside the scheduler image."""
from airflow.models import DagBag
from pathlib import Path
from datetime import timedelta
import pendulum

bag=DagBag(dag_folder=str(Path(__file__).resolve().parent/'dags'),include_examples=False)
assert not bag.import_errors,bag.import_errors
for name,order,expected in [
    ('warehouse',['check_silver','load_and_publish','compare_totals'],'2026-12-24T00:05:00Z'),
    ('model',['train_candidate','verify_candidate'],'2026-12-24T02:00:00Z')]:
    dag=bag.dags['finstream_'+name]
    assert not dag.catchup and dag.max_active_runs==1
    assert [t.task_id for t in dag.topological_sort()]==order
    for i,task in enumerate(dag.topological_sort()):
        assert task.retries==2 and task.retry_delay==timedelta(minutes=1)
        assert task.upstream_task_ids==set(order[max(i-1,0):i])
    assert dag.following_schedule(pendulum.datetime(2026,12,24,tz='UTC'))==pendulum.parse(expected)
    print(name,'passed')
