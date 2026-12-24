FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt kafka-python==2.2.15
COPY *.py index.html ./
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
COPY model/ /app/model/
