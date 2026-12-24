import asyncio, os
from contextlib import asynccontextmanager, closing
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pipeline import connect, simulate

import json
from risk import Engine,score_batch,features,KINDS
from pydantic import BaseModel,Field
from fastapi import HTTPException

def run_batch(engine):
    with closing(connect(path)) as db:
        return score_batch(db,engine)

class Transaction(BaseModel):
    kind: str
    cents: int = Field(gt=0,lt=10**15,strict=True)
    prior_cents: list[int] = Field(default_factory=list,max_length=5)

kafka = os.getenv('FINSTREAM_MODE') == 'kafka'
history = os.getenv('FINSTREAM_MODE') == 'paysim'
path = 'paysim.db' if history else os.getenv('STREAM_DB','stream.db')

@asynccontextmanager
async def lifespan(app):
    with closing(connect(path)) as db:
        async def stream():
            while True:
                simulate(db, 5)
                await asyncio.sleep(1)
        if not history and not kafka:
            simulate(db, 30)
            task = asyncio.create_task(stream())
        engine=Engine()
        app.state.engine=engine
        score_batch(db,engine)
        async def predict():
            while True:
                size=await asyncio.to_thread(run_batch,engine)
                await asyncio.sleep(0.05 if size==512 else 1)
        worker=asyncio.create_task(predict())
        app.state.worker=worker
        try:
            yield
        finally:
            worker.cancel()
            await asyncio.gather(worker,return_exceptions=True)
            if not history and not kafka:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

app = FastAPI(lifespan=lifespan)

@app.get("/evaluation")
def evaluation():
    return FileResponse("model/Threshold-Lab.html")

@app.get('/api/model')
def model_info():
    return app.state.engine.info


@app.post('/api/score')
def score(transaction:Transaction):
    if transaction.kind not in KINDS or any(not 0<c<10**15 for c in transaction.prior_cents):
        raise HTTPException(422,'Invalid transaction kind or prior amount')
    return app.state.engine.score([features(transaction.cents,transaction.kind,transaction.prior_cents)])[0]


@app.get('/api/risk')
def risk(review_only:bool=False):
    if app.state.worker.done():
        raise HTTPException(503,'Scoring stopped. Check the database and restart.')
    model=app.state.engine.info
    where="AND json_extract(p.result,'$.review')=1" if review_only else ""
    with closing(connect(path)) as db:
        rows=db.execute(f"""SELECT e.id,e.account,e.kind,e.cents,p.result FROM predictions p
                       JOIN events e ON e.id=p.event_id WHERE p.version=? {where}
                       ORDER BY p.seq DESC LIMIT 12""",(model['version'],)).fetchall()
        return dict(source=model['source'],threshold=model['threshold'],
                    rows=[dict(id=r[0],account=r[1],kind=r[2],cents=r[3],**json.loads(r[4])) for r in rows])


@app.get('/')
def home():
    return FileResponse('index.html')

@app.get('/api/overview')
def overview():
    import time
    model=app.state.engine.info
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        last=db.execute('SELECT rowid,received FROM events ORDER BY rowid DESC LIMIT 1').fetchone()
        records=db.execute("""SELECT p.seq,e.id,e.account,e.kind,e.cents,e.received,e.reason,p.result
            FROM predictions p JOIN events e ON e.id=p.event_id
            WHERE p.version=? ORDER BY p.seq DESC LIMIT 600""",(model['version'],)).fetchall()
    rows=[]
    for record in records:
        row=dict(record)
        row.update(json.loads(row.pop('result')))
        rows.append(row)
    return dict(rows=rows,model=model,source='PaySim' if history else 'Kafka' if kafka else 'Simulator',
                worker=not app.state.worker.done(),now=int(time.time()),
                last=last[1] if last else None,pending=(last[0] if last else 0)-(rows[0]['seq'] if rows else 0))

@app.get('/api/feed')
def feed(alerts: bool=False):
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        total = db.execute('SELECT count(*) FROM events').fetchone()[0]
        flagged = db.execute("SELECT count(*) FROM events WHERE reason IN ('Large transfer','Large withdrawal')").fetchone()[0]
        where = "WHERE reason != 'Routine'" if alerts else ''
        rows = db.execute(f'SELECT * FROM events {where} ORDER BY rowid DESC LIMIT 20')
        return dict(total=total, flagged=flagged, history=history, kafka=kafka, rows=list(map(dict,rows)))

@app.get('/api/minutes')
def minutes():
    import json
    from pathlib import Path
    file = Path(os.getenv('METRICS_DIR','/metrics')) / 'latest.json'
    return json.loads(file.read_text()) if file.exists() else {'minutes':[]}

@app.get('/api/warehouse')
def warehouse_report():
    import json
    from fastapi import HTTPException
    from warehouse import query, REPORT, DAILY
    if not os.getenv('CH_PASSWORD'):
        return {'enabled':False}
    try:
        return {'enabled':True, **{name:json.loads(query(sql+' FORMAT JSON'))['data']
              for name,sql in [('customers',REPORT),('daily',DAILY)]}}
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503,'Warehouse starting or unavailable') from exc

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8000)

