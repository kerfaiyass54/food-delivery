from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Food Intelligence API"
    database_url: str
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_username: str | None = None
    elasticsearch_password: SecretStr | None = None
    # This is an alias, not a concrete index name.
    elasticsearch_index: str = "food-products-v2"
    admin_api_key: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()
