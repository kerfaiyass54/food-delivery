import asyncio
import json
import uuid
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError
from .security import kafka_security_options


class KafkaRpcClient:
    """Request/reply adapter bound to one request and response topic pair."""

    def __init__(
        self,
        bootstrap_servers: str,
        client_id: str,
        group_id: str,
        request_topic: str,
        response_topic: str,
        timeout_seconds: float,
    ) -> None:
        self._bootstrap_servers = bootstrap_servers
        self._client_id = client_id
        self._group_id = f"{group_id}.{response_topic}"
        self._request_topic = request_topic
        self._response_topic = response_topic
        self._timeout_seconds = timeout_seconds
        self._producer: AIOKafkaProducer | None = None
        self._consumer: AIOKafkaConsumer | None = None
        self._pending: dict[str, asyncio.Future] = {}
        self._listener: asyncio.Task | None = None

    async def start(self) -> None:
        producer = AIOKafkaProducer(
            bootstrap_servers=self._bootstrap_servers,
            client_id=self._client_id,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            **kafka_security_options(),
        )
        consumer = AIOKafkaConsumer(
            self._response_topic,
            bootstrap_servers=self._bootstrap_servers,
            client_id=f"{self._client_id}.{self._response_topic}.consumer",
            group_id=self._group_id,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
            auto_offset_reset="latest",
            enable_auto_commit=True,
            **kafka_security_options(),
        )
        producer_started = False
        consumer_started = False
        try:
            await producer.start()
            producer_started = True
            await consumer.start()
            consumer_started = True
        except Exception:
            if consumer_started:
                await consumer.stop()
            if producer_started:
                await producer.stop()
            raise

        self._producer = producer
        self._consumer = consumer
        self._listener = asyncio.create_task(
            self._listen(), name=f"kafka-rpc-{self._response_topic}"
        )

    async def close(self) -> None:
        if self._listener:
            self._listener.cancel()
            try:
                await self._listener
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
        if self._producer:
            await self._producer.stop()
            self._producer = None

        for future in self._pending.values():
            if not future.done():
                future.cancel()
        self._pending.clear()

    async def _listen(self) -> None:
        assert self._consumer is not None
        async for message in self._consumer:
            payload = message.value
            if not isinstance(payload, dict):
                continue
            correlation_id = payload.get("correlationId")
            if not isinstance(correlation_id, str):
                continue
            future = self._pending.get(correlation_id)
            if future is None or future.done():
                continue
            future.set_result(payload)

    async def request(
        self, command_id: int | None, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if self._producer is None:
            raise RuntimeError("Kafka RPC client has not started.")

        request_id = str(uuid.uuid4())
        correlation_id = str(uuid.uuid4())
        future = asyncio.get_running_loop().create_future()
        self._pending[correlation_id] = future
        envelope = {
            "requestId": request_id,
            "correlationId": correlation_id,
            "replyTo": self._response_topic,
            "commandId": command_id,
            "payload": payload,
        }

        try:
            await self._producer.send_and_wait(
                self._request_topic,
                envelope,
                headers=[
                    ("correlation-id", correlation_id.encode("utf-8")),
                    ("request-id", request_id.encode("utf-8")),
                    ("reply-to", self._response_topic.encode("utf-8")),
                ],
            )
            response = await asyncio.wait_for(future, timeout=self._timeout_seconds)
            if response.get("requestId") != request_id:
                raise RuntimeError("Kafka reply requestId does not match the outstanding request.")
            if response.get("status") != "success":
                raise RuntimeError(response.get("error") or "Downstream agent request failed.")
            return response.get("data") or {}
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"Timed out waiting for {self._response_topic}.") from exc
        except KafkaError as exc:
            raise RuntimeError(f"Kafka request failed for {self._request_topic}.") from exc
        finally:
            self._pending.pop(correlation_id, None)
            if not future.done():
                future.cancel()
