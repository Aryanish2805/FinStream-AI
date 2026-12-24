"""Exercise actual loader SQL via a socket-free PostgreSQL backend on Linux."""
import re, subprocess, json, tempfile, pgserver
from contextlib import nullcontext
from pathlib import Path
from psycopg.sql import Literal
from chdb.session import Session
import warehouse as w
import pyarrow as pa, pyarrow.parquet as pq
from io import BytesIO
from datetime import datetime
from decimal import Decimal

binpath=Path(pgserver.__file__).parent/'pginstall/bin'
class Local:
    def transaction(self):
        return nullcontext()
    def cursor(self):
        return nullcontext(self)
    def executemany(self,sql,rows):
        for row in rows:
            self.execute(sql,row)
    def execute(self,sql,args=()):
        sql=' '.join(sql.split()) % tuple(Literal(a).as_string() for a in args)
        result=subprocess.run([binpath/'postgres','--single','-D',directory,'postgres'],
                              input=sql+';\n',capture_output=True,text=True,check=True)
        assert 'ERROR:' not in result.stderr,result.stderr
        return result.stdout

with tempfile.TemporaryDirectory() as directory:
    subprocess.run([binpath/'initdb','-D',directory,'-A','trust'],capture_output=True,check=True)
    db=Local()
    db.execute(w.SCHEMA)
    data=BytesIO()
    pq.write_table(pa.table(dict(id=['a','a','b'],account=['C1']*3,kind=['TRANSFER']*2+['PAYMENT'],
                   timestamp=[datetime(2026,1,1)]*3,inr=[Decimal('50000.00')]*2+[Decimal('10.25')])),data)
    for key in ['one','one','two']:
        w.load(db,key,'etag',BytesIO(data.getvalue()))
    print(db.execute('SELECT * FROM customer_summary'))
    assert 'ok = "t"' in db.execute('SELECT transactions=2 AND inr=50010.25 AND alerts=1 AS ok FROM customer_summary')
    class Pending(Local):
        def execute(self,sql,args=()):
            result=super().execute(sql,args)
            if sql.startswith('SELECT'):
                values=re.findall(r'\d+: [^\n]+? = "([^"]*)"',result)
                assert len(values)%6==0
                parsed=[tuple(values[i:i+3]+list(map(int,values[i+3:i+6]))) for i in range(0,len(values),6)]
                return type('Result',(),{'fetchall':lambda self: parsed})()
    ch=Session()
    ch.query(w.DDL)
    def fail(sql):
        ch.query(sql)
        raise ConnectionError
    try:
        w.publish(Pending(),fail)
    except ConnectionError:
        pass
    assert 'ok = "t"' in db.execute('SELECT count(*)=2 AS ok FROM fact_transaction WHERE NOT published')
    w.publish(Pending(),ch.query)
    assert 'ok = "t"' in db.execute('SELECT count(*)=0 AS ok FROM fact_transaction WHERE NOT published')
    report=json.loads(str(ch.query(w.REPORT,'JSONEachRow')))
    print(report)
    assert [int(report[k]) for k in ('transactions','total_paise','alerts')]==[2,5001025,1]
    print(ch.query(w.DAILY))
