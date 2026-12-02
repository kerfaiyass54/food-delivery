import pytest
from datetime import date, time

from meal_recommendation.agents import ScheduleAgent


@pytest.mark.asyncio
async def test_schedule_agent_uses_restaurant_opening_hours():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00", "operatingDays": ["Thursday"]}
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(18, 30), 90, schedule, time(8, 0), time(23, 0)
    )
    assert result["valid"] is True
    assert result["endTime"] == "20:00:00"


@pytest.mark.asyncio
async def test_schedule_agent_rejects_closed_weekday():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00", "offDays": ["Thursday"]}
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(18, 30), 90, schedule, time(8, 0), time(23, 0)
    )
    assert result["valid"] is False


@pytest.mark.asyncio
async def test_schedule_agent_rejects_duration_crossing_midnight():
    schedule = {"timeOpen": "09:00:00", "timeClose": "23:59:00"}
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(23, 30), 90, schedule, time(8, 0), time(23, 59)
    )
    assert result["valid"] is False


@pytest.mark.asyncio
async def test_schedule_agent_rejects_time_outside_service_window():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00"}
    result = await ScheduleAgent().run(
        date(2026, 12, 10), time(8, 30), 60, schedule, time(8, 0), time(23, 0)
    )
    assert result["valid"] is False
