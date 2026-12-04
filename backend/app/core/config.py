from pathlib import Path

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "athenas"
    postgres_user: str = "athenas"
    postgres_password: SecretStr
    web_origin: str = "http://localhost:3000"
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
    demo_enabled: bool = False
    demo_session_max_age: int = Field(default=4 * 60 * 60, ge=60, le=24 * 60 * 60)
    session_max_age: int = Field(default=8 * 60 * 60, ge=60, le=7 * 24 * 60 * 60)

    @field_validator("web_origin")
    @classmethod
    def validate_web_origin(cls, value: str) -> str:
        url = AnyHttpUrl(value)
        if (
            url.username is not None
            or url.password is not None
            or url.query is not None
            or url.fragment is not None
            or url.path not in {None, "/"}
        ):
            raise ValueError("WEB_ORIGIN must contain only scheme, host and optional port")
        if url.scheme == "http" and url.host not in {"localhost", "127.0.0.1", "[::1]"}:
            raise ValueError("WEB_ORIGIN requires HTTPS outside loopback")
        return str(url).removesuffix("/")

    @property
    def google_configured(self) -> bool:
        return not self.demo_enabled and bool(
            self.google_client_id.strip() and self.google_client_secret.get_secret_value().strip()
        )

    @property
    def google_redirect_uri(self) -> str:
        return f"{self.web_origin}/auth/google/callback"

    @property
    def secure_cookies(self) -> bool:
        return self.web_origin.startswith("https://")

    @property
    def database_url(self) -> URL:
        # URL.create preserva caracteres especiais sem interpolar credenciais em uma string.
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
