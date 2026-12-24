"""Local Spark driver sink. A single atomic object per layer and batch."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

BUCKET = 'finstream'


def upload(key, path):
    from minio import Minio
    from minio.error import S3Error
    client = Minio('minio:9000', os.environ['MINIO_ROOT_USER'],
                   os.environ['MINIO_ROOT_PASSWORD'], secure=False)
    if not client.bucket_exists(BUCKET):
        try:
            client.make_bucket(BUCKET)
        except S3Error as exc:
            if exc.code not in ('BucketAlreadyOwnedByYou','BucketAlreadyExists'):
                raise
    client.fput_object(BUCKET, key, str(path))


def write_layer(frame, batch_id, layer, put=upload):
    # Consume the entire stateful batch, including batches with no output rows.
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / 'out'
        frame.coalesce(1).write.parquet(str(target))
        part, = target.glob('part-*.parquet')
        put(f'{layer}/batch-{batch_id:020d}.parquet',part)


def bronze(frame, batch_id):
    write_layer(frame,batch_id,'bronze')


def silver(frame, batch_id):
    write_layer(frame,batch_id,'silver')


def gold(frame, batch_id):
    write_layer(frame.selectExpr('window.start as minute_utc','transactions','volume','alerts'),
                batch_id,'gold')
