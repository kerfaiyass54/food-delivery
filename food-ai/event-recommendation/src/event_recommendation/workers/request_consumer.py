import asyncio
import json
import logging
from aiokafka import AIOKafkaConsumer
from event_recommendation.application.generate_suggestions import GenerateSuggestions
from event_recommendation.infrastructure.kafka_producer import KafkaMessagePublisher

logger = logging.getLogger(__name__)

class RecommendationRequestConsumer:
    def __init__(self, consumer: AIOKafkaConsumer, use_case: GenerateSuggestions,
                 publisher: KafkaMessagePublisher, dead_letter_topic: str,
                 max_retries: int, retry_delay: float):
        self._consumer = consumer
        self._use_case = use_case
        self._publisher = publisher
        self._dead_letter_topic = dead_letter_topic
        self._max_retries = max_retries
        self._retry_delay = retry_delay

    async def run(self) -> None:
        async for record in self._consumer:
            try:
                message = json.loads(record.value.decode("utf-8"))
                await self._use_case.execute(message)
                await self._consumer.commit()
            except Exception as exc:
                logger.exception("Recommendation request failed")
                attempts = int(record.headers[-1][1].decode()) + 1 if record.headers and record.headers[-1][0] == "attempt" else 1
                if attempts >= self._max_retries:
                    await self._publisher.publish(self._dead_letter_topic, str(record.key or "unknown"), {
                        "originalMessage": record.value.decode("utf-8", errors="replace"),
                        "error": str(exc), "attempts": attempts
                    })
                    await self._consumer.commit()
                else:
                    await asyncio.sleep(self._retry_delay)
                    # Retry is delegated to Kafka redelivery by not committing this offset.
                    break
