from datetime import date, time
import pytest
from meal_recommendation.application.agents.schedule_agent import ScheduleAgent

@pytest.mark.asyncio
async def test_schedule_agent_accepts_opening_hours():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00", "operatingDays": ["Thursday"]}
    result = await ScheduleAgent().execute(date(2026, 12, 10), time(18, 30), 90, schedule)
    assert result["valid"] is True
    assert result["endTime"] == "20:00:00"

@pytest.mark.asyncio
async def test_schedule_agent_rejects_closed_weekday():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00", "offDays": ["Thursday"]}
    result = await ScheduleAgent().execute(date(2026, 12, 10), time(18, 30), 90, schedule)
    assert result["valid"] is False

@pytest.mark.asyncio
async def test_schedule_agent_rejects_time_outside_opening_hours():
    schedule = {"timeOpen": "09:00:00", "timeClose": "22:00:00"}
    result = await ScheduleAgent().execute(date(2026, 12, 10), time(8, 30), 60, schedule)
    assert result["valid"] is False

@pytest.mark.asyncio
async def test_schedule_agent_rejects_missing_hours():
    result = await ScheduleAgent().execute(date(2026, 12, 10), time(18, 30), 60, {})
    assert result["valid"] is False
