FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.26 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/worker/pyproject.toml apps/worker/pyproject.toml
COPY packages/ops-simulator/pyproject.toml packages/ops-simulator/pyproject.toml
COPY packages/evals/pyproject.toml packages/evals/pyproject.toml
RUN uv sync --locked --no-dev --no-install-workspace

COPY apps apps
COPY packages packages
RUN uv sync --locked --no-dev

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    TZ=Asia/Shanghai

RUN groupadd --gid 10001 appuser \
    && useradd --create-home --uid 10001 --gid 10001 appuser

WORKDIR /app
COPY --from=builder --chown=10001:10001 /app /app
RUN mkdir -p /app/data && chown -R 10001:10001 /app/data

USER appuser

EXPOSE 8000
