# Docsly

Przestrzeń pracy dla programistów i zespołów biurowych. Notatki, dokumenty, asystent, sandbox kodu,
kontakty, pipeline, zadania, finanse, sejf, skrzynka i historia aktywności w jednym, minimalnym
interfejsie — lokalnie w przeglądarce albo przez lokalny serwer Rust (axum) z bazą SQLite.

- Dokumentacja polska: ten plik
- English documentation: [docs/README.en.md](docs/README.en.md)
- Architektura: [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md)

## Stack

| Warstwa          | Technologia                                                  |
| ---------------- | ------------------------------------------------------------ |
| Frontend         | Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS 4, Vite 7 |
| Desktop          | Tauri 2 (Windows, macOS, Linux)                              |
| Backend          | Rust 1.90, axum 0.8, tokio, sqlx 0.8 (SQLite)                |
| Dane             | SQLite w trybie WAL, plik `var/docsly.db`                    |
| Uwierzytelnianie | JWT (HS256) + bcrypt, jeden lokalny użytkownik startowy      |
| Sejf             | ChaCha20-Poly1305 (klucz z `DOCSLY_VAULT_SECRET`)            |
| Sandbox          | Piston (uruchamianie kodu w izolowanym kontenerze)           |
| Orkiestracja     | Docker Compose (API + Piston, opcjonalnie desktop)           |

Cały backend to jeden proces: REST, SSE i WebSockety obsługuje ten sam serwer axum, więc nie ma
osobnego gatewaya ani Redisa. Serwer potrafi też serwować zbudowany frontend (`DOCSLY_STATIC_DIR`).

## Szybki start

### Tylko frontend (bez backendu)

```bash
npm install
npm run dev
```

Aplikacja działa wtedy w trybie lokalnym: dane trzyma `localStorage`, asystent odpowiada
demonstracyjnie, a sandbox nie uruchamia kodu poza przeglądarką.

### Serwer Rust (axum)

```bash
npm run api:build     # cargo build --release serwera
npm run api           # http://127.0.0.1:8000 (samo API)
npm run api:serve     # API + zbudowany frontend na http://127.0.0.1:8000
```

Ręcznie, bez skryptów npm:

```bash
cargo run --release --manifest-path server/Cargo.toml
```

Przy pierwszym starcie powstaje baza `var/docsly.db` i konto startowe
`dev@docsly.local` / `docsly-dev`. Frontend loguje się nim automatycznie — w Ustawieniach wystarczy
przełączyć **Źródło danych → API (Rust)**.

- API: `http://127.0.0.1:8000/api/`
- zdrowie: `GET /api/health/` → `{"status":"ok","database":"up","version":"3.0.0"}`
- token: `POST /api/auth/token/` z `{"email":"dev@docsly.local","password":"docsly-dev"}`
- WebSocket: `ws://127.0.0.1:8000/ws/presence/?token=<JWT>`

### Docker (opcjonalnie)

```bash
cp .env.example .env
docker compose up --build                      # API + frontend: http://127.0.0.1:8000
docker compose --profile sandbox up --build    # dodatkowo Piston (sandbox kodu)
```

### Asystent AI (Google Gemma 4 12B)

Asystent używa modelu `google/gemma-4-12b-it` przez endpoint zgodny z OpenAI. Wybierz dostawcę
zmienną `DOCSLY_ASSISTANT_PROVIDER`:

| Wartość  | Endpoint                                              | Klucz API                          |
| -------- | ----------------------------------------------------- | ---------------------------------- |
| `gemma`  | lokalny serwer LiteRT-LM, `http://127.0.0.1:9379`     | niepotrzebny                       |
| `gemini` | Google AI Studio (OpenAI-compatible)                  | `DOCSLY_ASSISTANT_API_KEY`         |
| `openai` | OpenAI                                                | `DOCSLY_ASSISTANT_API_KEY`         |
| `custom` | dowolny endpoint z `DOCSLY_ASSISTANT_PROVIDER_URL`    | zależnie od serwera                |

Lokalnie, bez chmury:

