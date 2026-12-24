from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from io import BytesIO
import json, pgserver, psycopg, pyarrow as pa, pyarrow.parquet as pq
from chdb.session import Session
import warehouse as w

with TemporaryDirectory() as d:
    pg=pgserver.get_server(Path(d)/'pg')
    ch=Session(str(Path(d)/'ch'))
    ch.query(w.DDL)
    data=BytesIO()
    pq.write_table(pa.table(dict(id=['a','a','b'],account=['C1']*3,kind=['TRANSFER']*2+['PAYMENT'],
                   timestamp=[datetime(2026,1,1)]*3,inr=[Decimal('50000.00')]*2+[Decimal('10.25')])),data)
    with psycopg.connect(pg.get_uri(),autocommit=True) as db:
        db.execute(w.SCHEMA)
        for name in ['one','one','two']:
            w.load(db,name,'etag',BytesIO(data.getvalue()))
        assert db.execute('select * from customer_summary').fetchone()==('C1',2,Decimal('50010.25'),1)
        def failure(sql):
            ch.query(sql)
            raise ConnectionError('lost response')
        try:
            w.publish(db,failure)
        except ConnectionError:
            pass
        assert db.execute('select count(*) from fact_transaction where not published').fetchone()==(2,)
        w.publish(db,ch.query)
        assert db.execute('select count(*) from fact_transaction where not published').fetchone()==(0,)
        result=json.loads(str(ch.query(w.REPORT,'JSONEachRow')))
        print(result)
        assert [int(result[k]) for k in ('transactions','total_paise','alerts')]==[2,5001025,1]
        print(ch.query(w.DAILY))
    ch.close()
    pg.cleanup()
