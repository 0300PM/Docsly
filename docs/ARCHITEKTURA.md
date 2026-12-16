# Architektura

## Widok ogólny

```
┌────────────────────────────┐        ┌───────────────────────────┐
│ Vue 3 + Tauri (frontend)   │        │ axum :8000 (Rust)         │
│  - widoki modułów          │  HTTP  │   ├─ REST /api/…          │
│  - Pinia store'y           │───────▶│   ├─ SSE /chat/…/stream/  │
│  - adapter lokalny/API     │  WS    │   ├─ WS /ws/presence/     │
└────────────────────────────┘        │   ├─ SQLite (WAL)         │
                                      │   └─ Piston (sandbox)     │
                                      └───────────────────────────┘
```

## Frontend

```
src/
├─ components/
│  ├─ layout/     AppShell, AppSidebar, AppHeader
│  └─ ui/         AppButton, AppPanel, AppField, AppModal, Badge, StatCard, …
├─ domain/        modele, etykiety, metryki (czyste funkcje, bez zależności)
├─ lib/           repozytoria: local-repository, api-repository, errors
├─ router/        trasy + nawigacja (jedno źródło prawdy dla sidebaru i skrótów)
├─ stores/        workspace (dane + persystencja), settings, ui
└─ views/         13 widoków modułów
```

### Warstwa danych

`Repository` to wąski interfejs (`loadWorkspace`, `loadData`, `save`, `streamChat`, `runCode`).
Dwa adaptery:

- `createLocalRepository()` — `localStorage`, odpowiedzi demonstracyjne, brak sieci;
- `createApiRepository()` — REST + SSE do serwera axum, JWT w nagłówku, token pobierany i odświeżany
  automatycznie przez `src/lib/auth.ts` (jedno logowanie kontem startowym).

Store `workspace` wybiera adapter na podstawie `settings.viewMode` i debounce'uje zapisy
(320 ms) per kolekcja, więc edycja w edytorze nie generuje żądania na każdy znak.

### Wydajność

- Trasy i widoki ładowane leniwie (`() => import(...)`).
- `manualChunks` oddziela vendor (Vue, Router, Pinia) od kodu aplikacji.
- Wszystkie listy filtrowane i sortowane w `computed` z jednym przejściem po tablicy.
- Metryki (`sortTasks`, `pipelineTotals`, `financeMetrics`) to czyste funkcje, testowane jednostkowo.
- Zapisy do API grupowane i wysyłane równolegle (`Promise.all`), z porównaniem istniejących ID.

## Backend

```
server/
├─ Cargo.toml        axum, tokio, sqlx (SQLite), jsonwebtoken, reqwest, chacha20poly1305
├─ src/main.rs       start procesu, logi (tracing)
├─ src/lib.rs        router, CORS, kompresja, bootstrap konta i przestrzeni, graceful shutdown
├─ src/config.rs    Config z DOCSLY_*, schemat bazy (CREATE TABLE IF NOT EXISTS), pula SQLite WAL
├─ src/state.rs      AppState (pula, konfiguracja, klient HTTP), autoryzacja nagłówka, limit żądań
├─ src/auth.rs       JWT HS256 (wydanie i walidacja)
├─ src/crypto.rs     bcrypt dla haseł, ChaCha20-Poly1305 dla sekretów sejfu
├─ src/collections.rs opis 13 kolekcji: kolumny, typy, walidacja, sortowanie, limit, pole sekretu
├─ src/assistant.rs  dostawcy modelu (gemma, gemini, openai, custom) i tryb demonstracyjny
├─ src/llm.rs        strumień SSE z OpenAI-compatible endpointu
├─ src/time.rs       znaczniki czasu w UTC
└─ src/routes/       auth, collections, workspace, chat, sandbox, sockets, system, static_files
```

- Jeden proces axum obsługuje REST, SSE i WebSockety — nie ma osobnego gatewaya ani Redisa.
  Ten sam proces serwuje też zbudowany frontend, gdy ustawione jest `DOCSLY_STATIC_DIR`
  (tak działa obraz Dockera).
- Baza to plik SQLite w trybie WAL (`journal_mode=WAL`, `busy_timeout=5s`, `foreign_keys=ON`),
  tworzony przy pierwszym starcie razem z kontem startowym i przestrzenią.
- Każda kolekcja jest opisana jednym `Spec` (tabela, pola, typy, walidacja, sortowanie, limit)
  i wystawiona pod `/api/collections/{kolekcja}/`; 13 kolekcji nie powiela tego samego kodu,
  a trasy specjalne (snapshot, udostępnianie dokumentu, zmiana etapu pipeline) siedzą obok.
- JSON jest w camelCase, bo nazwy pól w `Spec` są camelCase, a kolumny w snake_case —
  konwersja dzieje się w jednym miejscu.
- Każde zapytanie jest filtrowane po `workspace_id` zalogowanego użytkownika; rekord spoza
  przestrzeni zwraca `404`.
- Sejf: pole `secret` jest szyfrowane ChaCha20-Poly1305 (klucz wyprowadzony z
  `DOCSLY_VAULT_SECRET` albo `DOCSLY_SECRET_KEY`) i odszyfrowywane przy odczycie.
- Czat: `POST /api/chat/threads/{id}/stream/` zwraca strumień SSE (`chunk` + `done`). Dostawca
  modelu jest wybierany przez `DOCSLY_ASSISTANT_PROVIDER` (`gemma` = lokalny serwer LiteRT-LM,
  `gemini` = Google AI Studio, `openai`, `custom`), a `GET /api/chat/config/` mówi, czy model
  jest skonfigurowany. Bez dostawcy odpowiedź jest demonstracyjna, a wiadomości i tak trafiają
  do bazy.
- WebSocket: `ws/presence/` (obecność, ping/pong) i `ws/threads/{id}/`, autoryzacja przez
  token w query string, bo przeglądarka nie ustawi nagłówka `Authorization`.
- Limit żądań: warstwa w aplikacji (600 żądań na minutę na adres), bez zewnętrznego proxy.

## Docker

- `Dockerfile` — trzy etapy: build frontendu (Node), build serwera (Rust), obraz końcowy
  `debian-slim` z binarką i plikami z `dist/`. Healthcheck pyta `/api/health/`.
- `docker-compose.yml` — API + Piston (sandbox kodu), dane w wolumenie `docsly-data`.
- `Dockerfile.desktop` + `docker-compose.desktop.yml` — aplikacja desktopowa Tauri zbudowana
  w obrazie i uruchomiona na wirtualnym ekranie (Xvfb + noVNC), dostępna pod `http://localhost:6080`.

## Desktop i mobile

Tauri 2 z jednym `src-tauri` dla Windows, macOS, Linux, Androida i iOS. CSP w
`tauri.conf.json` dopuszcza tylko lokalny frontend, Google Fonts oraz `127.0.0.1:8000`.

## Testy

- `tests/domain.spec.ts` — metryki i logika domenowa.
- `tests/workspace.spec.ts` — store: CRUD, aktywność, slug.
- `tests/components.spec.ts` — komponenty UI (badge, progress, stat card).
