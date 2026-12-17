FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    KOUMA_DEVICE=cpu \
    KOUMA_DB_PATH=/data/kouman.sqlite3 \
    KOUMA_API_KEYS_DB=/data/api_keys.sqlite3 \
    PORT=7860

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /data /srv/data \
    && chmod 777 /data

WORKDIR /srv/backend
COPY backend/requirements.txt backend/requirements-model.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && python -m pip install --no-cache-dir "transformers>=4.41,<5" -r requirements-model.txt \
    && python -m pip install --no-cache-dir python-multipart google-auth PyJWT scipy soundfile numpy requests

COPY data/orange_idioms.json /srv/data/orange_idioms.json
COPY backend/app ./app
COPY backend/config ./config
COPY backend/frontend ./frontend
COPY backend/scripts ./scripts

EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --workers 1"]
