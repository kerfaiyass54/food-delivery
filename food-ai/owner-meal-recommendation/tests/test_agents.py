import pytest
from datetime import date, time

from meal_recommendation.agents import ScheduleAgent


@pytest.mark.asyncio
async def test_schedule_agent_calculates_end_time():
    result = await ScheduleAgent().run(date(2026, 12, 10), time(18, 30), 90)
    assert result["valid"] is True
    assert result["endTime"] == "20:00:00"


@pytest.mark.asyncio
async def test_schedule_agent_rejects_duration_crossing_midnight():
    result = await ScheduleAgent().run(date(2026, 12, 10), time(23, 30), 90)
    assert result["valid"] is False
