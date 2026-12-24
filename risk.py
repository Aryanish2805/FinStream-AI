"""Shared pre-transaction features and local inference."""
from pathlib import Path
import json, math
import numpy as np
import xgboost as xgb
from sklearn.ensemble import IsolationForest

from sample_event import KINDS
NAMES = ['Amount','Prior mean','Amount vs history','Prior count'] + list(KINDS)
ROOT = Path(__file__).parent / 'model'


def features(cents, kind, previous):
    mean = sum(previous)/len(previous) if previous else 0
    amount = math.log1p(cents/100)
    baseline = math.log1p(mean/100)
    return [amount,baseline,amount-baseline if previous else 0,len(previous),
            *[int(k==kind) for k in KINDS]]


def forest(reference):
    return IsolationForest(n_estimators=64,random_state=17,n_jobs=1).fit(reference)


class Engine:
    def __init__(self, root=ROOT):
        self.info=json.loads((root/'metrics.json').read_text())
        self.model=xgb.Booster(params={'nthread':1})
        self.model.load_model(root/'classifier.ubj')
        self.model.set_param({'nthread':1})
        self.detector=forest(np.load(root/'reference.npy',allow_pickle=False))

    def score(self, rows):
        X=np.asarray(rows,dtype=np.float32)
        matrix=xgb.DMatrix(X,nthread=1)
        scores=self.model.predict(matrix)
        contributions=self.model.predict(matrix,pred_contribs=True)
        unusual=-self.detector.score_samples(X)
        return [dict(score=float(p),review=bool(p>=self.info['threshold']),
                     anomaly_score=float(a),unusual=bool(a>=self.info['anomaly_threshold']),
                     base=float(c[-1]),shap=dict(zip(NAMES,map(float,c[:-1]))))
                for p,a,c in zip(scores,unusual,contributions)]


def score_batch(db, engine):
    version=engine.info['version']
    db.execute('''CREATE TABLE IF NOT EXISTS predictions(
                  seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE, version TEXT, result TEXT)''')
    db.execute('CREATE INDEX IF NOT EXISTS account_history ON events(account)')
    db.execute('CREATE INDEX IF NOT EXISTS prediction_version ON predictions(version,seq)')
    last=db.execute('SELECT coalesce(max(seq),0) FROM predictions WHERE version=?',(version,)).fetchone()[0]
    batch=db.execute('SELECT rowid,id,account,kind,cents FROM events WHERE rowid>? ORDER BY rowid LIMIT 512',(last,)).fetchall()
    if not batch:
        return 0
    vectors=[]
    for seq,key,account,kind,cents in batch:
        past=[r[0] for r in db.execute('SELECT cents FROM events WHERE account=? AND rowid<? ORDER BY rowid DESC LIMIT 5',(account,seq))]
        vectors.append(features(cents,kind,past))
    with db:
        db.executemany('INSERT OR REPLACE INTO predictions VALUES(?,?,?,?)',
                       [(r[0],r[1],version,json.dumps(s)) for r,s in zip(batch,engine.score(vectors))])
    return len(batch)
