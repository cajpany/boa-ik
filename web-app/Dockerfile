# Multi-stage Docker build for AI Banking Web App with Enhanced Goals System
FROM python:3.11-slim-bullseye as builder

# Set working directory
WORKDIR /app

# Install system dependencies for building
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Production stage with distroless-like approach
FROM python:3.11-slim-bullseye

# Set working directory
WORKDIR /app

# Install only essential runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user for security
RUN groupadd --gid 1000 banking-app \
    && useradd --uid 1000 --gid banking-app --create-home --shell /bin/bash banking-app

# Copy Python packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY app/ ./app/
COPY live_banking_app.py .
COPY requirements.txt .

# Create necessary directories with proper permissions
RUN mkdir -p /app/data /app/tmp /app/logs \
    && chown -R banking-app:banking-app /app \
    && chmod -R 755 /app

# Switch to non-root user
USER banking-app

# Environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production
ENV GOALS_SYSTEM_VERSION=v2.0-enhanced

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start the enhanced application with goals system
CMD ["uvicorn", "live_banking_app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--access-log"]
