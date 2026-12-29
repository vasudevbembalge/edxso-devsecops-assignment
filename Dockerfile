FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001:10001 /data
COPY api.py core.py auth.py index.html ui.js ./
USER 10001:10001
ENV DB=/data/studio.db PYTHONDONTWRITEBYTECODE=1
CMD ["python","api.py"]
