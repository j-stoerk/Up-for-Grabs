FROM ghcr.io/astral-sh/uv:0.9.9 AS uv
FROM litestream/litestream:0.3.13 AS litestream
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
COPY --from=litestream /usr/local/bin/litestream /usr/local/bin/litestream
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:${PATH}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --extra backup
COPY . .
RUN uv sync --frozen --no-dev --extra backup && chmod +x deploy/start.sh
CMD ["sh", "deploy/start.sh"]
