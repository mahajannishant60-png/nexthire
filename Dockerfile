# Recipe for a box that runs the ETL pipeline the same way on any computer.

# 1. Start from a small official Python image (fixed version = same result everywhere)
FROM python:3.12-slim

# 2. Don't write .pyc files; print logs immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Work inside /app in the container
WORKDIR /app

# 4. Install libraries first (Docker caches this layer, so rebuilds are fast
#    when only the code changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the pipeline code, config and SQL (NOT .env or data - see .dockerignore)
COPY src/ src/
COPY config/ config/
COPY sql/ sql/

# 6. Run the full pipeline when the container starts
CMD ["python", "-m", "src.pipeline"]
