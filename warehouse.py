"""Single-worker Silver ingestion. PostgreSQL owns the canonical transaction ID."""
import json
import os
import time
from urllib.request import Request, urlopen

SCHEMA = """
CREATE TABLE IF NOT EXISTS dim_account(account text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS dim_kind(kind text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS fact_transaction(
 id text PRIMARY KEY, account text NOT NULL REFERENCES dim_account,
 kind text NOT NULL REFERENCES dim_kind, occurred timestamptz NOT NULL,
 paise bigint NOT NULL CHECK(paise>0), alert boolean NOT NULL,
 published boolean DEFAULT false NOT NULL);
CREATE INDEX IF NOT EXISTS pending ON fact_transaction(id) WHERE NOT published;
CREATE TABLE IF NOT EXISTS loaded_files(name text PRIMARY KEY, etag text NOT NULL);
CREATE OR REPLACE VIEW customer_summary AS
 SELECT account,count(*) AS transactions,sum(paise)/100.0 AS inr,
 count(*) FILTER (WHERE alert) AS alerts FROM fact_transaction GROUP BY account;
"""
DDL = """CREATE TABLE IF NOT EXISTS transactions
(id String, account String, kind LowCardinality(String), epoch Int64, paise UInt64, alert UInt8)
ENGINE=ReplacingMergeTree ORDER BY id"""
REPORT = """SELECT account,count() AS transactions,sum(paise) AS total_paise,
sum(alert) AS alerts FROM transactions FINAL GROUP BY account
ORDER BY total_paise DESC, account LIMIT 10"""
DAILY = """SELECT toDate(toDateTime(epoch,'UTC')) AS day,kind,count() AS transactions,
sum(paise) AS total_paise,sum(alert) AS alerts FROM transactions FINAL
GROUP BY day,kind ORDER BY day DESC,kind LIMIT 35"""
INSERT = 'INSERT INTO transactions FORMAT JSONEachRow\n'


def query(sql):
    request = Request('http://clickhouse:8123/?wait_end_of_query=1',data=sql.encode(),
                      headers={'X-ClickHouse-User':'finstream','X-ClickHouse-Key':os.environ['CH_PASSWORD']})
    with urlopen(request,timeout=25) as response:
        return response.read().decode()


def load(db,name,etag,stream):
    import pyarrow.parquet as pq
    rows = []
    for item in pq.read_table(stream,columns=['id','account','kind','timestamp','inr']).to_pylist():
        amount = int(item['inr']*100)
        flag = amount >= 5000000 and item['kind'] in ('TRANSFER','CASH_OUT')
        rows.append((item['id'],item['account'],item['kind'],item['timestamp'],amount,flag))
    with db.transaction(), db.cursor() as cur:
        cur.executemany('INSERT INTO dim_account VALUES (%s) ON CONFLICT DO NOTHING',
                        sorted({(r[1],) for r in rows}))
        cur.executemany('INSERT INTO dim_kind VALUES (%s) ON CONFLICT DO NOTHING',
                        sorted({(r[2],) for r in rows}))
        cur.executemany('''INSERT INTO fact_transaction(id,account,kind,occurred,paise,alert)
                         VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING''', rows)
        cur.execute('''INSERT INTO loaded_files VALUES (%s,%s) ON CONFLICT(name)
                        DO UPDATE SET etag=excluded.etag''',(name,etag))


def publish(db,send=query):
    while True:
        with db.transaction():
            rows=db.execute("""SELECT id,account,kind,floor(extract(epoch from occurred))::bigint,
                             paise,alert::int FROM fact_transaction WHERE NOT published
                             ORDER BY id LIMIT 5000 FOR UPDATE""").fetchall()
            if not rows:
                return
            fields=('id','account','kind','epoch','paise','alert')
            send(INSERT+''.join(json.dumps(dict(zip(fields,row)))+'\n' for row in rows))
            db.execute('UPDATE fact_transaction SET published=true WHERE id=ANY(%s)',([r[0] for r in rows],))


def database():
    import psycopg
    return psycopg.connect(host='postgres',user='finstream',dbname='finstream',
                           password=os.environ['PG_PASSWORD'],autocommit=True,
                           options='-c timezone=UTC',connect_timeout=10)


def storage():
    from minio import Minio
    return Minio('minio:9000',os.environ['MINIO_ROOT_USER'],os.environ['MINIO_ROOT_PASSWORD'],secure=False)


def sync(db,client,require_data=False):
    from io import BytesIO
    db.execute(SCHEMA)
    query(DDL)
    publish(db)
    count=0
    found=False
    if client.bucket_exists('finstream'):
        known=dict(db.execute('SELECT name,etag FROM loaded_files').fetchall())
        for obj in client.list_objects('finstream',prefix='silver/',recursive=True):
            if not obj.object_name.endswith('.parquet'):
                continue
            found=True
            if known.get(obj.object_name)==obj.etag:
                continue
            res=client.get_object('finstream',obj.object_name)
            try:
                load(db,obj.object_name,obj.etag,BytesIO(res.read()))
            finally:
                res.close()
                res.release_conn()
            publish(db)
            count+=1
            print('Loaded',obj.object_name,flush=True)
    if require_data and not found:
        raise RuntimeError('Missing Silver parquet files')
    return count


def main():
    client=storage()
    with database() as db:
        while True:
            sync(db,client)
            time.sleep(15)


if __name__=='__main__':
    main()
