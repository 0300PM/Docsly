# Docsly

A workspace for developers and office teams. Notes, documents, an assistant, a code sandbox,
contacts, pipeline, tasks, finance, a vault, an inbox and an activity log in one minimal
interface — locally in the browser or through your own backend.

- Polish documentation: [../README.md](../README.md)
- Architecture: [ARCHITEKTURA.md](ARCHITEKTURA.md)

## Stack

Vue 3 · TypeScript · Pinia · Vue Router · Tailwind CSS 4 · Vite 7 · Tauri 2 · Django 5 ·
Django REST Framework · SimpleJWT · Channels · PostgreSQL 16 · Redis 7 · Piston · Docker Compose.

## Quick start

```bash
npm install
npm run dev          # local mode, data in localStorage
docker compose up    # full stack: api, db, redis, gateway, piston
```

The gateway listens on `http://localhost:8080`; `GET /health` reports the API state.
Get a token with `POST /api/auth/token/` (`dev@docsly.local` / `docsly-dev` by default), then
switch **Settings → Data source → API** and paste the gateway URL and the token.

## Desktop

```bash
npm run desktop:dev
npm run desktop:build
```

## Quality

```bash
npm run typecheck && npm run lint && npm test && npm run build
```

## License

MIT.
