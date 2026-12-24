FROM eclipse-temurin:17-jre AS java
FROM python:3.12-slim
COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
RUN apt-get update && apt-get install -y --no-install-recommends bash procps && pip install --no-cache-dir pyspark==3.5.5
RUN pip install --no-cache-dir minio==7.2.15
ENV PYTHONPATH=/app
COPY analytics.py verify_lake.py lake.py /app/
CMD ["spark-submit","--master","local[2]","--conf","spark.sql.shuffle.partitions=3","--repositories","https://repo.maven.apache.org/maven2","--packages","org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.5","/app/analytics.py"]
