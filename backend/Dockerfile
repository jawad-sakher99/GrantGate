# Build context is the repository root, so config/call_rules.json can be copied in.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# The production build passes requirements.txt, so no test tools are shipped.
ARG REQUIREMENTS=requirements-dev.txt
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements-dev.txt ./
RUN pip install --no-cache-dir -r "$REQUIREMENTS" && useradd --system --create-home app \
    && mkdir /app/media && chown app /app/media
COPY config /app/config
COPY backend ./
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000"]
