import json
from aiokafka import AIOKafkaProducer

class KafkaMessagePublisher:
    def __init__(self, producer: AIOKafkaProducer):
        self._producer = producer

    async def publish(self, topic: str, key: str, payload: dict) -> None:
        await self._producer.send_and_wait(
            topic, json.dumps(payload, default=str).encode("utf-8"),
            key=key.encode("utf-8")
        )
