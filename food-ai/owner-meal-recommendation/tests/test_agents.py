import pytest
from datetime import date, time

from meal_recommendation.agents import ScheduleAgent


@pytest.mark.asyncio
async def test_schedule_agent_calculates_end_time_inside_service_window():
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(18, 30), 90, time(9, 0), time(22, 0)
    )
    assert result["valid"] is True
    assert result["endTime"] == "20:00:00"


@pytest.mark.asyncio
async def test_schedule_agent_rejects_duration_crossing_midnight():
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(23, 30), 90, time(9, 0), time(23, 59)
    )
    assert result["valid"] is False


@pytest.mark.asyncio
async def test_schedule_agent_rejects_time_outside_service_window():
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(8, 30), 60, time(9, 0), time(22, 0)
    )
    assert result["valid"] is False
