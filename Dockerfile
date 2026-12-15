# The hosted norapi: the generated site plus the MCP server over HTTP, in one process.
# Railway builds this on every push to main (the weekly harvest included) and sets $PORT.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1
WORKDIR /app

# Dependencies first, so a registry-only change reuses this layer.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

COPY src ./src
COPY site ./site
COPY registry ./registry
RUN uv sync --locked --no-dev

# Generate the site for its public address, and the search index the MCP tools read.
ARG NORAPI_BASE_URL=https://norapi.no/
RUN uv run --no-sync norapi site --out _site --base-url "$NORAPI_BASE_URL" \
 && uv run --no-sync python -c "from norapi.build import ensure_index; ensure_index()"

RUN useradd --system --uid 10001 --no-create-home norapi
USER norapi

# Run the venv directly: `uv run` would want a writable cache as the unprivileged user.
ENV NORAPI_CANONICAL_HOST=norapi.no PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["sh", "-c", "exec norapi serve --site _site --host 0.0.0.0 --port ${PORT:-8000}"]
