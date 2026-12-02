from datetime import datetime, timedelta
from typing import Any

from .kafka_rpc import KafkaRpcClient


class ScheduleAgent:
    async def run(
        self, requested_date, start_time, duration_minutes: int, schedule_start, schedule_end
    ) -> dict[str, Any]:
        if schedule_start >= schedule_end:
            return {"valid": False, "reason": "The service schedule must end after it starts."}

        start = datetime.combine(requested_date, start_time)
        end = start + timedelta(minutes=duration_minutes)
        if end.date() != requested_date:
            return {"valid": False, "reason": "The requested duration extends beyond the selected day."}
        if start_time < schedule_start or end.time() > schedule_end:
            return {"valid": False, "reason": "The requested time and duration fall outside the service schedule."}

        return {
            "valid": True,
            "date": requested_date.isoformat(),
            "startTime": start_time.isoformat(),
            "endTime": end.time().isoformat(),
            "durationMinutes": duration_minutes,
            "serviceWindow": {"from": schedule_start.isoformat(), "to": schedule_end.isoformat()},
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
