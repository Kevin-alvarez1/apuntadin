FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg chromium && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY requirements.txt requirements-ia.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-ia.txt
ENV LD_LIBRARY_PATH=/usr/local/lib/python3.12/site-packages/nvidia/cublas/lib:/usr/local/lib/python3.12/site-packages/nvidia/cudnn/lib
ENV HF_HOME=/app/modelos
COPY . .
RUN useradd -m -u 1000 app && mkdir -p /app/data /app/modelos && chown app /app/data /app/modelos
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
ENV DENO_DIR=/tmp/deno XDG_CACHE_HOME=/tmp/cache