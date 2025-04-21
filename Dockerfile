# ============================================================
# KAI Mind Dockerfile
# Multi-stage build for optimized image size
#
# Build:  docker build -t kai-mind:latest .
# Run:    docker run -p 3333:3333 kai-mind:latest
# ============================================================

# ==================== Stage 1: Builder ====================
FROM python:3.12-slim-bookworm AS builder

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
# - build-essential: C compiler for spaCy, FAISS, etc.
# - libopenblas-dev: Linear algebra acceleration for NumPy/FAISS
# - libffi-dev, libssl-dev: Required by cryptography package
# - libsqlite3-dev: SQLite support
# - curl: Health check and downloads
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libffi-dev \
    libssl-dev \
    libsqlite3-dev \
    libopenblas-dev \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency file (UTF-8 encoded, Windows packages removed)
COPY requirements.docker.txt requirements.txt

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install PyTorch CPU-only first (largest package, better cache)
# Using official PyTorch CPU wheel to reduce image size
# Version locked to match requirements.docker.txt
RUN pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
RUN pip install -r requirements.txt

# Pre-download spaCy model during build (faster startup)
RUN python -m spacy download en_core_web_sm

# Pre-download sentence-transformers model during build
# This avoids runtime download and permission issues
ENV HF_HOME=/opt/hf_cache
RUN mkdir -p /opt/hf_cache && \
    python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# ==================== Stage 2: Runtime ====================
FROM python:3.12-slim-bookworm AS runtime

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production \
    APP_HOME=/app \
    # Numba cache directory (fixes UMAP/numba caching issue for non-root user)
    NUMBA_CACHE_DIR=/tmp/numba_cache \
    # Matplotlib config directory (fixes permission denied for non-root user)
    MPLCONFIGDIR=/tmp/matplotlib \
    # HuggingFace cache directory (sentence-transformers models)
    # Note: TRANSFORMERS_CACHE is deprecated in v5, HF_HOME is sufficient
    HF_HOME=/opt/hf_cache

# Install runtime dependencies only (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsqlite3-0 \
    libopenblas0 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    # Create non-root user for security
    && groupadd -r kaimind \
    && useradd -r -g kaimind kaimind

WORKDIR $APP_HOME

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy HuggingFace cache (pre-downloaded models) from builder stage
# IMPORTANT: Use --chown to fix permission for non-root user (moby/moby#37123)
COPY --chown=kaimind:kaimind --from=builder /opt/hf_cache /opt/hf_cache

# Copy application source code
COPY --chown=kaimind:kaimind . .

# Create required directories with proper permissions
RUN mkdir -p \
    uploads \
    excel_result_Clustered \
    excel_result_Unclustered \
    cache \
    chat_history \
    backup \
    config \
    logs \
    data/sentences \
    StorageAddress \
    persistent_data \
    && chown -R kaimind:kaimind $APP_HOME

# Copy and setup entrypoint script
COPY --chown=kaimind:kaimind docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Switch to non-root user
USER kaimind

# Expose Flask port
EXPOSE 3333

# Health check configuration
# - start_period: Allow time for model loading (~30-60s)
# - interval: Check every 30 seconds
# - timeout: Fail if no response in 10 seconds
# - retries: Mark unhealthy after 3 consecutive failures
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:3333/ping || exit 1

# Entrypoint handles initialization
ENTRYPOINT ["docker-entrypoint.sh"]

# Default command: Gunicorn for production
# - 4 workers for concurrency
# - 120s timeout for long-running AI operations
# Development: override with "python Analysis.py"
CMD ["gunicorn", "--bind", "0.0.0.0:3333", "--workers", "4", "--timeout", "120", "Analysis:app"]
