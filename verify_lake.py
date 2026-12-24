"""Run inside the Spark container after the Kafka producer starts."""
from lake import BUCKET
from minio import Minio
import os,time

client=Minio('minio:9000',os.environ['MINIO_ROOT_USER'],os.environ['MINIO_ROOT_PASSWORD'],secure=False)
for attempt in range(36):
    if client.bucket_exists(BUCKET):
        keys={o.object_name.split('/')[0] for o in client.list_objects(BUCKET,recursive=True)
              if o.size and o.object_name.endswith('.parquet')}
        if {'bronze','silver','gold'} <= keys:
            print('PASS: Parquet objects found in all three layers')
            break
    time.sleep(5)
else:
    raise SystemExit('Missing lake objects. Check docker compose logs spark minio')
