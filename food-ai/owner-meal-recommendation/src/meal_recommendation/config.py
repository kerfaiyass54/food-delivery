from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "owner-meal-recommendation"
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_client_id: str = "owner-meal-recommendation"
    kafka_menu_request_topic: str = "food.menu.lookup.requests"
    kafka_menu_response_topic: str = "food.menu.lookup.responses"
    kafka_budget_request_topic: str = "food.budget.quantity.requests"
    kafka_budget_response_topic: str = "food.budget.quantity.responses"
    kafka_group_id: str = "owner-meal-recommendation"
    kafka_request_timeout_seconds: float = 12.0
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "food_delivery_ai"
    mongodb_collection: str = "owner_meal_recommendations"
    cors_origins: str = "http://localhost:4200"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
