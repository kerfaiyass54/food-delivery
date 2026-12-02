from datetime import datetime, time, timedelta
from typing import Any


class ScheduleAgent:
    async def run(
        self,
        requested_date,
        start_time,
        duration_minutes: int,
        restaurant_schedule: dict,
        fallback_start: time,
        fallback_end: time,
    ) -> dict[str, Any]:
        day_name = requested_date.strftime("%A")
        operating_days = restaurant_schedule.get("operatingDays") or []
        off_days = restaurant_schedule.get("offDays") or []
        if day_name in off_days:
            return {"valid": False, "reason": f"The restaurant is closed on {day_name}."}
        if operating_days and day_name not in operating_days:
            return {"valid": False, "reason": f"The restaurant is not scheduled to operate on {day_name}."}

        opens_at = restaurant_schedule.get("timeOpen") or fallback_start.isoformat()
        closes_at = restaurant_schedule.get("timeClose") or fallback_end.isoformat()
        schedule_start = time.fromisoformat(opens_at) if isinstance(opens_at, str) else opens_at
        schedule_end = time.fromisoformat(closes_at) if isinstance(closes_at, str) else closes_at

        if schedule_start >= schedule_end:
            return {"valid": False, "reason": "The restaurant service schedule is invalid."}

        start = datetime.combine(requested_date, start_time)
        end = start + timedelta(minutes=duration_minutes)
        if end.date() != requested_date:
            return {"valid": False, "reason": "The requested duration extends beyond the selected day."}
        if start_time < schedule_start or end.time() > schedule_end:
            return {"valid": False, "reason": "The requested time and duration fall outside the restaurant schedule."}

        return {
            "valid": True,
            "date": requested_date.isoformat(),
            "startTime": start_time.isoformat(),
            "endTime": end.time().isoformat(),
            "durationMinutes": duration_minutes,
            "serviceWindow": {"from": schedule_start.isoformat(), "to": schedule_end.isoformat()},
            "operatingDay": day_name,
        }
