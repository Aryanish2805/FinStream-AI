#!/bin/bash
set -eu
export HOME=/tmp
export SPARK_LOCAL_IP=127.0.0.1
exec /opt/spark/bin/spark-submit --master 'local[1]' --driver-memory 480m --conf spark.ui.enabled=false --conf spark.sql.shuffle.partitions=1 --conf spark.jars.ivy=/tmp/ivy --repositories https://repo.maven.apache.org/maven2 --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.5 /tmp/minutes.py
