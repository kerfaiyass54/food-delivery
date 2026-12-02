import asyncio
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from motor.motor_asyncio import AsyncIOMotorClient
import asyncpg

from event_recommendation.api import router
from event_recommendation.security import KeycloakAuthMiddleware
from event_recommendation.kafka_security import kafka_security_options
from event_recommendation.core.config import get_settings
from event_recommendation.application.generate_suggestions import GenerateSuggestions
from event_recommendation.application.ranking_service import EventRankingService
from event_recommendation.infrastructure.postgres_candidate_repository import PostgresCandidateRepository
from event_recommendation.infrastructure.mongo_suggestion_repository import MongoSuggestionRepository
from event_recommendation.infrastructure.kafka_producer import KafkaMessagePublisher
from event_recommendation.workers.outbox_publisher import OutboxPublisher
from event_recommendation.workers.request_consumer import RecommendationRequestConsumer

logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    postgres = await asyncpg.create_pool(settings.postgres_dsn, min_size=1, max_size=5)
    mongo_client = AsyncIOMotorClient(settings.mongodb_url)
    database = mongo_client[settings.mongodb_database]
    repository = MongoSuggestionRepository(database, settings.mongodb_suggestions_collection,
                                           settings.mongodb_outbox_collection)
    await repository.ensure_indexes()
    await database.command("ping")

    producer = AIOKafkaProducer(bootstrap_servers=settings.kafka_bootstrap_servers, **kafka_security_options())
    consumer = AIOKafkaConsumer(
        settings.kafka_request_topic, bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id=settings.kafka_group_id, enable_auto_commit=False,
        auto_offset_reset="earliest", **kafka_security_options()
    )
    await producer.start()
    try:
        await consumer.start()
    except Exception:
        await producer.stop()
        raise

    publisher = KafkaMessagePublisher(producer)
    use_case = GenerateSuggestions(PostgresCandidateRepository(postgres),
                                   EventRankingService(settings.model_path),
                                   repository, settings.top_suggestions_limit)
    request_consumer = RecommendationRequestConsumer(
        consumer, use_case, publisher, settings.kafka_dead_letter_topic,
        settings.kafka_max_retries, settings.kafka_retry_delay_seconds
    )
    outbox = OutboxPublisher(repository, publisher, settings.kafka_response_topic)
    consumer_task = asyncio.create_task(request_consumer.run())
    outbox_task = asyncio.create_task(outbox.run())
    app.state.suggestion_repository = repository
    try:
        yield
    finally:
        outbox.stop()
        consumer_task.cancel()
        outbox_task.cancel()
        await asyncio.gather(consumer_task, outbox_task, return_exceptions=True)
        await consumer.stop()
        await producer.stop()
        mongo_client.close()
        await postgres.close()

app = FastAPI(title="Client Event Recommendation", version="1.0.0", lifespan=lifespan)
app.add_middleware(KeycloakAuthMiddleware)
app.include_router(router)
