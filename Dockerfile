
FROM python:3.14.8-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /uvx /usr/local/bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project --python /usr/local/bin/python

RUN useradd --create-home --uid 10001 appuser

COPY src/ src/
RUN uv sync --frozen --no-dev --python /usr/local/bin/python
COPY configs/ configs/
COPY reports/legacy_audit.json reports/repaired_audit.json reports/
COPY artifacts/versions/ artifacts/versions/

RUN mkdir -p /app/.runtime \
    && chown appuser:appuser /app/.runtime

USER appuser

EXPOSE 8000

CMD ["uvicorn", "modelrescue.api:app", "--host", "0.0.0.0", "--port", "8000"]
