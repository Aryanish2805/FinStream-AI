import os, json
from pathlib import Path
from pyspark.sql import SparkSession, functions as F


def clean(source):
    events = source.selectExpr("timestamp", "cast(key as string) as account_key",
                               "cast(value as string) as payload").select(
        "timestamp","account_key",F.from_json("payload","id string, account string, kind string, amount string").alias("e")
    ).select("timestamp","account_key","e.*")
    valid = events.filter("""
        trim(id) <> '' AND trim(account) <> '' AND account = account_key
        AND kind IN ('CASH_IN','CASH_OUT','TRANSFER','PAYMENT','DEBIT')
        AND amount RLIKE '^[0-9]+([.][0-9]{1,2})?$'
    """).withColumn("inr",F.col("amount").cast("decimal(15,2)")).filter("inr > 0")
    if not source.isStreaming:
        return valid.dropDuplicates(["id"])
    return valid.withWatermark("timestamp","5 minutes").dropDuplicatesWithinWatermark(["id"])


def summarize(source):
    return clean(source).groupBy(F.window("timestamp","1 minute")).agg(
        F.count("*").alias("transactions"), F.sum("inr").alias("volume"),
        F.sum(F.expr("CASE WHEN kind IN ('TRANSFER','CASH_OUT') AND inr >= 50000 THEN 1 ELSE 0 END")).alias("alerts")
    )


def snapshot(batch, batch_id):
    root = Path(os.getenv("METRICS_DIR","/metrics"))
    rows = batch.orderBy(F.desc("window")).limit(60).selectExpr(
        "cast(window.start as string) as minute_utc","transactions","cast(volume as string) as volume","alerts").collect()
    if rows:
        tmp = root / 'pending.json'
        tmp.write_text(json.dumps(dict(batch=batch_id,minutes=[r.asDict() for r in rows])))
        tmp.replace(root / 'latest.json')


if __name__ == '__main__':
    spark = SparkSession.builder.appName('FinStream').config('spark.sql.session.timeZone','UTC').getOrCreate()
    source = (spark.readStream.format('kafka').option('kafka.bootstrap.servers','kafka:9092')
              .option('subscribe','transactions').option('startingOffsets','earliest')
              .option('maxOffsetsPerTrigger',10000).load())
    if os.getenv('ENABLE_LAKE') == '1':
        from lake import bronze, silver, gold
        for frame, sink, mode in [(source, bronze, 'append'), (clean(source), silver, 'append'),
                                  (summarize(source), gold, 'complete')]:
            (frame.writeStream.outputMode(mode).foreachBatch(sink)
             .option('checkpointLocation','/metrics/lake/'+sink.__name__)
             .trigger(processingTime='60 seconds').start())
    (summarize(source).writeStream.outputMode('complete').foreachBatch(snapshot)
     .option('checkpointLocation','/metrics/checkpoint').trigger(processingTime='10 seconds')
     .start())
    spark.streams.awaitAnyTermination()
