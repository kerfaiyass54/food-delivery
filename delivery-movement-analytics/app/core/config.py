from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Delivery Movement Analytics"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    postgres_url: str
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_username: str | None = None
    elasticsearch_password: str | None = None
    elasticsearch_events_index: str = "delivery-movement-events"
    elasticsearch_analyses_index: str = "delivery-movement-analyses"
    cors_origins: str = "http://localhost:4200,https://localhost:4200"
    max_gps_accuracy_meters: float = 100.0
    min_point_interval_seconds: int = 3
    max_point_age_seconds: int = 300
    gps_retention_days: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
