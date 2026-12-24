from pathlib import Path
import mlflow
mlflow.set_tracking_uri(Path('mlruns').resolve().as_uri())
for run in mlflow.search_runs(experiment_names=['FinStream'],output_format='list'):
    print(run.info.run_id,run.info.status,run.data.params.get('source'),run.data.metrics)
