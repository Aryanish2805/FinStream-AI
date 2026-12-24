import json, time
from urllib.request import urlopen

def count():
    with urlopen('http://localhost:8000/api/feed',timeout=5) as response:
        data=json.load(response)
    if not data['kafka']:
        raise RuntimeError('Expected Kafka mode')
    return data['total']

start=count()
for _ in range(60):
    time.sleep(1)
    end=count()
    if end>start:
        print('PASS: stored events increased from',start,'to',end)
        break
else:
    raise SystemExit('No new events. Check docker compose logs consumer producer kafka')
