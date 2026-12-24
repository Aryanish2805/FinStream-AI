"""Scheduled Spark batch over the recent private Kafka log. Publish only complete minutes."""
import time
from pyspark.sql import SparkSession, functions as F
spark = SparkSession.builder.appName('FinStreamMinutes').config('spark.sql.session.timeZone','UTC').getOrCreate()
spark.sparkContext.setLogLevel('WARN')
broker='finstream-ingest.railway.internal:9092'
end=int(time.time()//60)*60
raw=(spark.read.format('kafka').option('kafka.bootstrap.servers',broker)
     .option('subscribe','transactions').option('startingOffsets','earliest')
     .option('endingOffsets','latest').load())
events=(raw.select(F.from_json(F.col('value').cast('string'),'seq LONG, cents LONG, reason STRING').alias('e'))
        .select('e.*').filter((F.col('seq')>=end-3600)&(F.col('seq')<end)).dropDuplicates(['seq']))
minutes=(events.groupBy(F.from_unixtime('seq','yyyy-MM-dd HH:mm:00').alias('minute_utc'))
         .agg(F.count('*').alias('transactions'),F.sum('cents').alias('cents'),
              F.sum((F.col('reason')!='Routine').cast('int')).alias('alerts')).filter('transactions = 60')
         .orderBy(F.desc('minute_utc')).limit(60).cache())
count=minutes.count()
if not count:
    raise RuntimeError('No complete minute in the last hour')
(minutes.selectExpr("minute_utc AS key","to_json(struct(*)) AS value").write.format('kafka')
 .option('kafka.bootstrap.servers',broker).option('topic','minutes').save())
print('FinStream published',count,'complete minutes ending before',end,flush=True)
spark.stop()
