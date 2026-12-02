from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "command-descriptions"
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "food_delivery"
    mongodb_collection: str = "command_descriptions"
    cors_origins: str = "http://localhost:4200"
    max_description_length: int = 2000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
