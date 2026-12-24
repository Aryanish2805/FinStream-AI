FROM apache/airflow:2.11.0-python3.12
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && mkdir -p /opt/jobs /opt/airflow/results && chown airflow:root /opt/jobs /opt/airflow/results
USER airflow
ENV PIP_USER=false
RUN python -m venv /opt/jobs && /opt/jobs/bin/python -m pip install --no-cache-dir "psycopg[binary]==3.2.9" minio==7.2.15 pyarrow==19.0.1 numpy==2.3.5 scikit-learn==1.8.0 'xgboost-cpu==3.1.2; platform_machine=="x86_64"' 'xgboost==3.1.2; platform_machine!="x86_64"' mlflow-skinny==3.8.1
COPY --chown=airflow:root *.py report_template.html /opt/project/
COPY --chown=airflow:root model /opt/project/model
COPY --chown=airflow:root dags /opt/project/dags
