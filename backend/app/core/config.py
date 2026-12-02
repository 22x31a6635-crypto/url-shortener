"""Application settings, read from environment variables or a .env file."""
from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "change-me-in-development-only"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Smart URL Shortener"
    environment: str = "development"  # "development" or "production"

    # Database
    database_url: str = "postgresql+psycopg://shortener:shortener@localhost:5432/shortener"

    # Security
    secret_key: str = DEFAULT_SECRET
    access_token_expire_minutes: int = 60 * 24  # 1 day
    cookie_name: str = "access_token"
    cookie_secure: bool = False  # set True in production (HTTPS only)
    cookie_samesite: str = "lax"
    trust_proxy: bool = False  # True when running behind Render/Nginx/Cloudflare

    # URLs
    base_url: str = "http://localhost:8000"  # public URL used to build short links
    frontend_url: str = "http://localhost:5173"  # allowed CORS origin

    # Limits
    rate_limit_enabled: bool = True
    default_rate_limit: str = "120/minute"
    auth_rate_limit: str = "10/minute"
    create_link_rate_limit: str = "30/minute"
    redirect_rate_limit: str = "300/minute"
    max_links_per_user: int = 1000
    max_url_length: int = 2048

    # URL safety
    safe_browsing_api_key: str = ""  # optional Google Safe Browsing key
    blocked_domains: str = ""  # comma separated extra blocked domains

    # Analytics
    geoip_db_path: str = ""  # optional path to a GeoLite2-Country.mmdb file

    @field_validator("database_url")
    @classmethod
    def fix_database_url(cls, v: str) -> str:
        # Render/Heroku/Neon give "postgres://" or "postgresql://"; we use psycopg 3.
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        return v

    @field_validator("base_url", "frontend_url")
    @classmethod
    def strip_slash(cls, v: str) -> str:
        return v.rstrip("/")

    @model_validator(mode="after")
    def check_production(self):
        if self.environment == "production":
            if self.secret_key == DEFAULT_SECRET or len(self.secret_key) < 32:
                raise ValueError("SECRET_KEY must be a random string of 32+ characters in production")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production (HTTPS)")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
