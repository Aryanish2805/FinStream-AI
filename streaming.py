from sample_event import sample
import json
import os
import random
import sys
import time
import uuid
from pipeline import connect, ingest

TOPIC = 'transactions'
BROKER = os.getenv('BROKER', 'kafka:9092')


def publish():
    from kafka import KafkaProducer
    producer = KafkaProducer(bootstrap_servers=BROKER, acks='all')
    while True:
        account,kind,cents,_=sample(random)
        event=dict(id=uuid.uuid4().hex,account=account,kind=kind,amount=cents/100)
        producer.send(TOPIC, key=account.encode(), value=json.dumps(event).encode()).get(timeout=30)
        time.sleep(0.2)


def process(db, message, commit):
    try:
        data = json.loads(message.value)
        key, account, kind, amount = (data[k] for k in ('id','account','kind','amount'))
        if not all(isinstance(s,str) and s.strip() for s in (key,account,kind)):
            raise ValueError
        if message.key != account.encode() or not isinstance(amount,(int,float,str)):
            raise ValueError
    except (ValueError, TypeError, KeyError):
        result = 'invalid'
    else:
        with db:
            result = ingest(db,key,account,kind,amount)
    if result == 'invalid':
        print('Rejected',message.partition,message.offset,flush=True)
    # A crash before this commit can replay a persisted event. IDs are unique.
    commit()
    return result


def consume():
    from kafka import KafkaConsumer
    db = connect(os.getenv('STREAM_DB','stream.db'))
    consumer = KafkaConsumer(TOPIC, bootstrap_servers=BROKER,
                             group_id='finstream-v1', auto_offset_reset='earliest',
                             enable_auto_commit=False)
    while True:
        for records in consumer.poll(timeout_ms=1000, max_records=1).values():
            for msg in records:
                process(db,msg,consumer.commit)


if __name__ == '__main__':
    {'publish':publish,'consume':consume}[sys.argv[1]]()
