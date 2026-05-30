FROM python:3.13-slim

# Install system dependencies needed by pip/poetry
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_VERSION=1.8.3 \
    POETRY_HOME=/opt/poetry \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1
RUN curl -sSL https://install.python-poetry.org | python3 -
ENV PATH="${POETRY_HOME}/bin:${PATH}"

# Create non-root user
RUN groupadd --gid 1001 sidecar && \
    useradd --uid 1001 --gid sidecar --shell /bin/bash --create-home sidecar

WORKDIR /app

# Copy dependency files first (layer cache)
COPY pyproject.toml poetry.lock* ./

# Install production dependencies only
RUN poetry install --only main --no-root

# Copy application source
COPY src/ ./src/

# Install the package itself
RUN poetry install --only main

# Data directory for watermark PVC mount
RUN mkdir -p /data && chown sidecar:sidecar /data

# Config directory for ConfigMap mount
RUN mkdir -p /config && chown sidecar:sidecar /config

USER sidecar

# No CMD — the K8s Deployment spec supplies the command.
# For local testing: docker run ... poetry run sidecar
