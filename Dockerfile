# ==============================================================================
# SENTINEL Multi-Stage Dockerfile (Backend API/Worker + Frontend Nginx targets)
# ==============================================================================

# ------------------------------------------------------------------------------
# Stage 1: Python dependency builder via uv --frozen
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS py-builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
COPY policies ./policies
RUN uv sync --frozen --no-dev

# ------------------------------------------------------------------------------
# Stage 2: Backend Runtime Image (non-root user)
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN groupadd --gid 10001 sentinel && \
    useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash sentinel

WORKDIR /app
COPY --from=py-builder --chown=sentinel:sentinel /app /app
COPY --chown=sentinel:sentinel data ./data
COPY --chown=sentinel:sentinel scripts ./scripts
COPY --chown=sentinel:sentinel docs/contracts ./docs/contracts

USER sentinel
EXPOSE 8000 9090

CMD ["uvicorn", "sentinel.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

# ------------------------------------------------------------------------------
# Stage 3: Frontend Vite Builder
# ------------------------------------------------------------------------------
FROM node:24-alpine AS frontend-builder

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend ./
RUN npm run build

# ------------------------------------------------------------------------------
# Stage 4: Frontend Nginx Static & Reverse-Proxy Image (non-root compatible port 8080)
# ------------------------------------------------------------------------------
FROM nginx:stable-alpine AS frontend

COPY infra/nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-builder /frontend/dist /usr/share/nginx/html

RUN chown -R nginx:nginx /usr/share/nginx/html /var/cache/nginx /var/log/nginx && \
    touch /var/run/nginx.pid && chown -R nginx:nginx /var/run/nginx.pid

USER nginx
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
