from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "var" / "docsly.db"


def _split(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="DOCSLY_", extra="ignore")

    secret_key: str = "dev-insecure-key-change-me"
    access_token_ttl_minutes: int = 60
    database_url: str = ""
    database_path: str = ""
    allowed_origins: str = (
        "http://localhost:1420,http://tauri.localhost,https://tauri.localhost,"
        "http://localhost:5173,http://127.0.0.1:5173"
    )
    vault_secret: str = ""
    assistant_provider: str = "gemma"
    assistant_provider_url: str = ""
    assistant_api_key: str = ""
    assistant_model: str = ""
    piston_url: str = "http://localhost:2000"
    sandbox_enabled: bool = True
    user_throttle_per_minute: int = 600
    bootstrap_email: str = "dev@docsly.local"
    bootstrap_password: str = "docsly-dev"
    log_level: str = "INFO"

    @property
    def origins(self) -> tuple[str, ...]:
        return _split(self.allowed_origins)

    @property
    def vault_key(self) -> str:
        return self.vault_secret or self.secret_key

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        path = Path(self.database_path) if self.database_path else DEFAULT_DB_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite+pysqlite:///{path.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
