from sample_event import sample
import csv, random, sqlite3, time, uuid
from decimal import Decimal, InvalidOperation

def connect(path='stream.db'):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS events(
        id TEXT PRIMARY KEY, account TEXT, kind TEXT, cents INTEGER,
        reason TEXT, received INTEGER);
    CREATE INDEX IF NOT EXISTS alerts ON events(reason);
    """)
    return db

def ingest(db, key, account, kind, amount):
    if not key or not account or kind not in ('TRANSFER','CASH_OUT','PAYMENT','CASH_IN','DEBIT'):
        return 'invalid'
    try:
        value = Decimal(str(amount))
        if not value.is_finite() or not 0 < value < 10**13:
            return 'invalid'
        cents = value * 100
        if cents != int(cents):
            return 'invalid'
    except InvalidOperation:
        return 'invalid'
    reason = 'Routine'
    if cents >= 5000000 and kind in ('TRANSFER','CASH_OUT'):
        reason = 'Large transfer' if kind == 'TRANSFER' else 'Large withdrawal'
    cur = db.execute('INSERT INTO events VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',
                     (key, account, kind, int(cents), reason, int(time.time())))
    return 'accepted' if cur.rowcount else 'duplicate'

def simulate(db, count):
    with db:
        for _ in range(count):
            account,kind,cents,_=sample(random)
            ingest(db,uuid.uuid4().hex,account,kind,Decimal(cents)/100)

def load_csv(db, path):
    totals = dict(accepted=0, invalid=0, duplicate=0)
    with open(path, encoding='utf-8-sig', newline='') as source, db:
        reader = csv.DictReader(source)
        if not {'nameOrig','type','amount'} <= set(reader.fieldnames or []):
            raise ValueError('Expected PaySim headers nameOrig,type,amount')
        for i,row in enumerate(reader,1):
            totals[ingest(db,f'paysim-{i}',row['nameOrig'],row['type'],row['amount'])]+=1
            if i%10000==0:
                db.commit()
    return totals

if __name__=='__main__':
    import sys
    print(load_csv(connect('paysim.db'), sys.argv[1]))
