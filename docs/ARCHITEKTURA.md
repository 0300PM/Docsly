# Architektura

## Widok ogólny

```
┌────────────────────────────┐        ┌───────────────────────────┐
│ Vue 3 + Tauri (frontend)   │        │ Docker Compose            │
│  - widoki modułów          │  HTTP  │  gateway:8080             │
│  - Pinia store'y           │───────▶│   ├─ proxy /api, /ws      │
│  - adapter lokalny/API     │   WS   │   ├─ /health, rate limit  │
└────────────────────────────┘        │  api:8000 (Daphne+ASGI)   │
                                      │   ├─ DRF, JWT, Channels   │
                                      │   ├─ PostgreSQL 16        │
                                      │   ├─ Redis 7 (channels)   │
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
- `createApiRepository()` — REST + SSE przez gateway, JWT w nagłówku.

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
backend/
├─ config/        settings, urls, asgi (ProtocolTypeRouter), wsgi, health
└─ apps/
   ├─ workspace/  modele domenowe, DRF ViewSety, snapshot, dokument publiczny
   ├─ chat/       wątki, wiadomości, streaming SSE, konsumenci WebSocket
   └─ sandbox/    proxy do Piston z limitem rozmiaru i throttlingiem
```

- Każdy model dziedziczy po `OwnedModel` (UUID, `workspace`, znaczniki czasu) i jest
  filtrowany przez `workspace__owner` — brak wycieku danych między kontami.
- Sejf: `VaultEntrySerializer` szyfruje pole `secret` algorytmem Fernet (klucz z `VAULT_SECRET`).
- Czat: `POST /api/chat/threads/<id>/stream/` zwraca `StreamingHttpResponse`; jeśli
  `ASSISTANT_PROVIDER_URL` jest pusty, odpowiedź jest demonstracyjna.
- WebSocket: `ws/presence/` (obecność, ping/pong) i `ws/threads/<id>/` (historia + nowe wiadomości),
  autoryzacja przez `JwtAuthMiddleware` (`?token=`).
- Throttling: `600/min` na użytkownika dla API, `30/min` dla uruchomień kodu.

## Gateway

`gateway/app.py` to lekki serwer oparty na `ThreadingHTTPServer`:

- przekazuje żądania HTTP do `api:8000`, powtarza raz przy 502/503/504;
- obsługuje preflight CORS i dodaje `X-Forwarded-For` / `X-Forwarded-Proto`;
- limit żądań na IP (`RATE_LIMIT_PER_MINUTE`), okno 60 s;
- `/health` sprawdza upstream i zwraca 200/503.

Dla ruchu WebSocket i SSE w produkcji `gateway/nginx.conf` zawiera gotową konfigurację
proxy z `Upgrade` i wyłączonym buforowaniem.

## Desktop i mobile

Tauri 2 z jednym `src-tauri` dla Windows, macOS, Linux, Androida i iOS. CSP w
`tauri.conf.json` dopuszcza tylko lokalny frontend, Google Fonts oraz `localhost:8000/8080`.

## Testy

- `tests/domain.spec.ts` — metryki i logika domenowa.
- `tests/workspace.spec.ts` — store: CRUD, aktywność, slug.
- `tests/components.spec.ts` — komponenty UI (badge, progress, stat card).
