# A named stage, because Dependabot reads FROM lines but not COPY --from.
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.14-slim AS build
COPY --from=uv /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE mkdocs.yml ./
COPY src ./src
COPY docs ./docs
COPY scripts/docs.py ./scripts/docs.py
# Build the documentation served at /docs/ before installing the package with it.
RUN UV_PROJECT_ENVIRONMENT=/tmp/docs-env uv run --frozen --no-dev --group docs \
    python scripts/docs.py build --strict
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.14-slim AS production
WORKDIR /app
RUN useradd --create-home --uid 1001 appuser
COPY --from=build --chown=appuser:appuser /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
USER appuser
EXPOSE 3000
ENTRYPOINT ["mcp-lightcast"]
CMD ["--transport", "stdio"]
