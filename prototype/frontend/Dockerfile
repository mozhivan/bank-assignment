# syntax=docker/dockerfile:1
# Frontend image (plan §9.1): deps → build → nginx, plus a test stage for Vitest.

# --- deps: pnpm through Corepack, at the version package.json pins (plan R-8)
FROM node:24-trixie-slim AS deps
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0 PNPM_HOME=/pnpm
RUN corepack enable pnpm
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN --mount=type=cache,target=/pnpm/store pnpm install --frozen-lockfile --store-dir /pnpm/store

# --- build: type-check and bundle; every asset, font and the logo end up in dist/ (NFR-001)
FROM deps AS build
COPY . .
RUN pnpm run build

# --- test: the same sources with dev dependencies; `make test` runs it (T-007)
FROM build AS test
CMD ["pnpm", "run", "test"]

# --- nginx: serves the bundle and proxies /api to the backend, one origin, no CORS (plan §8)
FROM nginx:1.30.8-alpine AS nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
