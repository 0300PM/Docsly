# Docsly

A workspace for developers and office teams. Notes, documents, an assistant, a code sandbox,
contacts, pipeline, tasks, finance, a vault, an inbox and an activity log in one minimal
interface — locally in the browser or through a local FastAPI backend with SQLite.

- Polish documentation: [../README.md](../README.md)
- Architecture: [ARCHITEKTURA.md](ARCHITEKTURA.md)

## Stack

Vue 3 · TypeScript · Pinia · Vue Router · Tailwind CSS 4 · Vite 7 · Tauri 2 · FastAPI ·
SQLAlchemy 2 · Pydantic 2 · Uvicorn · SQLite (WAL) · JWT + bcrypt · Fernet · Piston · Docker Compose.

## Quick start

```bash
npm install
npm run dev          # local mode, data in localStorage

npm run api:install  # creates backend/.venv and installs dependencies
npm run api          # uvicorn main:app on http://127.0.0.1:8000
```

The API listens on `http://127.0.0.1:8000`; `GET /api/health/` reports the database state.
The first start creates `backend/var/docsly.db` and the bootstrap account
(`dev@docsly.local` / `docsly-dev`). The frontend signs in with it automatically — just switch
**Settings → Data source → FastAPI**.

Optional container setup: `docker compose up --build`, or `docker compose --profile sandbox up`
to add Piston for the code sandbox.

## Desktop

```bash
npm run desktop:dev
npm run desktop:build
```

## Quality

```bash
npm run typecheck && npm run lint && npm test && npm run build
backend/.venv/Scripts/python -m pytest backend/tests -q
```

## License

MIT.
