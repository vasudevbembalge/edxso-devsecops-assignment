FROM python:3.12-alpine

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB=/data/studio.db

RUN apk upgrade --no-cache

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN addgroup -g 10001 appgroup && \
    adduser -D -u 10001 -G appgroup appuser && \
    mkdir -p /data && \
    chown 10001:10001 /data

COPY api.py core.py auth.py index.html ui.js ./

USER 10001:10001

CMD ["python", "api.py"]