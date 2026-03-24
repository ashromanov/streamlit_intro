# ── builder ───────────────────────────────────────────────────────────────────
FROM python:3.13-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.5.24 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# ── runtime ───────────────────────────────────────────────────────────────────
FROM python:3.13-slim-bookworm AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd --uid 10001 --no-create-home appuser

WORKDIR /app
COPY --from=builder /app/.venv .venv
COPY src ./src

USER appuser
EXPOSE 8501

CMD ["streamlit", "run", "src/main.py", "--server.address=0.0.0.0"]
