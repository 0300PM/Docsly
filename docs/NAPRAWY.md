# Docsly — naprawy, backend w Rust i Docker

Data: 2026-12-16

## Asystent AI: Google Gemma 4 12B

Model: `google/gemma-4-12b-it`, endpoint zgodny z OpenAI (`/v1/chat/completions`, streaming SSE).

Nowy plik `backend/assistant.py` opisuje dostawców, a `backend/routers/chat.py` wybiera jednego z nich:

| `DOCSLY_ASSISTANT_PROVIDER` | Endpoint                                          | Klucz API                  |
| --------------------------- | ------------------------------------------------- | -------------------------- |
| `gemma` (domyślnie)         | lokalny serwer LiteRT-LM, `http://127.0.0.1:9379` | niepotrzebny               |
| `gemini`                    | Google AI Studio (OpenAI-compatible)              | `DOCSLY_ASSISTANT_API_KEY` |
| `openai`                    | OpenAI                                            | `DOCSLY_ASSISTANT_API_KEY` |
| `custom`                    | dowolny adres z `DOCSLY_ASSISTANT_PROVIDER_URL`   | zależnie od serwera        |

Nowy endpoint `GET /api/chat/config/` zwraca `{provider, model, configured}`. Pasek pod polem
wiadomości w module Asystent pokazuje, który model odpowiada i czy jest skonfigurowany.

Uruchomienie modelu lokalnie:

```bash
litert-lm import --from-huggingface-repo=litert-community/gemma-4-12B-it-litert-lm \
  gemma-4-12B-it.litertlm gemma4-12b
litert-lm serve
```

W chmurze (bez lokalnego serwera): `DOCSLY_ASSISTANT_PROVIDER=gemini` i klucz z Google AI Studio.

## Błędy, które naprawiono

1. **Testy backendu nie startowały** — `backend/pytest.ini` nie miał ścieżki importu, więc
   `import db` kończyło się `ModuleNotFoundError`. Dodano `pythonpath = .` i `testpaths = tests`
   (`python -m pytest backend/tests` przechodzi: 13 testów).
2. **Kontrola jakości frontendu** — `eslint .` zgłaszał 6 błędów `process is not defined` w
   `scripts/*.mjs`. Dodano blok `globals.node` dla `scripts/**/*.mjs`.
3. **Konfiguracja API w buildzie** — adres backendu i konto startowe były zahardkodowane w
   `src/domain/collections.ts`. Teraz pochodzą z `VITE_API_URL`, `VITE_API_EMAIL`,
   `VITE_API_PASSWORD` (z wartościami domyślnymi), a `env.d.ts` deklaruje te zmienne.
4. **Niespójne nazewnictwo backendu** — interfejs mówił o „Django”, a backend to FastAPI
   (`AppSidebar.vue`, `SettingsView.vue`, `local-repository.ts`). Poprawiono teksty.
5. **Puste zapytanie do asystenta** — `POST /api/chat/threads/{id}/stream/` z samymi spacjami
   zapisywał pustą wiadomość. Teraz zwraca `422`.
6. **SQLite / WAL** — baza z commita (`var/docsly.db` z plikami `-wal`, `-shm`) była kopiowana do
   repozytorium i blokowała `git checkout`. Pliki przywrócono do stanu z repo; katalog `var/`
   najlepiej dodać do `.gitignore`, żeby baza nie trafiała do gita.
7. **Build desktop** — konfiguracja Tauri 2 jest poprawna; build wymaga Rusta i zależności
   systemowych Tauri. Dokumentacja w README została uzupełniona o te wymagania.

## Weryfikacja

```bash
npm run typecheck && npm run lint && npm test && npm run build
backend/.venv/Scripts/python -m pytest backend/tests -q
```

Wszystko przechodzi. Strumień asystenta sprawdzono end-to-end na atrapie serwera
OpenAI-compatible: odpowiedź jest strumieniowana i zapisywana w bazie.

## Przepisanie backendu na Rust

Backend FastAPI (2 119 linii Pythona) zastąpił serwer w Rust w katalogu `server/`:

| Element     | FastAPI                   | Rust                                  |
| ----------- | ------------------------- | ------------------------------------- |
| HTTP        | Uvicorn + Starlette       | axum 0.8 + tokio                      |
| Baza        | SQLAlchemy 2 + SQLite     | sqlx 0.8 + SQLite (WAL)               |
| Walidacja   | Pydantic 2                | opisy kolekcji `Spec` + walidacja pól |
| JWT         | python-jose               | jsonwebtoken (HS256)                  |
| Hasła       | passlib/bcrypt            | bcrypt                                |
| Sejf        | Fernet                    | ChaCha20-Poly1305                     |
| Strumień AI | httpx + StreamingResponse | reqwest + SSE                         |
| Testy       | pytest (13)               | `cargo test` (20)                     |

Zmiany w zachowaniu:

- Czat zwraca teraz SSE (`data: {"type":"chunk"…}` i `data: {"type":"done"…}`) zamiast czystego
  tekstu — łatwiej odróżnić koniec odpowiedzi od błędu.
- Kolekcje mają jedną trasę `/api/collections/{kolekcja}/`; dotychczasowe adresy
  (`/api/notes/`, `/api/crm/contacts/`, …) obsługują trasy specjalne tam, gdzie są potrzebne.
- Serwer może serwować zbudowany frontend (`DOCSLY_STATIC_DIR`) — dzięki temu obraz Dockera
  to jeden proces na jednym porcie.
- Katalog `backend/` (Python) został jako odniesienie; schemat bazy jest ten sam, więc
  wystarczy skopiować plik `backend/var/docsly.db` do `var/docsly.db`.

## Docker

```bash
docker compose up --build                                # http://127.0.0.1:8000 (API + frontend + Piston)
docker compose -f docker-compose.desktop.yml up --build  # desktop Tauri w przeglądarce: http://127.0.0.1:6080
```

- `Dockerfile` — build frontendu, build serwera, obraz `debian-slim` z binarką i `dist/`.
  Healthcheck: `curl /api/health/`. Sprawdzone: kontener startuje, `/api/health/` zwraca `ok`,
  frontend odpowiada `200`, logowanie i CRUD działają.
- `Dockerfile.desktop` — aplikacja Tauri zbudowana w obrazie (Rust + WebKitGTK) i uruchomiona
  na wirtualnym ekranie Xvfb, podglądana przez noVNC na porcie 6080. Aplikacja desktopowa sama
  uruchamia dołączoną binarkę `docsly-api` (zmienna `DOCSLY_API_BINARY`).
- Aplikacja desktopowa na Windows/macOS/Linux: `npm run desktop:dev` / `npm run desktop:build`
  (`beforeBuildCommand` buduje serwer Rust, aplikacja startuje go przy otwarciu okna).
