"""Finite Airflow jobs, also runnable from the project root."""
import json, os, sys, math
from pathlib import Path
from datetime import datetime, timezone
import warehouse

def ready():
    client=warehouse.storage()
    if not client.bucket_exists('finstream'):
        raise RuntimeError('Waiting for finstream bucket')
    newest=max((o.last_modified for o in client.list_objects('finstream',prefix='silver/',recursive=True)
                if o.object_name.endswith('.parquet') and o.size),default=None)
    if not newest or (datetime.now(timezone.utc)-newest).total_seconds()>900:
        raise RuntimeError('No Silver file updated within 15 minutes')
    return newest.isoformat()


def ingest():
    with warehouse.database() as db:
        return {'new_files':warehouse.sync(db,warehouse.storage(),require_data=True)}


def reconcile():
    with warehouse.database() as db:
        n,total,alerts,pending=db.execute("""SELECT count(*),coalesce(sum(paise),0),
          count(*) FILTER(WHERE alert),count(*) FILTER(WHERE NOT published)
          FROM fact_transaction""").fetchone()
    actual=warehouse.query('SELECT count(),sum(paise),sum(alert) FROM transactions FINAL FORMAT TabSeparated')
    expected=(n,int(total),alerts)
    observed=tuple(map(int,actual.strip().split()))
    if pending or not n or expected!=observed:
        raise RuntimeError(f'PostgreSQL {expected}, ClickHouse {observed}, outstanding {pending}')
    return dict(transactions=n,paise=int(total),alerts=alerts)


def evaluate(root):
    from risk import Engine
    candidate=Engine(root)
    active=Engine()
    info=candidate.info
    if info['source']!='Synthetic demo' or info['splits']!=[42000,9000,9000]:
        raise ValueError('Expected the standard synthetic evaluation')
    # Recompute the held-out confusion matrix from the saved booster.
    from train import prepare,synthetic
    from sklearn.metrics import confusion_matrix, f1_score, average_precision_score
    X,y,_,b=prepare(synthetic(60000))
    scores=candidate.model.inplace_predict(X[b:])
    pred=scores>=info['threshold']
    if confusion_matrix(y[b:],pred).tolist()!=info['confusion']:
        raise ValueError('Candidate confusion matrix mismatch')
    for name,value in [('f1',f1_score(y[b:],pred)),('average_precision',average_precision_score(y[b:],scores))]:
        if not math.isclose(value,info['metrics'][name],abs_tol=1e-6):
            raise ValueError(f'{name} does not match the report')
        if active.info['source']==info['source'] and active.info['splits']==info['splits'] and value+1e-6<active.info['metrics'][name]:
            raise ValueError(f'{name} below packaged baseline')
    return dict(candidate=info['version'],active=active.info['version'],auto_promoted=False)


if __name__=='__main__':
    commands={'ready':ready,'ingest':ingest,'reconcile':reconcile,
              'evaluate':lambda:evaluate(Path(sys.argv[2]))}
    print(json.dumps(commands[sys.argv[1]]()))
