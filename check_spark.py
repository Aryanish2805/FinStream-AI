import tempfile, os, json
from pathlib import Path
import lake, shutil
from analytics import clean, SparkSession,summarize,snapshot

with tempfile.TemporaryDirectory() as d:
    os.environ['METRICS_DIR']=d
    root=Path(d)
    spark=(SparkSession.builder.master('local[2]').config('spark.sql.shuffle.partitions','2')
           .config('spark.sql.session.timeZone','UTC').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    src=spark.readStream.schema('timestamp timestamp,key string,value string').json(d)
    for i,items in enumerate([[('a',50000),('b',-2)],[('a',50000),('c',10.25)]]):
        with (root/f'{i}.json').open('w') as f:
            for key,amount in items:
                value=json.dumps(dict(id=key,account='C1',kind='TRANSFER',amount=amount))
                print(json.dumps(dict(timestamp='2026-01-01T10:00:05Z',key='C1',value=value)),file=f)
        query=(summarize(src).writeStream.outputMode('complete').foreachBatch(snapshot)
               .option('checkpointLocation',d+'/_checkpoint').trigger(availableNow=True).start())
        query.awaitTermination()
        (root/'latest.json').rename(root/'_result')
    result=json.loads((root/'_result').read_text())['minutes']
    print(result)
    assert result==[dict(minute_utc='2026-01-01 10:00:00',transactions=2,volume='50010.25',alerts=1)]
    def local(key, path):
        out = root / '_lake' / key
        out.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(path,out)
    raw = spark.read.schema(src.schema).json(d)
    valid = clean(raw)
    for name,frame in [('bronze',raw),('silver',valid),('gold',summarize(raw))]:
        lake.write_layer(frame,0,name,local)
        if name == 'bronze':
            lake.write_layer(frame,0,name,local)
        files = list((root/'_lake'/name).glob('*.parquet'))
        assert len(files)==1
        stored = spark.read.parquet(str(files[0]))
        assert stored.count()=={'bronze':4,'silver':2,'gold':1}[name]
        if name=='gold':
            assert str(stored.first().volume)=='50010.25'
    print('Lake round trip passed')
    spark.stop()
