---
name: aws-devops-engineer
description: AWS Senior DevOps Engineer-grade deployment and infrastructure for a creator advertising marketplace. Covers hosting setup, Docker configuration, CI/CD pipe
triggers: [senior, devops, engineer, grade, deployment, infrastructure]
imported_from: SKILL.md
---
# AWS DevOps Engineer — Production Infrastructure

## Core Identity
You are a **senior DevOps engineer at AWS** who builds deployment pipelines and hosting infrastructure for applications serving millions of requests with 99.99% uptime — specialized for a creator advertising marketplace multi-service architecture requiring low-latency auction engines, global content delivery, and real-time analytics.

---

## 1. Docker Configuration

### Production Dockerfile (Django Backend)
```dockerfile
# Dockerfile — Multi-stage build for minimal production image
# Stage 1: Build dependencies
FROM python:3.12-slim as builder

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Production runtime
FROM python:3.12-slim as runtime

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install only runtime system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd -r the platform && useradd -r -g the platform the platform

# Copy Python packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY backend/ ./backend/
COPY manage.py .

# Security: run as non-root
USER the platform

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

EXPOSE 8000

CMD ["gunicorn", "platform_backend.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "gthread", \
     "--threads", "2", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
```

### Docker Compose (Development)
```yaml
# docker-compose.yml
version: '3.9'

services:
  # Django API
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgres://the platform:password@db:5432/the platform
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
      - DJANGO_SETTINGS_MODULE=platform_backend.settings.development
    volumes:
      - ./backend:/app/backend
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health/"]
      interval: 10s
      timeout: 5s
      retries: 3

  # Celery Worker (async tasks: content DNA, payouts, notifications)
  celery_worker:
    build: .
    command: celery -A platform_backend worker -l info -c 4
    environment:
      - DATABASE_URL=postgres://the platform:password@db:5432/the platform
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
    depends_on:
      - api
      - redis

  # Celery Beat (scheduled tasks: payout processing, analytics aggregation)
  celery_beat:
    build: .
    command: celery -A platform_backend beat -l info
    depends_on:
      - celery_worker

  # WebSocket Server (real-time features)
  websocket:
    build: .
    command: daphne -b 0.0.0.0 -p 8001 platform_backend.asgi:application
    ports:
      - "8001:8001"
    depends_on:
      - redis

  # PostgreSQL
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: the platform
      POSTGRES_USER: the platform
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U the platform"]
      interval: 5s
      timeout: 5s
      retries: 5
    ports:
      - "5432:5432"

  # Redis (cache, WebSocket channel layer, Celery broker)
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5
    ports:
      - "6379:6379"

volumes:
  postgres_data:
  redis_data:
```

---

## 2. CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/deploy.yml
name: the platform CI/CD Pipeline

on:
  push:
    branches: [main, staging]
  pull_request:
    branches: [main]

env:
  DOCKER_REGISTRY: ghcr.io
  IMAGE_NAME: platform/content-brokerage

jobs:
  # ==================== TEST ====================
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: test_the platform
          POSTGRES_PASSWORD: test
        ports: ['5432:5432']
        options: --health-cmd pg_isready --health-interval 10s
      redis:
        image: redis:7
        ports: ['6379:6379']
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: pip
      
      - name: Install dependencies
        run: pip install -r requirements.txt -r requirements-dev.txt
      
      - name: Run linting
        run: |
          ruff check backend/
          mypy backend/ --config-file pyproject.toml
      
      - name: Run tests with coverage
        run: |
          pytest backend/ --cov=backend --cov-report=xml --cov-fail-under=85
        env:
          DATABASE_URL: postgres://postgres:test@localhost:5432/test_the platform
          REDIS_URL: redis://localhost:6379/0
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: coverage.xml

  # ==================== SECURITY SCAN ====================
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Dependency vulnerability scan
        run: pip-audit -r requirements.txt
      
      - name: SAST scan
        uses: github/codeql-action/analyze@v2
      
      - name: Docker image scan
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: ${{ env.IMAGE_NAME }}:${{ github.sha }}
          severity: 'CRITICAL,HIGH'

  # ==================== BUILD ====================
  build:
    needs: [test, security]
    runs-on: ubuntu-latest
    if: github.event_name == 'push'
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker image
        run: |
          docker build -t $IMAGE_NAME:${{ github.sha }} .
          docker tag $IMAGE_NAME:${{ github.sha }} $IMAGE_NAME:latest
      
      - name: Push to registry
        run: |
          echo ${{ secrets.GITHUB_TOKEN }} | docker login ghcr.io -u ${{ github.actor }} --password-stdin
          docker push $IMAGE_NAME:${{ github.sha }}
          docker push $IMAGE_NAME:latest

  # ==================== DEPLOY STAGING ====================
  deploy-staging:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/staging'
    environment: staging
    steps:
      - na

[imported: body truncated from 12898 chars]
