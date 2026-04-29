# ─── Stage 1: Build frontend ───
FROM node:18-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --silent
COPY frontend/ ./
RUN npm run build

# ─── Stage 2: Python backend ───
FROM python:3.11-slim
WORKDIR /app

# System dependencies for audio processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY run.py .
COPY .env.example .env

# Copy frontend build from stage 1
COPY --from=frontend-build /app/frontend/build frontend/build/

# Create workspace and data directories
RUN mkdir -p workspace data

EXPOSE 8000

CMD ["python", "run.py"]