```bash
litert-lm import --from-huggingface-repo=litert-community/gemma-4-12B-it-litert-lm \
  gemma-4-12B-it.litertlm gemma4-12b
litert-lm serve
```

W chmurze wystarczy klucz z Google AI Studio:

```bash
DOCSLY_ASSISTANT_PROVIDER=gemini
DOCSLY_ASSISTANT_API_KEY=<klucz>
```

Stan modelu pokazuje `GET /api/chat/config/`, a pasek pod polem wiadomości w module Asystent.
Bez klucza (lub bez lokalnego serwera) asystent odpowiada demonstracyjnie, ale rozmowy nadal
zapisują się w bazie.

### Desktop

```bash
npm run desktop:dev     # build frontendu i API, potem okno Tauri
npm run desktop:build   # instalator
```

Okno desktopowe ładuje interfejs z lokalnego serwera Rust (`http://127.0.0.1:8000`), więc
wygląda dokładnie tak jak wersja web. Build wymaga Rust (stable) i zależności systemowych Tauri
(https://v2.tauri.app/start/prerequisites/).

## Moduły

| Moduł      | Co robi                                                         |
| ---------- | --------------------------------------------------------------- |
| Pulpit     | zadania na dziś, postęp, pipeline, przypięte notatki, aktywność |
| Notatki    | edytor z tagami, folderami i przypinaniem                       |
| Dokumenty  | dokumenty, arkusze, tablice, specyfikacje + link publiczny      |
| Asystent   | rozmowy ze strumieniowaną odpowiedzią (SSE)                     |
| Sandbox    | uruchamianie kodu w 9 językach, historia uruchomień             |
| Zadania    | priorytety, terminy, statusy, tagi, filtry                      |
| Kontakty   | osoby i organizacje, wartości, statusy                          |
| Pipeline   | 5 etapów, wartość ważona, drag & drop                           |
| Finanse    | przychody, koszty, przepływy miesięczne, kategorie              |
| Sejf       | dane dostępowe, siła hasła, kopiowanie                          |
| Skrzynka   | wiadomości, ważne, nieprzeczytane                               |
| Aktywność  | dziennik zdarzeń z całej przestrzeni                            |
| Ustawienia | motyw, język, waluta, źródło danych, test połączenia            |

## API

Każda kolekcja ma ten sam kontrakt: `GET /api/<kolekcja>/`, `POST /api/<kolekcja>/`,
`GET|PATCH|DELETE /api/<kolekcja>/{id}/`. Pola są w camelCase, tak jak w froncie.

| Ścieżka                          | Zawartość                                |
| -------------------------------- | ---------------------------------------- |
| `/api/notes/`                    | notatki                                  |
| `/api/documents/`                | dokumenty                                |
| `/api/documents/{id}/share/`     | przełączenie publicznego linku           |
| `/api/public/documents/{id}/`    | dokument bez tokenu (tylko udostępniony) |
| `/api/crm/contacts/`             | kontakty                                 |
| `/api/crm/organizations/`        | organizacje                              |
| `/api/crm/pipeline/`             | pozycje pipeline                         |
| `/api/crm/pipeline/{id}/stage/`  | zmiana etapu i prawdopodobieństwa        |
| `/api/tasks/`                    | zadania                                  |
| `/api/finance/transactions/`     | transakcje                               |
| `/api/vault/`                    | wpisy sejfu (sekret szyfrowany AEAD)     |
| `/api/inbox/`                    | skrzynka                                 |
| `/api/activity/`                 | dziennik aktywności                      |
| `/api/chat/threads/`             | rozmowy asystenta                        |
| `/api/chat/messages/`            | wiadomości                               |
| `/api/chat/snippets/`            | snippety sandboxa                        |
| `/api/chat/threads/{id}/stream/` | strumień SSE z odpowiedzią asystenta     |
| `/api/sandbox/run/`              | uruchomienie kodu przez Piston           |
| `/api/workspace/`                | nazwa i slug przestrzeni                 |
| `/api/workspace/snapshot/`       | cała przestrzeń jednym zapytaniem        |
| `/api/health/`                   | stan API i bazy                          |

## Skróty klawiaturowe

| Skrót                           | Działanie               |
| ------------------------------- | ----------------------- |
| `Ctrl K` / `⌘ K`                | wyszukiwanie globalne   |
| `g` + `d n o a s z k p f w i y` | przejście do modułu     |
| `n` (na pulpicie)               | nowa notatka            |
| `Enter`                         | wyślij w asystencie     |
| `Ctrl Enter`                    | uruchom kod w sandboxie |

## Jakość

```bash
npm run typecheck
npm run lint
npm test
npm run build
cargo test --manifest-path server/Cargo.toml   # 20 testów backendu
```

### Aplikacja desktopowa (Tauri)

Okno desktopowe pokazuje interfejs z serwera Rust, a serwer uruchamia się razem z aplikacją.

```bash
npm run desktop:dev     # build frontendu + API, potem okno Tauri
npm run desktop:build   # instalator (Tauri buduje frontend i serwer Rust)
```

Przy pierwszym `desktop:dev` Rust kompiluje okno Tauri (kilka minut). Serwer API startuje
osobno (`npm run api:serve`) i odpowiada pod `http://127.0.0.1:8000`; okno ładuje ten adres.

Docker:

```bash
docker compose up --build                                  # API + frontend + Piston: http://127.0.0.1:8000
docker compose -f docker-compose.desktop.yml up --build    # interfejs + pulpit w przeglądarce (noVNC): http://127.0.0.1:6080
```

## Zmienne środowiskowe

Prefiks `DOCSLY_`; wartości można trzymać w `.env` (wzór: `.env.example`).

| Zmienna                         | Opis                                                    |
| ------------------------------- | ------------------------------------------------------- |
| `DOCSLY_SECRET_KEY`             | klucz JWT (min. 32 bajty na produkcji)                  |
| `DOCSLY_DATABASE_PATH`          | ścieżka pliku SQLite, domyślnie `var/docsly.db`         |
| `DOCSLY_VAULT_SECRET`           | klucz szyfrowania sejfu (pusty = z `SECRET_KEY`)        |
| `DOCSLY_STATIC_DIR`             | katalog zbudowanego frontendu do serwowania (opcjonalny) |
| `DOCSLY_BOOTSTRAP_EMAIL`        | konto startowe (domyślnie `dev@docsly.local`)           |
| `DOCSLY_BOOTSTRAP_PASSWORD`     | hasło konta startowego                                  |
| `DOCSLY_ASSISTANT_PROVIDER`     | `gemma`, `gemini`, `openai` lub `custom` (domyślnie `gemma`) |
| `DOCSLY_ASSISTANT_PROVIDER_URL` | endpoint modelu (OpenAI-compatible, streaming)          |
| `DOCSLY_ASSISTANT_API_KEY`      | klucz dostawcy modelu                                   |
| `DOCSLY_ASSISTANT_MODEL`        | nazwa modelu, domyślnie `google/gemma-4-12b-it`          |
| `DOCSLY_PISTON_URL`             | adres Piston (domyślnie `http://localhost:2000`)        |
| `DOCSLY_SANDBOX_ENABLED`        | wyłączenie sandboxa (`false`)                           |
| `DOCSLY_ALLOWED_ORIGINS`        | dozwolone originy frontendu                             |

## Bezpieczeństwo

- JWT (HS256) dla REST i WebSocket (`?token=`), bcrypt dla haseł, brak sesji serwerowych.
- Sejf szyfrowany AEAD (ChaCha20-Poly1305) po stronie serwera, klucz wyłącznie w środowisku procesu.
- Każde zapytanie jest ograniczone do przestrzeni zalogowanego użytkownika.
- CSP w Tauri ogranicza źródła skryptów, stylów i połączeń do `127.0.0.1:8000`.
- Sandbox uruchamia kod w kontenerze Piston z limitami czasu i pamięci.
- Limit żądań na minutę pilnuje middleware w aplikacji, bez zewnętrznego proxy.

## Licencja

MIT.
