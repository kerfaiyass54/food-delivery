from datetime import date, datetime, time, timedelta
from typing import Any

class ScheduleAgent:
    """Validates the requested service window against the restaurant's persisted schedule."""
    async def execute(self, requested_date: date, start_time: time, duration_minutes: int,
                      restaurant_schedule: dict[str, Any]) -> dict[str, Any]:
        weekday = requested_date.strftime("%A")
        operating_days = {str(day).casefold() for day in restaurant_schedule.get("operatingDays", [])}
        off_days = {str(day).casefold() for day in restaurant_schedule.get("offDays", [])}
        if weekday.casefold() in off_days:
            return {"valid": False, "reason": f"The restaurant is closed on {weekday}."}
        if operating_days and weekday.casefold() not in operating_days:
            return {"valid": False, "reason": f"The restaurant is not operating on {weekday}."}

        opens_at = restaurant_schedule.get("timeOpen")
        closes_at = restaurant_schedule.get("timeClose")
        if not opens_at or not closes_at:
            return {"valid": False, "reason": "The restaurant opening hours are not configured."}
        opening = time.fromisoformat(str(opens_at))
        closing = time.fromisoformat(str(closes_at))
        if opening >= closing:
            return {"valid": False, "reason": "The restaurant opening-hours configuration is invalid."}

        start = datetime.combine(requested_date, start_time)
        end = start + timedelta(minutes=duration_minutes)
        if end.date() != requested_date or start_time < opening or end.time() > closing:
            return {"valid": False, "reason": "The requested time and duration are outside restaurant opening hours."}
        return {
            "valid": True, "date": requested_date.isoformat(), "startTime": start_time.isoformat(),
            "endTime": end.time().isoformat(), "durationMinutes": duration_minutes,
            "serviceWindow": {"from": opening.isoformat(), "to": closing.isoformat()},
            "operatingDay": weekday,
        }
