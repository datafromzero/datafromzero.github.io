# The churn service as a smaller container: the libraries come from service/pyproject.toml, and only the finished environment is copied into the last stage.
# Build it from the repository root, after `uv run python -m ml_starter.export`, so that model/ exists:  docker build -f service/Dockerfile -t churn-slim .
FROM python:3.13-slim AS build

RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /app
COPY service/pyproject.toml service/uv.lock ./
RUN uv sync --locked --no-dev --no-cache

FROM python:3.13-slim

WORKDIR /app
COPY --from=build /app/.venv ./.venv
COPY src ./src
COPY model ./model

ENV PYTHONPATH=/app/src PATH="/app/.venv/bin:$PATH" PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health')"
# The secret is not here: API_TOKEN is given when the container starts (docker run --env-file .env).
CMD ["sh", "-c", "exec uvicorn ml_starter.secure:app --host 0.0.0.0 --port $PORT"]
