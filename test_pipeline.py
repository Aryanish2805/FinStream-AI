import unittest
from pipeline import connect, ingest
from fastapi.testclient import TestClient
import app

class Tests(unittest.TestCase):
    def test_ingestion(self):
        db = connect(':memory:')
        for amount in ['NaN',0,-10,'abc','1.005']:
            self.assertEqual(ingest(db,'a','C1','TRANSFER',amount),'invalid')
        self.assertEqual(ingest(db,'a','C1','TRANSFER',50000),'accepted')
        self.assertEqual(ingest(db,'a','C1','TRANSFER',50000),'duplicate')
        self.assertEqual(db.execute('select reason from events').fetchone()[0],'Large transfer')

    def test_feed(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            app.path = tmp+'/test.db'
            app.history = False
            with TestClient(app.app) as client:
                self.assertEqual(client.get('/').status_code,200)
                self.assertGreaterEqual(client.get('/api/feed').json()['total'],30)
                for row in client.get('/api/feed?alerts=true').json()['rows']:
                    self.assertNotEqual(row['reason'],'Routine')

    def test_replay(self):
        from pipeline import load_csv
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)/'sample.csv'
            p.write_text('nameOrig,type,amount\nC1,TRANSFER,49999.99\nC2,CASH_OUT,bad\n')
            db = connect(':memory:')
            self.assertEqual(load_csv(db,p),dict(accepted=1,duplicate=0,invalid=1))
            self.assertEqual(load_csv(db,p)['duplicate'],1)
            self.assertEqual(db.execute('select reason from events').fetchone()[0],'Routine')
