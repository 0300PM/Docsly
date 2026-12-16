# Stary backend (Python)

Ten katalog zawiera poprzednią wersję API w FastAPI. **Nie jest już używany** — backend został
przepisany na Rust (axum + sqlx) i mieszka w katalogu [`../server`](../server).

Zostawiony wyłącznie jako odniesienie przy migracji danych. Katalog można bezpiecznie usunąć,
gdy dane z `backend/var/docsly.db` zostaną przeniesione do `var/docsly.db` (oba pliki mają ten sam
schemat SQLite, więc wystarczy skopiowanie pliku).
