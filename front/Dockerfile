FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY front/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY front/ ./front/
COPY shared/ ./shared/

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash frontend && \
    chown -R frontend:frontend /app
USER frontend

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/ || exit 1

# Run the application
CMD ["python", "-m", "front.main"]
