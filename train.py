from sample_event import sample
import argparse, csv, random, json, os
from collections import deque
from decimal import Decimal
from pathlib import Path
from sklearn.metrics import precision_recall_curve,precision_score,recall_score,f1_score,roc_auc_score,average_precision_score,confusion_matrix
from risk import ROOT, KINDS, NAMES, features, forest, np, xgb


def synthetic(n):
    rng=random.Random(17)
    for i in range(n):
        yield i,*sample(rng)



def paysim(path,n):
    with open(path,encoding='utf-8-sig',newline='') as f:
        for i,row in enumerate(csv.DictReader(f)):
            if i>=n:
                break
            value=Decimal(row['amount'])*100
            if value>0 and value==int(value) and value<10**15:
                yield int(row['step']),row['nameOrig'],row['type'],int(value),int(row['isFraud'])


def prepare(source):
    history={}
    X,y,steps=[],[],[]
    for step,account,kind,cents,label in source:
        if steps and step<steps[-1]:
            raise ValueError('Sort CSV by step before training')
        if kind not in KINDS or not account or label not in (0,1):
            raise ValueError('Invalid labeled transaction')
        previous=history.setdefault(account,deque(maxlen=5))
        X.append(features(cents,kind,previous))
        previous.append(cents)
        y.append(label)
        steps.append(step)
    if len(y)<100:
        raise ValueError('Need at least 100 usable events')
    a,b=np.searchsorted(steps,[steps[int(len(y)*p)] for p in (.70,.85)])
    if any(len(set(s))!=2 for s in (y[:a],y[a:b],y[b:])):
        raise ValueError('Each time split needs both classes. Increase --rows.')
    return np.asarray(X,dtype=np.float32),np.array(y),int(a),int(b)


def report(out,info,prob,test):
    bins={}
    for score,label in zip(prob,test):
        pair=bins.setdefault(float(score),[0,0])
        pair[1-int(label)]+=1
    data=dict(source=info['source'],n=len(test),positives=int(test.sum()),
              auc=info['metrics']['roc_auc'],cut=info['threshold'],
              bins=[[score,*pair] for score,pair in bins.items()])
    template=Path(__file__).with_name('report_template.html').read_text(encoding='utf-8')
    (out/'Threshold-Lab.html').write_text(template.replace('DATASET',json.dumps(data)),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--paysim')
    parser.add_argument('--rows',type=int)
    parser.add_argument('--output',type=Path,default=ROOT)
    args=parser.parse_args()
    source=paysim(args.paysim,args.rows or 500000) if args.paysim else synthetic(args.rows or 60000)
    X,y,a,b=prepare(source)
    params=dict(n_estimators=95,max_depth=4,learning_rate=.09,random_state=17,n_jobs=2,tree_method='hist')
    model=xgb.XGBClassifier(**params).fit(X[:a],y[:a])
    val=model.predict_proba(X[a:b])[:,1]
    p,r,t=precision_recall_curve(y[a:b],val)
    cutoff=float(t[np.argmax((2*p*r/(p+r+1e-12))[:-1])])
    normals=X[:a][y[:a]==0]
    ref=normals[np.random.default_rng(17).choice(len(normals),min(2048,len(normals)),replace=False)]
    iso=forest(ref)
    limit=float(np.quantile(-iso.score_samples(X[a:b][y[a:b]==0]),.99))
    prob=model.predict_proba(X[b:])[:,1]
    pred=prob>=cutoff
    test=y[b:]
    metrics=dict(precision=float(precision_score(test,pred,zero_division=0)),
                 recall=float(recall_score(test,pred)),f1=float(f1_score(test,pred)),
                 roc_auc=float(roc_auc_score(test,prob)),average_precision=float(average_precision_score(test,prob)),
                 isolation_auc=float(roc_auc_score(test,-iso.score_samples(X[b:]))),
                 prevalence=float(test.mean()))
    os.environ.setdefault('MLFLOW_ALLOW_FILE_STORE','true')
    import mlflow
    mlflow.set_tracking_uri(Path('mlruns').resolve().as_uri())
    mlflow.set_experiment('FinStream')
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    with mlflow.start_run() as run:
        info=dict(version=run.info.run_id,source='PaySim' if args.paysim else 'Synthetic demo',
                  features=NAMES,threshold=cutoff,anomaly_threshold=limit,
                  splits=[a,b-a,len(test)],metrics=metrics,confusion=confusion_matrix(test,pred).tolist())
        mlflow.log_params(dict(**params,source=info['source'],rows=len(y),threshold=cutoff,anomaly_threshold=limit))
        mlflow.log_metrics(metrics)
        model.get_booster().save_model(out/'classifier.ubj')
        np.save(out/'reference.npy',ref)
        (out/'metrics.json').write_text(json.dumps(info,indent=2))
        report(out,info,prob,test)
        for file in ["Threshold-Lab.html",'metrics.json','classifier.ubj','reference.npy']:
            mlflow.log_artifact(str(out/file))
        print(json.dumps(info,indent=2))

if __name__=='__main__':
    main()
