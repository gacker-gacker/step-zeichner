FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libxrender1 libxext6 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD gunicorn app:app --bind 0.0.0.0:${PORT:-10000} --workers 1 --timeout 600
