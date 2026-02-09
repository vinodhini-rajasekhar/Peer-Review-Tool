# One-link deploy: build frontend + run backend in one container
FROM node:20-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci --omit=dev
COPY frontend/ ./
# Production build uses same-origin API
ENV VITE_API_BASE=
RUN npm run build

FROM python:3.11-slim
WORKDIR /app

# Backend deps
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Backend code
COPY backend/ ./backend/
# Frontend build into backend/static
COPY --from=frontend /app/frontend/dist ./backend/static

ENV PRODUCTION=1
ENV PYTHONPATH=/app
EXPOSE 8000
ENV PORT=8000
CMD sh -c 'uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}'
