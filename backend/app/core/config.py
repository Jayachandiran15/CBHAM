from pathlib import Path
from typing import List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
DEV_DEFAULT_JWT_SECRET = "dev-only-change-before-production-cbham-secret-key-2026"


def normalize_postgres_url(raw_url: str) -> str:
    """
    Normalize PostgreSQL / Supabase connection strings for SQLAlchemy + psycopg2:
      - Converts `postgres://` or `postgresql://` -> `postgresql+psycopg2://`
      - Enforces `sslmode=require` on Supabase hosts if not already present
    """
    url = (raw_url or "").strip()
    if not url:
        return url

    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if "supabase.co" in host or "supabase.com" in host:
        query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if "sslmode" not in query_params:
            query_params["sslmode"] = "require"
            parsed = parsed._replace(query=urlencode(query_params))
            url = urlunparse(parsed)

    return url


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CBHAM - Cognitive Bias & Hallucination Mapping System"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security
    JWT_SECRET_KEY: str = DEV_DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # PostgreSQL / Supabase
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "cbham"
    POSTGRES_PASSWORD: str = "cbham_dev_password"
    POSTGRES_DB: str = "cbham_db"
    DATABASE_URL: str = (
        "postgresql+psycopg2://cbham:cbham_dev_password@localhost:5432/cbham_db"
    )
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_DB_URL: str = ""

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    # Qdrant
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""
    QDRANT_LOCAL_PATH: str = str(ROOT_DIR / "backend" / "qdrant_data")
    QDRANT_COLLECTION: str = "cbham_evidence"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "cbham_neo4j_password"

    # LLM Providers (Never exposed to frontend)
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LLAMA_API_BASE_URL: str = "https://api.groq.com/openai/v1"
    LLAMA_API_KEY: str = ""
    LLAMA_DEFAULT_MODEL: str = "llama-3.3-70b-versatile"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def normalize_cors(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Reject unsafe development defaults when deploying in production."""
        if self.APP_ENV.strip().lower() == "production":
            if len(self.JWT_SECRET_KEY) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must contain at least 32 characters in production."
                )
            if self.JWT_SECRET_KEY == DEV_DEFAULT_JWT_SECRET:
                raise ValueError("The development JWT secret cannot be used in production.")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
            if "*" in self.cors_origin_list:
                raise ValueError("Wildcard CORS origins are not allowed in production.")
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def effective_database_url(self) -> str:
        """Prefer SUPABASE_DB_URL when provided, falling back to DATABASE_URL."""
        raw = self.SUPABASE_DB_URL.strip() or self.DATABASE_URL.strip()
        return normalize_postgres_url(raw)

    @property
    def is_supabase_configured(self) -> bool:
        db_url = self.effective_database_url.lower()
        return bool(
            self.SUPABASE_DB_URL.strip()
            or self.SUPABASE_URL.strip()
            or "supabase.co" in db_url
            or "supabase.com" in db_url
        )


settings = Settings()
