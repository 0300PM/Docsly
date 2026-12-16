FROM node:22-bookworm AS web
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM rust:1.90-bookworm AS api
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends pkg-config libssl-dev && rm -rf /var/lib/apt/lists/*
COPY server/Cargo.toml server/Cargo.lock* ./
RUN mkdir src && echo "fn main() {}" > src/main.rs && cargo build --release && rm -rf src
COPY server/src ./src
COPY server/tests ./tests
RUN touch src/main.rs && cargo build --release

FROM debian:bookworm-slim AS runtime
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY --from=api /src/target/release/docsly-api /usr/local/bin/docsly-api
COPY --from=web /app/dist /app/dist
ENV DOCSLY_PORT=8000 \
    DOCSLY_DATABASE_PATH=/data/docsly.db \
    DOCSLY_STATIC_DIR=/app/dist
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD curl -fsS http://127.0.0.1:8000/api/health/ || exit 1
ENTRYPOINT ["/usr/local/bin/docsly-api"]
