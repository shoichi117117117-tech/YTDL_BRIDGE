# Build stage: install system deps + Python packages
FROM ghcr.io/astral-sh/uv:python3.13-bookworm AS builder
WORKDIR /app

# Install system dependencies: ffmpeg, chromaprint (fpcalc), yt-dlp
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libchromaprint-tools \
    && rm -rf /var/lib/apt/lists/*

# Install deno (required by yt-dlp for YouTube JS extraction)
COPY --from=denoland/deno:bin /deno /usr/local/bin/deno

# Copy project files and sync Python deps (as root)
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy source code and config
COPY src/ ./src/
COPY config/ ./config/

# Install the project itself into the venv (still as root)
RUN uv sync --frozen --no-dev

# Copy entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Set PATH to include venv binaries (so gunicorn, yt-dlp, beet are found)
ENV PATH="/app/.venv/bin:$PATH"

# Create non-root user and switch to it at the very end
RUN useradd --create-home --shell /bin/bash appuser
USER appuser

EXPOSE 5000
ENTRYPOINT ["/entrypoint.sh"]