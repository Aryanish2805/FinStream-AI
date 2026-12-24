import tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import app

class OverviewTest(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d,patch.object(app,'path',d+'/test.db'),patch.object(app,'history',False),patch.object(app,'kafka',False):
            with TestClient(app.app) as client:
                data=client.get('/api/overview').json()
                self.assertTrue(data['worker'])
                self.assertEqual(data['source'],'Simulator')
                rows=data['rows']
                self.assertGreaterEqual(len(rows),30)
                self.assertLessEqual(len(rows),600)
                self.assertGreater(rows[0]['seq'],rows[-1]['seq'])
                self.assertEqual(rows[0]['review'],rows[0]['score']>=data['model']['threshold'])
                self.assertIn('shap',rows[0])
