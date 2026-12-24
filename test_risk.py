import unittest, tempfile, math
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
import app
from pipeline import connect,ingest
from risk import Engine,features,score_batch
from train import prepare, synthetic

class RiskTests(unittest.TestCase):
    def test_chronology(self):
        x,y,a,b=prepare(synthetic(60000))
        self.assertEqual([a,b-a,len(y)-b],[42000,9000,9000])
        engine=Engine()
        if engine.info['source']=='Synthetic demo' and engine.info['splits']==[42000,9000,9000]:
            from sklearn.metrics import confusion_matrix
            pred=engine.model.inplace_predict(x[b:])>=engine.info['threshold']
            self.assertEqual(confusion_matrix(y[b:],pred).tolist(),engine.info['confusion'])

    def test_restart(self):
        engine=Engine()
        db=connect(':memory:')
        with db:
            for i in range(8):
                ingest(db,str(i),'A','TRANSFER',i+1)
        self.assertEqual(score_batch(db,engine),8)
        self.assertEqual(score_batch(db,engine),0)
        import json
        score=json.loads(db.execute("SELECT result FROM predictions WHERE event_id='7'").fetchone()[0])
        self.assertEqual(score,engine.score([features(800,'TRANSFER',[300,400,500,600,700])])[0])

    def test_api(self):
        with tempfile.TemporaryDirectory() as d,patch.object(app,'path',str(Path(d)/'data.db')),patch.object(app,'kafka',False),patch.object(app,'history',False):
            with TestClient(app.app) as client:
                self.assertTrue(client.get('/api/risk').json()['rows'])
                self.assertTrue(all(r['review'] for r in client.get('/api/risk?review_only=true').json()['rows']))
                self.assertEqual(client.post('/api/score',json=dict(kind='BAD',cents=-1)).status_code,422)
                result=client.post('/api/score',json=dict(kind='TRANSFER',cents=3320000)).json()
                margin=result['base']+sum(result['shap'].values())
                self.assertAlmostEqual(result['score'],1/(1+math.exp(-margin)),places=5)
