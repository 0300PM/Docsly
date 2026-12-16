# Architektura

## Widok ogólny

```
┌────────────────────────────┐        ┌───────────────────────────┐
│ Vue 3 + Tauri (frontend)   │        │ Uvicorn :8000 (FastAPI)   │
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
- `createApiRepository()` — REST + SSE do FastAPI, JWT w nagłówku, token pobierany i odświeżany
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
backend/
├─ main.py        create_app: CORS, GZip, rate limit, auth, WebSockety, bootstrap
├─ config.py      Settings (pydantic-settings, prefiks DOCSLY_), URL bazy, originy, klucz sejfu
├─ db.py          engine SQLite (WAL, foreign_keys, busy_timeout), sesje, reset dla testów
├─ models.py      modele SQLAlchemy 2 (Mapped), OwnedMixin, typy UTCDateTime i JSONList
├─ schemas.py     modele Pydantic z aliasami camelCase, patche cząstkowe, kontrakty żądań
├─ crud.py        Collection: jeden opis kolekcji + list/create/update/fetch/delete
├─ security.py    bcrypt, JWT, current_user, WebSocket token, Fernet dla sejfu
├─ domain.py      slugify
├─ routers/
│  ├─ workspace.py  przestrzeń, snapshot, dokument publiczny, 10 kolekcji, health
│  ├─ chat.py       wątki, wiadomości, snippety, strumień SSE
│  └─ sandbox.py    proxy do Piston, lista języków i wersji runtime
└─ tests/         testy API na SQLite w pamięci
```

- Jeden proces ASGI (Uvicorn) obsługuje REST, SSE i WebSockety — nie ma osobnego gatewaya
  ani Redisa, bo aplikacja jest desktopowa i pracuje dla jednego użytkownika.
- Baza to plik SQLite w trybie WAL: równoległe odczyty nie blokują zapisu, a `busy_timeout`
  usuwa błędy „database is locked” przy zapisie z kilku żądań.
- Każda kolekcja jest opisana jednym `Collection` (schemat, model, pole sekretu, limit, sortowanie)
  i rejestrowana przez `register()`; trasy `GET/POST/GET/PATCH/DELETE` powstają z tego opisu,
  więc 13 kolekcji nie powiela tego samego kodu.
- Schematy Pydantic mają generator aliasów camelCase, więc frontend dostaje dokładnie ten sam
  JSON co wcześniej; `PATCH` przyjmuje osobny schemat cząstkowy, żeby zmiana jednego pola nie
  nadpisywała reszty.
- Każde zapytanie jest filtrowane po `workspace_id` zalogowanego użytkownika; rekord spoza
  przestrzeni zwraca `404`.
- Sejf: pole `secret` jest szyfrowane Fernet przed zapisem i odszyfrowywane przy odczycie.
- Czat: `POST /api/chat/threads/{id}/stream/` zwraca `text/plain` ze strumieniem. Dostawca
  modelu jest wybierany przez `DOCSLY_ASSISTANT_PROVIDER` (`gemma` = lokalny serwer LiteRT-LM,
  `gemini` = Google AI Studio, `openai`, `custom`), a `GET /api/chat/config/` mówi, czy model
  jest skonfigurowany. Bez klucza odpowiedź jest demonstracyjna, a wiadomości użytkownika
  i asystenta i tak trafiają do bazy.
- WebSocket: `ws/presence/` (obecność, ping/pong) i `ws/threads/{id}/`, autoryzacja przez
  token w query string, bo przeglądarka nie ustawi nagłówka `Authorization`.
- Limit żądań: middleware w aplikacji (`RateLimitMiddleware`), okno 60 s, bez zewnętrznego proxy.

## Gateway

Gateway nie istnieje — jego rolę przejęła aplikacja FastAPI: CORS, kompresja GZip, limit żądań,
`/api/health/` i obsługa WebSocketów w tym samym procesie.

## Desktop i mobile

Tauri 2 z jednym `src-tauri` dla Windows, macOS, Linux, Androida i iOS. CSP w
`tauri.conf.json` dopuszcza tylko lokalny frontend, Google Fonts oraz `127.0.0.1:8000`.

## Testy

- `tests/domain.spec.ts` — metryki i logika domenowa.
- `tests/workspace.spec.ts` — store: CRUD, aktywność, slug.
- `tests/components.spec.ts` — komponenty UI (badge, progress, stat card).
