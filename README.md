# Docsly

Przestrzeń pracy dla programistów i zespołów biurowych. Notatki, dokumenty, asystent, sandbox kodu,
kontakty, pipeline, zadania, finanse, sejf, skrzynka i historia aktywności w jednym, minimalnym
interfejsie — lokalnie w przeglądarce lub przez własny backend.

- Dokumentacja polska: ten plik
- English documentation: [docs/README.en.md](docs/README.en.md)
- Architektura: [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md)

## Stack

| Warstwa    | Technologia                                                    |
| ---------- | -------------------------------------------------------------- |
| Frontend   | Vue 3, TypeScript, Pinia, Vue Router, Tailwind CSS 4, Vite 7   |
| Desktop    | Tauri 2 (Windows, macOS, Linux) oraz Android i iOS             |
| Backend    | Django 5, Django REST Framework, SimpleJWT, Channels, Daphne   |
| Dane       | PostgreSQL 16, Redis 7 (kanały WebSocket)                      |
| Sandbox    | Piston (uruchamianie kodu w izolowanym kontenerze)             |
| Gateway    | własny proxy HTTP/WS do kontenerów + `/health`, rate limit     |
| Orkiestracja | Docker Compose                                               |

## Szybki start

### Tylko frontend (bez backendu)

```bash
npm install
npm run dev
```

Aplikacja działa wtedy w trybie lokalnym: dane trzyma `localStorage`, asystent odpowiada
demonstracyjnie, a sandbox nie uruchamia kodu poza przeglądarką.

### Pełny stack

```bash
cp .env.example .env
docker compose up --build
```

Po starcie:

- gateway: `http://localhost:8080` (`/health` zwraca stan API)
- API: `http://localhost:8080/api/`
- token: `POST /api/auth/token/` z `{"username": "dev@docsly.local", "password": "docsly-dev"}`
- WebSocket: `ws://localhost:8080/ws/presence/?token=<JWT>`

W ustawieniach aplikacji wybierz **Źródło danych → API**, wpisz adres gateway i token.

### Desktop

```bash
npm run desktop:dev
npm run desktop:build
```

## Moduły

| Moduł        | Co robi                                                              |
| ------------ | -------------------------------------------------------------------- |
| Pulpit       | zadania na dziś, postęp, pipeline, przypięte notatki, aktywność      |
| Notatki      | edytor z tagami, folderami i przypinaniem                            |
| Dokumenty    | dokumenty, arkusze, tablice, specyfikacje + link publiczny           |
| Asystent     | rozmowy ze strumieniowaną odpowiedzią (SSE)                          |
| Sandbox      | uruchamianie kodu w 9 językach, historia uruchomień                  |
| Zadania      | priorytety, terminy, statusy, tagi, filtry                           |
| Kontakty     | osoby i organizacje, wartości, statusy                               |
| Pipeline     | 5 etapów, wartość ważona, drag & drop                                |
| Finanse      | przychody, koszty, przepływy miesięczne, kategorie                   |
| Sejf         | dane dostępowe, siła hasła, kopiowanie                               |
| Skrzynka     | wiadomości, ważne, nieprzeczytane                                    |
| Aktywność    | dziennik zdarzeń z całej przestrzeni                                 |
| Ustawienia   | motyw, język, waluta, źródło danych, test gateway                    |

## Skróty klawiaturowe

| Skrót            | Działanie                        |
| ---------------- | -------------------------------- |
| `Ctrl K` / `⌘ K` | wyszukiwanie globalne            |
| `g` + `d n o a s z k p f w i y` | przejście do modułu |
| `n` (na pulpicie) | nowa notatka                    |
| `Enter`          | wyślij w asystencie              |
| `Ctrl Enter`     | uruchom kod w sandboxie          |

## Jakość

```bash
npm run typecheck
npm run lint
npm test
npm run build
```

## Zmienne środowiskowe

| Zmienna                  | Opis                                          |
| ------------------------ | --------------------------------------------- |
| `DJANGO_SECRET_KEY`      | klucz Django (wymagany na produkcji)          |
| `POSTGRES_*`             | dane bazy PostgreSQL                          |
| `REDIS_URL`              | adres Redis dla kanałów                       |
| `CORS_ALLOWED_ORIGINS`   | dozwolone originy frontendu                   |
| `ASSISTANT_PROVIDER_URL` | endpoint modelu (OpenAI-compatible, streaming) |
| `ASSISTANT_API_KEY`      | klucz dostawcy modelu                         |
| `VAULT_SECRET`           | klucz szyfrowania sejfu (Fernet)              |
| `RATE_LIMIT_PER_MINUTE`  | limit żądań gateway                           |

## Bezpieczeństwo

- JWT dla REST i WebSocket (`?token=`), brak sesji w trybie API.
- Sejf szyfrowany Fernet po stronie backendu, klucz wyłącznie w środowisku serwera.
- CSP w Tauri ogranicza źródła skryptów, stylów i połączeń.
- Sandbox uruchamia kod w kontenerze Piston z limitami czasu.
- Gateway dodaje nagłówki CORS, rate limit i nagłówek `X-Forwarded-For`.

## Licencja

MIT.

## Szybki start (Docker)

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost:8080/health
```

Konto deweloperskie tworzy komenda `bootstrap` przy starcie API:
`dev@docsly.local` / `docsly-dev`.

| Usługa | Adres | Opis |
| --- | --- | --- |
| gateway | http://localhost:8080 | jedyny publiczny port, proxy HTTP + WS |
| api | wewnętrzny `api:8000` | Django + DRF + Daphne (ASGI) |
| db | wewnętrzny `db:5432` | PostgreSQL 16 |
| redis | wewnętrzny `redis:6379` | kanały, cache, throttling |
| piston | wewnętrzny `piston:2000` | sandbox wykonawczy |

### Sandbox

Środowiska Piston instalują się leniwie: pierwsze uruchomienie danego języka
pobiera runtime (kilkanaście sekund), kolejne są natychmiastowe. Dostępne
runtime'y: Python 3.10, JavaScript 20, TypeScript 5, Go 1.16, Rust 1.68,
Java 15, Bash 5.2.

### WebSockety

Gateway tuneluje `Upgrade: websocket` bez buforowania, więc kanały Daphne
działają przez ten sam port co REST.

- `ws://localhost:8080/ws/presence/?token=<access>` — status, `ping`/`pong`, subskrypcja rozmowy
- `ws://localhost:8080/ws/threads/<id>/?token=<access>` — historia i nowe wiadomości rozmowy

Token JWT trafia w query string, bo przeglądarka nie pozwala ustawić nagłówka
`Authorization` w `WebSocket`.
