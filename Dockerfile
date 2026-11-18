
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 appuser

COPY src/ src/
COPY configs/ configs/
COPY reports/legacy_audit.json reports/repaired_audit.json reports/
COPY artifacts/versions/ artifacts/versions/

RUN mkdir -p /app/.runtime \
    && chown appuser:appuser /app/.runtime

USER appuser

EXPOSE 8000

CMD ["uvicorn", "modelrescue.api:app", "--host", "0.0.0.0", "--port", "8000"]
