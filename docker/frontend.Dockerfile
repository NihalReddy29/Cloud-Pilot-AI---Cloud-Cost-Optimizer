# CloudPilot AI — Frontend
# Targets: development | production

ARG NODE_VERSION=22

# ---------------------------------------------------------------------------
# Development — Vite HMR
# ---------------------------------------------------------------------------
FROM node:${NODE_VERSION}-alpine AS development

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

COPY frontend ./

ENV VITE_API_BASE_URL=http://localhost:8000/api/v1

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

# ---------------------------------------------------------------------------
# Build static assets
# ---------------------------------------------------------------------------
FROM node:${NODE_VERSION}-alpine AS build

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

COPY frontend ./

# Same-origin API via nginx proxy in production
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN npm run build

# ---------------------------------------------------------------------------
# Production — nginx serves SPA + proxies /api
# ---------------------------------------------------------------------------
FROM nginx:1.27-alpine AS production

COPY docker/nginx/frontend.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]
