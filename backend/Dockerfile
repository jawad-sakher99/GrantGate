# Build context is the repository root, so config/call_rules.json can be copied in.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements-dev.txt ./
# shortcut: dev tools are in the one image; split the stages when the prod compose file is added
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY config /app/config
COPY backend ./
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000"]
