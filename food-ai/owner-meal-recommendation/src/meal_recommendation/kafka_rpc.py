import asyncio
import json
import uuid
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer


class KafkaRpcClient:
    """One RPC client per agent/response topic; replies resolve by correlation ID only."""

    def __init__(self, bootstrap_servers: str, client_id: str, group_id: str,
                 request_topic: str, response_topic: str, timeout_seconds: float):
        self.bootstrap_servers = bootstrap_servers
        self.client_id = client_id
        self.group_id = f"{group_id}.{response_topic}"
        self.request_topic = request_topic
        self.response_topic = response_topic
        self.timeout_seconds = timeout_seconds
        self.producer: AIOKafkaProducer | None = None
        self.consumer: AIOKafkaConsumer | None = None
        self.pending: dict[str, asyncio.Future] = {}
        self.listener: asyncio.Task | None = None

    async def start(self) -> None:
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            client_id=self.client_id,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        )
        self.consumer = AIOKafkaConsumer(
            self.response_topic,
            bootstrap_servers=self.bootstrap_servers,
            client_id=f"{self.client_id}.{self.response_topic}.consumer",
            group_id=self.group_id,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
            auto_offset_reset="latest",
            enable_auto_commit=True,
        )
        await self.producer.start()
        await self.consumer.start()
        self.listener = asyncio.create_task(self._listen())

    async def close(self) -> None:
        if self.listener:
            self.listener.cancel()
            try:
                await self.listener
            except asyncio.CancelledError:
                pass
        if self.consumer:
            await self.consumer.stop()
        if self.producer:
            await self.producer.stop()
        for future in self.pending.values():
            if not future.done():
                future.set_exception(RuntimeError("Kafka RPC client stopped."))
        self.pending.clear()

    async def _listen(self) -> None:
        assert self.consumer is not None
        async for message in self.consumer:
            payload = message.value
            correlation_id = payload.get("correlationId")
            future = self.pending.get(correlation_id)
            if future is None or future.done():
                continue
            future.set_result(payload)

    async def request(self, command_id: int | None, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.producer:
            raise RuntimeError("Kafka RPC client has not started.")
        request_id = str(uuid.uuid4())
        correlation_id = str(uuid.uuid4())
        future = asyncio.get_running_loop().create_future()
        self.pending[correlation_id] = future
        envelope = {
            "requestId": request_id,
            "correlationId": correlation_id,
            "replyTo": self.response_topic,
            "commandId": command_id,
            "payload": payload,
        }
        try:
            await self.producer.send_and_wait(
                self.request_topic,
                envelope,
                headers=[
                    ("correlation-id", correlation_id.encode("utf-8")),
                    ("request-id", request_id.encode("utf-8")),
                    ("reply-to", self.response_topic.encode("utf-8")),
                ],
            )
            response = await asyncio.wait_for(future, timeout=self.timeout_seconds)
            if response.get("requestId") != request_id:
                raise RuntimeError("Kafka response requestId does not match the request.")
            if response.get("status") != "success":
                raise RuntimeError(response.get("error") or "Kafka agent request failed.")
            return response.get("data") or {}
        finally:
            self.pending.pop(correlation_id, None)
            if not future.done():
                future.cancel()
