import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from pipeline import connect
from streaming import process
import sqlite3

class Replay(unittest.TestCase):
    def setUp(self):
        self.db = connect(':memory:')
        self.msg = SimpleNamespace(key=b'C1',partition=0,offset=1,
            value=b'{"id":"tx","account":"C1","kind":"TRANSFER","amount":80000}')

    def test_commit_failure(self):
        with self.assertRaises(RuntimeError):
            process(self.db,self.msg,Mock(side_effect=RuntimeError))
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(process(self.db,self.msg,Mock()),'duplicate')
        self.assertEqual(self.db.execute('select count(*) from events').fetchone()[0],1)

    def test_invalid(self):
        self.msg.value=b'bad'
        commit=Mock()
        self.assertEqual(process(self.db,self.msg,commit),'invalid')
        commit.assert_called_once()

    def test_db_failure(self):
        self.db.close()
        commit=Mock()
        with self.assertRaises(sqlite3.Error):
            process(self.db,self.msg,commit)
        commit.assert_not_called()
