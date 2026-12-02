from datetime import datetime, timedelta
from typing import Any

from .kafka_rpc import KafkaRpcClient


class ScheduleAgent:
    async def run(self, requested_date, start_time, duration_minutes: int) -> dict[str, Any]:
        start = datetime.combine(requested_date, start_time)
        end = start + timedelta(minutes=duration_minutes)
        if end.date() != requested_date:
            return {"valid": False, "reason": "The requested duration extends beyond the selected day."}
        return {
            "valid": True,
            "date": requested_date.isoformat(),
            "startTime": start_time.isoformat(),
            "endTime": end.time().isoformat(),
            "durationMinutes": duration_minutes,
        }


class ExistingMealsAgent:
    def __init__(self, rpc: KafkaRpcClient):
        self.rpc = rpc

    async def run(self, command_id: int | None, request: dict) -> dict:
        return await self.rpc.request(command_id, request)


class QuantityBudgetAgent:
    def __init__(self, rpc: KafkaRpcClient):
        self.rpc = rpc

    async def run(self, command_id: int | None, request: dict) -> dict:
        return await self.rpc.request(command_id, request)
