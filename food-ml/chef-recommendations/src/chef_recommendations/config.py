from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    database_url: str
    admin_api_key: SecretStr
    data_dir: Path = Path("data/raw/foodcom")
    model_dir: Path = Path("artifacts")


@lru_cache
def get_settings() -> Settings:
    return Settings()
