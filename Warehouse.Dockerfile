FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "psycopg[binary]==3.2.9" minio==7.2.15 pyarrow==19.0.1
COPY warehouse.py ./
CMD ["python","warehouse.py"]
