import asyncio
import logging
from event_recommendation.infrastructure.kafka_producer import KafkaMessagePublisher
from event_recommendation.infrastructure.mongo_suggestion_repository import MongoSuggestionRepository

logger = logging.getLogger(__name__)

class OutboxPublisher:
    def __init__(self, repository: MongoSuggestionRepository, publisher: KafkaMessagePublisher,
                 topic: str, interval_seconds: float = 2):
        self._repository = repository
        self._publisher = publisher
        self._topic = topic
        self._interval = interval_seconds
        self._running = False

    async def run(self) -> None:
        self._running = True
        while self._running:
            records = await self._repository.pending_outbox()
            for record in records:
                try:
                    await self._publisher.publish(self._topic, record["key"], record["payload"])
                    await self._repository.mark_published(record["messageId"])
                except Exception as exc:
                    logger.exception("Could not publish recommendation outbox record %s", record["messageId"])
                    await self._repository.mark_attempt(record["messageId"], str(exc))
            await asyncio.sleep(self._interval)

    def stop(self) -> None:
        self._running = False
