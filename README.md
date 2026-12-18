# Docsly

**One workspace for notes, documents, CRM, tasks, finance and an AI assistant — as a web app, a desktop app and a single-container Docker image, on one Rust backend.**

[![Vue](https://img.shields.io/badge/Vue-3.5-42b883?logo=vuedotjs&logoColor=white)](https://vuejs.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178c6?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Vite](https://img.shields.io/badge/Vite-7-646cff?logo=vite&logoColor=white)](https://vite.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-38bdf8?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![Rust](https://img.shields.io/badge/Rust-1.90-dea584?logo=rust&logoColor=white)](https://www.rust-lang.org)
[![axum](https://img.shields.io/badge/axum-0.8-000000)](https://github.com/tokio-rs/axum)
[![SQLite](https://img.shields.io/badge/SQLite-WAL-003b57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![Tauri](https://img.shields.io/badge/Tauri-2-24c8db?logo=tauri&logoColor=white)](https://tauri.app)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ed?logo=docker&logoColor=white)](https://www.docker.com)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

![Docsly dashboard](docs/screenshots/dashboard.png)

---

## Table of contents

- [What Docsly is](#what-docsly-is)
- [Screenshots](#screenshots)
- [Feature overview](#feature-overview)
- [Architecture](#architecture)
- [How the UI is built](#how-the-ui-is-built)
- [Getting started](#getting-started)
- [Running the desktop app](#running-the-desktop-app)
- [Docker](#docker)
- [API](#api)
- [AI assistant](#ai-assistant)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Quality](#quality)
- [Configuration](#configuration)
- [Security](#security)
- [Repository layout](#repository-layout)
- [License](#license)

---

## What Docsly is

Docsly is a small, self-hosted workspace for developers and office teams. Everything a team writes,
tracks and sells lives in one place: notes, documents, tasks, a CRM with a pipeline, finance, a
secret vault, an inbox, an activity log, a code sandbox and a streaming AI assistant.

It is deliberately **one product on one backend**:

- **one process** serves the REST API, the SSE chat stream, the WebSocket presence channel and the
  built frontend — no gateway, no Redis, no reverse proxy to wire up;
- **one database** — SQLite in WAL mode, a single file you can copy;
- **three ways to run it** — the browser, the Tauri desktop window, or a Docker image;
- **offline-first UI** — the frontend can run against `localStorage` when no API is running, and
  switches to the Rust API from Settings.

## Screenshots

| Tasks — KPI row, sortable table, bulk actions, detail drawer                     |
| -------------------------------------------------------------------------------- |
| ![Tasks](docs/screenshots/tasks.png)                                             |
| **Contacts — metrics, segmented scopes, master/detail with inline record panel** |
| ![Contacts](docs/screenshots/crm.png)                                            |
| **Pipeline — stage columns with weighted value**                                 |
| ![Pipeline](docs/screenshots/pipeline.png)                                       |
| **Finance — income, expenses, balance and monthly cashflow**                     |
| ![Finance](docs/screenshots/finance.png)                                         |
| **Notes — list + editor with folders, tags and pinning**                         |
| ![Notes](docs/screenshots/notes.png)                                             |
| **Inbox — messages, unread state, detail view**                                  |
| ![Inbox](docs/screenshots/inbox.png)                                             |

## Feature overview

| Module    | What it does                                                                    |
| --------- | ------------------------------------------------------------------------------- |
| Dashboard | today's tasks, completion, pipeline value, unread inbox, pinned notes, activity |
| Notes     | editor with folders, tags and pinning                                           |
| Documents | docs, sheets, boards, specs, public share links                                 |
| Assistant | streamed chat answers (SSE) with provider status                                |
| Sandbox   | run code in 9 languages through Piston, with run history                        |
| Tasks     | priorities, due dates, statuses, tags, filters, bulk completion                 |
| Contacts  | people and organizations, deal value, relationship status                       |
| Pipeline  | 5 stages, weighted value, drag & drop between stages                            |
| Finance   | income, expenses, monthly cashflow, category breakdown                          |
| Vault     | credentials encrypted server-side (ChaCha20-Poly1305)                           |
| Inbox     | messages, starred and unread state, archive                                     |
| Activity  | audit-style event log for the whole workspace                                   |
| Settings  | theme, locale, currency, data source, connection test                           |

## Architecture

```text
┌─────────────────────────────┐        ┌──────────────────────────────────────────┐
│  Vue 3 + TS + Vite (SPA)    │  REST  │  Rust · axum 0.8 (single process)        │
│  Pinia stores · Router      │◄──────►│  /api/*   collections, auth, workspace   │
│  Tailwind 4 · design system │   SSE  │  /api/chat/threads/{id}/stream/           │
│                             │◄──────►│  /ws/presence/?token=…                   │
└──────────┬──────────────────┘        │  /*       built frontend (static dir)    │
           │                           └───────────────┬──────────────────────────┘
           │ Tauri webview                             │ sqlx
           ▼                                           ▼
┌─────────────────────────────┐        ┌──────────────────────────────────────────┐
│  Tauri 2 shell (desktop)    │        │  SQLite (WAL) · 13 tables                │
│  loads http://127.0.0.1:8000│        │  JWT (HS256) · bcrypt · AEAD vault       │
└─────────────────────────────┘        └───────────────┬──────────────────────────┘
                                                       │ HTTP
                                       ┌───────────────▼──────────────────────────┐
                                       │  Piston (optional, sandboxed code runs)  │
                                       └──────────────────────────────────────────┘
```

| Layer         | Technology                                                     |
| ------------- | -------------------------------------------------------------- |
| Frontend      | Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS 4, Vite 7   |
| Desktop       | Tauri 2 (Windows, macOS, Linux)                                |
| Backend       | Rust 1.90, axum 0.8, tokio, sqlx 0.8 (SQLite)                  |
| Data          | SQLite in WAL mode, `var/docsly.db`                            |
| Auth          | JWT (HS256) + bcrypt, one bootstrapped local user              |
| Vault         | ChaCha20-Poly1305, key from `DOCSLY_VAULT_SECRET`              |
| Sandbox       | Piston (isolated container)                                    |
| Orchestration | Docker Compose (API + optional Piston, optional desktop/noVNC) |

### What was rebuilt and why

The project started as a Vue frontend with a Python/FastAPI backend. The backend was **rewritten in
Rust** so that one binary can do everything the product needs:

| Concern          | Before (FastAPI)           | Now (Rust · axum)                                    |
| ---------------- | -------------------------- | ---------------------------------------------------- |
| Runtime          | Python + ASGI server       | one static binary, no interpreter                    |
| REST collections | 13 hand-written routers    | one generic `/api/collections/{name}/` + typed specs |
| Chat stream      | `StreamingResponse`        | SSE via `futures_util::stream::unfold`               |
| Static frontend  | separate web server        | `DOCSLY_STATIC_DIR`, SPA fallback built in           |
| Desktop          | separate process to manage | Tauri spawns the bundled `docsly-api` binary         |
| Tests            | pytest                     | `cargo test` (20) + Vitest (26)                      |

The old Python backend stays in `backend/` as a migration reference and is no longer used at
runtime.

### Data flow

1. The frontend reads a repository abstraction (`src/lib/repository.ts`) with two implementations:
   `local-repository.ts` (localStorage) and `api-repository.ts` (REST).
2. The API repository authenticates once, caches the JWT, retries a single time on `401`, and
   **diffs** every collection against its last snapshot — only new, changed and deleted rows are sent.
3. Writes are debounced (320 ms) and counted, so the sidebar can show a live "sync in progress" state.
4. Chat answers arrive as SSE events (`{"type":"chunk","text":…}` … `{"type":"done"}`), parsed into
   incremental message updates.

## How the UI is built

The interface follows one pattern in every module, so a new screen is a composition, not a new design:

1. **`PageHeader`** — breadcrumb, title, description, primary actions on the right.
2. **`MetricCard` row** — 4 KPIs per module, clickable when they lead to a filtered view.
3. **`FilterBar`** — search plus segmented scopes in one strip.
4. **`DataTable`** — sortable columns, row selection, responsive column hiding, footer with counts.
5. **`BulkActions`** — sticky bar with actions for the selection.
6. **`DrawerPanel` + `KeyValueList`** — record details in a side panel with a primary action.

Navigation is a **collapsible sidebar** (icon rail on demand, state persisted), grouped into
_Work / Data / System_ sections that remember whether they were open. Its footer is a workspace
status block: data source, sync queue, workspace name, region and the last sync error.

Design tokens live in `src/style.css` (Tailwind 4 `@theme`): a dark-first palette with a lime accent,
`--app-*` CSS variables for surfaces, lines and text, plus a light theme, a reduced-motion mode and a
visible focus ring on every interactive element.

Accessibility and ergonomics: skip link, `aria-current` navigation, labelled form controls,
`Ctrl/⌘ K` command palette, `g` + letter jumps, escape-to-close overlays, focus restoration.

## Getting started

Requirements: Node.js 20.19+ (or 22.12+), npm 10+, and Rust stable for the backend.

```bash
npm install
npm run api:build     # cargo build --release for the Rust server
npm run api:serve     # API + built frontend → http://127.0.0.1:8000
```

Open <http://127.0.0.1:8000> and sign in with the bootstrapped account
`dev@docsly.local` / `docsly-dev` (override with `DOCSLY_BOOTSTRAP_EMAIL` /
`DOCSLY_BOOTSTRAP_PASSWORD`).

Frontend-only development with hot reload:

```bash
npm run api     # API alone on :8000
npm run dev     # Vite on :5173, proxying to the API
```

## Running the desktop app

The desktop window shows the same interface served by the local Rust server, so web and desktop
never drift apart.

```bash
npm run desktop:dev     # builds frontend + API, starts the server, then opens the Tauri window
npm run desktop:build   # installer for the current platform
```

`scripts/desktop-dev.mjs` builds the frontend, starts the API, waits for `/api/health/`, and only
then opens the window. The first run compiles the Tauri shell (a few minutes). System prerequisites:
<https://v2.tauri.app/start/prerequisites/>.

## Docker

```bash
docker compose up --build                    # API + frontend on http://127.0.0.1:8000
docker compose --profile sandbox up --build  # plus Piston for the code sandbox
```

The image is a three-stage build (Node for the frontend, Rust for the server, `debian-slim` for
runtime) with a health check on `/api/health/` and a named volume for the database.

A second compose file runs the interface together with a virtual desktop (Xvfb + noVNC) and a
terminal inside one container, so the app can be inspected from any browser:

```bash
docker compose -f docker-compose.desktop.yml up --build
# interface: http://127.0.0.1:8000 · virtual desktop: http://127.0.0.1:6080
```

## API

Every collection shares one contract: `GET /api/<collection>/`, `POST /api/<collection>/`,
`GET|PATCH|DELETE /api/<collection>/{id}/`. Payloads use camelCase, exactly like the frontend.

| Path                             | Contents                                   |
| -------------------------------- | ------------------------------------------ |
| `/api/health/`                   | API and database status                    |
| `/api/auth/token/`               | email + password → JWT                     |
| `/api/workspace/`                | workspace name and slug                    |
| `/api/workspace/snapshot/`       | whole workspace in one request             |
| `/api/notes/`                    | notes                                      |
| `/api/documents/`                | documents                                  |
| `/api/documents/{id}/share/`     | toggle a public link                       |
| `/api/public/documents/{id}/`    | shared document without a token            |
| `/api/tasks/`                    | tasks                                      |
| `/api/crm/contacts/`             | contacts                                   |
| `/api/crm/organizations/`        | organizations                              |
| `/api/crm/pipeline/`             | pipeline items                             |
| `/api/crm/pipeline/{id}/stage/`  | move stage, adjust probability             |
| `/api/finance/transactions/`     | transactions                               |
| `/api/vault/`                    | vault entries (secret encrypted with AEAD) |
| `/api/inbox/`                    | inbox messages                             |
| `/api/activity/`                 | activity log                               |
| `/api/chat/threads/`             | assistant threads                          |
| `/api/chat/messages/`            | messages                                   |
| `/api/chat/snippets/`            | sandbox snippets                           |
| `/api/chat/config/`              | active provider and model status           |
| `/api/chat/threads/{id}/stream/` | SSE stream of the assistant answer         |
| `/api/sandbox/run/`              | execute code through Piston                |

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H 'content-type: application/json' \
  -d '{"email":"dev@docsly.local","password":"docsly-dev"}' | jq -r .access)

curl -s -H "authorization: Bearer $TOKEN" http://127.0.0.1:8000/api/tasks/
```

## AI assistant

The assistant talks to any OpenAI-compatible endpoint with streaming, chosen by
`DOCSLY_ASSISTANT_PROVIDER`:

| Value    | Endpoint                                          | API key                    |
| -------- | ------------------------------------------------- | -------------------------- |
| `gemma`  | local LiteRT-LM server, `http://127.0.0.1:9379`   | not required               |
| `gemini` | Google AI Studio (OpenAI-compatible)              | `DOCSLY_ASSISTANT_API_KEY` |
| `openai` | OpenAI                                            | `DOCSLY_ASSISTANT_API_KEY` |
| `custom` | any endpoint from `DOCSLY_ASSISTANT_PROVIDER_URL` | depends on the server      |

The default model is `google/gemma-4-12b-it`. Without a reachable model the assistant answers in a
clearly labelled demo mode, and conversations are still stored. `GET /api/chat/config/` reports the
active provider, model and whether it is configured; the assistant module shows the same status.

## Keyboard shortcuts

| Shortcut                        | Action                  |
| ------------------------------- | ----------------------- |
| `Ctrl K` / `⌘ K`                | global search           |
| `g` + `d n o a s z k p f w i y` | jump to a module        |
| `n` (dashboard)                 | new note                |
| `Enter`                         | send in the assistant   |
| `Ctrl Enter`                    | run code in the sandbox |

## Quality

```bash
npm run typecheck                              # vue-tsc
npm run lint                                   # eslint
npm test                                       # 26 Vitest tests
npm run build                                  # production bundle
cargo test --manifest-path server/Cargo.toml   # 20 Rust tests (unit + HTTP integration)
npm run api:clippy                             # clippy with -D warnings
npm run api:fmt                                # rustfmt
```

CI-style expectation for this repository: typecheck, lint, both test suites and a release build must
all pass before a change lands.

## Configuration

All variables use the `DOCSLY_` prefix and can live in `.env` (template: `.env.example`).

| Variable                        | Description                                       |
| ------------------------------- | ------------------------------------------------- |
| `DOCSLY_SECRET_KEY`             | JWT signing key (min. 32 bytes in production)     |
| `DOCSLY_DATABASE_PATH`          | SQLite file path, default `var/docsly.db`         |
| `DOCSLY_VAULT_SECRET`           | vault encryption key (falls back to `SECRET_KEY`) |
| `DOCSLY_STATIC_DIR`             | built frontend directory to serve (optional)      |
| `DOCSLY_BOOTSTRAP_EMAIL`        | bootstrapped account (default `dev@docsly.local`) |
| `DOCSLY_BOOTSTRAP_PASSWORD`     | bootstrapped account password                     |
| `DOCSLY_ASSISTANT_PROVIDER`     | `gemma`, `gemini`, `openai` or `custom`           |
| `DOCSLY_ASSISTANT_PROVIDER_URL` | model endpoint (OpenAI-compatible, streaming)     |
| `DOCSLY_ASSISTANT_API_KEY`      | provider API key                                  |
| `DOCSLY_ASSISTANT_MODEL`        | model name, default `google/gemma-4-12b-it`       |
| `DOCSLY_PISTON_URL`             | Piston address, default `http://localhost:2000`   |
| `DOCSLY_SANDBOX_ENABLED`        | disable the sandbox with `false`                  |
| `DOCSLY_ALLOWED_ORIGINS`        | allowed frontend origins                          |

## Security

- JWT (HS256) for REST and WebSocket (`?token=`), bcrypt password hashing, no server-side sessions.
- Vault secrets encrypted with ChaCha20-Poly1305 (`v1:` payloads); the key only ever lives in the
  process environment.
- Every query is scoped to the signed-in user's workspace.
- The Tauri CSP limits scripts, styles and connections to `127.0.0.1:8000`.
- Sandbox code runs in a Piston container with time and memory limits.
- Per-minute request limiting happens inside the application, without an external proxy.

## Repository layout

```text
src/                 Vue frontend
  components/layout/ AppShell, AppHeader, AppSidebar, SidebarGroup, SidebarLink
  components/ui/     DataTable, MetricCard, PageHeader, FilterBar, DrawerPanel, …
  views/             one view per module
  stores/            Pinia: workspace, settings, ui
  lib/               repository (local + API), auth, formatters, sockets
  domain/            models, labels, metrics, collection specs
server/              Rust backend (axum + sqlx)
  src/routes/        auth, chat, collections, aliases, sandbox, sockets, system, workspace
  tests/api.rs       HTTP integration tests
src-tauri/           Tauri 2 shell (spawns docsly-api)
scripts/             api.mjs, desktop-dev.mjs, api-install.mjs
backend/             previous Python/FastAPI backend (reference only)
docs/                architecture, fix log, screenshots
```

## License

MIT.
