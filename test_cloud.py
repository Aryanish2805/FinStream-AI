import unittest,random,subprocess,json
from risk import Engine,features,KINDS

class Cloud(unittest.TestCase):
    def test_parity(self):
        rng=random.Random(42)
        cases=[dict(kind=rng.choice(KINDS),cents=rng.randrange(1,30000000),prior_cents=[rng.randrange(1,10000000) for _ in range(i%6)]) for i in range(500)]
        expected=Engine().score([features(t['cents'],t['kind'],t['prior_cents']) for t in cases])
        actual=json.loads(subprocess.check_output(['node','-e',"console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(require('./cloud/score').score)))"],input=json.dumps(cases).encode()))
        for a,b in zip(actual,expected,strict=True):
            for key in ['review','unusual']:
                self.assertEqual(a[key],b[key])
            for key in ['score','base','anomaly_score']:
                self.assertAlmostEqual(a[key],b[key],delta=1e-5)
            for key in b['shap']:
                self.assertAlmostEqual(a['shap'][key],b['shap'][key],delta=1e-5)
