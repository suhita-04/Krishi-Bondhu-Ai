FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend

# Run as an unprivileged user; the SQLite database and caches live in /app/backend/data.
RUN useradd --create-home --uid 1000 appuser && chown -R appuser:appuser /app/backend/data
USER appuser

EXPOSE 8000
# Secrets (NASA_API_KEY, JWT_SECRET) are passed at runtime:  docker run --env-file .env -p 8000:8000 krishi-bondhu
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
