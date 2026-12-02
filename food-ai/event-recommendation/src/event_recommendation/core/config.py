from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    service_name: str = "event-recommendation"
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_request_topic: str = "event.recommendation.requests"
    kafka_response_topic: str = "event.recommendation.responses"
    kafka_dead_letter_topic: str = "event.recommendation.dead-letter"
    kafka_group_id: str = "event-recommendation-worker"
    kafka_client_id: str = "event-recommendation"
    kafka_max_retries: int = 3
    kafka_retry_delay_seconds: float = 2
    postgres_dsn: str = "postgresql://postgres:postgres@localhost:5432/fooddelivery"
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "food_delivery_ai"
    mongodb_suggestions_collection: str = "event_suggestions"
    mongodb_outbox_collection: str = "event_suggestion_outbox"
    model_path: str = "models/event_ranker.joblib"
    top_suggestions_limit: int = 5

@lru_cache
def get_settings() -> Settings:
    return Settings()
