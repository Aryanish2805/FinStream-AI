import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock,patch
from types import SimpleNamespace
import jobs,warehouse


class JobTests(unittest.TestCase):
    @patch('warehouse.storage')
    def test_lake_freshness(self,storage):
        client=storage.return_value
        client.bucket_exists.return_value=False
        with self.assertRaises(RuntimeError):
            jobs.ready()
        client.bucket_exists.return_value=True
        file=SimpleNamespace(object_name='silver/test.parquet',size=45,last_modified=datetime.now(timezone.utc)-timedelta(minutes=17))
        client.list_objects.return_value=[file]
        with self.assertRaises(RuntimeError):
            jobs.ready()
        file.last_modified=datetime.now(timezone.utc)
        self.assertTrue(jobs.ready())

    @patch('warehouse.query')
    @patch('warehouse.database')
    def test_mismatch(self,connection,query):
        row=connection.return_value.__enter__.return_value.execute.return_value.fetchone
        query.return_value='2\t5001025\t1\n'
        for values in [(2,5001025,1,1),(2,5001024,1,0),(1,5001025,1,0),(2,5001025,0,0),(0,0,0,0)]:
            row.return_value=values
            with self.assertRaises(RuntimeError):
                jobs.reconcile()
        row.return_value=(2,5001025,1,0)
        self.assertEqual(jobs.reconcile()['paise'],5001025)

    @patch('warehouse.query')
    @patch('warehouse.publish')
    @patch('warehouse.load')
    def test_retry_after_publish_failure(self,load,publish,query):
        db,client=MagicMock(),MagicMock()
        client.get_object.return_value.read.return_value=b"fixture"
        client.list_objects.return_value=[SimpleNamespace(object_name='silver/a.parquet',etag='v1')]
        db.execute.return_value.fetchall.side_effect=[[],[('silver/a.parquet','v1')]]
        publish.side_effect=[None,ConnectionError('lost response'),None]
        with self.assertRaises(ConnectionError):
            warehouse.sync(db,client,True)
        self.assertEqual(warehouse.sync(db,client,True),0)
        self.assertEqual(publish.call_count,3)
        self.assertEqual(load.call_count,1)
        client.get_object.return_value.release_conn.assert_called_once()
