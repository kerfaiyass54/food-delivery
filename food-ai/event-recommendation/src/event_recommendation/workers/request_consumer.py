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
        self._max_retries = max(1, max_retries)
        self._retry_delay = retry_delay

    async def run(self) -> None:
        async for record in self._consumer:
            message = None
            try:
                message = json.loads(record.value.decode("utf-8"))
                for attempt in range(1, self._max_retries + 1):
                    try:
                        await self._use_case.execute(message)
                        await self._consumer.commit()
                        break
                    except Exception as exc:
                        logger.exception("Recommendation request attempt %s/%s failed",
                                         attempt, self._max_retries)
                        if attempt == self._max_retries:
                            await self._publisher.publish(
                                self._dead_letter_topic, str(record.key or "unknown"),
                                {"originalMessage": message, "error": str(exc),
                                 "attempts": attempt}
                            )
                            await self._consumer.commit()
                        else:
                            await asyncio.sleep(self._retry_delay * attempt)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                logger.error("Malformed recommendation message: %s", exc)
                await self._publisher.publish(
                    self._dead_letter_topic, str(record.key or "unknown"),
                    {"originalMessage": record.value.decode("utf-8", errors="replace"),
                     "error": str(exc), "attempts": 1}
                )
                await self._consumer.commit()
